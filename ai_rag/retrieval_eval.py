"""Retrieval evaluation shared by the local baseline and the Snowflake Cortex run.

A search function takes (question, k) and returns a ranked list of dicts that contain at
least "file_name" and "page_number". A hit means the labelled (file, page) is in the list.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

import yaml

EVAL_FILE = Path(__file__).resolve().parent / "eval_questions.yml"

SearchFn = Callable[[str, int], list[dict]]


def load_questions(path: Path = EVAL_FILE) -> list[dict]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))["questions"]


def rank_of(results: list[dict], file_name: str, page: int) -> int | None:
    for i, r in enumerate(results, start=1):
        if r["file_name"] == file_name and int(r["page_number"]) == int(page):
            return i
    return None


def evaluate(search: SearchFn, k: int = 5, questions: list[dict] | None = None) -> dict:
    qs = questions or load_questions()
    rows = []
    for q in qs:
        rank = rank_of(search(q["question"], k), q["file"], q["page"])
        rows.append({**q, "rank": rank})

    def share(subset, cutoff):
        return round(sum(1 for r in subset if r["rank"] and r["rank"] <= cutoff) / len(subset), 2) if subset else 0.0

    kw = [r for r in rows if r["style"] == "keyword"]
    pa = [r for r in rows if r["style"] == "paraphrase"]
    summary = {
        "questions": len(rows),
        "hit@1": share(rows, 1),
        "hit@3": share(rows, 3),
        "mrr": round(sum(1 / r["rank"] for r in rows if r["rank"]) / len(rows), 2),
        "hit@3_keyword": share(kw, 3),
        "hit@3_paraphrase": share(pa, 3),
    }
    return {"rows": rows, "summary": summary}


def print_report(result: dict, label: str) -> None:
    print(f"\n{label}\n" + "-" * len(label))
    print(f"{'id':<5}{'style':<12}{'rank':<6}question")
    for r in result["rows"]:
        print(f"{r['id']:<5}{r['style']:<12}{(r['rank'] or '-')!s:<6}{r['question']}")
    print("\nSummary:", result["summary"])
