"""Ask a question over the wealth-management documents.

    python ai_rag/ask.py "Which household refuses to invest in cigarette makers?"
    python ai_rag/ask.py "What is the rebalancing rule?" --household HH000012
    python ai_rag/ask.py "What is the MER?" --doc-type fund_facts --k 3
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rag_client import CortexRAG  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("question")
    p.add_argument("--household", help="limit to one household, e.g. HH000012")
    p.add_argument("--doc-type", help="investment_policy_statement | market_commentary | fund_facts | policy | "
                                      "fee_schedule | procedure")
    p.add_argument("--k", type=int, default=5, help="number of passages to retrieve")
    a = p.parse_args(argv)

    ans = CortexRAG().ask(a.question, a.k, a.household, a.doc_type)
    print(f"\nQ: {ans.question}\n\nA: {ans.answer}\n\nSources:")
    for i, s in enumerate(ans.sources, start=1):
        print(f"  [{i}] {s['file_name']}  page {s['page_number']}  ({s.get('doc_type', '')})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
