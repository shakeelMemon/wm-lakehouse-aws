"""Render the synthetic document corpus to PDFs plus a metadata manifest.

    python ai_rag/make_documents.py            # writes ai_rag/documents/*.pdf and manifest.csv

The manifest carries the business metadata (document type, household, advisor, as-of date)
that Snowflake loads next to the parsed text, so Cortex Search can filter on it.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from corpus import DISCLAIMER, DOCUMENTS  # noqa: E402

OUT = Path(__file__).resolve().parent / "documents"
MANIFEST_COLUMNS = ["file_name", "title", "doc_type", "household_id", "advisor_id", "as_of_date", "page_count"]


def _styles():
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("t", parent=base["Title"], fontSize=16, spaceAfter=6),
        "meta": ParagraphStyle("m", parent=base["Normal"], fontSize=8.5, textColor="#555555", spaceAfter=14),
        "h": ParagraphStyle("h", parent=base["Heading2"], fontSize=12, spaceBefore=8, spaceAfter=4),
        "p": ParagraphStyle("p", parent=base["Normal"], fontSize=10.5, leading=15),
    }


def render(doc: dict, out_dir: Path) -> Path:
    st = _styles()
    path = out_dir / doc["file_name"]

    def footer(canvas, d):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.drawString(inch, 0.6 * inch, f"{doc['title']}  |  Page {d.page}  |  {DISCLAIMER}")
        canvas.restoreState()

    story = []
    for i, page in enumerate(doc["pages"]):
        if i:
            story.append(PageBreak())
        story.append(Paragraph(doc["title"], st["title"]))
        meta = f"Document type: {doc['doc_type']}  |  As of {doc['as_of_date']}"
        if doc["household_id"]:
            meta += f"  |  Household {doc['household_id']}  |  Advisor {doc['advisor_id']}"
        story.append(Paragraph(meta, st["meta"]))
        for heading, text in page:
            story.append(Paragraph(heading, st["h"]))
            story.append(Paragraph(text, st["p"]))
            story.append(Spacer(1, 4))
    SimpleDocTemplate(str(path), pagesize=LETTER, title=doc["title"], author="WM Lakehouse demo",
                      leftMargin=inch, rightMargin=inch, topMargin=inch, bottomMargin=inch
                      ).build(story, onFirstPage=footer, onLaterPages=footer)
    return path


def write_manifest(out_dir: Path) -> Path:
    path = out_dir / "manifest.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=MANIFEST_COLUMNS)
        w.writeheader()
        for d in DOCUMENTS:
            w.writerow({**{k: d[k] for k in MANIFEST_COLUMNS[:-1]}, "page_count": len(d["pages"])})
    return path


def main(out_dir: Path = OUT) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = [render(d, out_dir) for d in DOCUMENTS]
    paths.append(write_manifest(out_dir))
    return paths


if __name__ == "__main__":
    for p in main():
        print(p.name)
