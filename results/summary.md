# Results (FinanceBench open sample, 150 questions, 84 filings)

- Median filing length 85,306 word-piece tokens (min 1,115, max 281,200).
- Gold evidence pages are a median 1/158 of the filing. An oracle that keeps only the gold pages reaches 10x or more on 95% of questions and 226x or more on 33%.
- 141 of 150 questions have evidence text that matches the PDF extraction at 90%+ token recall. 33 have an answer read directly off the page (scored on answer survival).

## Every gold evidence page has some kept text (% of 150 questions)

| ratio | bm25_window | bm25_chunk | bm25_page | head_truncate | random |
|---|---|---|---|---|---|
| 2 | 94.7 | 99.3 | 74.7 | 66.0 | 98.7 |
| 4 | 84.7 | 92.7 | 59.3 | 34.0 | 87.3 |
| 10 | 71.3 | 80.7 | 45.3 | 20.7 | 53.3 |
| 25 | 51.3 | 62.7 | 31.3 | 14.0 | 29.3 |
| 50 | 39.3 | 49.3 | 26.7 | 11.3 | 18.0 |
| 100 | 32.7 | 35.3 | 23.3 | 8.7 | 12.0 |
| 226 | 24.0 | 24.7 | 17.3 | 4.0 | 10.0 |

## Mean share of gold evidence tokens kept on the gold page (%)

| ratio | bm25_window | bm25_chunk | bm25_page | head_truncate | random |
|---|---|---|---|---|---|
| 2 | 83.6 | 79.2 | 72.2 | 61.3 | 60.4 |
| 4 | 65.4 | 61.1 | 57.2 | 29.7 | 35.3 |
| 10 | 44.7 | 41.8 | 40.9 | 16.7 | 14.6 |
| 25 | 30.6 | 28.3 | 25.4 | 10.1 | 6.7 |
| 50 | 21.7 | 22.6 | 16.8 | 5.7 | 2.7 |
| 100 | 15.3 | 15.6 | 10.9 | 4.0 | 1.3 |
| 226 | 9.8 | 9.4 | 4.7 | 1.8 | 0.7 |

## Answer number kept on the gold page (% of 33 extractive questions)

| ratio | bm25_window | bm25_chunk | bm25_page | head_truncate | random |
|---|---|---|---|---|---|
| 2 | 90.9 | 93.9 | 87.9 | 78.8 | 42.4 |
| 4 | 84.8 | 75.8 | 78.8 | 57.6 | 18.2 |
| 10 | 66.7 | 66.7 | 60.6 | 33.3 | 12.1 |
| 25 | 60.6 | 57.6 | 45.5 | 9.1 | 6.1 |
| 50 | 39.4 | 48.5 | 27.3 | 3.0 | 3.0 |
| 100 | 27.3 | 39.4 | 21.2 | 3.0 | 0.0 |
| 226 | 18.2 | 9.1 | 3.0 | 0.0 | 0.0 |

## Text-only check, comparable to score_external: answer number anywhere in kept text (%)

| ratio | bm25_window | bm25_chunk | bm25_page | head_truncate | random |
|---|---|---|---|---|---|
| 2 | 100.0 | 97.0 | 97.0 | 81.8 | 75.8 |
| 4 | 93.9 | 90.9 | 97.0 | 69.7 | 51.5 |
| 10 | 84.8 | 78.8 | 87.9 | 48.5 | 30.3 |
| 25 | 72.7 | 72.7 | 81.8 | 27.3 | 15.2 |
| 50 | 54.5 | 63.6 | 51.5 | 21.2 | 12.1 |
| 100 | 42.4 | 51.5 | 33.3 | 12.1 | 3.0 |
| 226 | 30.3 | 24.2 | 12.1 | 9.1 | 0.0 |

## bm25_window page hit by number of gold evidence passages (%)

| ratio | 1 evidence passage(s), n=115 | 2 evidence passage(s), n=31 | 3 evidence passage(s), n=4 |
|---|---|---|---|
| 2 | 95.7 | 96.8 | 50.0 |
| 4 | 88.7 | 74.2 | 50.0 |
| 10 | 78.3 | 51.6 | 25.0 |
| 25 | 59.1 | 29.0 | 0.0 |
| 50 | 46.1 | 19.4 | 0.0 |
| 100 | 39.1 | 12.9 | 0.0 |
| 226 | 29.6 | 6.5 | 0.0 |

## bm25_window page hit by FinanceBench question type (%)

| ratio | domain-relevant | metrics-generated | novel-generated |
|---|---|---|---|
| 2 | 88.0 | 98.0 | 98.0 |
| 4 | 70.0 | 90.0 | 94.0 |
| 10 | 54.0 | 82.0 | 78.0 |
| 25 | 40.0 | 56.0 | 58.0 |
| 50 | 30.0 | 42.0 | 46.0 |
| 100 | 24.0 | 32.0 | 42.0 |
| 226 | 18.0 | 26.0 | 28.0 |
