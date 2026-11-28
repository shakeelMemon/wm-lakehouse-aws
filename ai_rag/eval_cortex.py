"""Score Cortex Search on the labelled question set and compare with the local keyword baseline.

    python ai_rag/eval_cortex.py              # Cortex Search vs BM25 baseline
    python ai_rag/eval_cortex.py --save       # also write ai_rag/results/latest.json

Same questions, same documents, same metrics (hit@1, hit@3, MRR), so the difference is
the retrieval method: hybrid vector + keyword search vs keyword only.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from local_baseline import BM25, load_chunks  # noqa: E402
from rag_client import CortexRAG  # noqa: E402
from retrieval_eval import evaluate, print_report  # noqa: E402


def main(argv: list[str] | None = None) -> dict:
    p = argparse.ArgumentParser()
    p.add_argument("--k", type=int, default=5)
    p.add_argument("--save", action="store_true")
    a = p.parse_args(argv)

    baseline = evaluate(BM25(load_chunks()).search, k=a.k)
    print_report(baseline, "Baseline: keyword search (BM25), local")

    rag = CortexRAG()
    cortex = evaluate(lambda q, k: rag.search(q, k), k=a.k)
    print_report(cortex, "Snowflake Cortex Search (hybrid vector + keyword)")

    print("\nComparison")
    print(f"{'metric':<20}{'BM25':>8}{'Cortex':>8}")
    for m in baseline["summary"]:
        if m != "questions":
            print(f"{m:<20}{baseline['summary'][m]:>8}{cortex['summary'][m]:>8}")

    out = {"run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "baseline_bm25": baseline["summary"], "cortex_search": cortex["summary"],
           "cortex_rows": [{k: r[k] for k in ("id", "style", "rank")} for r in cortex["rows"]]}
    if a.save:
        (HERE / "results").mkdir(exist_ok=True)
        (HERE / "results" / "latest.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
        print("\nSaved ai_rag/results/latest.json")
    return out


if __name__ == "__main__":
    main()
