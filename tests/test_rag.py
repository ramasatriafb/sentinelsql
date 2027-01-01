"""Unit tests for PostgreSQL pgvector + tsvector Hybrid RAG (RRF) helpers."""

from __future__ import annotations

import pytest

from core.rag import build_hybrid_rrf_sql, chunk_text, compute_rrf_scores


def test_chunk_text_with_overlap_and_deterministic_hash():
    text = " ".join(f"word{i}" for i in range(100))
    chunks1 = chunk_text(text, document_name="sop.pdf", section="Page 1", chunk_size=120, overlap=20)
    chunks2 = chunk_text(text, document_name="sop.pdf", section="Page 1", chunk_size=120, overlap=20)

    assert len(chunks1) >= 2
    assert [c.content_hash for c in chunks1] == [c.content_hash for c in chunks2]
    assert len({c.content_hash for c in chunks1}) == len(chunks1)


def test_chunk_text_rejects_invalid_overlap():
    with pytest.raises(ValueError):
        chunk_text("hello world", document_name="a.pdf", chunk_size=50, overlap=50)


def test_compute_rrf_scores_boosts_hybrid_overlap():
    # doc_b appears in BOTH vector (#2) and full-text (#1), so it should beat doc_a (vector #1 only)
    ranked = compute_rrf_scores(
        vector_ids=["doc_a", "doc_b", "doc_c"],
        fts_ids=["doc_b", "doc_d"],
        k=60,
        top_n=3,
    )
    assert ranked[0]["id"] == "doc_b"
    assert ranked[0]["vec_rank"] == 2
    assert ranked[0]["fts_rank"] == 1
    assert ranked[0]["rrf_score"] > ranked[1]["rrf_score"]


def test_build_hybrid_rrf_sql_is_parameterized_and_uses_k60():
    sql = build_hybrid_rrf_sql(rrf_k=60)
    assert "embedding <=> $1::vector" in sql
    assert "websearch_to_tsquery('english', $2)" in sql
    assert "1.0 / (60 + v.vec_rank)" in sql
    assert "1.0 / (60 + f.fts_rank)" in sql
    assert "FULL OUTER JOIN" in sql
    assert "LIMIT $4" in sql
