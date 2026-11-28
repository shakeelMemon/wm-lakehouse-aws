"""Keyword-only (BM25) baseline over the same PDFs, with no cloud services.

    python ai_rag/local_baseline.py

It mirrors the Snowflake pipeline at small scale - parse each page, split into chunks,
rank chunks - so its score is a fair "before" number to compare with Cortex Search
(hybrid vector + keyword search) on exactly the same labelled questions.
"""

from __future__ import annotations

import math
import re
import sys
from collections import Counter
from pathlib import Path

from pypdf import PdfReader

sys.path.insert(0, str(Path(__file__).resolve().parent))
from retrieval_eval import evaluate, print_report  # noqa: E402

DOCS = Path(__file__).resolve().parent / "documents"
STOP = set("a an and are as at be by can do does for from has have how in is it its of on or the this to "
           "what when where which who why with any each into our your their than that these those".split())


def tokenize(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9.]+", text.lower()) if t not in STOP]


def split_chunks(text: str, size: int = 600, overlap: int = 80) -> list[str]:
    """Recursive-style splitter: paragraphs first, then fixed windows for long paragraphs."""
    out, buf = [], ""
    for para in [p.strip() for p in re.split(r"\n\s*\n|\n(?=[A-Z][a-z]+ [a-z]+\n)", text) if p.strip()]:
        if len(buf) + len(para) + 1 <= size:
            buf = f"{buf}\n{para}".strip()
            continue
        if buf:
            out.append(buf)
        while len(para) > size:
            out.append(para[:size])
            para = para[size - overlap:]
        buf = para
    if buf:
        out.append(buf)
    return out


def load_chunks(docs: Path = DOCS) -> list[dict]:
    chunks = []
    for pdf in sorted(docs.glob("*.pdf")):
        for page_no, page in enumerate(PdfReader(pdf).pages, start=1):
            for i, text in enumerate(split_chunks(page.extract_text() or "")):
                chunks.append({"file_name": pdf.name, "page_number": page_no, "chunk_index": i, "chunk": text})
    return chunks


class BM25:
    def __init__(self, chunks: list[dict], k1: float = 1.5, b: float = 0.75):
        self.chunks, self.k1, self.b = chunks, k1, b
        self.docs = [Counter(tokenize(c["chunk"])) for c in chunks]
        self.lens = [sum(d.values()) for d in self.docs]
        self.avg = sum(self.lens) / max(len(self.lens), 1)
        df = Counter(t for d in self.docs for t in d)
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def search(self, query: str, k: int = 5) -> list[dict]:
        q = tokenize(query)
        scored = []
        for i, d in enumerate(self.docs):
            s = sum(self.idf.get(t, 0) * d[t] * (self.k1 + 1) /
                    (d[t] + self.k1 * (1 - self.b + self.b * self.lens[i] / self.avg)) for t in q if t in d)
            if s > 0:
                scored.append((s, i))
        scored.sort(reverse=True)
        seen, out = set(), []
        for s, i in scored:  # one result per page, like a page-level citation
            c = self.chunks[i]
            key = (c["file_name"], c["page_number"])
            if key not in seen:
                seen.add(key)
                out.append({**c, "score": round(s, 3)})
            if len(out) == k:
                break
        return out


def main() -> dict:
    index = BM25(load_chunks())
    result = evaluate(index.search)
    print_report(result, "Baseline: keyword search (BM25), local")
    return result


if __name__ == "__main__":
    main()
