"""Manufacturing360 analytics dashboard (Streamlit in Snowflake / local).

Reads the dbt MARTS layer (MANUFACTURING360.MARTS) and presents four modules:
  1. Executive KPI Overview & Production Efficiency
  2. Machine Utilization & Maintenance Alerts
  3. Inventory & Stock Reorder Alerts
  4. Supplier Performance Scorecard

Data source resolution order (first one that works wins):
  * Snowsight  : snowflake.snowpark.context.get_active_session()
  * Local      : st.connection("snowflake") configured via .streamlit/secrets.toml
                 (never commit that file) or environment-driven connection settings
  * Fallback   : deterministic synthetic sample data (also forced with
                 MANUFACTURING360_USE_MOCK=1) so the UI can be developed offline.
"""

from __future__ import annotations

import logging
import os

import numpy as np
import pandas as pd
import streamlit as st

logger = logging.getLogger("manufacturing360.dashboard")

DATABASE = "MANUFACTURING360"
SCHEMA = "MARTS"
CACHE_TTL_SECONDS = 600

MARTS_TABLES = {
    "products": "DIM_PRODUCTS",
    "machines": "DIM_MACHINES",
    "suppliers": "DIM_SUPPLIERS",
    "orders": "FCT_PRODUCTION_ORDERS",
    "deliveries": "FCT_SUPPLIER_DELIVERIES",
}

DATE_COLUMNS = {
    "products": [],
    "machines": ["last_maintenance_date", "next_maintenance_due_date"],
    "suppliers": [],
    "orders": ["start_time", "end_time", "start_date"],
    "deliveries": ["promised_date", "actual_date"],
}

NUMERIC_COLUMNS = {
    "products": [
        "unit_cost", "stock_quantity", "reorder_level", "maximum_stock_level",
        "units_to_reorder", "stock_health_score", "stock_value",
    ],
    "machines": ["capacity_units_per_hour", "maintenance_interval_days"],
    "suppliers": [
        "contracted_lead_time_days", "rating", "total_deliveries",
        "on_time_delivery_pct", "avg_delay_days", "supplier_defect_rate_pct",
        "performance_score", "supplier_performance_rank",
    ],
    "orders": [
        "planned_quantity", "produced_quantity", "defective_quantity",
        "good_quantity", "efficiency_pct", "yield_pct", "defect_rate_pct",
        "duration_hours", "downtime_minutes", "downtime_hours",
    ],
    "deliveries": [
        "ordered_quantity", "received_quantity", "defective_quantity",
        "fulfillment_pct", "defect_rate_pct", "delay_days",
    ],
}


# ---------------------------------------------------------------------------
# Data access
# ---------------------------------------------------------------------------
def _run_query(sql: str) -> pd.DataFrame:
    """Run SQL via the active Snowpark session (Snowsight) or st.connection (local)."""
    try:
        from snowflake.snowpark.context import get_active_session

        return get_active_session().sql(sql).to_pandas()
    except Exception:  # not running inside Snowflake -> try a local connection
        logger.info("No active Snowpark session; trying st.connection('snowflake').")
    conn = st.connection("snowflake")
    return conn.query(sql, ttl=CACHE_TTL_SECONDS)


def _coerce(name: str, df: pd.DataFrame) -> pd.DataFrame:
    """Lower-case columns and coerce Snowflake types (Decimal, date) to pandas types."""
    df = df.copy()
    df.columns = [str(c).lower() for c in df.columns]
    for col in DATE_COLUMNS[name]:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col])
    for col in NUMERIC_COLUMNS[name]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col])
    return df


def _load_live() -> dict[str, pd.DataFrame]:
    data = {}
    for name, table in MARTS_TABLES.items():
        data[name] = _coerce(name, _run_query(f"SELECT * FROM {DATABASE}.{SCHEMA}.{table}"))
    return data


def _make_mock_data(seed: int = 42) -> dict[str, pd.DataFrame]:
    """Deterministic synthetic data mirroring the MARTS schema."""
    rng = np.random.default_rng(seed)
    today = pd.Timestamp.today().normalize()

    # Products ------------------------------------------------------------
    categories = [
        "Electronic Components", "Industrial Fasteners", "Hydraulic Parts",
        "Packaging Materials", "Raw Metals",
    ]
    n_prod = 60
    reorder = rng.integers(50, 200, n_prod)
    maximum = (reorder * rng.uniform(3, 6, n_prod)).astype(int)
    stock = (rng.uniform(0.2, 1.35, n_prod) * maximum).astype(int)
    products = pd.DataFrame({
        "product_id": [f"P{i:04d}" for i in range(1, n_prod + 1)],
        "product_name": [f"Product {i:03d}" for i in range(1, n_prod + 1)],
        "category": rng.choice(categories, n_prod),
        "unit_cost": rng.uniform(5, 250, n_prod).round(2),
        "stock_quantity": stock,
        "reorder_level": reorder,
        "maximum_stock_level": maximum,
    })
    products["stock_status"] = np.select(
        [products.stock_quantity <= products.reorder_level,
         products.stock_quantity > products.maximum_stock_level],
        ["LOW_STOCK", "OVERSTOCK"], default="OK",
    )
    products["units_to_reorder"] = np.where(
        products.stock_status == "LOW_STOCK",
        products.maximum_stock_level - products.stock_quantity, 0,
    )
    products["stock_value"] = (products.stock_quantity * products.unit_cost).round(2)

    # Machines ------------------------------------------------------------
    n_mach = 24
    last_maint = today - pd.to_timedelta(rng.integers(0, 130, n_mach), unit="D")
    interval = rng.choice([30, 60, 90], n_mach)
    machines = pd.DataFrame({
        "machine_id": [f"M{i:03d}" for i in range(1, n_mach + 1)],
        "production_line": [f"L{(i % 6) + 1:02d}" for i in range(n_mach)],
        "machine_type": rng.choice(
            ["Stamping Press", "CNC Mill", "Drilling Machine", "Assembly Robot", "Packaging Unit"], n_mach),
        "status": rng.choice(["Operational", "Under Maintenance", "Idle"], n_mach, p=[0.8, 0.1, 0.1]),
        "capacity_units_per_hour": rng.integers(100, 400, n_mach),
        "last_maintenance_date": last_maint,
        "maintenance_interval_days": interval,
    })
    machines["next_maintenance_due_date"] = machines.last_maintenance_date + pd.to_timedelta(
        machines.maintenance_interval_days, unit="D")

    # Production orders ---------------------------------------------------
    n_ord = 900
    start = today - pd.to_timedelta(rng.integers(0, 365, n_ord), unit="D") \
        + pd.to_timedelta(rng.integers(0, 24 * 60, n_ord), unit="m")
    duration = rng.uniform(3, 16, n_ord).round(2)
    planned = rng.integers(300, 5000, n_ord)
    produced = (planned * np.clip(rng.normal(0.93, 0.08, n_ord), 0.5, 1.05)).astype(int)
    defective = (produced * np.clip(rng.exponential(0.025, n_ord), 0, 0.2)).astype(int)
    downtime_min = rng.integers(0, 240, n_ord)
    orders = pd.DataFrame({
        "production_order_id": [f"PO{i:05d}" for i in range(1, n_ord + 1)],
        "product_id": rng.choice(products.product_id, n_ord),
        "machine_id": rng.choice(machines.machine_id, n_ord),
        "status": rng.choice(["Completed", "Partially Completed", "Cancelled"], n_ord, p=[0.8, 0.15, 0.05]),
        "start_time": start,
        "end_time": start + pd.to_timedelta(duration, unit="h"),
        "planned_quantity": planned,
        "produced_quantity": produced,
        "defective_quantity": defective,
        "duration_hours": duration,
        "downtime_minutes": downtime_min,
        "downtime_hours": (downtime_min / 60).round(2),
    })
    orders["start_date"] = orders.start_time.dt.normalize()
    orders["good_quantity"] = orders.produced_quantity - orders.defective_quantity
    orders["efficiency_pct"] = (orders.produced_quantity * 100 / orders.planned_quantity).round(2)
    orders["yield_pct"] = (orders.good_quantity * 100 / orders.produced_quantity).round(2)
    orders["defect_rate_pct"] = (orders.defective_quantity * 100 / orders.produced_quantity).round(2)

    # Suppliers & deliveries ---------------------------------------------
    n_sup = 15
    suppliers = pd.DataFrame({
        "supplier_id": [f"S{i:03d}" for i in range(1, n_sup + 1)],
        "supplier_name": [f"Supplier {chr(65 + i)} Ltd" for i in range(n_sup)],
        "country": rng.choice(["Germany", "India", "China", "USA", "Mexico", "Japan"], n_sup),
        "material_category": rng.choice(categories, n_sup),
        "contracted_lead_time_days": rng.integers(5, 30, n_sup),
        "rating": rng.uniform(2.5, 5.0, n_sup).round(1),
    })
    reliability = rng.uniform(0.55, 0.98, n_sup)
    n_del = 700
    sup_idx = rng.integers(0, n_sup, n_del)
    promised = today - pd.to_timedelta(rng.integers(0, 365, n_del), unit="D")
    is_late = rng.random(n_del) > reliability[sup_idx]
    delay = np.where(is_late, rng.integers(1, 14, n_del), -rng.integers(0, 4, n_del))
    ordered = rng.integers(100, 2000, n_del)
    received = (ordered * rng.uniform(0.9, 1.0, n_del)).astype(int)
    defect_factor = rng.uniform(0.005, 0.06, n_sup)[sup_idx]
    deliveries = pd.DataFrame({
        "delivery_id": [f"D{i:05d}" for i in range(1, n_del + 1)],
        "supplier_id": suppliers.supplier_id.to_numpy()[sup_idx],
        "product_id": rng.choice(products.product_id, n_del),
        "status": np.where(is_late, "Late", "On Time"),
        "promised_date": promised,
        "actual_date": promised + pd.to_timedelta(delay, unit="D"),
        "ordered_quantity": ordered,
        "received_quantity": received,
        "defective_quantity": (received * defect_factor * rng.uniform(0.5, 1.5, n_del)).astype(int),
        "delay_days": delay,
    })
    deliveries["fulfillment_pct"] = (deliveries.received_quantity * 100 / deliveries.ordered_quantity).round(2)
    deliveries["defect_rate_pct"] = (deliveries.defective_quantity * 100 / deliveries.received_quantity).round(2)
    return {"products": products, "machines": machines, "suppliers": suppliers,
            "orders": orders, "deliveries": deliveries}


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner="Loading Manufacturing360 data...")
def load_data() -> tuple[dict[str, pd.DataFrame], str]:
    """Return (tables, source_label). Falls back to sample data when Snowflake is unavailable."""
    if os.environ.get("MANUFACTURING360_USE_MOCK") == "1":
        return _make_mock_data(), "Sample data (forced)"
    try:
        return _load_live(), f"Snowflake {DATABASE}.{SCHEMA}"
    except Exception:
        logger.error("Live Snowflake load failed; using sample data.", exc_info=True)
        return _make_mock_data(), "Sample data (Snowflake unavailable)"


# ---------------------------------------------------------------------------
# Calculation helpers
# ---------------------------------------------------------------------------
def pct(numerator, denominator):
    """Percentage that tolerates zero denominators (returns NaN)."""
    denominator = pd.Series(denominator, dtype="float64") if not np.isscalar(denominator) else denominator
    if np.isscalar(denominator):
        return np.nan if not denominator else numerator * 100.0 / denominator
    return numerator * 100.0 / denominator.replace(0, np.nan)


def fmt_pct(value) -> str:
    return "n/a" if value is None or pd.isna(value) else f"{value:,.1f}%"


def fmt_num(value, decimals: int = 0) -> str:
    return "n/a" if value is None or pd.isna(value) else f"{value:,.{decimals}f}"


def select_filter(series: pd.Series, selected: list) -> pd.Series:
    """Boolean mask; an empty selection means 'all'."""
    return series.isin(selected) if selected else pd.Series(True, index=series.index)


def summarize_orders(df: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    grouped = df.groupby(by, dropna=False).agg(
        orders=("production_order_id", "count"),
        planned=("planned_quantity", "sum"),
        produced=("produced_quantity", "sum"),
        defective=("defective_quantity", "sum"),
    ).reset_index()
    grouped["efficiency_pct"] = pct(grouped.produced, grouped.planned)
    grouped["yield_pct"] = pct(grouped.produced - grouped.defective, grouped.produced)
    grouped["defect_rate_pct"] = pct(grouped.defective, grouped.produced)
    return grouped


def score_suppliers(deliveries: pd.DataFrame, suppliers: pd.DataFrame) -> pd.DataFrame:
    """Recompute supplier KPIs on the filtered deliveries (same formulas as the dbt mart)."""
    d = deliveries.copy()
    d["is_on_time"] = d.actual_date <= d.promised_date
    d["late_days"] = d.delay_days.clip(lower=0)
    agg = d.groupby("supplier_id").agg(
        deliveries=("delivery_id", "count"),
        on_time=("is_on_time", "sum"),
        avg_delay_days=("late_days", "mean"),
        avg_variance_days=("delay_days", "mean"),
        received=("received_quantity", "sum"),
        defective=("defective_quantity", "sum"),
    ).reset_index()
    agg["on_time_pct"] = pct(agg.on_time, agg.deliveries)
    agg["defect_rate_pct"] = pct(agg.defective, agg.received)
    agg["performance_score"] = (
        0.5 * agg.on_time_pct
        + 0.3 * (100 - (agg.defect_rate_pct * 10).clip(upper=100))
        + 0.2 * (100 - (agg.avg_delay_days * 10).clip(upper=100))
    ).round(2)
    agg["tier"] = np.select(
        [agg.performance_score >= 90, agg.performance_score >= 75],
        ["PREFERRED", "STANDARD"], default="AT_RISK",
    )
    agg["rank"] = agg.performance_score.rank(method="dense", ascending=False).astype("Int64")
    out = suppliers[["supplier_id", "supplier_name", "country", "material_category",
                     "contracted_lead_time_days", "rating"]].merge(agg, on="supplier_id", how="inner")
    return out.sort_values(["rank", "supplier_name"]).reset_index(drop=True)


def maintenance_badge(days_to_due: float) -> str:
    if pd.isna(days_to_due):
        return "Unknown"
    days = int(days_to_due)
    if days < 0:
        return f"🔴 Overdue by {-days} d"
    if days <= 14:
        return f"🟠 Due in {days} d"
    return f"🟢 Due in {days} d"


TIER_BADGE = {"PREFERRED": "🟢 PREFERRED", "STANDARD": "🟡 STANDARD", "AT_RISK": "🔴 AT_RISK"}


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------
def render_sidebar(data: dict[str, pd.DataFrame]) -> dict:
    products, machines, suppliers = data["products"], data["machines"], data["suppliers"]
    orders, deliveries = data["orders"], data["deliveries"]

    st.sidebar.header("Filters")
    st.sidebar.caption("Leave a multi-select empty to include everything.")

    all_dates = pd.concat([orders.start_date.dropna(), deliveries.actual_date.dropna()])
    today = pd.Timestamp.today().normalize()
    min_d = (all_dates.min() if not all_dates.empty else today).date()
    max_d = (all_dates.max() if not all_dates.empty else today).date()
    picked = st.sidebar.date_input("Date range", value=(min_d, max_d), min_value=min_d, max_value=max_d)
    start_d, end_d = (picked if isinstance(picked, (tuple, list)) and len(picked) == 2 else (min_d, max_d))

    categories = st.sidebar.multiselect("Product category", sorted(products.category.dropna().unique()))
    lines = st.sidebar.multiselect("Production line", sorted(machines.production_line.dropna().unique()))
    machine_pool = machines[select_filter(machines.production_line, lines)]
    machine_ids = st.sidebar.multiselect("Machine", sorted(machine_pool.machine_id.unique()))
    supplier_names = st.sidebar.multiselect("Supplier", sorted(suppliers.supplier_name.dropna().unique()))

    return {
        "start": pd.Timestamp(start_d), "end": pd.Timestamp(end_d),
        "categories": categories, "lines": lines, "machines": machine_ids,
        "suppliers": suppliers[suppliers.supplier_name.isin(supplier_names)].supplier_id.tolist()
        if supplier_names else [],
    }


def apply_filters(data: dict[str, pd.DataFrame], f: dict) -> dict[str, pd.DataFrame]:
    products = data["products"][select_filter(data["products"].category, f["categories"])]
    machines = data["machines"][
        select_filter(data["machines"].production_line, f["lines"])
        & select_filter(data["machines"].machine_id, f["machines"])
    ]
    suppliers = data["suppliers"][select_filter(data["suppliers"].supplier_id, f["suppliers"])]

    orders = data["orders"].merge(
        data["machines"][["machine_id", "production_line", "machine_type"]], on="machine_id", how="left"
    ).merge(
        data["products"][["product_id", "product_name", "category"]], on="product_id", how="left"
    )
    orders = orders[
        orders.start_date.between(f["start"], f["end"])
        & select_filter(orders.category, f["categories"])
        & select_filter(orders.production_line, f["lines"])
        & select_filter(orders.machine_id, f["machines"])
    ]

    deliveries = data["deliveries"].merge(
        data["products"][["product_id", "category"]], on="product_id", how="left"
    )
    deliveries = deliveries[
        deliveries.actual_date.between(f["start"], f["end"])
        & select_filter(deliveries.category, f["categories"])
        & select_filter(deliveries.supplier_id, f["suppliers"])
    ]

    # Inventory is a point-in-time snapshot: only category (and, if chosen, supplier) apply.
    if f["suppliers"]:
        supplied = data["deliveries"][data["deliveries"].supplier_id.isin(f["suppliers"])].product_id.unique()
        products = products[products.product_id.isin(supplied)]

    return {"products": products, "machines": machines, "suppliers": suppliers,
            "orders": orders, "deliveries": deliveries}


def tab_production(orders: pd.DataFrame) -> None:
    st.subheader("Executive KPI Overview & Production Efficiency")
    if orders.empty:
        st.info("No production orders match the current filters.")
        return

    planned, produced = orders.planned_quantity.sum(), orders.produced_quantity.sum()
    defective = orders.defective_quantity.sum()
    c = st.columns(6)
    c[0].metric("Orders", fmt_num(len(orders)))
    c[1].metric("Planned units", fmt_num(planned))
    c[2].metric("Produced units", fmt_num(produced))
    c[3].metric("Efficiency", fmt_pct(pct(produced, planned)))
    c[4].metric("Yield", fmt_pct(pct(produced - defective, produced)))
    c[5].metric("Defect rate", fmt_pct(pct(defective, produced)))

    grain = st.radio("Trend granularity", ["Week", "Month"], index=1, horizontal=True)
    freq = "W" if grain == "Week" else "M"
    trend_src = orders.assign(period=orders.start_date.dt.to_period(freq).dt.start_time)

    left, right = st.columns(2)
    with left:
        st.markdown("**Planned vs produced units**")
        by_period = summarize_orders(trend_src, ["period"]).set_index("period")
        st.bar_chart(by_period[["planned", "produced"]])
    with right:
        st.markdown("**Efficiency % and yield % trend**")
        st.line_chart(by_period[["efficiency_pct", "yield_pct"]])

    st.markdown("**Defect rate % trend by production line**")
    by_line_period = summarize_orders(trend_src, ["period", "production_line"])
    st.line_chart(by_line_period.pivot(index="period", columns="production_line", values="defect_rate_pct"))

    left, right = st.columns(2)
    by_line = summarize_orders(orders, ["production_line"]).sort_values("production_line")
    by_machine = summarize_orders(orders, ["machine_id", "production_line"])
    with left:
        st.markdown("**Efficiency % by production line**")
        st.bar_chart(by_line.set_index("production_line")[["efficiency_pct"]])
    with right:
        st.markdown("**Highest defect rate % by machine (top 15)**")
        top = by_machine.sort_values("defect_rate_pct", ascending=False).head(15)
        st.bar_chart(top.set_index("machine_id")[["defect_rate_pct"]])

    st.markdown("**Machine detail**")
    st.dataframe(
        by_machine.sort_values("efficiency_pct")[
            ["machine_id", "production_line", "orders", "planned", "produced", "defective",
             "efficiency_pct", "yield_pct", "defect_rate_pct"]],
        hide_index=True,
        column_config={
            "efficiency_pct": st.column_config.NumberColumn("Efficiency %", format="%.1f"),
            "yield_pct": st.column_config.NumberColumn("Yield %", format="%.1f"),
            "defect_rate_pct": st.column_config.NumberColumn("Defect rate %", format="%.2f"),
        },
    )


def tab_machines(machines: pd.DataFrame, orders: pd.DataFrame) -> None:
    st.subheader("Machine Utilization & Maintenance Alerts")
    if machines.empty:
        st.info("No machines match the current filters.")
        return

    today = pd.Timestamp.today().normalize()
    o = orders.assign(
        duration=orders.duration_hours.fillna(0),
        downtime=np.minimum(orders.downtime_hours.fillna(0), orders.duration_hours.fillna(0)),
    )
    hours = o.groupby("machine_id").agg(available_hours=("duration", "sum"), downtime_hours=("downtime", "sum"))
    m = machines.merge(hours, on="machine_id", how="left").fillna({"available_hours": 0, "downtime_hours": 0})
    m["run_hours"] = m.available_hours - m.downtime_hours
    m["utilization_pct"] = pct(m.run_hours, m.available_hours)
    m["days_to_due"] = (m.next_maintenance_due_date - today).dt.days
    m["maintenance_alert"] = m.days_to_due.apply(maintenance_badge)

    overdue = int((m.days_to_due < 0).sum())
    due_soon = int(m.days_to_due.between(0, 14).sum())
    if overdue:
        st.error(f"{overdue} machine(s) are past their maintenance due date.")
    elif due_soon:
        st.warning(f"{due_soon} machine(s) are due for maintenance within 14 days.")
    else:
        st.success("All filtered machines are up to date on maintenance.")

    c = st.columns(5)
    c[0].metric("Machines", fmt_num(len(m)))
    c[1].metric("Avg utilization", fmt_pct(pct(m.run_hours.sum(), m.available_hours.sum())))
    c[2].metric("Run hours", fmt_num(m.run_hours.sum()))
    c[3].metric("Downtime hours", fmt_num(m.downtime_hours.sum()))
    c[4].metric("Maintenance overdue", fmt_num(overdue))

    left, right = st.columns(2)
    with left:
        st.markdown("**Run vs downtime hours by machine (top 20 by scheduled hours)**")
        top = m.sort_values("available_hours", ascending=False).head(20).set_index("machine_id")
        st.bar_chart(top[["run_hours", "downtime_hours"]])
    with right:
        st.markdown("**Utilization % by production line**")
        by_line = m.groupby("production_line").agg(run=("run_hours", "sum"), avail=("available_hours", "sum"))
        by_line["utilization_pct"] = pct(by_line.run, by_line.avail)
        st.bar_chart(by_line[["utilization_pct"]])

    st.markdown("**Maintenance schedule (most urgent first)**")
    st.dataframe(
        m.sort_values("days_to_due")[
            ["machine_id", "production_line", "machine_type", "status", "maintenance_alert",
             "days_to_due", "next_maintenance_due_date", "last_maintenance_date",
             "utilization_pct", "run_hours", "downtime_hours"]],
        hide_index=True,
        column_config={
            "maintenance_alert": st.column_config.TextColumn("Maintenance"),
            "days_to_due": st.column_config.NumberColumn("Days to due", format="%d"),
            "next_maintenance_due_date": st.column_config.DateColumn("Next due"),
            "last_maintenance_date": st.column_config.DateColumn("Last serviced"),
            "utilization_pct": st.column_config.ProgressColumn(
                "Utilization %", format="%.1f", min_value=0, max_value=100),
            "run_hours": st.column_config.NumberColumn("Run h", format="%.1f"),
            "downtime_hours": st.column_config.NumberColumn("Downtime h", format="%.1f"),
        },
    )


def tab_inventory(products: pd.DataFrame) -> None:
    st.subheader("Inventory & Stock Reorder Alerts")
    if products.empty:
        st.info("No products match the current filters.")
        return

    p = products.assign(reorder_cost=products.units_to_reorder * products.unit_cost)
    low = p[p.stock_status == "LOW_STOCK"]
    over = p[p.stock_status == "OVERSTOCK"]

    c = st.columns(5)
    c[0].metric("Low-stock products", fmt_num(len(low)))
    c[1].metric("Overstock products", fmt_num(len(over)))
    c[2].metric("Healthy (OK)", fmt_num((p.stock_status == "OK").sum()))
    c[3].metric("Inventory value", f"${p.stock_value.sum():,.0f}")
    c[4].metric("Reorder cost estimate", f"${low.reorder_cost.sum():,.0f}")
    if len(low):
        st.warning(f"{len(low)} product(s) are at or below their reorder level.")

    left, right = st.columns(2)
    with left:
        st.markdown("**Inventory value by category**")
        st.bar_chart(p.groupby("category").stock_value.sum())
    with right:
        st.markdown("**Stock status by category**")
        st.bar_chart(pd.crosstab(p.category, p.stock_status))

    st.markdown("**Reorder planner (units to reorder = maximum level - current stock)**")
    plan = low.assign(stock_cover_pct=pct(low.stock_quantity, low.reorder_level)).sort_values("stock_cover_pct")
    st.dataframe(
        plan[["product_id", "product_name", "category", "stock_quantity", "reorder_level",
              "maximum_stock_level", "units_to_reorder", "unit_cost", "reorder_cost", "stock_cover_pct"]],
        hide_index=True,
        column_config={
            "unit_cost": st.column_config.NumberColumn("Unit cost", format="$%.2f"),
            "reorder_cost": st.column_config.NumberColumn("Reorder cost", format="$%.0f"),
            "stock_cover_pct": st.column_config.ProgressColumn(
                "Stock vs reorder level %", format="%.0f", min_value=0, max_value=100),
        },
    )

    st.markdown("**Overstocked products**")
    excess = over.assign(
        excess_units=over.stock_quantity - over.maximum_stock_level,
        excess_value=(over.stock_quantity - over.maximum_stock_level) * over.unit_cost,
    ).sort_values("excess_value", ascending=False)
    st.dataframe(
        excess[["product_id", "product_name", "category", "stock_quantity", "maximum_stock_level",
                "excess_units", "excess_value"]],
        hide_index=True,
        column_config={"excess_value": st.column_config.NumberColumn("Excess value", format="$%.0f")},
    )


def tab_suppliers(deliveries: pd.DataFrame, suppliers: pd.DataFrame) -> None:
    st.subheader("Supplier Performance Scorecard")
    if deliveries.empty or suppliers.empty:
        st.info("No supplier deliveries match the current filters.")
        return

    sc = score_suppliers(deliveries, suppliers)
    if sc.empty:
        st.info("No supplier deliveries match the current filters.")
        return
    sc["tier_badge"] = sc.tier.map(TIER_BADGE)

    on_time = deliveries.actual_date <= deliveries.promised_date
    c = st.columns(5)
    c[0].metric("Deliveries", fmt_num(len(deliveries)))
    c[1].metric("On-time delivery", fmt_pct(on_time.mean() * 100))
    c[2].metric("Avg delay (late only)", f"{deliveries.delay_days.clip(lower=0).mean():.1f} d")
    c[3].metric("Defect rate", fmt_pct(pct(deliveries.defective_quantity.sum(), deliveries.received_quantity.sum())))
    c[4].metric("At-risk suppliers", fmt_num((sc.tier == "AT_RISK").sum()))

    left, right = st.columns(2)
    with left:
        st.markdown("**On-time delivery % by supplier**")
        st.bar_chart(sc.set_index("supplier_name")[["on_time_pct"]])
    with right:
        st.markdown("**Delay distribution (delivery count)**")
        bins = [-np.inf, -1, 0, 2, 5, 10, np.inf]
        labels = ["Early", "On day", "1-2 d late", "3-5 d late", "6-10 d late", ">10 d late"]
        dist = pd.cut(deliveries.delay_days, bins=bins, labels=labels).value_counts().reindex(labels)
        st.bar_chart(dist)

    left, right = st.columns(2)
    with left:
        st.markdown("**Defect rate % by supplier**")
        st.bar_chart(sc.set_index("supplier_name")[["defect_rate_pct"]])
    with right:
        st.markdown("**Lead-time variance: avg days vs promise (negative = early)**")
        st.bar_chart(sc.set_index("supplier_name")[["avg_variance_days"]])

    st.markdown("**Supplier ranking**")
    st.dataframe(
        sc[["rank", "supplier_name", "country", "material_category", "tier_badge", "performance_score",
            "on_time_pct", "avg_delay_days", "avg_variance_days", "defect_rate_pct",
            "contracted_lead_time_days", "rating", "deliveries"]],
        hide_index=True,
        column_config={
            "rank": st.column_config.NumberColumn("Rank", format="%d"),
            "tier_badge": st.column_config.TextColumn("Tier"),
            "performance_score": st.column_config.ProgressColumn(
                "Score", format="%.1f", min_value=0, max_value=100),
            "on_time_pct": st.column_config.NumberColumn("On-time %", format="%.1f"),
            "avg_delay_days": st.column_config.NumberColumn("Avg delay (d)", format="%.1f"),
            "avg_variance_days": st.column_config.NumberColumn("Lead-time variance (d)", format="%.1f"),
            "defect_rate_pct": st.column_config.NumberColumn("Defect %", format="%.2f"),
            "contracted_lead_time_days": st.column_config.NumberColumn("Contract lead (d)", format="%d"),
            "rating": st.column_config.NumberColumn("Rating", format="%.1f"),
        },
    )
    st.caption("Tiers: PREFERRED >= 90, STANDARD >= 75, AT_RISK < 75 "
               "(score = 50% on-time + 30% quality + 20% punctuality).")


def main() -> None:
    st.set_page_config(page_title="Manufacturing360 Dashboard", layout="wide")
    st.title("Manufacturing360 Analytics Dashboard")

    data, source = load_data()
    if source.startswith("Sample"):
        st.warning(f"Data source: {source}. Figures below are synthetic.")
    else:
        st.caption(f"Data source: {source}")

    filters = render_sidebar(data)
    filtered = apply_filters(data, filters)

    tabs = st.tabs([
        "Production Efficiency", "Machines & Maintenance", "Inventory & Reorder", "Supplier Scorecard",
    ])
    with tabs[0]:
        tab_production(filtered["orders"])
    with tabs[1]:
        tab_machines(filtered["machines"], filtered["orders"])
    with tabs[2]:
        tab_inventory(filtered["products"])
    with tabs[3]:
        tab_suppliers(filtered["deliveries"], filtered["suppliers"])


main()
