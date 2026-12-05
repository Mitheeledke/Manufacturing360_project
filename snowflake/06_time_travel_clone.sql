-- =====================================================================
-- 06_time_travel_clone.sql
-- Time Travel query + zero-copy clone, demonstrated on RAW.PRODUCTS.
-- Run as ROLE_ENGINEER, statement by statement (or Run All).
-- =====================================================================

USE ROLE ROLE_ENGINEER;
USE WAREHOUSE WH_MANUFACTURING360;
USE DATABASE MANUFACTURING360;
USE SCHEMA RAW;

-- ---------------------------------------------------------------------
-- A. TIME TRAVEL: simulate a bad update, then query / recover the old data
-- ---------------------------------------------------------------------
SELECT product_id, name, unit_cost FROM PRODUCTS WHERE product_id = 'P0001';   -- original value

-- "Accident": wrong unit cost written to the table
UPDATE PRODUCTS SET unit_cost = '0.01' WHERE product_id = 'P0001';
SET bad_query_id = LAST_QUERY_ID();

SELECT product_id, unit_cost FROM PRODUCTS WHERE product_id = 'P0001';         -- shows 0.01

-- Time Travel: read the table as it was BEFORE the bad statement
SELECT product_id, unit_cost FROM PRODUCTS BEFORE (STATEMENT => $bad_query_id) WHERE product_id = 'P0001';

-- Other ways to travel back (default retention is 1 day):
-- SELECT COUNT(*) FROM PRODUCTS AT (OFFSET => -60*5);                          -- 5 minutes ago
-- SELECT COUNT(*) FROM PRODUCTS AT (TIMESTAMP => '2026-12-02 10:00:00'::TIMESTAMP_LTZ);

-- Recover the row from history
UPDATE PRODUCTS p
   SET unit_cost = h.unit_cost
  FROM (SELECT product_id, _source_file, unit_cost FROM PRODUCTS BEFORE (STATEMENT => $bad_query_id)) h
 WHERE p.product_id = h.product_id AND p._source_file = h._source_file AND p.product_id = 'P0001';

SELECT product_id, unit_cost FROM PRODUCTS WHERE product_id = 'P0001';         -- original again

-- ---------------------------------------------------------------------
-- B. ZERO-COPY CLONE: instant copy that shares storage until data changes
-- ---------------------------------------------------------------------
CREATE OR REPLACE TABLE PRODUCTS_CLONE CLONE PRODUCTS;

SELECT (SELECT COUNT(*) FROM PRODUCTS)       AS source_rows,
       (SELECT COUNT(*) FROM PRODUCTS_CLONE) AS clone_rows;

-- Changing the clone does not touch the source
UPDATE PRODUCTS_CLONE SET unit_cost = '999' WHERE product_id = 'P0002';
SELECT 'source' AS tbl, unit_cost FROM PRODUCTS       WHERE product_id = 'P0002'
UNION ALL
SELECT 'clone',        unit_cost FROM PRODUCTS_CLONE WHERE product_id = 'P0002';

-- Clean up the demo object
DROP TABLE IF EXISTS PRODUCTS_CLONE;

-- ---------------------------------------------------------------------
-- How we use these in this project
--  * Time Travel: undo a bad load or a faulty dbt run on RAW/MARTS (query the
--    table BEFORE the offending statement and restore from it), and compare
--    MARTS before/after a refresh when a KPI looks wrong.
--  * Zero-copy clone: make a free copy of the database (or one schema) to test
--    dbt changes and the batch-2 refresh safely, then drop it; clone before
--    risky backfills as a restore point.
-- ---------------------------------------------------------------------
