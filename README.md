# context-budget-bench

An open harness for one question about compressing long financial filings before they reach an LLM. At a given compression ratio, does the passage that answers the question survive?

It runs on the 150-question open sample of FinanceBench (Patronus AI) over 84 full 10-K, 10-Q, and 8-K filings. It scores five open baselines at 2x to 226x. A separate scorer takes any compressor's output as plain text, so a learned compressor can be dropped into the same tables.

## Why this exists

[Compresr](https://compresr.ai) (YC W26, San Francisco) sells question-aware context compression for agents and RAG. You send the query and the context, and it returns a shorter context that keeps what the answer needs. Public claims from its site and its [YC page](https://www.ycombinator.com/companies/compresr):

- On FinanceBench (128 questions over SEC filings), its latte_v2 model at about 2x compression moved GPT-5.2 accuracy from 73% to 77% while cutting average context from about 106K to 56K tokens.
- A Boeing 10-K demo went from 112,552 tokens to 498 (226x).
- It also ships an open-source agent proxy, [Context-Gateway](https://github.com/Compresr-ai/Context-Gateway).

End-to-end accuracy mixes two things, whether the compressor kept the evidence and whether the model reasoned well over it. This harness isolates the first one, with no LLM calls and no API keys. It answers "how much evidence is left at 10x, 50x, or 226x, and which questions lose it first," and gives a floor that any learned compressor should clear.

## What I built

- `bench/textprep.py` extracts each filing page by page with PyMuPDF and splits pages into about 60-token chunks on line breaks, so every chunk knows its page.
- `bench/compressors.py` has five baselines. Each keeps chunks up to a token budget of filing length divided by the ratio, then restores document order.
  - `bm25_chunk` ranks chunks by BM25 against the question.
  - `bm25_window` is BM25 plus the chunk before and after each hit, so table rows keep their headers.
  - `bm25_page` ranks whole pages.
  - `head_truncate` keeps the start of the filing.
  - `random` keeps random chunks (seed 0).
- `bench/score.py` has the checks.
  - Page hit means some kept text came from every gold evidence page.
  - Evidence recall is the share of the gold evidence passage's tokens kept on its page.
  - Answer survival covers the 33 questions whose answer numbers appear verbatim in the gold evidence (read off the page, not computed). It checks whether those numbers are still in the kept text.
- `bench/run.py` runs every question by method by ratio (5,250 rows in `results/per_question.csv`).
- `bench/summarize.py` writes `results/summary.md` and the summary CSVs.
- `bench/score_external.py` scores any compressor's output with the text-only checks.
- `tests/` has unit tests for tokenizing, chunking, BM25, budgets, and scoring.

FinanceBench page numbers are sometimes off by one against PyMuPDF, so the runner matches each evidence passage to the best page within two of the listed one. 141 of 150 passages match their page at 90%+ token recall.

## Results

Full tables are in [results/summary.md](results/summary.md). Tokens here are word pieces (words, numbers, and punctuation marks), so ratios carry over to BPE tokenizers but absolute counts differ from GPT-style counts.

**There is a lot of room.** The median filing is 85,306 tokens. The gold evidence pages are a median 1/158 of the filing. An oracle that keeps only the gold pages compresses 10x or more on 95% of questions and 226x or more on 33%.

**Keyword retrieval leaves much of that room on the table.** Answer survival on the 33 extractive questions, kept on the gold page:

| ratio | bm25_window | bm25_chunk | bm25_page | head_truncate | random |
|---|---|---|---|---|---|
| 2 | 90.9 | 93.9 | 87.9 | 78.8 | 42.4 |
| 4 | 84.8 | 75.8 | 78.8 | 57.6 | 18.2 |
| 10 | 66.7 | 66.7 | 60.6 | 33.3 | 12.1 |
| 25 | 60.6 | 57.6 | 45.5 | 9.1 | 6.1 |
| 50 | 39.4 | 48.5 | 27.3 | 3.0 | 3.0 |
| 100 | 27.3 | 39.4 | 21.2 | 3.0 | 0.0 |
| 226 | 18.2 | 9.1 | 3.0 | 0.0 | 0.0 |

At 10x, the best keyword baseline loses the answer number on 1 in 3 extractive questions, even though an oracle could keep every gold page at that ratio for 95% of questions. That gap is what a learned, question-aware compressor is for.

**Multi-passage questions break first.** With `bm25_window`, the share of questions where every gold page keeps some text:

| ratio | 1 passage (n=115) | 2 passages (n=31) | 3 passages (n=4) |
|---|---|---|---|
| 2 | 95.7 | 96.8 | 50.0 |
| 10 | 78.3 | 51.6 | 25.0 |
| 50 | 46.1 | 19.4 | 0.0 |
| 226 | 29.6 | 6.5 | 0.0 |

When the answer needs two statements (say, a cash flow line and a balance sheet line), one query has to pull both pages. At 10x the baseline reaches both on about half of these questions. This is the slice I'd test any compressor on first.

**FinanceBench's "domain-relevant" questions are the hardest to retrieve by keyword.** At 10x, `bm25_window` reaches every gold page on 54% of domain-relevant questions, against 82% for metrics-generated and 78% for novel-generated. Domain-relevant questions are phrased like an analyst would ask them, for example whether a company has a healthy liquidity profile, rather than naming the line item.

## How to plug in another compressor

Write one JSON line per question and ratio.

```
{"id": "financebench_id_03029", "ratio": 10, "compressed": "...the compressed context..."}
```

Then run the scorer.

```
python -m bench.score_external --fb financebench --pred preds.jsonl --name my_compressor
```

It prints mean evidence recall and answer survival per ratio, using the same text-only checks as the "Text-only check" table in `results/summary.md`. Those checks don't need chunk or page ids, so token-level pruning that returns one string works.

## How to run

```
git clone --depth 1 https://github.com/patronus-ai/financebench.git   # about 670 MB of PDFs
pip install -r requirements.txt
python -m pytest -q tests
python -m bench.run --fb financebench --out results     # about 2 minutes on a laptop
python -m bench.summarize
```

## Limits

- This measures whether evidence survives, not whether an LLM answers correctly. Keeping the evidence is necessary for a correct answer, not sufficient.
- The text-only checks are looser than the page-aware ones. Common words and repeated numbers (a revenue figure in both MD&A and the income statement) can count as kept even when they came from a different page.
- Answer survival covers only 33 questions, since most FinanceBench answers are computed. Each one is worth about 3 points.
- The gold evidence for some questions is a whole page, so full-passage recall is a strict bar at high ratios. Page hit and answer survival are the better headline checks there.
- The baselines are simple on purpose. They are a floor, not a model of how Compresr or any other product works.
- 150 questions is the public sample only. The full FinanceBench set is not public.

## Data and license

FinanceBench is by Patronus AI ([repo](https://github.com/patronus-ai/financebench), [paper](https://arxiv.org/abs/2311.11944)) and is released under CC BY-NC 4.0. This repo does not copy its questions, answers, evidence text, or PDFs. It stores only question ids, document names, and computed scores, and it reads the data from your own clone at run time. The filings themselves are public SEC documents.

Code in this repo is MIT licensed (see LICENSE).
