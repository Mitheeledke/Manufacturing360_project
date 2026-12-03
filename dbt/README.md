# dbt – setup and run guide

## Layout
```
dbt/
├── dbt_project.yml          project config (schemas, materializations, as_of_date var)
├── packages.yml             dbt_utils
├── profiles.yml.example     connection template (copy to profiles.yml, which is git-ignored)
├── macros/generate_schema_name.sql   models land in STAGING / INTERMEDIATE / MARTS exactly
├── models/
│   ├── staging/       sources.yml, stg_* (5), _stg_models.yml
│   ├── intermediate/  int_* (4), _int_models.yml
│   └── marts/         dim_* (3), fct_* (2), _marts_models.yml
├── snapshots/         snap_products, snap_suppliers
└── tests/             3 custom business-rule tests
```

## One-time setup (PowerShell, from the project root)

```powershell
# 1. Run snowflake/08_snapshots_schema.sql once in Snowsight (creates the SNAPSHOTS schema)

# 2. Activate the virtual environment
.\.venv\Scripts\Activate.ps1

# 3. Create your profile from the template (no secrets inside; it only reads env vars)
Copy-Item dbt/profiles.yml.example dbt/profiles.yml

# 4. Set credentials for THIS terminal session only
$env:SNOWFLAKE_ACCOUNT  = "<orgname-accountname>"
$env:SNOWFLAKE_USER     = "<your_username>"
$env:SNOWFLAKE_PASSWORD = Read-Host "Snowflake password"
$env:DBT_PROFILES_DIR   = (Resolve-Path ./dbt).Path

# 5. Install packages and test the connection
cd dbt
dbt deps
dbt debug
```

`dbt debug` should end with `All checks passed!`.
If `$env:SNOWFLAKE_PASSWORD = Read-Host` echoes your typing, use `Read-Host -AsSecureString` and convert, or type it in the session. Never write it into a file.

## Run

```powershell
cd dbt
dbt build            # models + tests + snapshots, in dependency order
```

Useful variations:

```powershell
dbt build --select staging              # one layer
dbt build --select +fct_production_orders   # a model and everything it depends on
dbt test                                 # tests only
dbt snapshot                             # snapshots only
dbt build --vars '{"as_of_date": "2026-12-15"}'   # change "today" for the maintenance check
```

## Documentation
```powershell
dbt docs generate
dbt docs serve --host 127.0.0.1 --port 8080     # then open http://127.0.0.1:8080
```

## Expected objects in Snowflake
| Schema | Objects |
|---|---|
| STAGING | `stg_products`, `stg_machines`, `stg_suppliers`, `stg_production_orders`, `stg_supplier_deliveries` (views) |
| INTERMEDIATE | `int_production_efficiency`, `int_machine_utilization`, `int_stock_status`, `int_supplier_performance` (views) |
| MARTS | `dim_products`, `dim_machines`, `dim_suppliers`, `fct_production_orders`, `fct_supplier_deliveries` (tables) |
| SNAPSHOTS | `snap_products`, `snap_suppliers` |

## Tests
- **Generic:** `unique`, `not_null`, `relationships`, `accepted_values` on keys and status columns. `dbt_utils.accepted_range` on percentages.
- **Custom business rules** (`tests/`):
  - `assert_production_quantities_consistent`: produced <= planned and defective <= produced.
  - `assert_delivery_status_matches_dates`: ON_TIME / DELAYED agree with the dates, and received <= ordered.
  - `assert_stock_status_consistent`: LOW_STOCK / OVERSTOCK / OK agree with the thresholds.

## Troubleshooting
| Symptom | Fix |
|---|---|
| `Env var required but not provided: SNOWFLAKE_ACCOUNT` | Set the four variables in step 4 in the same terminal |
| `Role 'ROLE_ENGINEER' is not granted` | Rerun snowflake/01 and check the grant to your user |
| `Schema 'SNAPSHOTS' does not exist` | Run snowflake/08 |
| `Object 'RAW.PRODUCTS' does not exist` | Run snowflake/02 and 04 first |
| A test fails | `dbt test --store-failures`, then query the failure table, or run the test SQL directly |


cd "C:\Users\EMitheel\Desktop\MY Courses\Capstone project\Manufacturing360_project"
.\.venv\Scripts\Activate.ps1
Copy-Item dbt/profiles.yml.example dbt/profiles.yml

$env:SNOWFLAKE_ACCOUNT  = "<orgname-accountname>"
$env:SNOWFLAKE_USER     = "<your_username>"
$env:SNOWFLAKE_PASSWORD = Read-Host "Snowflake password"
$env:DBT_PROFILES_DIR   = (Resolve-Path ./dbt).Path

cd dbt
dbt deps
dbt debug        # must end with "All checks passed!"
dbt build        # models + tests + snapshots