# Manufacturing360 – Streamlit Dashboard

Interactive analytics dashboard over the dbt `MARTS` layer. The same
[`streamlit_app.py`](streamlit_app.py) runs inside **Snowsight** (Streamlit in Snowflake)
and **locally**.

| Tab | Content |
|---|---|
| Production Efficiency | Planned vs produced, efficiency %, yield %, defect-rate trends by line and machine |
| Machines & Maintenance | Utilization %, run vs downtime hours, overdue / due-soon badges with day countdowns |
| Inventory & Reorder | Low-stock and overstock cards, inventory value, units-to-reorder planner |
| Supplier Scorecard | On-time %, lead-time variance / delay days, defect rate, tier ranking |

Sidebar filters: date range, product category, production line, machine, supplier
(an empty multi-select means "all").

**Data read:** `MANUFACTURING360.MARTS` → `DIM_PRODUCTS`, `DIM_MACHINES`, `DIM_SUPPLIERS`,
`FCT_PRODUCTION_ORDERS`, `FCT_SUPPLIER_DELIVERIES`.

## Prerequisites

1. Snowflake scripts `snowflake/01`–`09` executed (schema `MANUFACTURING360.APP` exists, see
   [`09_streamlit_app_schema.sql`](../snowflake/09_streamlit_app_schema.sql)).
2. dbt models built: `dbt run -s intermediate marts` (tables exist in `MARTS`).
3. `ROLE_ENGINEER` (the app owner) has `SELECT` on the `MARTS` tables and usage on `WH_MANUFACTURING360`.

## Deploy in Snowsight (Projects → Streamlit)

1. In Snowsight switch role to **ROLE_ENGINEER** (bottom-left user menu → *Switch Role*).
2. Go to **Projects → Streamlit** and click **+ Streamlit App**.
3. Fill the dialog:
   - **App title:** `MANUFACTURING360_DASHBOARD`
   - **App location:** database `MANUFACTURING360`, schema `APP`
   - **App warehouse:** `WH_MANUFACTURING360`
4. Click **Create**. Snowsight opens the editor with a sample app.
5. Replace the editor contents with [`streamlit_app.py`](streamlit_app.py) (copy / paste).
6. Open the **Packages** drop-down in the editor and add `pandas` and `numpy`
   (`streamlit` is built in). Alternatively, upload [`environment.yml`](environment.yml) next to
   the app file in the app's stage (*Files* panel → *+* → upload) so the packages are declared.
7. Click **Run**. The caption under the title should read
   `Data source: Snowflake MANUFACTURING360.MARTS`.
   If you see an orange "Sample data" banner the app could not read `MARTS` – check the grants above.
8. Share with analysts (run as `ROLE_ENGINEER`, or `ACCOUNTADMIN`/`SECURITYADMIN` for the grant):

   ```sql
   GRANT USAGE ON STREAMLIT MANUFACTURING360.APP.MANUFACTURING360_DASHBOARD TO ROLE ROLE_ANALYST;
   ```

   The app runs with the owner's rights, so analysts see the dashboard without direct table access.

### Optional: deploy from SQL

Upload both files to a stage and create the app (the stage must be an internal stage in `APP`):

```sql
USE ROLE ROLE_ENGINEER;
USE SCHEMA MANUFACTURING360.APP;
CREATE STAGE IF NOT EXISTS STREAMLIT_STAGE
  DIRECTORY = (ENABLE = TRUE)
  ENCRYPTION = (TYPE = 'SNOWFLAKE_SSE');
-- from SnowSQL / Snowflake CLI:
--   PUT file://streamlit/streamlit_app.py @STREAMLIT_STAGE AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
--   PUT file://streamlit/environment.yml  @STREAMLIT_STAGE AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
CREATE OR REPLACE STREAMLIT MANUFACTURING360_DASHBOARD
  ROOT_LOCATION = '@MANUFACTURING360.APP.STREAMLIT_STAGE'
  MAIN_FILE = 'streamlit_app.py'
  QUERY_WAREHOUSE = WH_MANUFACTURING360;
```

## Run locally

```powershell
# from the project root, inside the project virtual environment
pip install streamlit pandas numpy snowflake-snowpark-python
streamlit run streamlit/streamlit_app.py
```

The app binds to `localhost` by default. To be explicit:
`streamlit run streamlit/streamlit_app.py --server.address 127.0.0.1`.

### Option A – sample data (no Snowflake account needed)

```powershell
$env:MANUFACTURING360_USE_MOCK = "1"
streamlit run streamlit/streamlit_app.py
```

If Snowflake cannot be reached the app also falls back to sample data automatically and shows a banner.
Without `MANUFACTURING360_USE_MOCK=1`, `st.connection("snowflake")` also reads
`~/.snowflake/connections.toml`; if that file defines a default connection with browser SSO, the app
will wait for the login. Set the variable above to skip Snowflake entirely.

### Option B – live Snowflake data

Create `streamlit/.streamlit/secrets.toml` (**never commit this file**; make sure
`.streamlit/secrets.toml` is in `.gitignore`):

```toml
[connections.snowflake]
account   = "<org>-<account>"
user      = "<your_user>"
authenticator = "externalbrowser"   # SSO / MFA – avoids storing a password
role      = "ROLE_ANALYST"
warehouse = "WH_MANUFACTURING360"
database  = "MANUFACTURING360"
schema    = "MARTS"
```

`ROLE_ANALYST` needs `SELECT` on the `MARTS` tables for local use. Run Streamlit from the
`streamlit/` directory (or copy the file to the project root) so the `.streamlit` folder is picked up.

## Troubleshooting

| Symptom | Fix |
|---|---|
| "Sample data (Snowflake unavailable)" banner | Check that `dbt run -s marts` has produced the five tables, the role has `SELECT`, and the warehouse is running. Details are logged server-side. |
| `ModuleNotFoundError` in Snowsight | Add the missing package in the **Packages** drop-down. |
| Stale numbers | Data is cached for 10 minutes; use *Rerun* → *Clear cache* (`C`). |
| Maintenance countdowns look off | Countdowns are computed against the browser/server current date; `dim_machines` uses `current_date()` at dbt run time. |
