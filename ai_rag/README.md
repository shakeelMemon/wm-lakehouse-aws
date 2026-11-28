# AI layer: Snowflake Cortex RAG over wealth-management documents

This module adds a **retrieval-augmented generation (RAG)** layer to the AWS lakehouse.
Documents land in the same **S3** raw bucket as the data feeds, Snowflake reads them through
a storage integration (no access keys), and **Snowflake Cortex** parses, chunks, indexes and
answers questions with citations.

```mermaid
flowchart LR
  GEN[make_documents.py<br/>IPS · commentary · fund facts<br/>policies · manifest.csv] -->|Terraform| S3[(S3 raw<br/>documents/)]
  S3 -->|storage integration<br/>IAM role + external ID| STG[Snowflake stage<br/>directory table]
  STG -->|PARSE_DOCUMENT<br/>LAYOUT, per page| PG[DOC_PAGES]
  PG -->|SPLIT_TEXT_RECURSIVE_CHARACTER<br/>+ manifest metadata| CH[DOC_CHUNKS]
  CH --> CS[Cortex Search service<br/>hybrid vector + keyword<br/>filters: household, doc type]
  CS -->|top-k passages| LLM[Cortex COMPLETE<br/>answer only from sources<br/>with citations]
  Q[ask.py / app] --> CS
  EV[eval_cortex.py<br/>20 labelled questions] --> CS
  T[Task: nightly refresh<br/>new or changed files only] -.-> PG
```

## What is in here

| File | Purpose |
|---|---|
| `corpus.py`, `make_documents.py` | 10 synthetic wealth-management PDFs (20 pages) and `manifest.csv` with business metadata (document type, household, advisor, as-of date). IDs match the lakehouse (`HH000012`, `ADV0007`, `CL0000031`) |
| `sql/01_setup.sql` | Warehouse, database `WM_AI`, schema `RAG`, roles `WM_RAG_ADMIN` (build) and `WM_RAG_APP` (read-only), Cortex access |
| `sql/02_storage_integration.sql` | Storage integration and external stage on `s3://<raw bucket>/documents/` |
| `sql/03_tables_and_refresh.sql` | Tables and the `REFRESH_DOCUMENTS()` procedure: parse page by page, chunk, attach metadata. Only new or changed files (by MD5) are parsed again; deleted files are removed; every run is logged |
| `sql/04_search_service.sql` | Cortex Search service `WM_DOCS_SEARCH` (embedding model `snowflake-arctic-embed-l-v2.0`) with smoke tests |
| `sql/05_schedule_and_monitor.sql` | Nightly task (created suspended) and monitoring queries |
| `sql/99_teardown.sql` | Removes everything in Snowflake |
| `rag_client.py`, `ask.py` | Retrieve with Cortex Search, answer with Cortex `COMPLETE`, print citations. Optional filters by household or document type |
| `eval_questions.yml`, `retrieval_eval.py` | 20 labelled questions (10 use the documents' own words, 10 are paraphrased), each with the correct file and page. Metrics: hit@1, hit@3, MRR |
| `local_baseline.py` | Keyword-only (BM25) search over the same PDFs, no cloud needed. The "before" number |
| `eval_cortex.py` | Scores Cortex Search on the same questions and prints the comparison |
| `make_keypair.py` | Key-pair sign-in for scripts, so no password is stored anywhere |

Terraform (`infra/terraform/snowflake_rag.tf`) uploads the documents to S3 and creates the
read-only IAM role that Snowflake assumes. It is off by default (`enable_snowflake_rag`).

## Design choices

* **Metadata travels with every chunk.** The manifest is joined to each chunk, so search can be
  limited to one household or one document type, and every answer can cite file and page.
* **Each chunk carries its title.** `search_text` = title + page + chunk, so a short passage still
  matches questions about its document.
* **Hybrid search.** Cortex Search combines vector (meaning) and keyword (exact terms) retrieval,
  which is what fixes paraphrased questions that keyword search misses.
* **Grounded answers.** The prompt allows only the retrieved sources, requires a citation for each
  fact, treats source text as data (prompt-injection guard), and says "I couldn't find this in the
  documents" instead of guessing.
* **Incremental and observable.** The refresh parses only changed files, removes deleted ones and
  writes a run log; the search service refreshes within its target lag.
* **Least privilege.** The IAM role can only read `documents/`; the app role can only use the search
  service and Cortex functions.

## Results

| Metric (20 questions) | Keyword baseline (BM25) | Cortex Search (hybrid) |
|---|---|---|
| hit@1 | 0.75 | _run `eval_cortex.py`_ |
| hit@3 | 0.90 | |
| MRR | 0.82 | |
| hit@3, document wording | 1.00 | |
| hit@3, paraphrased | 0.80 | |

The baseline misses paraphrased questions such as *"Which household refuses to invest in
cigarette makers?"* because the document says "tobacco". Run `python ai_rag/eval_cortex.py --save`
after deployment to fill in the Cortex column.

Deployment steps: [`docs/cortex_rag_deploy.md`](../docs/cortex_rag_deploy.md).
