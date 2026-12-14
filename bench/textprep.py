"""PDF text extraction, tokenizing, and chunking for FinanceBench filings."""
import json
import os
import re

TOKEN_RE = re.compile(r"\d[\d,]*\.?\d*|[A-Za-z]+(?:'[a-z]+)?|[^\sA-Za-z\d]")
NUM_RE = re.compile(r"\d[\d,]*\.?\d*")


def tokens(text):
    """Word pieces used as the token unit. Real BPE tokenizers give roughly
    1.0x to 1.3x this count on filings, so ratios carry over, absolute
    counts do not."""
    return TOKEN_RE.findall(text)


def norm_tok(t):
    t = t.lower()
    if t[0].isdigit():
        t = t.replace(",", "").rstrip(".")
    return t


def numbers(text):
    out = []
    for m in NUM_RE.findall(text):
        v = m.replace(",", "").rstrip(".")
        if v and v.replace(".", "").isdigit():
            out.append(v)
    return out


def extract_pages(pdf_path, cache_dir):
    """Return list of page texts (0-indexed), cached as JSON."""
    os.makedirs(cache_dir, exist_ok=True)
    name = os.path.splitext(os.path.basename(pdf_path))[0]
    cache = os.path.join(cache_dir, name + ".json")
    if os.path.exists(cache):
        with open(cache) as f:
            return json.load(f)
    import pymupdf
    doc = pymupdf.open(pdf_path)
    pages = [p.get_text() for p in doc]
    with open(cache, "w") as f:
        json.dump(pages, f)
    return pages


def chunk_pages(pages, target=60):
    """Split each page into chunks of about `target` tokens on line
    boundaries. Each chunk = dict(page, text, ntok)."""
    chunks = []
    for pi, page in enumerate(pages):
        buf, n = [], 0
        for line in page.split("\n"):
            lt = len(tokens(line))
            if lt == 0:
                continue
            buf.append(line)
            n += lt
            if n >= target:
                chunks.append({"page": pi, "text": "\n".join(buf), "ntok": n})
                buf, n = [], 0
        if buf:
            chunks.append({"page": pi, "text": "\n".join(buf), "ntok": n})
    for i, c in enumerate(chunks):
        c["id"] = i
    return chunks
