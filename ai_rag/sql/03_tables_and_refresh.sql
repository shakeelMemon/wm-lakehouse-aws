-- 03_tables_and_refresh.sql  - tables plus an incremental refresh procedure
-- Flow: S3 PDFs -> PARSE_DOCUMENT (page by page) -> SPLIT_TEXT_RECURSIVE_CHARACTER -> DOC_CHUNKS
-- Only new or changed files (by MD5) are parsed again, so the job can run every night.

USE ROLE WM_RAG_ADMIN;
USE WAREHOUSE WM_RAG_WH;
USE SCHEMA WM_AI.RAG;

CREATE FILE FORMAT IF NOT EXISTS MANIFEST_CSV
  TYPE = CSV SKIP_HEADER = 1 FIELD_OPTIONALLY_ENCLOSED_BY = '"' EMPTY_FIELD_AS_NULL = TRUE;

-- Business metadata for each document (from manifest.csv)
CREATE TABLE IF NOT EXISTS DOC_CATALOG (
  file_name     STRING NOT NULL,
  title         STRING,
  doc_type      STRING,
  household_id  STRING,
  advisor_id    STRING,
  as_of_date    DATE,
  page_count    NUMBER,
  loaded_at     TIMESTAMP_LTZ DEFAULT CURRENT_TIMESTAMP()
);

-- Which file version has been processed (lineage + incremental control)
CREATE TABLE IF NOT EXISTS DOC_FILES (
  file_name     STRING NOT NULL,
  md5           STRING,
  size_bytes    NUMBER,
  page_count    NUMBER,
  processed_at  TIMESTAMP_LTZ DEFAULT CURRENT_TIMESTAMP()
);

-- One row per PDF page, as parsed by Cortex
CREATE TABLE IF NOT EXISTS DOC_PAGES (
  file_name     STRING NOT NULL,
  page_number   NUMBER NOT NULL,
  page_text     STRING,
  md5           STRING,
  parsed_at     TIMESTAMP_LTZ DEFAULT CURRENT_TIMESTAMP()
);

-- Search-ready chunks with metadata; Cortex Search indexes this table
CREATE TABLE IF NOT EXISTS DOC_CHUNKS (
  chunk_id      STRING NOT NULL,
  file_name     STRING NOT NULL,
  page_number   NUMBER NOT NULL,
  chunk_index   NUMBER NOT NULL,
  title         STRING,
  doc_type      STRING,
  household_id  STRING,
  advisor_id    STRING,
  as_of_date    DATE,
  chunk         STRING,   -- text shown to the user and the LLM
  search_text   STRING,   -- chunk plus title, so each chunk carries its context
  created_at    TIMESTAMP_LTZ DEFAULT CURRENT_TIMESTAMP()
);

-- Simple run log for monitoring
CREATE TABLE IF NOT EXISTS RAG_REFRESH_LOG (
  run_at        TIMESTAMP_LTZ DEFAULT CURRENT_TIMESTAMP(),
  files_changed NUMBER,
  pages_parsed  NUMBER,
  chunks_total  NUMBER,
  status        STRING,
  message       STRING
);

CREATE OR REPLACE PROCEDURE REFRESH_DOCUMENTS()
RETURNS STRING
LANGUAGE SQL
EXECUTE AS CALLER
AS
$$
DECLARE
  changed NUMBER DEFAULT 0;
  pages   NUMBER DEFAULT 0;
  chunks  NUMBER DEFAULT 0;
BEGIN
  ALTER STAGE DOCS_STAGE REFRESH;

  -- 1. Metadata: reload the manifest every run (small file, full refresh)
  TRUNCATE TABLE DOC_CATALOG;
  COPY INTO DOC_CATALOG (file_name, title, doc_type, household_id, advisor_id, as_of_date, page_count)
    FROM @DOCS_STAGE/manifest.csv FILE_FORMAT = (FORMAT_NAME = 'MANIFEST_CSV') FORCE = TRUE;

  -- 2. New or changed PDFs since the last run
  CREATE OR REPLACE TEMPORARY TABLE CHANGED_FILES AS
    SELECT d.relative_path AS file_name, d.md5, d.size
    FROM DIRECTORY(@DOCS_STAGE) d
    LEFT JOIN DOC_FILES f ON f.file_name = d.relative_path AND f.md5 = d.md5
    WHERE d.relative_path ILIKE '%.pdf' AND f.file_name IS NULL;

  SELECT COUNT(*) INTO :changed FROM CHANGED_FILES;

  -- 3. Remove old versions of changed files and anything deleted from S3
  DELETE FROM DOC_PAGES  WHERE file_name IN (SELECT file_name FROM CHANGED_FILES)
                            OR file_name NOT IN (SELECT relative_path FROM DIRECTORY(@DOCS_STAGE));
  DELETE FROM DOC_CHUNKS WHERE file_name IN (SELECT file_name FROM CHANGED_FILES)
                            OR file_name NOT IN (SELECT relative_path FROM DIRECTORY(@DOCS_STAGE));
  DELETE FROM DOC_FILES  WHERE file_name IN (SELECT file_name FROM CHANGED_FILES)
                            OR file_name NOT IN (SELECT relative_path FROM DIRECTORY(@DOCS_STAGE));

  -- 4. Parse page by page (LAYOUT mode keeps headings and tables)
  INSERT INTO DOC_PAGES (file_name, page_number, page_text, md5)
    SELECT c.file_name,
           p.value:index::NUMBER + 1,
           p.value:content::STRING,
           c.md5
    FROM CHANGED_FILES c,
         LATERAL FLATTEN(INPUT => SNOWFLAKE.CORTEX.PARSE_DOCUMENT(
             '@WM_AI.RAG.DOCS_STAGE', c.file_name, {'mode': 'LAYOUT', 'page_split': TRUE}):pages) p;

  SELECT COUNT(*) INTO :pages FROM DOC_PAGES WHERE file_name IN (SELECT file_name FROM CHANGED_FILES);

  -- 5. Chunk (about 1,200 characters, 150 overlap, split on markdown structure first) + attach metadata
  INSERT INTO DOC_CHUNKS (chunk_id, file_name, page_number, chunk_index, title, doc_type, household_id,
                          advisor_id, as_of_date, chunk, search_text)
    SELECT x.file_name || '#p' || x.page_number || '#c' || ch.index,
           x.file_name, x.page_number, ch.index,
           x.title, x.doc_type, x.household_id, x.advisor_id, x.as_of_date,
           ch.value::STRING,
           COALESCE(x.title, x.file_name) || ' (page ' || x.page_number || '): ' || ch.value::STRING
    FROM (
        SELECT pg.file_name, pg.page_number, pg.page_text,
               cat.title, cat.doc_type, cat.household_id, cat.advisor_id, cat.as_of_date
        FROM DOC_PAGES pg
        JOIN CHANGED_FILES c ON c.file_name = pg.file_name
        LEFT JOIN DOC_CATALOG cat ON cat.file_name = pg.file_name
    ) x,
    LATERAL FLATTEN(INPUT => SNOWFLAKE.CORTEX.SPLIT_TEXT_RECURSIVE_CHARACTER(x.page_text, 'markdown', 1200, 150)) ch
    WHERE LENGTH(TRIM(ch.value::STRING)) > 20;

  -- 6. Metadata changes (e.g. a corrected household_id) apply to unchanged files too
  UPDATE DOC_CHUNKS t SET title = c.title, doc_type = c.doc_type, household_id = c.household_id,
                          advisor_id = c.advisor_id, as_of_date = c.as_of_date
    FROM DOC_CATALOG c WHERE c.file_name = t.file_name;

  INSERT INTO DOC_FILES (file_name, md5, size_bytes, page_count)
    SELECT c.file_name, c.md5, c.size, COUNT(p.page_number)
    FROM CHANGED_FILES c LEFT JOIN DOC_PAGES p ON p.file_name = c.file_name
    GROUP BY c.file_name, c.md5, c.size;

  SELECT COUNT(*) INTO :chunks FROM DOC_CHUNKS;
  INSERT INTO RAG_REFRESH_LOG (files_changed, pages_parsed, chunks_total, status, message)
    VALUES (:changed, :pages, :chunks, 'SUCCEEDED', NULL);
  RETURN 'files_changed=' || changed || ' pages_parsed=' || pages || ' chunks_total=' || chunks;
EXCEPTION
  WHEN OTHER THEN
    INSERT INTO RAG_REFRESH_LOG (files_changed, pages_parsed, chunks_total, status, message)
      VALUES (:changed, :pages, :chunks, 'FAILED', :SQLERRM);
    RAISE;
END;
$$;

CALL REFRESH_DOCUMENTS();

-- Checks: 10 files, 20 pages, every chunk has metadata
SELECT COUNT(*) AS files FROM DOC_FILES;
SELECT COUNT(*) AS pages FROM DOC_PAGES;
SELECT doc_type, COUNT(*) AS chunks FROM DOC_CHUNKS GROUP BY doc_type ORDER BY doc_type;
SELECT COUNT(*) AS chunks_missing_metadata FROM DOC_CHUNKS WHERE doc_type IS NULL;
