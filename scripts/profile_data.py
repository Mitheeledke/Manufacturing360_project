#!/usr/bin/env python3
"""
Manufacturing360 data profiler (standard library only).

Usage:
    python scripts/profile_data.py --dir Datasets/igenerated/batch1 --report docs/data_profile_report_batch1.md

Checks: row counts, nulls, duplicates, value ranges, primary/foreign keys,
business rules and the realism targets from the project brief.
Exit code 1 if any hard check fails.
"""
import argparse
import csv
import statistics
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

REF_DATE = date(2026, 12, 2)
PKS = {"products": "product_id", "machines": "machine_id", "suppliers": "supplier_id",
       "production_orders": "production_order_id", "supplier_deliveries": "delivery_id"}
FMT = "%Y-%m-%d %H:%M:%S"


def load(d, name):
    p = Path(d) / f"{name}.csv"
    if not p.exists():
        return None
    with open(p, newline="", encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


class Report:
    def __init__(self):
        self.lines, self.fails = [], 0

    def add(self, s=""):
        self.lines.append(s)

    def check(self, label, ok, detail=""):
        if not ok:
            self.fails += 1
        self.add(f"| {'PASS' if ok else 'FAIL'} | {label} | {detail} |")


def profile_table(rep, name, rows):
    rep.add(f"### {name} ({len(rows):,} rows)")
    rep.add()
    rep.add("| Column | Nulls | Distinct | Min | Max |")
    rep.add("|---|---|---|---|---|")
    for c in rows[0].keys():
        vals = [r[c] for r in rows]
        nonnull = [v for v in vals if v.strip() != ""]
        nums = [num(v) for v in nonnull]
        if nonnull and all(n is not None for n in nums):
            lo, hi = min(nums), max(nums)
        else:
            lo, hi = (min(nonnull), max(nonnull)) if nonnull else ("", "")
        rep.add(f"| {c} | {len(vals) - len(nonnull)} | {len(set(nonnull))} | {lo} | {hi} |")
    rep.add()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="Datasets/igenerated/batch1")
    ap.add_argument("--report", default="")
    a = ap.parse_args()

    t = {n: load(a.dir, n) for n in PKS}
    t = {n: r for n, r in t.items() if r is not None}
    rep = Report()
    rep.add(f"# Data profile – `{a.dir}`")
    rep.add()
    rep.add("## 1. Column profile (row counts, nulls, distinct values, ranges)")
    rep.add()
    for n, rows in t.items():
        profile_table(rep, n, rows)

    rep.add("## 2. Integrity and business-rule checks")
    rep.add()
    rep.add("| Result | Check | Detail |")
    rep.add("|---|---|---|")
    for n, rows in t.items():
        pk = PKS[n]
        keys = [r[pk] for r in rows]
        rep.check(f"{n}: primary key `{pk}` unique and not null", len(set(keys)) == len(keys) and "" not in keys,
                  f"{len(keys) - len(set(keys))} duplicates")
        full = len(rows) - len({tuple(r.values()) for r in rows})
        rep.check(f"{n}: no fully duplicated rows", full == 0, f"{full} duplicates")

    P, M, S = t.get("products"), t.get("machines"), t.get("suppliers")
    O, L = t.get("production_orders"), t.get("supplier_deliveries")
    pi = {r["product_id"] for r in P or []}
    mi = {r["machine_id"] for r in M or []}
    si = {r["supplier_id"] for r in S or []}

    if O is not None and P is not None and M is not None:
        rep.check("production_orders.product_id -> products", all(r["product_id"] in pi for r in O),
                  f"{sum(r['product_id'] not in pi for r in O)} orphans")
        rep.check("production_orders.machine_id -> machines", all(r["machine_id"] in mi for r in O),
                  f"{sum(r['machine_id'] not in mi for r in O)} orphans")
    if L is not None and S is not None and P is not None:
        rep.check("supplier_deliveries.supplier_id -> suppliers", all(r["supplier_id"] in si for r in L),
                  f"{sum(r['supplier_id'] not in si for r in L)} orphans")
        rep.check("supplier_deliveries.product_id -> products", all(r["product_id"] in pi for r in L),
                  f"{sum(r['product_id'] not in pi for r in L)} orphans")

    if O:
        rep.check("orders: produced <= planned", all(int(r["produced_quantity"]) <= int(r["planned_quantity"]) for r in O))
        rep.check("orders: defective <= produced", all(int(r["defective_quantity"]) <= int(r["produced_quantity"]) for r in O))
        rep.check("orders: quantities and downtime >= 0",
                  all(int(r[c]) >= 0 for r in O for c in ("planned_quantity", "produced_quantity", "defective_quantity", "downtime_minutes")))
        done = [r for r in O if r["status"] == "Completed"]
        bad = [r for r in done if not r["end_time"] or datetime.strptime(r["end_time"], FMT) <= datetime.strptime(r["start_time"], FMT)]
        rep.check("orders: Completed have end_time > start_time", not bad, f"{len(bad)} bad")
        rep.check("orders: status in allowed set", {r["status"] for r in O} <= {"Completed", "Cancelled", "In Progress"},
                  str(sorted({r["status"] for r in O})))
    if L:
        rep.check("deliveries: received <= ordered", all(int(r["received_quantity"]) <= int(r["ordered_quantity"]) for r in L))
        rep.check("deliveries: defective <= received", all(int(r["defective_quantity"]) <= int(r["received_quantity"]) for r in L))
        mism = [r for r in L if (r["actual_date"] > r["promised_date"]) != (r["status"] == "Delayed")]
        rep.check("deliveries: status consistent with dates", not mism, f"{len(mism)} mismatches")
    if P:
        rep.check("products: reorder_level < maximum_stock_level",
                  all(int(r["reorder_level"]) < int(r["maximum_stock_level"]) for r in P))
        rep.check("products: unit_cost > 0", all(float(r["unit_cost"]) > 0 for r in P))
    if M:
        rep.check("machines: capacity and interval > 0",
                  all(int(r["capacity_units_per_hour"]) > 0 and int(r["maintenance_interval_days"]) > 0 for r in M))
        rep.check("machines: last_maintenance_date >= installation_date",
                  all(r["last_maintenance_date"] >= r["installation_date"] for r in M))
    if S:
        rep.check("suppliers: rating between 1 and 5", all(1 <= float(r["rating"]) <= 5 for r in S))
    rep.add()

    rep.add("## 3. Realism checks (targets from the project brief)")
    rep.add()
    rep.add("| Result | Check | Detail |")
    rep.add("|---|---|---|")

    if M and O:
        mach = {r["machine_id"]: r for r in M}
        starts = [datetime.strptime(r["start_time"], FMT) for r in O]
        window_h = (max(starts) - min(starts)).total_seconds() / 3600 or 1
        run_h = defaultdict(float)
        dt_min = defaultdict(list)
        planned, defect, produced = defaultdict(int), defaultdict(int), defaultdict(int)
        for r in O:
            if r["status"] != "Completed":
                continue
            mins = (datetime.strptime(r["end_time"], FMT) - datetime.strptime(r["start_time"], FMT)).total_seconds() / 60
            run_h[r["machine_id"]] += max(0, mins - int(r["downtime_minutes"])) / 60
            dt_min[r["machine_id"]].append(int(r["downtime_minutes"]))
            produced[r["machine_id"]] += int(r["produced_quantity"])
            defect[r["machine_id"]] += int(r["defective_quantity"])
        util = {m: run_h[m] / window_h for m in mach}
        by_line = defaultdict(list)
        for m, u in util.items():
            by_line[mach[m]["production_line"]].append(u)
        line_avg = {l: statistics.mean(v) for l, v in by_line.items()}
        rep.check("utilization varies by machine", max(util.values()) - min(util.values()) >= 0.15,
                  f"min {min(util.values()):.0%}, max {max(util.values()):.0%}")
        rep.check("utilization varies by production line", max(line_avg.values()) - min(line_avg.values()) >= 0.10,
                  f"min {min(line_avg.values()):.0%}, max {max(line_avg.values()):.0%}")
        avg_dt = {m: statistics.mean(v) for m, v in dt_min.items() if v}
        rep.check("downtime differs by machine", max(avg_dt.values()) >= 2 * min(avg_dt.values()),
                  f"avg downtime/order min {min(avg_dt.values()):.0f} min, max {max(avg_dt.values()):.0f} min")
        drate = {m: defect[m] / produced[m] for m in produced if produced[m]}
        rep.check("defect rate differs by machine", max(drate.values()) >= 2 * min(drate.values()),
                  f"min {min(drate.values()):.1%}, max {max(drate.values()):.1%}")
        overdue = [m for m, r in mach.items()
                   if (REF_DATE - date.fromisoformat(r["last_maintenance_date"])).days > int(r["maintenance_interval_days"])]
        rep.check("some machines overdue for maintenance (not all)", 0 < len(overdue) < len(mach),
                  f"{len(overdue)} of {len(mach)} overdue as of {REF_DATE}")

    if P:
        low = sum(int(r["stock_quantity"]) < int(r["reorder_level"]) for r in P)
        over = sum(int(r["stock_quantity"]) > int(r["maximum_stock_level"]) for r in P)
        rep.check("some products below reorder level", low > 0, f"{low} of {len(P)}")
        rep.check("some products above maximum stock level", over > 0, f"{over} of {len(P)}")

    if L:
        late = sum(r["status"] == "Delayed" for r in L) / len(L)
        rep.check("late deliveries between 10% and 20%", 0.10 <= late <= 0.20, f"{late:.1%}")
        sl, sn, sd, sr = defaultdict(int), defaultdict(int), defaultdict(int), defaultdict(int)
        for r in L:
            s = r["supplier_id"]
            sn[s] += 1
            sl[s] += r["status"] == "Delayed"
            sd[s] += int(r["defective_quantity"])
            sr[s] += int(r["received_quantity"])
        lr = {s: sl[s] / sn[s] for s in sn if sn[s] >= 20}
        weak = [s for s, v in lr.items() if v >= 0.30]
        if lr:  # skipped for small batches (< 20 deliveries per supplier)
            rep.check("a few clearly weaker suppliers (>= 30% late)", 2 <= len(weak) <= max(2, len(lr) // 5),
                      f"{len(weak)} of {len(lr)} suppliers: {', '.join(sorted(weak))}")
        dr = {s: sd[s] / sr[s] for s in sr if sr[s]}
        rep.check("defect rate differs by supplier", max(dr.values()) >= 2 * min(dr.values()),
                  f"min {min(dr.values()):.1%}, max {max(dr.values()):.1%}")

    out = "\n".join(rep.lines)
    out += f"\n\n**Hard-check failures: {rep.fails}**\n"
    print(out)
    if a.report:
        Path(a.report).parent.mkdir(parents=True, exist_ok=True)
        Path(a.report).write_text(out, encoding="utf-8")
    raise SystemExit(1 if rep.fails else 0)


if __name__ == "__main__":
    main()
