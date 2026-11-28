-- 05_schedule_and_monitor.sql  - nightly refresh and simple monitoring
-- The task parses new or changed PDFs; the search service then picks up the new
-- chunks within its TARGET_LAG (1 day).

USE ROLE WM_RAG_ADMIN;
USE WAREHOUSE WM_RAG_WH;
USE SCHEMA WM_AI.RAG;

CREATE OR REPLACE TASK REFRESH_DOCUMENTS_NIGHTLY
  WAREHOUSE = WM_RAG_WH
  SCHEDULE = 'USING CRON 0 6 * * * America/Toronto'
  COMMENT = 'Parse and chunk new or changed documents from S3'
AS
  CALL REFRESH_DOCUMENTS();

-- The task is created suspended. Resume it only if you want it to run every day
-- (it uses credits). For the demo, CALL REFRESH_DOCUMENTS() by hand instead.
-- ALTER TASK REFRESH_DOCUMENTS_NIGHTLY RESUME;

-- Monitoring
SELECT * FROM RAG_REFRESH_LOG ORDER BY run_at DESC LIMIT 10;

SELECT name, state, scheduled_time, completed_time, error_message
FROM TABLE(INFORMATION_SCHEMA.TASK_HISTORY(TASK_NAME => 'REFRESH_DOCUMENTS_NIGHTLY'))
ORDER BY scheduled_time DESC LIMIT 10;

SHOW CORTEX SEARCH SERVICES IN SCHEMA WM_AI.RAG;   -- check indexing_state and source_data_num_rows
