"""Score any compressor's output with the same text-only checks the
baselines get, so a learned compressor can be dropped into the tables.

Input JSONL, one line per (question, ratio):
  {"id": "financebench_id_03029", "ratio": 10, "compressed": "...text..."}

usage: python -m bench.score_external --fb PATH --pred preds.jsonl --name mycomp
"""
import argparse
import csv
import json
import os

from .score import text_scores
from .textprep import tokens


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fb", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--name", default="external")
    ap.add_argument("--out", default="results/external.csv")
    a = ap.parse_args()
    qs = {}
    for l in open(os.path.join(a.fb, "data/financebench_open_source.jsonl")):
        q = json.loads(l)
        qs[q["financebench_id"]] = q
    rows = []
    for l in open(a.pred):
        p = json.loads(l)
        q = qs[p["id"]]
        r = {"id": p["id"], "qtype": q["question_type"], "ratio": p["ratio"], "method": a.name,
             "kept_tokens": len(tokens(p["compressed"]))}
        r.update(text_scores(q, p["compressed"]))
        rows.append(r)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    by = {}
    for r in rows:
        by.setdefault(r["ratio"], []).append(r)
    for ratio in sorted(by):
        rs = by[ratio]
        sc = [r for r in rs if r["ans_scored"]]
        print(f"ratio {ratio}: n={len(rs)} mean evidence recall {sum(r['recall_text'] for r in rs) / len(rs):.3f}"
              f"  answer kept {sum(r['ans_kept_text'] for r in sc)}/{len(sc)}")


if __name__ == "__main__":
    main()
