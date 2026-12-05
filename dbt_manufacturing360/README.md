# dbt_manufacturing360

dbt project for the Manufacturing360 pipeline (Snowflake database `MANUFACTURING360`).

## Setup

1. Activate the Python 3.12 environment: `..\.venv\Scripts\Activate.ps1`
2. Copy `profiles.yml.example` to `profiles.yml` and `.env.example` to `.env`; fill in the Snowflake account, user and password (never commit them).
3. Load the variables into your shell (see the comment in `.env.example`), then run:

```powershell
dbt deps      # install dbt_utils
dbt debug     # verify the Snowflake connection
```

## Snowflake connection parameters

| Setting | Value |
|---|---|
| Warehouse | `WH_MANUFACTURING360` |
| Role | `ROLE_ENGINEER` |
| Database | `MANUFACTURING360` |
| Source schema | `RAW` |

## Layout

| Path | Purpose | Schema |
|---|---|---|
| `models/staging` | `stg_` models (views) | `STAGING` |
| `models/intermediate` | `int_` models (views) | `INTERMEDIATE` |
| `models/marts` | `dim_` / `fct_` models (tables) | `MARTS` |
| `snapshots` | `snap_` SCD Type 2 snapshots | `SNAPSHOTS` |
| `tests`, `macros`, `analyses`, `seeds` | singular tests, macros, ad-hoc SQL, seed CSVs | - |

`macros/generate_schema_name.sql` makes dbt use the configured schema names as-is (no `<target>_` prefix).
