"""Turn results/per_question.csv into results/summary.md and summary CSVs."""
import sys

import pandas as pd

ORDER = ["bm25_window", "bm25_chunk", "bm25_page", "head_truncate", "random"]


def md(t):
    cols = [str(t.index.name or "")] + [str(c) for c in t.columns]
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for i, r in t.iterrows():
        out.append("| " + " | ".join([str(i)] + [f"{v:.1f}" for v in r.values]) + " |")
    return "\n".join(out)


def pct(df):
    return (df * 100).round(1)


def main(path="results/per_question.csv", out="results"):
    d = pd.read_csv(path)
    q = d.drop_duplicates("id").copy()
    q["oracle_ratio"] = q.doc_tokens / q.gold_page_tokens
    lines = ["# Results (FinanceBench open sample, 150 questions, 84 filings)", ""]
    lines.append(f"- Median filing length {q.doc_tokens.median():,.0f} word-piece tokens "
                 f"(min {q.doc_tokens.min():,}, max {q.doc_tokens.max():,}).")
    lines.append(f"- Gold evidence pages are a median 1/{q.oracle_ratio.median():.0f} of the filing. "
                 f"An oracle that keeps only the gold pages reaches 10x or more on {100 * (q.oracle_ratio >= 10).mean():.0f}% "
                 f"of questions and 226x or more on {100 * (q.oracle_ratio >= 226).mean():.0f}%.")
    lines.append(f"- {int(q.matchable.sum())} of {len(q)} questions have evidence text that matches the "
                 f"PDF extraction at 90%+ token recall. {int(q.ans_scored.sum())} have an answer read directly off the page "
                 "(scored on answer survival).")
    lines.append("")

    tables = {
        "page_hit": ("Every gold evidence page has some kept text (% of 150 questions)", d),
        "recall_page": ("Mean share of gold evidence tokens kept on the gold page (%)", d),
        "ans_kept_page": (f"Answer number kept on the gold page (% of {int(q.ans_scored.sum())} extractive questions)",
                          d[d.ans_scored == 1]),
        "ans_kept_text": ("Text-only check, comparable to score_external: answer number anywhere in kept text (%)",
                          d[d.ans_scored == 1]),
    }
    for col, (title, sub) in tables.items():
        t = pct(sub.pivot_table(index="ratio", columns="method", values=col))[ORDER]
        t.to_csv(f"{out}/summary_{col}.csv")
        lines += [f"## {title}", "", md(t), ""]

    bw = d[d.method == "bm25_window"]
    t = pct(bw.pivot_table(index="ratio", columns="n_evidence", values="page_hit"))
    t.columns = [f"{c} evidence passage(s), n={int((q.n_evidence == c).sum())}" for c in t.columns]
    lines += ["## bm25_window page hit by number of gold evidence passages (%)", "", md(t), ""]
    t = pct(bw.pivot_table(index="ratio", columns="qtype", values="page_hit"))
    lines += ["## bm25_window page hit by FinanceBench question type (%)", "", md(t), ""]

    open(f"{out}/summary.md", "w").write("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:])
