-- 02_storage_integration.sql  - connect Snowflake to the S3 documents folder (no access keys)
-- Values come from `terraform output`:
--   <SNOWFLAKE_DOCS_ROLE_ARN>  = snowflake_docs_role_arn
--   <DOCUMENTS_S3_URL>         = documents_s3_url   (ends with /documents/)
--
-- Two-step handshake:
--   1. Run STEP A, then DESC INTEGRATION and copy STORAGE_AWS_IAM_USER_ARN and
--      STORAGE_AWS_EXTERNAL_ID into envs/dev.tfvars (snowflake_iam_user_arn,
--      snowflake_external_id) and run `terraform apply` again. This lets only
--      your Snowflake account assume the IAM role.
--   2. Run STEP B.

-- ---------------------------------------------------------------- STEP A
USE ROLE ACCOUNTADMIN;

CREATE STORAGE INTEGRATION IF NOT EXISTS WM_S3_DOCS
  TYPE = EXTERNAL_STAGE
  STORAGE_PROVIDER = 'S3'
  ENABLED = TRUE
  STORAGE_AWS_ROLE_ARN = '<SNOWFLAKE_DOCS_ROLE_ARN>'
  STORAGE_ALLOWED_LOCATIONS = ('<DOCUMENTS_S3_URL>')
  COMMENT = 'Read-only access to the WM lakehouse documents prefix';

DESC INTEGRATION WM_S3_DOCS;   -- copy STORAGE_AWS_IAM_USER_ARN and STORAGE_AWS_EXTERNAL_ID

GRANT USAGE ON INTEGRATION WM_S3_DOCS TO ROLE WM_RAG_ADMIN;

-- ---------------------------------------------------------------- STEP B (after terraform apply)
USE ROLE WM_RAG_ADMIN;
USE WAREHOUSE WM_RAG_WH;
USE SCHEMA WM_AI.RAG;

CREATE STAGE IF NOT EXISTS DOCS_STAGE
  URL = '<DOCUMENTS_S3_URL>'
  STORAGE_INTEGRATION = WM_S3_DOCS
  DIRECTORY = (ENABLE = TRUE)
  COMMENT = 'Wealth-management documents landed in S3';

ALTER STAGE DOCS_STAGE REFRESH;

-- Should list the 10 PDFs and manifest.csv
SELECT relative_path, size, last_modified FROM DIRECTORY(@DOCS_STAGE) ORDER BY relative_path;
