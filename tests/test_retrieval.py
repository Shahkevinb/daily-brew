"""Tests for KB loading and BM25 retrieval relevance."""

from services.retrieval_service import BM25Retriever, load_kb_entries


def test_kb_loads_20_entries_and_preserves_original_5():
    entries = load_kb_entries()
    assert len(entries) == 20
    by_id = {e.id: e for e in entries}
    for orig_id in ("kb-001", "kb-002", "kb-003", "kb-004", "kb-005"):
        assert orig_id in by_id
    assert "2–6°C" in by_id["kb-001"].text
    assert "1 part coarse-ground coffee with 8 parts cold water" in by_id["kb-002"].text
    assert "Never give medical advice" in by_id["kb-003"].text
    assert "1–2 business days" in by_id["kb-004"].text
    assert "150 mg caffeine" in by_id["kb-005"].text


def test_retrieval_returns_top_relevant_entries_capped_at_3():
    retriever = BM25Retriever()
    hits = retriever.retrieve("How do I make cold brew at home with coarse coffee?")
    assert 1 <= len(hits) <= 3
    assert hits[0][0].id == "kb-002"


def test_hinglish_query_retrieval():
    retriever = BM25Retriever()
    hits = retriever.retrieve("Cold brew bottle open karne ke baad kitne din chalega?")
    hit_ids = [e.id for e, _ in hits]
    assert "kb-001" in hit_ids or "kb-013" in hit_ids


def test_arabic_query_retrieval_for_uae():
    retriever = BM25Retriever()
    hits = retriever.retrieve("كم سعر التوصيل في دبي؟", country="uae")
    hit_ids = [e.id for e, _ in hits]
    assert any(k in hit_ids for k in ("kb-011", "kb-015"))


def test_off_topic_query_returns_empty_below_threshold():
    retriever = BM25Retriever()
    hits = retriever.retrieve("Who won the IPL cricket tournament last season?")
    assert hits == []
