"""Scoring shared by the baselines and by external compressor outputs.

Two kinds of checks.
- Page-aware (baselines only, since we know which page each kept chunk came
  from): did any kept text come from every gold evidence page, and how much
  of the gold evidence passage survives on that page.
- Text-only (works for any compressor, including token-level pruning that
  returns a single string): how much of the gold evidence's token multiset
  survives anywhere, and whether the answer's numbers survive anywhere.
"""
from collections import Counter

from .textprep import norm_tok, numbers, tokens

YEARS = {str(y) for y in range(1990, 2031)}
SURVIVE = 0.9


def nnum(x):
    x = x.replace(",", "")
    if "." in x:
        x = x.rstrip("0").rstrip(".")
    return x


def tok_counter(text):
    return Counter(norm_tok(t) for t in tokens(text))


def multiset_recall(need, have):
    if not need:
        return 1.0
    hit = sum(min(c, have.get(t, 0)) for t, c in need.items())
    return hit / sum(need.values())


def answer_numbers(q):
    """Numbers in the gold answer that also appear verbatim in the gold
    evidence. A question is scored on answer survival only when every answer
    number does (the answer is read off the page, not computed)."""
    an = [nnum(a) for a in numbers(q["answer"])]
    an = [a for a in an if a not in YEARS and len(a.replace(".", "")) >= 2]
    evn = {nnum(x) for e in q["evidence"] for x in numbers(e["evidence_text"])}
    if an and all(a in evn for a in an):
        return sorted(set(an))
    return []


def text_scores(q, kept_text):
    """Page-agnostic scores for any compressed context string."""
    have = tok_counter(kept_text)
    recs = [multiset_recall(tok_counter(e["evidence_text"]), have) for e in q["evidence"]]
    ans = answer_numbers(q)
    kept_nums = {nnum(x) for x in numbers(kept_text)}
    return {
        "recall_text": round(min(recs), 4),
        "ans_scored": int(bool(ans)),
        "ans_kept_text": int(bool(ans) and all(x in kept_nums for x in ans)),
    }
