#!/usr/bin/env python3
"""
Manufacturing360 synthetic data generator (standard library only, repeatable).

Usage:
    python scripts/generate_data.py --out datasets/igenerated --seed 42

Produces:
    <out>/batch1/  products, machines, production_orders, suppliers, supplier_deliveries
    <out>/batch2/  products, suppliers, production_orders, supplier_deliveries
                   (refresh simulation: new orders/deliveries, a few unit cost,
                    category, supplier rating and lead-time changes)

Same --seed => identical files. Dates are ISO (YYYY-MM-DD, YYYY-MM-DD HH:MM:SS).
"""
import argparse
import csv
import random
from datetime import date, datetime, timedelta
from pathlib import Path

# ---------------------------------------------------------------- constants
BATCH1_START, BATCH1_END = date(2026, 3, 1), date(2026, 10, 31)
BATCH2_START, BATCH2_END = date(2026, 11, 1), date(2026, 11, 30)
REF_DATE = date(2026, 12, 2)  # "today" for maintenance-overdue logic
LATE_BUFFER_DAYS = 15         # promised dates stop this many days before window end

CATEGORIES = {  # category: (items, unit cost range)
    "Food - Dressings": (["Ranch Dressing", "Caesar Dressing", "Balsamic Vinaigrette", "Honey Mustard", "Italian Dressing"], (300, 1500)),
    "Food - Frozen": (["Berry Smoothie Pack", "Veggie Stir Fry Mix", "Frozen Pizza", "Ice Cream Tub", "Frozen Waffles"], (800, 2500)),
    "Fitness": (["Resistance Bands", "Yoga Mat", "Dumbbell Set", "Jump Rope", "Foam Roller"], (900, 3500)),
    "Electronics": (["USB-C Charger", "Bluetooth Speaker", "Wireless Mouse", "Power Bank", "LED Desk Lamp"], (1500, 9000)),
    "Home & Kitchen": (["Cutlery Set", "Storage Container", "Cooking Pot", "Bamboo Cutting Board", "Water Bottle"], (500, 4000)),
    "Automotive": (["Brake Pad Set", "Oil Filter", "Wiper Blade", "Spark Plug Kit", "Car Phone Mount"], (700, 6000)),
    "Apparel": (["Cotton T-Shirt", "Denim Jacket", "Sports Socks", "Wool Beanie", "Rain Poncho"], (400, 5000)),
    "Personal Care": (["Shampoo", "Body Lotion", "Face Wash", "Toothpaste", "Hand Soap"], (200, 1200)),
}
VARIANTS = ["Classic", "Organic", "Premium", "Family Pack", "Value", "Deluxe"]

MACHINE_TYPES = ["Drilling Machine", "Assembly Machine", "CNC Mill", "Packaging Machine",
                 "Injection Molding Machine", "Welding Station", "Conveyor Line"]
CAPACITIES = [60, 90, 120, 150, 180, 240]
INTERVALS = [30, 60, 90, 120, 180]
MACHINE_STATUS = (["Operational"] * 14) + (["Under Maintenance"] * 3) + (["Idle"] * 2) + ["Breakdown"]

SUP_PREFIX = ["Aibox", "Centidel", "Skinder", "Voltra", "Nexora", "Brightway", "Kelvin", "Orbis", "Tandem", "Zentro"]
SUP_SUFFIX = ["Supply", "Industries", "Materials", "Global", "Works", "Trading", "Group", "Partners"]
SUP_CATEGORIES = ["Paper and Pulp", "Packaging Materials", "Textiles and Fabrics", "Electronic Components",
                  "Plastics and Resins", "Metals and Alloys", "Food Ingredients", "Chemicals"]
COUNTRIES = ["India", "China", "Germany", "United States", "United Kingdom", "Indonesia",
             "Vietnam", "Mexico", "Poland", "Brazil"]

FILES = {
    "products": ["product_id", "name", "category", "unit_cost", "stock_quantity", "reorder_level", "maximum_stock_level"],
    "machines": ["machine_id", "production_line", "type", "capacity_units_per_hour", "installation_date",
                 "last_maintenance_date", "maintenance_interval_days", "status"],
    "production_orders": ["production_order_id", "product_id", "machine_id", "planned_quantity", "produced_quantity",
                          "defective_quantity", "start_time", "end_time", "downtime_minutes", "status"],
    "suppliers": ["supplier_id", "name", "country", "material_category", "contracted_lead_time_days", "rating"],
    "supplier_deliveries": ["delivery_id", "supplier_id", "product_id", "ordered_quantity", "received_quantity",
                            "defective_quantity", "promised_date", "actual_date", "status"],
}


def clip(x, lo, hi):
    return max(lo, min(hi, x))


def write_csv(path, name, rows):
    path.mkdir(parents=True, exist_ok=True)
    with open(path / f"{name}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FILES[name], extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


# ---------------------------------------------------------------- products
def gen_products(rng, n):
    combos = [(c, i, v) for c, (items, _) in CATEGORIES.items() for i in items for v in VARIANTS]
    if n > len(combos):
        raise SystemExit(f"--products max is {len(combos)}")
    rng.shuffle(combos)
    rows = []
    for idx, (cat, item, var) in enumerate(combos[:n], 1):
        lo, hi = CATEGORIES[cat][1]
        reorder = rng.randint(10, 60)
        maximum = reorder * rng.randint(3, 6)
        r = rng.random()
        if r < 0.15:        # low stock
            stock = rng.randint(0, reorder - 1)
        elif r < 0.27:      # overstock
            stock = rng.randint(maximum + 1, int(maximum * 1.5))
        else:
            stock = rng.randint(reorder, maximum)
        rows.append({"product_id": f"P{idx}", "name": f"{var} {item}", "category": cat,
                     "unit_cost": round(rng.uniform(lo, hi), 2), "stock_quantity": stock,
                     "reorder_level": reorder, "maximum_stock_level": maximum})
    return rows


def evolve_products(rng, products):
    """Batch 2: some unit cost changes, a few category changes, stock drift."""
    out = [dict(p) for p in products]
    for p in rng.sample(out, 18):
        p["unit_cost"] = round(p["unit_cost"] * rng.choice([rng.uniform(1.05, 1.15), rng.uniform(0.88, 0.96)]), 2)
    for p in rng.sample(out, 4):
        p["category"] = rng.choice([c for c in CATEGORIES if c != p["category"]])
    for p in out:
        p["stock_quantity"] = max(0, p["stock_quantity"] + rng.randint(-10, 20))
    return out


# ---------------------------------------------------------------- machines
def gen_machines(rng, n, n_lines=10):
    lines = [f"L{i:02d}" for i in range(1, n_lines + 1)]
    line_util = {l: rng.uniform(0.25, 0.75) for l in lines}
    line_eff = {l: rng.uniform(0.78, 0.95) for l in lines}
    bad_quality = set(rng.sample(range(n), max(2, n // 10)))
    high_downtime = set(rng.sample(range(n), max(2, n // 10)))
    overdue = set(rng.sample(range(n), max(3, n // 5)))
    rows = []
    for i in range(n):
        line = lines[i % n_lines]
        interval = rng.choice(INTERVALS)
        install = date(2015, 1, 1) + timedelta(days=rng.randint(0, 3300))
        since = interval + rng.randint(1, 75) if i in overdue else rng.randint(0, interval - 1)
        rows.append({
            "machine_id": f"M{i + 1}", "production_line": line, "type": rng.choice(MACHINE_TYPES),
            "capacity_units_per_hour": rng.choice(CAPACITIES), "installation_date": install.isoformat(),
            "last_maintenance_date": (REF_DATE - timedelta(days=since)).isoformat(),
            "maintenance_interval_days": interval, "status": rng.choice(MACHINE_STATUS),
            # hidden behaviour parameters (not written to CSV)
            "_util": clip(line_util[line] + rng.gauss(0, 0.10), 0.10, 0.90),
            "_eff": clip(line_eff[line] + rng.gauss(0, 0.04), 0.60, 0.98),
            "_defect": rng.uniform(0.06, 0.10) if i in bad_quality else rng.uniform(0.007, 0.03),
            "_downtime": rng.uniform(100, 150) if i in high_downtime else rng.uniform(10, 45),
        })
    return rows


# ---------------------------------------------------------------- production orders
def gen_orders(rng, machines, products, start, end, first_id):
    """Sequential, non-overlapping schedule per machine; utilization varies by machine/line."""
    end_dt = datetime.combine(end, datetime.min.time()) + timedelta(days=1)
    raw = []
    for m in machines:
        cursor = datetime.combine(start, datetime.min.time()) + timedelta(minutes=rng.randint(0, 3 * 24 * 60))
        while True:
            run_hours = rng.uniform(3, 12)
            planned = max(1, round(m["capacity_units_per_hour"] * run_hours))
            downtime = 0 if rng.random() < 0.30 else int(min(rng.expovariate(1 / m["_downtime"]), 300))
            duration = run_hours * 60 + downtime
            s = cursor.replace(microsecond=0)
            e = (s + timedelta(minutes=duration)).replace(microsecond=0)
            if e >= end_dt:
                break
            if rng.random() < 0.04:  # cancelled
                row = dict(status="Cancelled", produced_quantity=0, defective_quantity=0, downtime_minutes=0, end_time="")
            else:
                produced = int(planned * clip(rng.gauss(m["_eff"], 0.06), 0.50, 1.0))
                defective = min(produced, round(produced * m["_defect"] * rng.uniform(0.5, 1.5)))
                row = dict(status="Completed", produced_quantity=produced, defective_quantity=defective,
                           downtime_minutes=downtime, end_time=e.strftime("%Y-%m-%d %H:%M:%S"))
            row.update(product_id=rng.choice(products)["product_id"], machine_id=m["machine_id"],
                       planned_quantity=planned, start_time=s.strftime("%Y-%m-%d %H:%M:%S"))
            raw.append(row)
            mean_gap = duration * (1 - m["_util"]) / m["_util"]
            cursor = e + timedelta(minutes=15 + rng.expovariate(1 / mean_gap))
    raw.sort(key=lambda r: r["start_time"])
    for i, r in enumerate(raw, first_id):
        r["production_order_id"] = f"PO{i}"
    return raw


# ---------------------------------------------------------------- suppliers / deliveries
def gen_suppliers(rng, n, n_weak=5):
    names = [f"{p} {s}" for p in SUP_PREFIX for s in SUP_SUFFIX]
    if n > len(names):
        raise SystemExit(f"--suppliers max is {len(names)}")
    rng.shuffle(names)
    weak = set(rng.sample(range(n), n_weak))
    rows = []
    for i in range(n):
        is_weak = i in weak
        rows.append({
            "supplier_id": f"SUP{i + 1}", "name": names[i], "country": rng.choice(COUNTRIES),
            "material_category": rng.choice(SUP_CATEGORIES), "contracted_lead_time_days": rng.randint(2, 30),
            "rating": round(rng.uniform(2.4, 3.4) if is_weak else rng.uniform(3.5, 5.0), 1),
            "_late": 0.45 if is_weak else 0.10,
            "_defect": rng.uniform(0.06, 0.09) if is_weak else rng.uniform(0.005, 0.03),
        })
    return rows


def evolve_suppliers(rng, suppliers):
    out = [dict(s) for s in suppliers]
    for s in rng.sample(out, 8):
        s["rating"] = round(clip(s["rating"] + rng.choice([-1, 1]) * rng.uniform(0.3, 0.8), 1.0, 5.0), 1)
    for s in rng.sample(out, 3):
        s["contracted_lead_time_days"] = max(1, s["contracted_lead_time_days"] + rng.choice([-3, -2, 2, 3, 4]))
    return out


def gen_deliveries(rng, suppliers, products, n, start, end, first_id):
    last_promised = (end - start).days - LATE_BUFFER_DAYS
    rows = []
    for i in range(first_id, first_id + n):
        sup = rng.choice(suppliers)
        ordered = int(clip(rng.lognormvariate(6.5, 0.6), 50, 5000))
        received = ordered if rng.random() < 0.92 else int(ordered * rng.uniform(0.80, 0.99))
        defective = min(received, round(received * sup["_defect"] * rng.uniform(0.6, 1.4)))
        promised = start + timedelta(days=rng.randint(0, last_promised))
        if rng.random() < sup["_late"]:
            delay = rng.randint(3, 21) if sup["_late"] > 0.2 else rng.randint(1, 14)
        else:
            delay = -rng.randint(0, 3)
        actual = promised + timedelta(days=delay)
        rows.append({"delivery_id": f"SD{i}", "supplier_id": sup["supplier_id"],
                     "product_id": rng.choice(products)["product_id"], "ordered_quantity": ordered,
                     "received_quantity": received, "defective_quantity": defective,
                     "promised_date": promised.isoformat(), "actual_date": actual.isoformat(),
                     "status": "Delayed" if delay > 0 else "On Time"})
    return rows


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="datasets/igenerated")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--products", type=int, default=240)
    ap.add_argument("--machines", type=int, default=30)
    ap.add_argument("--suppliers", type=int, default=50)
    ap.add_argument("--deliveries", type=int, default=3000, help="batch 1 deliveries (batch 2 gets 1/8)")
    a = ap.parse_args()

    rng = random.Random(a.seed)
    out = Path(a.out)

    products = gen_products(rng, a.products)
    machines = gen_machines(rng, a.machines)
    suppliers = gen_suppliers(rng, a.suppliers)
    orders1 = gen_orders(rng, machines, products, BATCH1_START, BATCH1_END, 1)
    deliv1 = gen_deliveries(rng, suppliers, products, a.deliveries, BATCH1_START, BATCH1_END, 1)

    b1 = out / "batch1"
    write_csv(b1, "products", products)
    write_csv(b1, "machines", machines)
    write_csv(b1, "suppliers", suppliers)
    write_csv(b1, "production_orders", orders1)
    write_csv(b1, "supplier_deliveries", deliv1)

    products2 = evolve_products(rng, products)
    suppliers2 = evolve_suppliers(rng, suppliers)
    orders2 = gen_orders(rng, machines, products2, BATCH2_START, BATCH2_END, len(orders1) + 1)
    deliv2 = gen_deliveries(rng, suppliers2, products2, a.deliveries // 8, BATCH2_START, BATCH2_END, len(deliv1) + 1)

    b2 = out / "batch2"
    write_csv(b2, "products", products2)
    write_csv(b2, "suppliers", suppliers2)
    write_csv(b2, "production_orders", orders2)
    write_csv(b2, "supplier_deliveries", deliv2)

    late = sum(d["status"] == "Delayed" for d in deliv1) / len(deliv1)
    low = sum(p["stock_quantity"] < p["reorder_level"] for p in products)
    over = sum(p["stock_quantity"] > p["maximum_stock_level"] for p in products)
    od = sum((REF_DATE - date.fromisoformat(m["last_maintenance_date"])).days > m["maintenance_interval_days"] for m in machines)
    print(f"Written to {out.resolve()}")
    print(f"batch1: products={len(products)} machines={len(machines)} suppliers={len(suppliers)} "
          f"orders={len(orders1)} deliveries={len(deliv1)}")
    print(f"batch2: products={len(products2)} suppliers={len(suppliers2)} orders={len(orders2)} deliveries={len(deliv2)}")
    print(f"checks: late deliveries={late:.1%} low-stock={low} overstock={over} maintenance-overdue machines={od}")


if __name__ == "__main__":
    main()
