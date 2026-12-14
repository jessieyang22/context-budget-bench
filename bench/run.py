"""Evidence-survival benchmark for context compression on FinanceBench.

For every question, compress the full filing to 1/ratio of its tokens with
each baseline, then check whether the gold evidence is still there.

usage: python -m bench.run --fb PATH_TO_FINANCEBENCH_CLONE [--out results]
"""
import argparse
import csv
import json
import os
import time
from collections import Counter

from .compressors import BM25, METHODS
from .score import SURVIVE, answer_numbers, multiset_recall, nnum, text_scores, tok_counter
from .textprep import chunk_pages, extract_pages, numbers, tokens

RATIOS = [2, 4, 10, 25, 50, 100, 226]


def locate_page(ev_tok, pages_tok, hint):
    """FinanceBench page numbers can be off by one against a given PDF
    reader. Pick the page near the hint that best contains the evidence."""
    best, best_r = hint, -1.0
    for p in range(max(0, hint - 2), min(len(pages_tok), hint + 3)):
        r = multiset_recall(ev_tok, pages_tok[p])
        if r > best_r:
            best, best_r = p, r
    return best, best_r


def load_doc(fb, dn, cache):
    pages = extract_pages(os.path.join(fb, "pdfs", dn + ".pdf"), cache)
    chunks = chunk_pages(pages)
    return {
        "pages": pages,
        "chunks": chunks,
        "index": BM25([c["text"] for c in chunks]),
        "page_index": BM25(pages),
        "pages_tok": [tok_counter(p) for p in pages],
        "ntok": sum(c["ntok"] for c in chunks),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fb", required=True)
    ap.add_argument("--out", default="results")
    ap.add_argument("--cache", default=".cache/pages")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    qs = [json.loads(l) for l in open(os.path.join(a.fb, "data/financebench_open_source.jsonl"))]
    if a.limit:
        qs = qs[: a.limit]

    docs, rows, t0 = {}, [], time.time()
    for qi, q in enumerate(qs):
        dn = q["doc_name"]
        if dn not in docs:
            docs[dn] = load_doc(a.fb, dn, a.cache)
        d = docs[dn]

        evs = []
        for e in q["evidence"]:
            et = tok_counter(e["evidence_text"])
            page, full_r = locate_page(et, d["pages_tok"], int(e["evidence_page_num"]))
            evs.append({"tok": et, "page": page, "full_recall": full_r})
        matchable = min(e["full_recall"] for e in evs) >= SURVIVE
        ans = answer_numbers(q)
        gold_pages = sorted({e["page"] for e in evs})
        gold_tok = sum(len(tokens(d["pages"][p])) for p in gold_pages)

        for ratio in RATIOS:
            budget = max(1, d["ntok"] // ratio)
            for mname, fn in METHODS.items():
                kept = fn(d["chunks"], q["question"], budget, index=d["index"],
                          page_index=d["page_index"], pages=d["pages"])
                kept_by_page = {}
                for i in kept:
                    c = d["chunks"][i]
                    kept_by_page.setdefault(c["page"], Counter()).update(tok_counter(c["text"]))
                recs = [multiset_recall(e["tok"], kept_by_page.get(e["page"], Counter())) for e in evs]
                gold_nums = {nnum(x) for i in kept if d["chunks"][i]["page"] in gold_pages
                             for x in numbers(d["chunks"][i]["text"])}
                kept_text = "\n".join(d["chunks"][i]["text"] for i in kept)
                row = {
                    "id": q["financebench_id"], "doc": dn, "qtype": q["question_type"],
                    "reasoning": q["question_reasoning"], "n_evidence": len(evs),
                    "doc_tokens": d["ntok"], "gold_page_tokens": gold_tok,
                    "ratio": ratio, "budget": budget, "method": mname,
                    "kept_tokens": sum(d["chunks"][i]["ntok"] for i in kept),
                    "matchable": int(matchable),
                    "page_hit": int(all(p in kept_by_page for p in gold_pages)),
                    "recall_page": round(min(recs), 4),
                    "ans_kept_page": int(bool(ans) and all(x in gold_nums for x in ans)),
                }
                row.update(text_scores(q, kept_text))
                rows.append(row)
        if (qi + 1) % 25 == 0:
            print(f"{qi + 1}/{len(qs)} questions, {len(docs)} docs, {time.time() - t0:.0f}s", flush=True)

    path = os.path.join(a.out, "per_question.csv")
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("wrote", path, len(rows), "rows")


if __name__ == "__main__":
    main()
