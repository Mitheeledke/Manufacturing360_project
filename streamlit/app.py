"""
Manufacturing360 dashboard - Streamlit in Snowflake.
Reads only from MANUFACTURING360.MARTS (read-only for ROLE_ANALYST).
Pages: Production efficiency | Machine utilization | Inventory & stock alerts | Supplier performance
Filters (sidebar): date range, product category, production line / machine, supplier.
"""
import pandas as pd
import streamlit as st
from snowflake.snowpark.context import get_active_session

st.set_page_config(page_title="Manufacturing360", layout="wide")
session = get_active_session()
MARTS = "MANUFACTURING360.MARTS"


@st.cache_data(ttl=600)
def load(table: str) -> pd.DataFrame:
    """Read one MARTS table (fixed names only) into a lower-case-column DataFrame."""
    df = session.table(f"{MARTS}.{table}").to_pandas()
    df.columns = [c.lower() for c in df.columns]
    return df


def to_num(df, cols):
    for c in cols:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def to_dt(df, cols):
    for c in cols:
        df[c] = pd.to_datetime(df[c])
    return df


def pct(num, den):
    """num / den * 100, NaN where den is 0."""
    return num / den.where(den > 0) * 100


# ----------------------------------------------------------------- data
orders = to_num(load("FCT_PRODUCTION_ORDERS"), [
    "planned_quantity", "produced_quantity", "defective_quantity", "good_quantity",
    "downtime_minutes", "efficiency_pct", "yield_pct", "defect_rate_pct"])
orders = to_dt(orders, ["order_date", "start_time", "end_time"])
orders["run_hours"] = (
    ((orders.end_time - orders.start_time).dt.total_seconds() / 3600 - orders.downtime_minutes / 60)
    .clip(lower=0).where(orders.status == "COMPLETED", 0.0).fillna(0.0))

machines = to_num(load("DIM_MACHINES"), [
    "capacity_units_per_hour", "maintenance_interval_days", "days_past_due", "completed_orders",
    "run_hours", "downtime_hours", "utilization_pct", "downtime_pct", "capacity_utilization_pct"])
machines = to_dt(machines, ["last_maintenance_date", "next_maintenance_due_date"])
machines["is_maintenance_overdue"] = machines["is_maintenance_overdue"].astype(bool)

products = to_num(load("DIM_PRODUCTS"), [
    "unit_cost", "stock_quantity", "reorder_level", "maximum_stock_level",
    "units_to_reorder", "units_over_max", "stock_value"])

suppliers = to_num(load("DIM_SUPPLIERS"), [
    "contracted_lead_time_days", "rating", "total_deliveries",
    "on_time_delivery_pct", "avg_delay_days", "defect_rate_pct", "supplier_rank"])

deliveries = to_num(load("FCT_SUPPLIER_DELIVERIES"), [
    "ordered_quantity", "received_quantity", "defective_quantity",
    "days_vs_promise", "delay_days", "defect_rate_pct", "fill_rate_pct"])
deliveries = to_dt(deliveries, ["promised_date", "actual_date"])
deliveries["is_on_time"] = deliveries["is_on_time"].astype(bool)

# ----------------------------------------------------------------- sidebar filters
st.sidebar.title("Manufacturing360")
page = st.sidebar.radio("Page", [
    "Production efficiency", "Machine utilization",
    "Inventory & stock alerts", "Supplier performance"])
st.sidebar.markdown("---")
st.sidebar.subheader("Filters")

lo = min(orders.order_date.min(), deliveries.promised_date.min()).date()
hi = max(orders.order_date.max(), deliveries.promised_date.max()).date()
picked = st.sidebar.date_input("Date range", value=(lo, hi), min_value=lo, max_value=hi)
if not (isinstance(picked, (tuple, list)) and len(picked) == 2):
    st.sidebar.info("Pick both a start and an end date.")
    st.stop()
d0, d1 = pd.Timestamp(picked[0]), pd.Timestamp(picked[1])

categories = sorted(products.category.dropna().unique())
sel_cat = st.sidebar.multiselect("Product category", categories, default=categories)

lines = sorted(machines.production_line.dropna().unique())
sel_line = st.sidebar.multiselect("Production line", lines, default=lines)

mach_opts = sorted(machines.loc[machines.production_line.isin(sel_line), "machine_id"],
                   key=lambda m: (len(m), m))
sel_mach = st.sidebar.multiselect("Machine", mach_opts, default=mach_opts)

sup_names = dict(zip(suppliers.supplier_id, suppliers.supplier_name + " (" + suppliers.supplier_id + ")"))
sup_opts = sorted(sup_names, key=lambda s: sup_names[s])
sel_sup = st.sidebar.multiselect("Supplier", sup_opts, default=sup_opts, format_func=sup_names.get)

# ----------------------------------------------------------------- filtered frames
orders_f = orders[orders.order_date.between(d0, d1)
                  & orders.category.isin(sel_cat)
                  & orders.production_line.isin(sel_line)
                  & orders.machine_id.isin(sel_mach)]
machines_f = machines[machines.production_line.isin(sel_line) & machines.machine_id.isin(sel_mach)]
products_f = products[products.category.isin(sel_cat)]
deliv_f = deliveries[deliveries.promised_date.between(d0, d1)
                     & deliveries.category.isin(sel_cat)
                     & deliveries.supplier_id.isin(sel_sup)]


def summarize_orders(df, by):
    """Efficiency / yield / defect rate per group, using COMPLETED orders only."""
    done = df[df.status == "COMPLETED"]
    g = done.groupby(by).agg(
        orders=("production_order_id", "count"),
        planned=("planned_quantity", "sum"),
        produced=("produced_quantity", "sum"),
        defective=("defective_quantity", "sum"),
        downtime_hours=("downtime_minutes", lambda s: s.sum() / 60),
        run_hours=("run_hours", "sum"),
    ).reset_index()
    g["efficiency_pct"] = pct(g.produced, g.planned)
    g["yield_pct"] = pct(g.produced - g.defective, g.produced)
    g["defect_rate_pct"] = pct(g.defective, g.produced)
    return g


def fmt(v, suffix="", digits=1):
    return "n/a" if pd.isna(v) else f"{v:,.{digits}f}{suffix}"


# ================================================================= PAGE 1
if page == "Production efficiency":
    st.title("Production efficiency")
    tot = summarize_orders(orders_f.assign(_all="all"), "_all")
    if tot.empty:
        st.warning("No completed production orders for the selected filters.")
        st.stop()
    t = tot.iloc[0]
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Completed orders", f"{int(t.orders):,}")
    c2.metric("Units produced", f"{int(t.produced):,}", f"of {int(t.planned):,} planned", delta_color="off")
    c3.metric("Efficiency", fmt(t.efficiency_pct, "%"))
    c4.metric("Yield", fmt(t.yield_pct, "%"))
    c5.metric("Defect rate", fmt(t.defect_rate_pct, "%"))

    done = orders_f[orders_f.status == "COMPLETED"].copy()
    done["month"] = done.order_date.dt.to_period("M").dt.to_timestamp()

    st.subheader("Monthly trend by production line")
    metric = st.radio("Metric", ["efficiency_pct", "yield_pct", "defect_rate_pct"], horizontal=True,
                      format_func=lambda m: {"efficiency_pct": "Efficiency %", "yield_pct": "Yield %",
                                             "defect_rate_pct": "Defect rate %"}[m])
    trend = summarize_orders(done, ["month", "production_line"])
    if not trend.empty:
        st.line_chart(trend.pivot(index="month", columns="production_line", values=metric))

    left, right = st.columns(2)
    with left:
        st.subheader("By production line")
        by_line = summarize_orders(done, "production_line").sort_values("production_line")
        st.bar_chart(by_line.set_index("production_line")[["efficiency_pct", "yield_pct"]])
    with right:
        st.subheader("Defect rate by product category")
        by_cat = summarize_orders(done, "category").sort_values("defect_rate_pct", ascending=False)
        st.bar_chart(by_cat.set_index("category")["defect_rate_pct"])

    st.subheader("By machine (worst defect rate first)")
    by_m = summarize_orders(done, ["machine_id", "production_line"]).sort_values("defect_rate_pct", ascending=False)
    st.dataframe(by_m[["machine_id", "production_line", "orders", "planned", "produced", "efficiency_pct",
                       "yield_pct", "defect_rate_pct"]].round(2), use_container_width=True, hide_index=True)

# ================================================================= PAGE 2
elif page == "Machine utilization":
    st.title("Machine utilization")
    st.caption("Utilization = run hours / hours in the selected date range. "
               "Maintenance status is as of the dbt as_of_date variable.")
    if machines_f.empty:
        st.warning("No machines for the selected filters.")
        st.stop()

    # recompute run/downtime for the selected date range and filters
    done = orders_f[orders_f.status == "COMPLETED"]
    span_h = max((d1 - d0).days + 1, 1) * 24
    agg = done.groupby("machine_id").agg(run_hours=("run_hours", "sum"),
                                         downtime_hours=("downtime_minutes", lambda s: s.sum() / 60)).reset_index()
    m = machines_f.drop(columns=["run_hours", "downtime_hours", "utilization_pct"]).merge(agg, on="machine_id", how="left")
    m[["run_hours", "downtime_hours"]] = m[["run_hours", "downtime_hours"]].fillna(0)
    m["utilization_pct"] = (m.run_hours / span_h * 100).clip(upper=100)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Machines", len(m))
    c2.metric("Avg utilization", fmt(m.utilization_pct.mean(), "%"))
    c3.metric("Total downtime", fmt(m.downtime_hours.sum(), " h", 0))
    c4.metric("Maintenance overdue", int(m.is_maintenance_overdue.sum()))

    left, right = st.columns(2)
    with left:
        st.subheader("Utilization by machine")
        st.bar_chart(m.sort_values("utilization_pct", ascending=False).set_index("machine_id")["utilization_pct"])
    with right:
        st.subheader("Average utilization by production line")
        st.bar_chart(m.groupby("production_line")["utilization_pct"].mean().sort_index())

    st.subheader("Downtime hours by machine")
    st.bar_chart(m.sort_values("downtime_hours", ascending=False).set_index("machine_id")["downtime_hours"])

    st.subheader("Maintenance alerts")
    alerts = m[m.is_maintenance_overdue].sort_values("days_past_due", ascending=False)
    if alerts.empty:
        st.success("No machines are overdue for maintenance.")
    else:
        st.error(f"{len(alerts)} machine(s) overdue for maintenance")
        st.dataframe(alerts[["machine_id", "production_line", "machine_type", "status", "last_maintenance_date",
                             "maintenance_interval_days", "next_maintenance_due_date", "days_past_due"]],
                     use_container_width=True, hide_index=True)

    with st.expander("All machines"):
        st.dataframe(m[["machine_id", "production_line", "machine_type", "status", "run_hours", "downtime_hours",
                        "utilization_pct", "is_maintenance_overdue"]].round(2),
                     use_container_width=True, hide_index=True)

# ================================================================= PAGE 3
elif page == "Inventory & stock alerts":
    st.title("Inventory & stock alerts")
    st.caption("Current stock position (a snapshot, so the date filter does not apply).")
    p = products_f
    if p.empty:
        st.warning("No products for the selected categories.")
        st.stop()
    status = st.multiselect("Stock status", ["LOW_STOCK", "OVERSTOCK", "OK"], default=["LOW_STOCK", "OVERSTOCK"])

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Products", len(p))
    c2.metric("Low stock", int((p.stock_status == "LOW_STOCK").sum()))
    c3.metric("Overstock", int((p.stock_status == "OVERSTOCK").sum()))
    c4.metric("Units to reorder", f"{int(p.units_to_reorder.sum()):,}")

    left, right = st.columns(2)
    with left:
        st.subheader("Stock status by category")
        st.bar_chart(p.groupby(["category", "stock_status"]).size().unstack(fill_value=0))
    with right:
        st.subheader("Units to reorder by category")
        st.bar_chart(p.groupby("category")["units_to_reorder"].sum().sort_values(ascending=False))

    st.subheader("Products needing attention")
    shown = p[p.stock_status.isin(status)].sort_values(["stock_status", "units_to_reorder"], ascending=[True, False])
    st.dataframe(shown[["product_id", "product_name", "category", "stock_status", "stock_quantity", "reorder_level",
                        "maximum_stock_level", "units_to_reorder", "units_over_max", "stock_value"]],
                 use_container_width=True, hide_index=True)

# ================================================================= PAGE 4
else:
    st.title("Supplier performance")
    if deliv_f.empty:
        st.warning("No deliveries for the selected filters.")
        st.stop()
    g = deliv_f.groupby("supplier_id").agg(
        deliveries=("delivery_id", "count"),
        on_time=("is_on_time", "sum"),
        avg_delay_days=("delay_days", lambda s: s[s > 0].mean() if (s > 0).any() else 0.0),
        received=("received_quantity", "sum"),
        defective=("defective_quantity", "sum"),
    ).reset_index()
    g["on_time_pct"] = pct(g.on_time, g.deliveries)
    g["defect_rate_pct"] = pct(g.defective, g.received)
    g = g.merge(suppliers[["supplier_id", "supplier_name", "country", "rating", "contracted_lead_time_days"]],
                on="supplier_id", how="left")
    g = g.sort_values(["on_time_pct", "defect_rate_pct"], ascending=[False, True]).reset_index(drop=True)
    g["rank"] = g.index + 1

    tot_on_time = pct(g.on_time.sum(), pd.Series([g.deliveries.sum()])).iloc[0]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Deliveries", f"{int(g.deliveries.sum()):,}")
    c2.metric("On-time delivery", fmt(tot_on_time, "%"))
    c3.metric("Avg delay (late deliveries)", fmt(deliv_f.loc[deliv_f.delay_days > 0, "delay_days"].mean(), " days"))
    c4.metric("Defect rate", fmt(pct(g.defective.sum(), pd.Series([g.received.sum()])).iloc[0], "%"))

    left, right = st.columns(2)
    with left:
        st.subheader("On-time delivery % by supplier (lowest 15)")
        st.bar_chart(g.nsmallest(15, "on_time_pct").set_index("supplier_name")["on_time_pct"])
    with right:
        st.subheader("Defect rate % by supplier (highest 15)")
        st.bar_chart(g.nlargest(15, "defect_rate_pct").set_index("supplier_name")["defect_rate_pct"])

    st.subheader("Monthly on-time delivery %")
    mon = deliv_f.assign(month=deliv_f.promised_date.dt.to_period("M").dt.to_timestamp()) \
                 .groupby("month").agg(n=("delivery_id", "count"), ok=("is_on_time", "sum"))
    mon["on_time_pct"] = pct(mon.ok, mon.n)
    st.line_chart(mon["on_time_pct"])

    st.subheader("Supplier ranking (1 = best)")
    st.dataframe(g.sort_values("rank")[["rank", "supplier_id", "supplier_name", "country", "rating", "deliveries",
                                        "on_time_pct", "avg_delay_days", "defect_rate_pct",
                                        "contracted_lead_time_days"]].round(2),
                 use_container_width=True, hide_index=True)
