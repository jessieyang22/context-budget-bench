"""Baseline query-aware and query-blind context compressors.

Every compressor takes (chunks, query, budget_tokens) and returns the ids of
the chunks it keeps. Kept chunks are always passed on in document order.
These are simple open baselines. They are the floor a learned compressor
should beat, not a model of any vendor's method."""
import math
import random
from collections import Counter

from .textprep import norm_tok, tokens

STOP = set(
    "the a an of and or to in for on by with as at from is are was were be been "
    "what which how much many did does do its it this that their there than "
    "per fy company s according".split()
)


def _terms(text):
    return [norm_tok(t) for t in tokens(text) if t[0].isalnum() and norm_tok(t) not in STOP]


class BM25:
    def __init__(self, docs, k1=1.5, b=0.75):
        self.tfs = [Counter(_terms(d)) for d in docs]
        self.lens = [sum(tf.values()) for tf in self.tfs]
        self.avg = (sum(self.lens) / len(self.lens)) if self.lens else 1.0
        df = Counter()
        for tf in self.tfs:
            df.update(tf.keys())
        n = len(docs)
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}
        self.k1, self.b = k1, b

    def scores(self, query):
        q = set(_terms(query))
        out = []
        for tf, ln in zip(self.tfs, self.lens):
            s = 0.0
            for t in q:
                f = tf.get(t)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * ln / self.avg))
            out.append(s)
        return out


def _fill(order, chunks, budget):
    kept, used = [], 0
    for i in order:
        n = chunks[i]["ntok"]
        if used + n > budget:
            continue
        kept.append(i)
        used += n
        if used >= budget:
            break
    return sorted(kept)


def head(chunks, query, budget, **_):
    return _fill(range(len(chunks)), chunks, budget)


def rand(chunks, query, budget, seed=0, **_):
    order = list(range(len(chunks)))
    random.Random(seed).shuffle(order)
    return _fill(order, chunks, budget)


def bm25(chunks, query, budget, index=None, **_):
    index = index or BM25([c["text"] for c in chunks])
    s = index.scores(query)
    order = sorted(range(len(chunks)), key=lambda i: -s[i])
    return _fill(order, chunks, budget)


def bm25_window(chunks, query, budget, index=None, **_):
    """BM25 hit plus the chunk before and after it, so table rows keep
    their column headers and line labels."""
    index = index or BM25([c["text"] for c in chunks])
    s = index.scores(query)
    order, seen = [], set()
    for i in sorted(range(len(chunks)), key=lambda i: -s[i]):
        for j in (i, i - 1, i + 1):
            if 0 <= j < len(chunks) and j not in seen:
                seen.add(j)
                order.append(j)
    return _fill(order, chunks, budget)


def bm25_page(chunks, query, budget, page_index=None, pages=None, **_):
    """Rank whole pages, keep pages in score order until the budget is hit."""
    s = page_index.scores(query)
    by_page = {}
    for c in chunks:
        by_page.setdefault(c["page"], []).append(c["id"])
    order = []
    for p in sorted(range(len(pages)), key=lambda p: -s[p]):
        order.extend(by_page.get(p, []))
    return _fill(order, chunks, budget)


METHODS = {
    "head_truncate": head,
    "random": rand,
    "bm25_chunk": bm25,
    "bm25_window": bm25_window,
    "bm25_page": bm25_page,
}
