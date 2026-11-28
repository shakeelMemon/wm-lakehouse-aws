-- 04_search_service.sql  - Cortex Search service (hybrid vector + keyword search, managed embeddings)
-- ATTRIBUTES can be used as filters at query time, e.g. only one household's documents.

USE ROLE WM_RAG_ADMIN;
USE WAREHOUSE WM_RAG_WH;
USE SCHEMA WM_AI.RAG;

CREATE OR REPLACE CORTEX SEARCH SERVICE WM_DOCS_SEARCH
  ON search_text
  ATTRIBUTES doc_type, household_id, advisor_id, file_name
  WAREHOUSE = WM_RAG_WH
  TARGET_LAG = '1 day'
  EMBEDDING_MODEL = 'snowflake-arctic-embed-l-v2.0'
  COMMENT = 'Wealth-management documents: IPS, commentary, fund facts, policies'
AS
  SELECT search_text, chunk, chunk_id, file_name, page_number, title, doc_type,
         household_id, advisor_id, as_of_date
  FROM DOC_CHUNKS;

GRANT USAGE ON CORTEX SEARCH SERVICE WM_DOCS_SEARCH TO ROLE WM_RAG_APP;

-- Smoke test: hybrid search, top 3
SELECT PARSE_JSON(SNOWFLAKE.CORTEX.SEARCH_PREVIEW(
  'WM_AI.RAG.WM_DOCS_SEARCH',
  '{"query": "Which household refuses to invest in cigarette makers?",
    "columns": ["file_name", "page_number", "chunk"],
    "limit": 3}'
)):results AS results;

-- Same search limited to one household (metadata filter)
SELECT PARSE_JSON(SNOWFLAKE.CORTEX.SEARCH_PREVIEW(
  'WM_AI.RAG.WM_DOCS_SEARCH',
  '{"query": "rebalancing rule",
    "columns": ["file_name", "page_number", "chunk"],
    "filter": {"@eq": {"household_id": "HH000012"}},
    "limit": 3}'
)):results AS results;
