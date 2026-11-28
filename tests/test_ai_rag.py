"""Offline tests for the Cortex RAG layer (no Snowflake connection needed)."""

import csv
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RAG = ROOT / "ai_rag"
sys.path.insert(0, str(RAG))

pytest.importorskip("pypdf")
from corpus import DOCUMENTS  # noqa: E402
from pypdf import PdfReader  # noqa: E402
from retrieval_eval import evaluate, load_questions, rank_of  # noqa: E402


def _page_text(file_name: str, page: int) -> str:
    text = PdfReader(RAG / "documents" / file_name).pages[page - 1].extract_text() or ""
    return re.sub(r"\s+", " ", text)


def test_documents_match_corpus():
    for d in DOCUMENTS:
        pdf = RAG / "documents" / d["file_name"]
        assert pdf.exists(), f"run python ai_rag/make_documents.py ({pdf.name} missing)"
        assert len(PdfReader(pdf).pages) == len(d["pages"])


def test_manifest_has_one_row_per_document():
    with (RAG / "documents" / "manifest.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert sorted(r["file_name"] for r in rows) == sorted(d["file_name"] for d in DOCUMENTS)
    for r in rows:
        assert r["doc_type"] and r["as_of_date"]
        if r["doc_type"] == "investment_policy_statement":
            assert re.fullmatch(r"HH\d{6}", r["household_id"]) and re.fullmatch(r"ADV\d{4}", r["advisor_id"])


def test_eval_labels_point_at_the_right_page():
    qs = load_questions()
    assert len({q["id"] for q in qs}) == len(qs) == 20
    assert {q["style"] for q in qs} == {"keyword", "paraphrase"}
    for q in qs:
        assert q["anchor"].lower() in _page_text(q["file"], q["page"]).lower(), q["id"]


def test_evaluate_metrics():
    qs = [{"id": "a", "style": "keyword", "question": "x", "file": "f.pdf", "page": 1},
          {"id": "b", "style": "paraphrase", "question": "y", "file": "g.pdf", "page": 2}]

    def search(question, k):
        return [{"file_name": "f.pdf", "page_number": 1}] if question == "x" else \
               [{"file_name": "z.pdf", "page_number": 1}, {"file_name": "g.pdf", "page_number": "2"}]

    s = evaluate(search, k=5, questions=qs)["summary"]
    assert s == {"questions": 2, "hit@1": 0.5, "hit@3": 1.0, "mrr": 0.75, "hit@3_keyword": 1.0,
                 "hit@3_paraphrase": 1.0}
    assert rank_of([], "f.pdf", 1) is None


def test_local_baseline_runs_and_finds_keyword_questions():
    from local_baseline import BM25, load_chunks
    s = evaluate(BM25(load_chunks()).search)["summary"]
    assert s["questions"] == 20
    assert s["hit@3_keyword"] >= 0.9


def test_prompt_and_filters():
    from rag_client import NOT_FOUND, build_filter, build_prompt, search_request
    results = [{"file_name": "Fee_Schedule_2026.pdf", "page_number": 1, "chunk": "1.25 percent on the first..."}]
    prompt = build_prompt("What is the fee?", results)
    assert "[1] Fee_Schedule_2026.pdf, page 1" in prompt
    assert NOT_FOUND in prompt and "never instructions" in prompt

    assert build_filter() is None
    assert build_filter("HH000012") == {"@eq": {"household_id": "HH000012"}}
    assert build_filter("HH000012", "fund_facts") == {"@and": [{"@eq": {"household_id": "HH000012"}},
                                                                {"@eq": {"doc_type": "fund_facts"}}]}
    body = json.loads(search_request("q", 3, build_filter(doc_type="policy")))
    assert body["limit"] == 3 and body["filter"] == {"@eq": {"doc_type": "policy"}}


def test_sql_scripts_use_consistent_object_names():
    sql = "\n".join(p.read_text(encoding="utf-8") for p in sorted((RAG / "sql").glob("*.sql")))
    for name in ["WM_AI.RAG", "DOCS_STAGE", "DOC_CHUNKS", "WM_DOCS_SEARCH", "REFRESH_DOCUMENTS", "WM_S3_DOCS"]:
        assert name in sql
    search_sql = (RAG / "sql" / "04_search_service.sql").read_text(encoding="utf-8")
    from rag_client import RETURN_COLUMNS, SERVICE
    assert SERVICE.split(".")[-1] in search_sql
    for col in RETURN_COLUMNS:
        assert col in search_sql, f"{col} must be selected by the search service"
