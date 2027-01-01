"""PostgreSQL pgvector + tsvector Hybrid RAG utilities with Reciprocal Rank Fusion (RRF).

Follows zero-budget production standards:
- Single PostgreSQL instance (HNSW cosine vector index + GIN tsvector index)
- Parameterized SQL queries ($1, $2, ...)
- Standard RRF fusion constant k = 60
- Lightweight idempotent chunking with SHA-256 content_hash deduplication
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class DocumentChunk:
    """Normalized text chunk ready for idempotent PostgreSQL ingestion."""

    document_name: str
    section: str
    content: str
    content_hash: str


def compute_content_hash(document_name: str, section: str, content: str) -> str:
    """Return a deterministic SHA-256 hash to prevent duplicate ingestion."""
    raw = f"{document_name}::{section}::{content.strip()}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def chunk_text(
    text: str,
    *,
    document_name: str,
    section: str = "General",
    chunk_size: int = 800,
    overlap: int = 120,
) -> list[DocumentChunk]:
    """Split text into overlapping chunks with deterministic deduplication hashes."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive.")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be >= 0 and smaller than chunk_size.")

    cleaned = " ".join(text.split())
    if not cleaned:
        return []

    chunks: list[DocumentChunk] = []
    step = chunk_size - overlap
    for start in range(0, len(cleaned), step):
        piece = cleaned[start : start + chunk_size].strip()
        if not piece:
            continue
        chunks.append(
            DocumentChunk(
                document_name=document_name,
                section=section,
                content=piece,
                content_hash=compute_content_hash(document_name, section, piece),
            )
        )
        if start + chunk_size >= len(cleaned):
            break
    return chunks


def extract_pdf_chunks(
    pdf_path: str,
    *,
    chunk_size: int = 800,
    overlap: int = 120,
) -> list[DocumentChunk]:
    """Lightweight PDF chunking using PyMuPDF (fitz) — optional dependency."""
    import fitz  # type: ignore[import-not-found]
    from pathlib import Path

    doc_name = Path(pdf_path).name
    results: list[DocumentChunk] = []
    with fitz.open(pdf_path) as doc:
        for page_num, page in enumerate(doc, start=1):
            page_text = page.get_text("text")
            results.extend(
                chunk_text(
                    page_text,
                    document_name=doc_name,
                    section=f"Page {page_num}",
                    chunk_size=chunk_size,
                    overlap=overlap,
                )
            )
    return results


def build_hybrid_rrf_sql(rrf_k: int = 60) -> str:
    """Build parameterized PostgreSQL Hybrid Search SQL using Reciprocal Rank Fusion (RRF).

    Parameters:
        $1: query embedding vector string (e.g., '[0.01, -0.02, ...]')
        $2: lexical search query text (passed to websearch_to_tsquery)
        $3: candidate limit per retriever (integer, e.g., 20)
        $4: final top-k rows to return (integer, e.g., 5)
    """
    k_int = max(1, int(rrf_k))
    return f"""
WITH vector_search AS (
    SELECT
        id,
        ROW_NUMBER() OVER (ORDER BY embedding <=> $1::vector) AS vec_rank
    FROM sop_documents
    WHERE embedding IS NOT NULL
    ORDER BY embedding <=> $1::vector
    LIMIT $3
),
fts_search AS (
    SELECT
        id,
        ROW_NUMBER() OVER (
            ORDER BY ts_rank_cd(search_vector, websearch_to_tsquery('english', $2)) DESC
        ) AS fts_rank
    FROM sop_documents
    WHERE search_vector @@ websearch_to_tsquery('english', $2)
    ORDER BY ts_rank_cd(search_vector, websearch_to_tsquery('english', $2)) DESC
    LIMIT $3
),
fused AS (
    SELECT
        COALESCE(v.id, f.id) AS doc_id,
        v.vec_rank,
        f.fts_rank,
        COALESCE(1.0 / ({k_int} + v.vec_rank), 0.0)
            + COALESCE(1.0 / ({k_int} + f.fts_rank), 0.0) AS rrf_score
    FROM vector_search v
    FULL OUTER JOIN fts_search f ON v.id = f.id
)
SELECT
    d.id,
    d.document_name,
    d.section,
    d.content,
    fused.vec_rank,
    fused.fts_rank,
    ROUND(fused.rrf_score::numeric, 6) AS rrf_score
FROM fused
JOIN sop_documents d ON d.id = fused.doc_id
ORDER BY fused.rrf_score DESC
LIMIT $4
""".strip()


def compute_rrf_scores(
    vector_ids: list[str],
    fts_ids: list[str],
    *,
    k: int = 60,
    top_n: int = 5,
) -> list[dict[str, Any]]:
    """Pure-Python Reciprocal Rank Fusion scorer for deterministic unit testing and A/B evals."""
    scores: dict[str, dict[str, Any]] = {}

    for rank, doc_id in enumerate(vector_ids, start=1):
        entry = scores.setdefault(doc_id, {"id": doc_id, "vec_rank": None, "fts_rank": None, "rrf_score": 0.0})
        entry["vec_rank"] = rank
        entry["rrf_score"] += 1.0 / (k + rank)

    for rank, doc_id in enumerate(fts_ids, start=1):
        entry = scores.setdefault(doc_id, {"id": doc_id, "vec_rank": None, "fts_rank": None, "rrf_score": 0.0})
        entry["fts_rank"] = rank
        entry["rrf_score"] += 1.0 / (k + rank)

    ranked = sorted(scores.values(), key=lambda x: x["rrf_score"], reverse=True)
    return [
        {**item, "rrf_score": round(item["rrf_score"], 6)}
        for item in ranked[:top_n]
    ]
