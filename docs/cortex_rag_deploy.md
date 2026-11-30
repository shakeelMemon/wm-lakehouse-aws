# Deploy the Snowflake Cortex RAG layer

About 45 minutes the first time. Commands are for PowerShell on Windows, run from the repo root.

## 0. Before you start

* **Snowflake account.** A 30-day trial works: Enterprise edition, cloud **AWS**, region
  **US East (N. Virginia)**, where every Cortex model and Cortex Search are available. A Canadian
  region also works if you turn on cross-region inference (see `sql/01_setup.sql`).
* **AWS.** The lakehouse Terraform state from the main deployment (same `envs/dev.backend.hcl`).
* **Python packages:**

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r ai_rag\requirements.txt pytest
```

## 1. Check it locally (no cloud)

```powershell
python ai_rag\make_documents.py        # only if you changed corpus.py; the PDFs are committed
pytest tests\test_ai_rag.py            # 7 tests: documents, labels, metrics, prompt, SQL names
python ai_rag\local_baseline.py        # keyword baseline: hit@1 0.75, hit@3 0.90
```

## 2. Terraform: put the documents in S3 and create the IAM role

Add one line to `infra\terraform\envs\dev.tfvars`:

```hcl
enable_snowflake_rag = true
```

```powershell
terraform -chdir=infra/terraform init -backend-config=envs/dev.backend.hcl
terraform -chdir=infra/terraform plan -var-file=envs/dev.tfvars
```

**Read the plan before applying.** It should only *add* 11 S3 objects (10 PDFs + manifest), one IAM
role and one role policy. If it wants to change or destroy anything else, stop and check.

```powershell
terraform -chdir=infra/terraform apply -var-file=envs/dev.tfvars
terraform -chdir=infra/terraform output snowflake_docs_role_arn
terraform -chdir=infra/terraform output documents_s3_url
```

## 3. Snowflake: setup and storage integration

Open a **SQL worksheet** in Snowsight.

1. Run `ai_rag\sql\01_setup.sql` (replace `<YOUR_SNOWFLAKE_USER>`).
2. In `02_storage_integration.sql`, replace `<SNOWFLAKE_DOCS_ROLE_ARN>` and `<DOCUMENTS_S3_URL>` with
   the Terraform outputs, then run **STEP A** only.
3. `DESC INTEGRATION WM_S3_DOCS` shows two values. Add them to `dev.tfvars`:

```hcl
snowflake_iam_user_arn = "<STORAGE_AWS_IAM_USER_ARN>"
snowflake_external_id  = "<STORAGE_AWS_EXTERNAL_ID>"
```

4. Apply again so the role trusts only your Snowflake account:

```powershell
terraform -chdir=infra/terraform apply -var-file=envs/dev.tfvars
```

5. Run **STEP B** of `02_storage_integration.sql`. The last query should list the 10 PDFs and
   `manifest.csv`.

## 4. Parse, chunk and index

Run `03_tables_and_refresh.sql`, then `04_search_service.sql`. Expected checks:

* `DOC_FILES` = 10, `DOC_PAGES` = 20, no chunks missing metadata.
* The smoke test for *"Which household refuses to invest in cigarette makers?"* returns
  `IPS_HH000012_2026.pdf`, page 2.

Optional: `05_schedule_and_monitor.sql` creates the nightly task (left suspended to save credits).

## 5. Ask questions and measure

Key-pair sign-in, so no password is stored in scripts:

```powershell
python ai_rag\make_keypair.py          # writes %USERPROFILE%\.snowflake\wm_rag_key.p8
```

Run the printed `ALTER USER ... SET RSA_PUBLIC_KEY=...` once in a worksheet. Then:

```powershell
$env:SNOWFLAKE_ACCOUNT = "<account identifier, e.g. abc12345.us-east-1>"
$env:SNOWFLAKE_USER = "<your user>"
$env:SNOWFLAKE_PRIVATE_KEY_FILE = "$env:USERPROFILE\.snowflake\wm_rag_key.p8"

python ai_rag\ask.py "Which household refuses to invest in cigarette makers?"
python ai_rag\ask.py "What is the rebalancing rule?" --household HH000012
python ai_rag\eval_cortex.py --save    # Cortex vs keyword baseline, writes ai_rag\results\latest.json
```

Copy the Cortex numbers into the Results table in `ai_rag/README.md`.

## Cost control

* The warehouse is XSMALL and suspends after 60 seconds.
* The nightly task is created suspended. `CALL REFRESH_DOCUMENTS();` by hand when you add documents.
* When you are done: run `sql/99_teardown.sql`, set `enable_snowflake_rag = false` and apply.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `Access Denied` listing the stage | Step 3.4 not applied yet, or the external ID was copied wrong. Re-run `DESC INTEGRATION` and compare |
| `AI_PARSE_DOCUMENT` fails on the S3 stage | Copy the files to an internal stage and parse from there: `CREATE STAGE DOCS_INTERNAL ENCRYPTION = (TYPE = 'SNOWFLAKE_SSE') DIRECTORY = (ENABLE = TRUE); COPY FILES INTO @DOCS_INTERNAL FROM @DOCS_STAGE;` then replace `DOCS_STAGE` with `DOCS_INTERNAL` in `03_tables_and_refresh.sql` |
| `Unknown model` from `AI_COMPLETE` | Set `$env:WM_RAG_MODEL = "claude-3-5-sonnet"` (or another model listed for your region), or enable cross-region inference in `01_setup.sql` |
| Embedding model not available | Remove the `EMBEDDING_MODEL` line in `04_search_service.sql` to use the default |
| Search returns nothing right after creation | Wait for `SHOW CORTEX SEARCH SERVICES` to show `indexing_state = ACTIVE` |
