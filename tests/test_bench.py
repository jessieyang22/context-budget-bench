from bench.compressors import BM25, METHODS
from bench.score import answer_numbers, multiset_recall, nnum, text_scores, tok_counter
from bench.textprep import chunk_pages, numbers, tokens

PAGES = [
    "Annual report\nForward looking statements\nRisk factors apply to everything here",
    "Consolidated Statement of Cash Flows\nPurchases of property, plant and equipment (1,577) (1,373)\nNet income 5,363",
    "Legal proceedings\nNone material",
]


def test_tokens_and_numbers():
    assert tokens("Capex was $1,577.") == ["Capex", "was", "$", "1,577."]
    assert numbers("$1,577.00 and 16%") == ["1577.00", "16"]
    assert nnum("1577.00") == "1577" and nnum("2.50") == "2.5"


def test_chunk_pages_keeps_page_ids():
    ch = chunk_pages(PAGES, target=5)
    assert {c["page"] for c in ch} == {0, 1, 2}
    assert sum(c["ntok"] for c in ch) == sum(len(tokens(p)) for p in PAGES)


def test_bm25_ranks_cash_flow_page_first():
    s = BM25(PAGES).scores("FY2018 capital expenditure purchases of property plant equipment cash flow")
    assert max(range(3), key=lambda i: s[i]) == 1


def test_every_method_respects_budget():
    ch = chunk_pages(PAGES, target=5)
    idx, pidx = BM25([c["text"] for c in ch]), BM25(PAGES)
    for name, fn in METHODS.items():
        kept = fn(ch, "property plant equipment", 12, index=idx, page_index=pidx, pages=PAGES)
        assert sum(ch[i]["ntok"] for i in kept) <= 12, name
        assert kept == sorted(kept), name


def test_recall_and_answer_scoring():
    assert multiset_recall(tok_counter("a a b"), tok_counter("a b")) == 2 / 3
    q = {"answer": "$1577.00", "evidence": [{"evidence_text": PAGES[1]}]}
    assert answer_numbers(q) == ["1577"]
    assert text_scores(q, PAGES[1])["ans_kept_text"] == 1
    assert text_scores(q, PAGES[0])["ans_kept_text"] == 0
    assert text_scores(q, PAGES[1])["recall_text"] == 1.0


def test_computed_answers_are_not_scored():
    q = {"answer": "The ratio is 0.42", "evidence": [{"evidence_text": PAGES[1]}]}
    assert answer_numbers(q) == []
