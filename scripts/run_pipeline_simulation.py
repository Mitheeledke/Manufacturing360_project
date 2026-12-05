#!/usr/bin/env python3
"""
run_pipeline_simulation.py - Manufacturing360 end-to-end pipeline simulation

Automates and verifies the full refresh story of the project (Sub-Task 8):

  batch1        PUT Batch 1 CSVs -> SP_LOAD_RAW('batch1') -> dbt build (baseline)
  batch2        PUT Batch 2 CSVs -> SP_LOAD_RAW('batch2') -> dbt build (incremental + snapshot update)
  verify-scd    SCD Type 2 checks on SNAPSHOTS.SNAP_PRODUCTS / SNAP_SUPPLIERS (old vs new rows)
  time-travel   Time Travel queries + accident/recovery demo + zero-copy clone demo
  monitoring    Task run (EXECUTE TASK), task history, audit trail, warehouse credits
  reset         Wipe RAW data, stage files and snapshots to re-run the simulation (needs --confirm-reset)
  all           batch1 -> batch2 -> time-travel -> monitoring (default; each batch phase also runs verify-scd)

Expected values (row counts, number of SCD changes) are computed from the CSV files in
Datasets/generatedus/, so every step ends with an explicit PASS / FAIL check.

Connection settings come from environment variables (never hardcode credentials):
  SNOWFLAKE_ACCOUNT, SNOWFLAKE_USER, SNOWFLAKE_PASSWORD
  SNOWFLAKE_AUTHENTICATOR=externalbrowser   (optional, SSO instead of a password)

Examples (PowerShell, from the project root, venv activated):
  python scripts/run_pipeline_simulation.py --dry-run
  python scripts/run_pipeline_simulation.py --phase batch1
  python scripts/run_pipeline_simulation.py --phase all
"""

import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import time
from decimal import Decimal
from pathlib import Path

# ==============================================================================
# CONFIGURATION
# ==============================================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "Datasets" / "generatedus"
DBT_DIR = PROJECT_ROOT / "dbt_manufacturing360"
STATE_FILE = Path(__file__).resolve().parent / ".pipeline_simulation_state.json"

DB = "MANUFACTURING360"
WAREHOUSE = "WH_MANUFACTURING360"
ROLE = "ROLE_ENGINEER"
STAGE = f"@{DB}.RAW.STG_MANUFACTURING360"
TASK_NAME = "TSK_LOAD_RAW_DAILY"
QUERY_TAG = "manufacturing360_simulation"

BATCHES = ("batch1", "batch2")

# csv stem -> (RAW table, key column, MARTS table)
ENTITIES = {
    "products": ("PRODUCTS", "product_id", "DIM_PRODUCTS"),
    "machines": ("MACHINES", "machine_id", "DIM_MACHINES"),
    "suppliers": ("SUPPLIERS", "supplier_id", "DIM_SUPPLIERS"),
    "production_orders": ("PRODUCTION_ORDERS", "production_order_id", "FCT_PRODUCTION_ORDERS"),
    "supplier_deliveries": ("SUPPLIER_DELIVERIES", "delivery_id", "FCT_SUPPLIER_DELIVERIES"),
}

# snapshot table -> (csv stem, key column, tracked columns with a normaliser)
SNAPSHOTS = {
    "SNAP_PRODUCTS": ("products", "product_id", {"unit_cost": Decimal, "category": lambda s: " ".join(s.split()).lower()}),
    "SNAP_SUPPLIERS": ("suppliers", "supplier_id", {"contracted_lead_time_days": int, "rating": Decimal}),
}

QUERY_ID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
RUN_ID_RE = re.compile(r"run_id=([0-9a-f-]{36})")


# ==============================================================================
# EXPECTED VALUES (derived from the generated CSV files)
# ==============================================================================

def read_rows(batch, stem):
    with open(DATA_DIR / batch / f"{stem}.csv", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def expected_raw_rows(stem, batches):
    """RAW keeps every delivered row (batch 2 re-delivers dimension rows)."""
    return sum(len(read_rows(b, stem)) for b in batches)


def expected_distinct_keys(stem, key, batches):
    """STAGING / MARTS deduplicate on the key (latest load wins)."""
    return len({r[key].strip().upper() for b in batches for r in read_rows(b, stem)})


def expected_scd_changes(stem, key, tracked):
    """Keys whose tracked columns differ between batch 1 and batch 2."""
    old = {r[key].strip().upper(): r for r in read_rows("batch1", stem)}
    changed = 0
    for row in read_rows("batch2", stem):
        before = old.get(row[key].strip().upper())
        if before is not None and any(fn(before[c]) != fn(row[c]) for c, fn in tracked.items()):
            changed += 1
    return changed


# ==============================================================================
# OUTPUT HELPERS
# ==============================================================================

def banner(title):
    print("\n" + "=" * 78)
    print(title)
    print("=" * 78)


def print_table(columns, rows, max_rows=25):
    if not rows:
        print("  (no rows)")
        return
    shown = rows[:max_rows]
    text = [[("" if v is None else str(v)) for v in row] for row in shown]
    widths = [max(len(str(c)), *(len(r[i]) for r in text)) for i, c in enumerate(columns)]
    print("  " + " | ".join(str(c).ljust(w) for c, w in zip(columns, widths)))
    print("  " + "-+-".join("-" * w for w in widths))
    for r in text:
        print("  " + " | ".join(v.ljust(w) for v, w in zip(r, widths)))
    if len(rows) > max_rows:
        print(f"  ... {len(rows) - max_rows} more row(s)")


def find_dbt():
    exe = shutil.which("dbt")
    if exe:
        return exe
    scripts = Path(sys.executable).parent
    for name in ("dbt.exe", "dbt"):
        if (scripts / name).exists():
            return str(scripts / name)
    raise RuntimeError("dbt executable not found; activate the project .venv first")


# ==============================================================================
# SIMULATION
# ==============================================================================

class Simulation:
    def __init__(self, dry_run=False, skip_dbt=False):
        self.dry_run = dry_run
        self.skip_dbt = skip_dbt
        self.conn = None
        self.failures = []
        self.state = {}
        if STATE_FILE.exists():
            self.state = json.loads(STATE_FILE.read_text(encoding="utf-8"))

    # ---------------- connection & SQL ----------------

    def _connect(self):
        import snowflake.connector

        missing = [v for v in ("SNOWFLAKE_ACCOUNT", "SNOWFLAKE_USER") if not os.environ.get(v)]
        if missing:
            raise RuntimeError("Missing environment variable(s): " + ", ".join(missing))
        params = {
            "account": os.environ["SNOWFLAKE_ACCOUNT"],
            "user": os.environ["SNOWFLAKE_USER"],
            "role": ROLE,
            "warehouse": WAREHOUSE,
            "database": DB,
            "schema": "RAW",
            "login_timeout": 60,
            "network_timeout": 300,
            "session_parameters": {"QUERY_TAG": QUERY_TAG},
        }
        if os.environ.get("SNOWFLAKE_AUTHENTICATOR"):
            params["authenticator"] = os.environ["SNOWFLAKE_AUTHENTICATOR"]
        elif os.environ.get("SNOWFLAKE_PASSWORD"):
            params["password"] = os.environ["SNOWFLAKE_PASSWORD"]
        else:
            raise RuntimeError("Set SNOWFLAKE_PASSWORD or SNOWFLAKE_AUTHENTICATOR=externalbrowser")
        self.conn = snowflake.connector.connect(**params)

    def query(self, sql):
        """Run one statement; returns (column_names, rows) and remembers the query id."""
        if self.dry_run:
            print("  [dry-run] SQL: " + " ".join(sql.split()))
            return [], []
        if self.conn is None:
            self._connect()
        cur = self.conn.cursor()
        try:
            cur.execute(sql)
            self.last_query_id = cur.sfqid
            cols = [d[0] for d in cur.description] if cur.description else []
            return cols, (cur.fetchall() if cur.description else [])
        finally:
            cur.close()

    def scalar(self, sql):
        _, rows = self.query(sql)
        return rows[0][0] if rows else 0

    def show(self, title, sql, max_rows=25):
        print(f"\n-- {title}")
        cols, rows = self.query(sql)
        if not self.dry_run:
            print_table(cols, rows, max_rows)
        return cols, rows

    def check(self, label, actual, expected):
        if self.dry_run:
            print(f"  [dry-run] check: {label} (expected {expected})")
            return
        ok = actual == expected
        print(f"  [{'PASS' if ok else 'FAIL'}] {label}: actual={actual} expected={expected}")
        if not ok:
            self.failures.append(label)

    def epoch_ms(self):
        return int(self.scalar("SELECT DATE_PART(EPOCH_MILLISECOND, CURRENT_TIMESTAMP())"))

    def save_state(self, key, value):
        self.state[key] = value
        if not self.dry_run:
            STATE_FILE.write_text(json.dumps(self.state, indent=2), encoding="utf-8")

    # ---------------- external tools ----------------

    def dbt(self, *args):
        if self.skip_dbt:
            print("  (--skip-dbt) skipping: dbt " + " ".join(args))
            return
        cmd = ["dbt", *args]
        print("  $ " + " ".join(cmd) + f"   (cwd={DBT_DIR.name})")
        if self.dry_run:
            return
        env = os.environ.copy()
        env.setdefault("DBT_PROFILES_DIR", str(DBT_DIR))
        subprocess.run([find_dbt(), *args], cwd=DBT_DIR, env=env, check=True)

    def upload(self, batch):
        banner(f"PUT {batch} CSV files to {STAGE}/{batch}/")
        for stem in ENTITIES:
            path = (DATA_DIR / batch / f"{stem}.csv").resolve()
            if "'" in str(path):
                raise RuntimeError("Project path must not contain a single quote")
            if not self.dry_run and not path.exists():
                raise RuntimeError(f"Missing data file: {path} (run scripts/generate_datasets.py)")
            self.query(f"PUT 'file://{path.as_posix()}' {STAGE}/{batch}/ AUTO_COMPRESS=FALSE OVERWRITE=TRUE")
        self.show("Stage listing", f"LIST {STAGE}/{batch}/")

    # ---------------- phases ----------------

    def load_and_build(self, batch):
        batches = BATCHES[: BATCHES.index(batch) + 1]
        banner(f"PHASE {batch.upper()}: stage upload + SP_LOAD_RAW('{batch}') + dbt build")

        if batch == "batch2":
            self.save_state("batch2_load_epoch_ms", self.epoch_ms())

        self.upload(batch)

        print(f"\n-- CALL SP_LOAD_RAW('{batch}')")
        _, rows = self.query(f"CALL {DB}.RAW.SP_LOAD_RAW('{batch}')")
        message = rows[0][0] if rows else "(dry-run)"
        print("  " + str(message))
        self.check("SP_LOAD_RAW finished without errors", str(message).startswith("COMPLETED |") or self.dry_run, True)
        match = RUN_ID_RE.search(str(message))
        if match:
            self.show("AUDIT_LOG for this run",
                      f"SELECT table_name, file_name, rows_loaded, rows_rejected, status, error_message "
                      f"FROM {DB}.RAW.AUDIT_LOG WHERE run_id = '{match.group(1)}' ORDER BY table_name")

        print("\n-- RAW row counts (cumulative: every delivered row is kept)")
        for stem, (table, _key, _mart) in ENTITIES.items():
            self.check(f"RAW.{table}", self.scalar(f"SELECT COUNT(*) FROM {DB}.RAW.{table}"),
                       expected_raw_rows(stem, batches))

        if batch == "batch2":
            self.save_state("batch2_dbt_epoch_ms", self.epoch_ms())
        if not (DBT_DIR / "dbt_packages" / "dbt_utils").exists():
            self.dbt("deps")
        try:
            self.dbt("build")
        except subprocess.CalledProcessError as exc:
            self.failures.append(f"dbt build ({batch}) exited with code {exc.returncode}")
            print(f"  [FAIL] dbt build exited with code {exc.returncode}")
            return

        print("\n-- MARTS row counts (deduplicated on the primary key)")
        for stem, (_table, key, mart) in ENTITIES.items():
            self.check(f"MARTS.{mart}", self.scalar(f"SELECT COUNT(*) FROM {DB}.MARTS.{mart}"),
                       expected_distinct_keys(stem, key, batches))

        self.verify_scd(expect_batch2=(batch == "batch2"), detail=(batch == "batch2"))

    def verify_scd(self, expect_batch2=True, detail=True):
        banner("SCD TYPE 2 VERIFICATION (dbt snapshots)")
        batches = BATCHES if expect_batch2 else BATCHES[:1]
        for snap, (stem, key, tracked) in SNAPSHOTS.items():
            fq = f"{DB}.SNAPSHOTS.{snap}"
            keys = expected_distinct_keys(stem, key, batches)
            changes = expected_scd_changes(stem, key, tracked) if expect_batch2 else 0
            print(f"\n### {fq}  (tracked: {', '.join(tracked)})")

            self.show("Row summary",
                      f"SELECT COUNT(*) AS total_rows, COUNT_IF(dbt_valid_to IS NULL) AS current_rows, "
                      f"COUNT_IF(dbt_valid_to IS NOT NULL) AS closed_rows FROM {fq}")
            self.check(f"{snap} total rows", self.scalar(f"SELECT COUNT(*) FROM {fq}"), keys + changes)
            self.check(f"{snap} current rows (dbt_valid_to IS NULL)",
                       self.scalar(f"SELECT COUNT(*) FROM {fq} WHERE dbt_valid_to IS NULL"), keys)
            self.check(f"{snap} closed rows (dbt_valid_to populated)",
                       self.scalar(f"SELECT COUNT(*) FROM {fq} WHERE dbt_valid_to IS NOT NULL"), changes)
            self.check(f"{snap} keys without exactly one current row",
                       self.scalar(f"SELECT COUNT(*) FROM (SELECT {key} FROM {fq} GROUP BY {key} "
                                   f"HAVING COUNT_IF(dbt_valid_to IS NULL) <> 1)"), 0)
            self.check(f"{snap} gaps/overlaps between versions",
                       self.scalar(f"SELECT COUNT(*) FROM (SELECT dbt_valid_to, LEAD(dbt_valid_from) OVER "
                                   f"(PARTITION BY {key} ORDER BY dbt_valid_from) AS next_from FROM {fq}) "
                                   f"WHERE dbt_valid_to IS NOT NULL AND dbt_valid_to <> next_from"), 0)

            if detail and changes:
                pairs = ", ".join(f"o.{c} AS old_{c}, n.{c} AS new_{c}" for c in tracked)
                self.show("Old vs new version of changed records (old.dbt_valid_to = new.dbt_valid_from)",
                          f"SELECT o.{key}, {pairs}, o.dbt_valid_from AS old_valid_from, "
                          f"o.dbt_valid_to AS old_valid_to, n.dbt_valid_from AS new_valid_from, "
                          f"n.dbt_valid_to AS new_valid_to FROM {fq} o JOIN {fq} n "
                          f"ON o.{key} = n.{key} AND n.dbt_valid_to IS NULL "
                          f"WHERE o.dbt_valid_to IS NOT NULL ORDER BY o.{key} LIMIT 10", max_rows=10)

    def time_travel_and_clone(self):
        banner("TIME TRAVEL + ZERO-COPY CLONE")
        raw = f"{DB}.RAW"

        # A. Query the data as it was before Batch 2 was loaded / built
        load_ms = self.state.get("batch2_load_epoch_ms")
        dbt_ms = self.state.get("batch2_dbt_epoch_ms")
        if (load_ms and dbt_ms) or self.dry_run:
            load_ms, dbt_ms = load_ms or 0, dbt_ms or 0
            print("\n-- A. Point-in-time queries (state recorded by the 'batch2' phase)")
            before_raw = self.scalar(f"SELECT COUNT(*) FROM {raw}.PRODUCTS AT (TIMESTAMP => TO_TIMESTAMP_LTZ({load_ms}, 3))")
            self.show("RAW.PRODUCTS: before vs after the Batch 2 load",
                      f"SELECT 'before batch 2' AS point_in_time, COUNT(*) AS row_count FROM {raw}.PRODUCTS "
                      f"AT (TIMESTAMP => TO_TIMESTAMP_LTZ({load_ms}, 3)) "
                      f"UNION ALL SELECT 'now', COUNT(*) FROM {raw}.PRODUCTS")
            self.check("RAW.PRODUCTS rows before Batch 2", before_raw, expected_raw_rows("products", BATCHES[:1]))
            before_snap = self.scalar(f"SELECT COUNT(*) FROM {DB}.SNAPSHOTS.SNAP_PRODUCTS "
                                      f"AT (TIMESTAMP => TO_TIMESTAMP_LTZ({dbt_ms}, 3))")
            self.show("SNAP_PRODUCTS: before vs after the Batch 2 dbt build",
                      f"SELECT 'before batch 2 build' AS point_in_time, COUNT(*) AS row_count, "
                      f"COUNT_IF(dbt_valid_to IS NOT NULL) AS closed_rows FROM {DB}.SNAPSHOTS.SNAP_PRODUCTS "
                      f"AT (TIMESTAMP => TO_TIMESTAMP_LTZ({dbt_ms}, 3)) "
                      f"UNION ALL SELECT 'now', COUNT(*), COUNT_IF(dbt_valid_to IS NOT NULL) "
                      f"FROM {DB}.SNAPSHOTS.SNAP_PRODUCTS")
            self.check("SNAP_PRODUCTS rows before Batch 2 build", before_snap,
                       expected_distinct_keys("products", "product_id", BATCHES[:1]))
        else:
            print("\n-- A. Skipped: run '--phase batch2' first so the Batch 2 timestamps are recorded.")

        # B. Accident + recovery, on a throw-away clone so RAW stays untouched
        print("\n-- B. Accident and recovery with Time Travel (on a clone of RAW.PRODUCTS)")
        demo, clone = f"{raw}.PRODUCTS_TT_DEMO", f"{raw}.PRODUCTS_CLONE"
        try:
            self.query(f"CREATE OR REPLACE TABLE {demo} CLONE {raw}.PRODUCTS")
            select_p1 = f"SELECT product_id, unit_cost, _source_file FROM {demo} WHERE product_id = 'P0001' ORDER BY _source_file"
            self.show("Original value", select_p1)
            self.query(f"UPDATE {demo} SET unit_cost = '0.01' WHERE product_id = 'P0001'")
            bad_qid = getattr(self, "last_query_id", "")
            if not self.dry_run and not QUERY_ID_RE.match(str(bad_qid)):
                raise RuntimeError("Unexpected query id format")
            self.show("After the bad UPDATE", select_p1)
            self.show("Time Travel: BEFORE the bad statement",
                      f"SELECT product_id, unit_cost, _source_file FROM {demo} BEFORE (STATEMENT => '{bad_qid}') "
                      f"WHERE product_id = 'P0001' ORDER BY _source_file")
            self.query(f"UPDATE {demo} d SET unit_cost = h.unit_cost FROM "
                       f"(SELECT product_id, _source_file, unit_cost FROM {demo} BEFORE (STATEMENT => '{bad_qid}')) h "
                       f"WHERE d.product_id = h.product_id AND d._source_file = h._source_file AND d.product_id = 'P0001'")
            self.check("rows still holding the bad value after recovery",
                       self.scalar(f"SELECT COUNT(*) FROM {demo} WHERE unit_cost = '0.01'"), 0)

            # C. Zero-copy clone
            print("\n-- C. Zero-copy clone (shares storage with the source until data changes)")
            started = time.time()
            self.query(f"CREATE OR REPLACE TABLE {clone} CLONE {raw}.PRODUCTS")
            print(f"  clone created in {(time.time() - started) * 1000:.0f} ms")
            self.show("Source vs clone row counts",
                      f"SELECT (SELECT COUNT(*) FROM {raw}.PRODUCTS) AS source_rows, "
                      f"(SELECT COUNT(*) FROM {clone}) AS clone_rows")
            self.query(f"UPDATE {clone} SET unit_cost = '999' WHERE product_id = 'P0002'")
            self.show("Changing the clone does not touch the source",
                      f"SELECT 'source' AS tbl, unit_cost FROM {raw}.PRODUCTS WHERE product_id = 'P0002' "
                      f"UNION ALL SELECT 'clone', unit_cost FROM {clone} WHERE product_id = 'P0002'")
            self.check("source rows modified by the clone update",
                       self.scalar(f"SELECT COUNT(*) FROM {raw}.PRODUCTS WHERE unit_cost = '999'"), 0)
        finally:
            for table in (demo, clone):
                if self.dry_run or self.conn is not None:
                    self.query(f"DROP TABLE IF EXISTS {table}")

    def monitoring(self):
        banner("SNOWFLAKE TASK + MONITORING")
        info = f"{DB}.INFORMATION_SCHEMA"

        _, rows = self.show("Task definition", f"SHOW TASKS LIKE '{TASK_NAME}' IN SCHEMA {DB}.RAW")
        if not rows and not self.dry_run:
            print(f"  Task {TASK_NAME} not found - run snowflake/07_task_and_monitoring.sql first.")
        else:
            marker = self.epoch_ms()
            self.query(f"EXECUTE TASK {DB}.RAW.{TASK_NAME}")
            history_sql = (
                f"SELECT name, state, scheduled_time, completed_time, error_message "
                f"FROM TABLE({info}.TASK_HISTORY(TASK_NAME => '{TASK_NAME}', "
                f"SCHEDULED_TIME_RANGE_START => TO_TIMESTAMP_LTZ({marker}, 3), RESULT_LIMIT => 5)) "
                f"ORDER BY scheduled_time DESC")
            state = None
            deadline = time.time() + 120
            while not self.dry_run and time.time() < deadline:
                _, hist = self.query(history_sql)
                state = hist[0][1] if hist else None
                if state in ("SUCCEEDED", "FAILED", "CANCELLED", "SKIPPED"):
                    break
                time.sleep(5)
            self.show("TASK_HISTORY (manual EXECUTE TASK run)", history_sql)
            self.check("manual task run state", state, "SUCCEEDED")
            print("  The task stays SUSPENDED; enable the schedule only when needed: "
                  f"ALTER TASK {DB}.RAW.{TASK_NAME} RESUME;")

        self.show("Load audit trail (latest 15 rows)",
                  f"SELECT run_id, table_name, file_name, rows_loaded, rows_rejected, status, load_time "
                  f"FROM {DB}.RAW.AUDIT_LOG ORDER BY load_time DESC LIMIT 15", max_rows=15)
        self.show("Audit status summary",
                  f"SELECT status, COUNT(*) AS audit_rows, SUM(rows_loaded) AS rows_loaded "
                  f"FROM {DB}.RAW.AUDIT_LOG GROUP BY status ORDER BY status")

        self.show("Warehouse activity by query tag, last 24 h (dbt = dbt_manufacturing360)",
                  f"SELECT query_tag, COUNT(*) AS queries, ROUND(SUM(total_elapsed_time) / 1000, 1) AS elapsed_s, "
                  f"COUNT_IF(execution_status <> 'SUCCESS') AS not_success "
                  f"FROM TABLE({info}.QUERY_HISTORY_BY_WAREHOUSE(WAREHOUSE_NAME => '{WAREHOUSE}', "
                  f"END_TIME_RANGE_START => DATEADD('hour', -24, CURRENT_TIMESTAMP()), RESULT_LIMIT => 10000)) "
                  f"GROUP BY query_tag ORDER BY queries DESC")
        self.show("Five slowest queries, last 24 h",
                  f"SELECT query_id, LEFT(query_text, 70) AS query_text, ROUND(total_elapsed_time / 1000, 1) AS seconds "
                  f"FROM TABLE({info}.QUERY_HISTORY_BY_WAREHOUSE(WAREHOUSE_NAME => '{WAREHOUSE}', "
                  f"END_TIME_RANGE_START => DATEADD('hour', -24, CURRENT_TIMESTAMP()), RESULT_LIMIT => 10000)) "
                  f"ORDER BY total_elapsed_time DESC LIMIT 5")

        self.show("Warehouse credits, last 7 days (INFORMATION_SCHEMA, no latency)",
                  f"SELECT TO_DATE(start_time) AS day, ROUND(SUM(credits_used_compute), 4) AS compute_credits, "
                  f"ROUND(SUM(credits_used_cloud_services), 4) AS cloud_services_credits, "
                  f"ROUND(SUM(credits_used), 4) AS total_credits "
                  f"FROM TABLE({info}.WAREHOUSE_METERING_HISTORY(DATE_RANGE_START => DATEADD('day', -7, CURRENT_TIMESTAMP()), "
                  f"WAREHOUSE_NAME => '{WAREHOUSE}')) GROUP BY 1 ORDER BY 1 DESC")
        try:
            self.show("Warehouse credits (ACCOUNT_USAGE, up to ~3 h latency)",
                      f"SELECT TO_DATE(start_time) AS day, ROUND(SUM(credits_used), 4) AS credits "
                      f"FROM SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY "
                      f"WHERE warehouse_name = '{WAREHOUSE}' GROUP BY 1 ORDER BY 1 DESC LIMIT 14")
        except Exception as exc:  # privilege or latency issue must not stop the run
            print(f"  ACCOUNT_USAGE not available yet ({type(exc).__name__}); "
                  "run the GRANT block of 07_task_and_monitoring.sql as ACCOUNTADMIN.")

    def reset(self):
        banner("RESET: wipe RAW data, stage files and snapshots")
        for _stem, (table, _k, _m) in ENTITIES.items():
            self.query(f"TRUNCATE TABLE {DB}.RAW.{table}")
        self.query(f"TRUNCATE TABLE {DB}.RAW.AUDIT_LOG")
        for batch in BATCHES:
            self.query(f"REMOVE {STAGE}/{batch}/")
        for snap in SNAPSHOTS:
            self.query(f"DROP TABLE IF EXISTS {DB}.SNAPSHOTS.{snap}")
        if not self.dry_run and STATE_FILE.exists():
            STATE_FILE.unlink()
        print("  Reset complete. Re-run with --phase all (batch1 PUT + load happen automatically).")

    def close(self):
        if self.conn is not None:
            self.conn.close()


# ==============================================================================
# CLI
# ==============================================================================

def main():
    parser = argparse.ArgumentParser(description="Manufacturing360 end-to-end pipeline simulation")
    parser.add_argument("--phase", default="all",
                        choices=["all", "batch1", "batch2", "verify-scd", "time-travel", "monitoring", "reset"])
    parser.add_argument("--dry-run", action="store_true", help="print every SQL/dbt step without executing")
    parser.add_argument("--skip-dbt", action="store_true", help="do not run dbt commands (already run elsewhere)")
    parser.add_argument("--confirm-reset", action="store_true", help="required with --phase reset")
    args = parser.parse_args()

    if args.phase == "reset" and not (args.confirm_reset or args.dry_run):
        parser.error("--phase reset deletes loaded data; add --confirm-reset to proceed")

    sim = Simulation(dry_run=args.dry_run, skip_dbt=args.skip_dbt)
    phases = {
        "batch1": lambda: sim.load_and_build("batch1"),
        "batch2": lambda: sim.load_and_build("batch2"),
        "verify-scd": sim.verify_scd,
        "time-travel": sim.time_travel_and_clone,
        "monitoring": sim.monitoring,
        "reset": sim.reset,
    }
    # batch1 / batch2 already run the SCD verification after their dbt build
    order = ["batch1", "batch2", "time-travel", "monitoring"] if args.phase == "all" else [args.phase]

    try:
        for name in order:
            phases[name]()
            if sim.failures and name in ("batch1", "batch2"):
                break  # later phases depend on a healthy load
    except Exception as exc:
        print(f"\nERROR: {type(exc).__name__}: {exc}")
        sim.failures.append(str(exc))
    finally:
        sim.close()

    banner("SUMMARY")
    if args.dry_run:
        print("  Dry run only - nothing was executed.")
        return 0
    if sim.failures:
        print(f"  {len(sim.failures)} problem(s):")
        for item in sim.failures:
            print("   - " + item)
        return 1
    print("  All checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
