-- =====================================================================
-- 03_put_files.sql   (run with SnowSQL, NOT in Snowsight - PUT needs a local client)
--
-- Usage (PowerShell, from the project root):
--   $env:SNOWSQL_PWD = Read-Host "Snowflake password"      # never hardcode it
--   snowsql -a <account_identifier> -u <username> -r ROLE_ENGINEER `
--           -D data_dir="$((Resolve-Path Datasets/generatedus).Path -replace '\\','/')" `
--           -o variable_substitution=true -f snowflake/03_put_files.sql
-- =====================================================================

USE ROLE ROLE_ENGINEER;
USE WAREHOUSE WH_MANUFACTURING360;
USE DATABASE MANUFACTURING360;
USE SCHEMA RAW;

-- CSVs are small, so AUTO_COMPRESS=FALSE keeps the original file names (products.csv, ...)
PUT 'file://&{data_dir}/batch1/*.csv' @STG_MANUFACTURING360/batch1/ AUTO_COMPRESS=FALSE OVERWRITE=TRUE;

-- Batch 2 is uploaded later for the refresh simulation:
-- PUT 'file://&{data_dir}/batch2/*.csv' @STG_MANUFACTURING360/batch2/ AUTO_COMPRESS=FALSE OVERWRITE=TRUE;

LIST @STG_MANUFACTURING360;
