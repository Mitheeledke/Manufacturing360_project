from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

from generate_architecture_deck import (
    BLUE, CORAL, GOLD, INK, INK2, LINE, LIME, MINT, MUTED, PAPER,
    PEACH, SKY, SOFT, TEAL, WHITE, add_table, arrow, base, card, label,
    line, rect, rgb, stat, textbox,
)


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "Manufacturing360_Project_Showcase.pptx"


def cover(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(INK)
    rect(slide, 8.95, 0, 4.38, 7.5, "DFE6E7", radius=False)
    rect(slide, 9.35, 0.72, 3.55, 2.2, TEAL, radius=False)
    rect(slide, 9.7, 1.05, 2.85, 0.6, MINT, radius=False)
    rect(slide, 10.05, 1.32, 2.15, 0.16, INK2, radius=False)
    rect(slide, 9.35, 3.23, 3.55, 1.08, BLUE, radius=False)
    rect(slide, 9.35, 4.62, 3.55, 1.08, GOLD, radius=False)
    rect(slide, 9.35, 6.0, 3.55, 0.65, CORAL, radius=False)
    for i, x in enumerate([9.75, 10.52, 11.29, 12.06]):
        rect(slide, x, 3.58, 0.42, 0.38, WHITE, radius=False)
        rect(slide, x, 4.96, 0.42, 0.4, INK, radius=False)
    textbox(slide, 0.82, 0.7, 6.8, 0.28, "PROJECT SHOWCASE", size=10,
            color=LIME, bold=True, margin=0)
    textbox(slide, 0.8, 1.45, 7.9, 1.45, "Manufacturing\n360", size=43,
            color=WHITE, bold=True, font="Aptos Display", margin=0)
    textbox(slide, 0.86, 3.36, 7.5, 0.84,
            "Turning manufacturing data into\nclearer operating decisions",
            size=22, color="D5E1E3", font="Aptos Display", margin=0)
    line(slide, 0.88, 4.66, 7.62, 4.66, "526A75", 1.1)
    textbox(slide, 0.9, 4.94, 7.2, 0.55,
            "A Snowflake + dbt + Streamlit analytics pipeline",
            size=14, color=WHITE, margin=0)
    label(slide, 0.9, 6.25, "Architecture", fill=TEAL, width=1.28)
    label(slide, 2.32, 6.25, "Business metrics", fill=CORAL, width=1.55)
    label(slide, 4.02, 6.25, "Data history", fill=BLUE, width=1.24)
    textbox(slide, 9.38, 6.9, 3.5, 0.25,
            "SYNTHETIC DATA  /  PROJECT REVIEW", size=8,
            color=INK2, bold=True, align=PP_ALIGN.CENTER, margin=0)


def slide_problem(prs):
    s = base(prs, "The challenge: operational data lives in separate workflows",
             "Manufacturing teams need one dependable view across production, machines, inventory and suppliers.",
             "01 / The problem", 2)
    domains = [
        ("PRODUCTS", "Stock, cost,\nreorder thresholds", GOLD),
        ("MACHINES", "Capacity, status,\nmaintenance dates", BLUE),
        ("ORDERS", "Planned, produced,\ndefective units", TEAL),
        ("SUPPLIERS", "Lead time, rating,\nquality", CORAL),
        ("DELIVERIES", "Promised vs actual,\nreceived quantity", INK2),
    ]
    for i, (name, body, color) in enumerate(domains):
        x = 0.67 + i * 2.52
        rect(s, x, 2.0, 2.18, 1.45, WHITE, line=LINE)
        rect(s, x, 2.0, 2.18, 0.16, color, radius=False)
        textbox(s, x + 0.14, 2.32, 1.9, 0.25, name, size=10,
                color=color, bold=True, margin=0)
        textbox(s, x + 0.14, 2.72, 1.9, 0.55, body, size=10,
                color=INK2, margin=0)
    textbox(s, 0.77, 4.05, 11.7, 0.3,
            "The project connects those records so managers can ask:", size=13,
            color=INK, bold=True, font="Aptos Display", margin=0)
    questions = [
        ("01", "Are we producing to plan and meeting quality targets?"),
        ("02", "Which machines lose time or need maintenance?"),
        ("03", "What should we reorder, and what inventory is overstocked?"),
        ("04", "Which suppliers are late or delivering defects?"),
    ]
    for i, (num, question) in enumerate(questions):
        x = 0.8 + (i % 2) * 6.0
        y = 4.62 + (i // 2) * 0.78
        label(s, x, y, num, fill=[TEAL, BLUE, GOLD, CORAL][i], width=0.54)
        textbox(s, x + 0.72, y - 0.02, 5.0, 0.36, question,
                size=11, color=INK2, bold=True, valign=MSO_ANCHOR.MIDDLE, margin=0)


def slide_solution(prs):
    s = base(prs, "The solution: a repeatable path from CSV to action",
             "A layered ELT design separates raw capture, business logic and analytics-ready outputs.",
             "02 / What we built", 3)
    steps = [
        ("GENERATE", "Two reproducible\nCSV batches", TEAL, MINT),
        ("LOAD", "Snowflake stage,\nRAW tables, audit", BLUE, SKY),
        ("TRANSFORM", "dbt cleaning,\nmetrics, tests", GOLD, "F5EBC8"),
        ("PUBLISH", "Dimension and\nfact marts", CORAL, PEACH),
        ("USE", "Streamlit operating\nscorecards", INK2, "DFE6E7"),
    ]
    for i, (name, body, accent, fill) in enumerate(steps):
        x = 0.64 + i * 2.55
        rect(s, x, 2.05, 2.1, 1.65, fill, line=LINE)
        rect(s, x, 2.05, 2.1, 0.43, accent, radius=False)
        textbox(s, x + 0.12, 2.16, 1.85, 0.2, name, size=9,
                color=WHITE, bold=True, align=PP_ALIGN.CENTER, margin=0)
        textbox(s, x + 0.15, 2.77, 1.8, 0.58, body, size=11,
                color=INK, bold=True, align=PP_ALIGN.CENTER, margin=0)
        if i < 4:
            arrow(s, x + 2.22, 2.72, color=TEAL, scale=0.16)
    stat(s, 0.82, 4.55, 2.7, "5", "source entities", accent=TEAL)
    stat(s, 3.68, 4.55, 2.7, "14", "dbt models", accent=BLUE)
    stat(s, 6.54, 4.55, 2.7, "2", "SCD2 snapshots", accent=CORAL)
    stat(s, 9.4, 4.55, 2.7, "4", "dashboard tabs", accent=INK2)
    textbox(s, 0.86, 5.93, 11.6, 0.38,
            "Built with synthetic, reproducible data. This is a capstone prototype, not a live production deployment.",
            size=10, color=CORAL, bold=True, align=PP_ALIGN.CENTER, margin=0)


def slide_architecture(prs):
    s = base(prs, "The architecture keeps responsibilities clear",
             "Snowflake handles ingestion and storage; dbt transforms and tests; Streamlit makes MARTS useful to operators.",
             "03 / Architecture", 4)
    boxes = [
        (0.72, "SOURCE", "Python data\ngenerator\n\nBatch 1 + Batch 2", TEAL, MINT),
        (3.15, "SNOWFLAKE RAW", "CSV stage\nCOPY INTO\nSP_LOAD_RAW\nAUDIT_LOG", BLUE, SKY),
        (5.58, "DBT", "STAGING views\nINTERMEDIATE views\nMARTS tables\nSnapshots + tests", GOLD, "F5EBC8"),
        (8.01, "CONSUMPTION", "Streamlit in\nSnowflake\n\nFour operating views", CORAL, PEACH),
        (10.44, "USERS", "Plant and\nprocurement\nanalysts", INK2, "DFE6E7"),
    ]
    for i, (x, head, body, accent, fill) in enumerate(boxes):
        rect(s, x, 2.0, 2.05, 2.5, fill, line=LINE)
        rect(s, x, 2.0, 2.05, 0.5, accent, radius=False)
        textbox(s, x + 0.1, 2.15, 1.85, 0.2, head, size=9,
                color=WHITE, bold=True, align=PP_ALIGN.CENTER, margin=0)
        textbox(s, x + 0.16, 2.82, 1.75, 1.35, body, size=11,
                color=INK, align=PP_ALIGN.CENTER, margin=0)
        if i < 4:
            arrow(s, x + 2.16, 2.95, color=TEAL, scale=0.16)
    rect(s, 1.1, 5.3, 11.1, 0.9, INK, radius=True)
    textbox(s, 1.38, 5.49, 10.55, 0.48,
            "Daily Snowflake task calls the RAW loader. The documented workflow runs dbt build after each load, then the app reads the refreshed MARTS.",
            size=11, color=WHITE, bold=True, align=PP_ALIGN.CENTER,
            valign=MSO_ANCHOR.MIDDLE, margin=0)


def slide_model(prs):
    s = base(prs, "Five entities support two connected operating workflows",
             "The marts use a compact constellation: production orders and deliveries share products, each with its own dimension.",
             "04 / Data model", 5)
    rect(s, 0.85, 2.0, 3.2, 1.18, SKY, line=BLUE)
    textbox(s, 1.08, 2.2, 2.75, 0.28, "dim_machines", size=15,
            color=INK, bold=True, align=PP_ALIGN.CENTER, margin=0)
    textbox(s, 1.07, 2.62, 2.75, 0.3, "utilization + maintenance", size=9,
            color=INK2, align=PP_ALIGN.CENTER, margin=0)
    rect(s, 5.02, 2.0, 3.2, 1.18, "F5EBC8", line=GOLD)
    textbox(s, 5.24, 2.2, 2.75, 0.28, "dim_products", size=15,
            color=INK, bold=True, align=PP_ALIGN.CENTER, margin=0)
    textbox(s, 5.24, 2.62, 2.75, 0.3, "inventory + production rollups", size=9,
            color=INK2, align=PP_ALIGN.CENTER, margin=0)
    rect(s, 9.15, 2.0, 3.2, 1.18, MINT, line=TEAL)
    textbox(s, 9.38, 2.2, 2.75, 0.28, "dim_suppliers", size=15,
            color=INK, bold=True, align=PP_ALIGN.CENTER, margin=0)
    textbox(s, 9.38, 2.62, 2.75, 0.3, "delivery performance", size=9,
            color=INK2, align=PP_ALIGN.CENTER, margin=0)
    rect(s, 1.0, 4.35, 5.25, 1.12, "DFE6E7", line=INK2)
    textbox(s, 1.28, 4.56, 4.7, 0.28, "fct_production_orders", size=15,
            color=INK, bold=True, align=PP_ALIGN.CENTER, margin=0)
    textbox(s, 1.27, 4.97, 4.7, 0.28, "one row per order  /  product_id + machine_id", size=9,
            color=INK2, align=PP_ALIGN.CENTER, margin=0)
    rect(s, 7.08, 4.35, 5.25, 1.12, PEACH, line=CORAL)
    textbox(s, 7.36, 4.56, 4.7, 0.28, "fct_supplier_deliveries", size=14,
            color=INK, bold=True, align=PP_ALIGN.CENTER, margin=0)
    textbox(s, 7.35, 4.97, 4.7, 0.28, "one row per delivery  /  product_id + supplier_id", size=9,
            color=INK2, align=PP_ALIGN.CENTER, margin=0)
    line(s, 2.45, 3.23, 2.8, 4.27, BLUE, 2)
    line(s, 6.58, 3.23, 3.85, 4.27, GOLD, 2)
    line(s, 6.58, 3.23, 9.55, 4.27, GOLD, 2)
    line(s, 10.7, 3.23, 10.25, 4.27, TEAL, 2)
    textbox(s, 0.92, 6.05, 11.4, 0.28,
            "Business keys connect events to context; dbt relationships tests validate these joins because Snowflake does not enforce them.",
            size=10, color=INK2, bold=True, align=PP_ALIGN.CENTER, margin=0)


def slide_metrics(prs):
    s = base(prs, "Transformations turn fields into decisions",
             "Each intermediate model has a defined grain and an operational interpretation.",
             "05 / Business metrics", 6)
    items = [
        ("PRODUCTION", "Efficiency = produced / planned\nYield = good / produced\nDefects = defective / produced", TEAL),
        ("MACHINES", "Run hours = scheduled - downtime\nUtilization = run / scheduled\nMaintenance due from last service + interval", BLUE),
        ("INVENTORY", "LOW / OK / OVERSTOCK classification\nUnits to refill to max when low\nStock value = units x unit cost", GOLD),
        ("SUPPLIERS", "On-time delivery share\nDefects / received quantity\nWeighted score and risk tier", CORAL),
    ]
    for i, (head, body, accent) in enumerate(items):
        x = 0.72 + (i % 2) * 6.05
        y = 1.85 + (i // 2) * 2.12
        rect(s, x, y, 5.75, 1.75, WHITE, line=LINE)
        rect(s, x, y, 0.08, 1.75, accent, radius=False)
        textbox(s, x + 0.22, y + 0.2, 5.25, 0.25, head, size=10,
                color=accent, bold=True, margin=0)
        textbox(s, x + 0.22, y + 0.65, 5.2, 0.88, body, size=12,
                color=INK, margin=0)
    rect(s, 0.82, 6.35, 11.65, 0.42, "F8E7DF", line=CORAL)
    textbox(s, 0.98, 6.43, 11.3, 0.24,
            "Supplier score weights, tier cutoffs and stock-health curve are project assumptions and should be approved by business owners.",
            size=9, color=INK, bold=True, align=PP_ALIGN.CENTER, margin=0)


def slide_history(prs):
    s = base(prs, "SCD Type 2 explains selected changes over time",
             "Current-state marts show the latest attributes; snapshots preserve old and new tracked versions.",
             "06 / Change history", 7)
    rect(s, 0.85, 2.05, 4.35, 1.05, SKY, line=BLUE)
    textbox(s, 1.05, 2.24, 3.95, 0.55,
            "OLDER VERSION\nvalid_to is set when tracked value changes",
            size=11, color=INK, bold=True, align=PP_ALIGN.CENTER,
            valign=MSO_ANCHOR.MIDDLE, margin=0)
    arrow(s, 5.35, 2.39, color=CORAL, scale=0.22)
    rect(s, 5.78, 2.05, 4.35, 1.05, MINT, line=TEAL)
    textbox(s, 5.98, 2.24, 3.95, 0.55,
            "CURRENT VERSION\nvalid_from begins at prior version's valid_to",
            size=11, color=INK, bold=True, align=PP_ALIGN.CENTER,
            valign=MSO_ANCHOR.MIDDLE, margin=0)
    stat(s, 1.1, 4.05, 3.0, "38", "product versions changed", accent=BLUE)
    stat(s, 5.15, 4.05, 3.0, "16", "supplier versions changed", accent=TEAL)
    stat(s, 9.2, 4.05, 3.0, "2", "tracked snapshot tables", accent=CORAL)
    textbox(s, 0.95, 5.55, 11.4, 0.7,
            "Products: unit_cost and category.  Suppliers: contracted lead time and rating.\nThese are expected Batch 2 counts, not results from a live Snowflake run.",
            size=11, color=INK2, bold=True, align=PP_ALIGN.CENTER,
            valign=MSO_ANCHOR.MIDDLE, margin=0)


def slide_evolution(prs):
    s = base(prs, "Batch 2 shows how current data and history differ",
             "Transaction facts accumulate; dimension staging keeps one latest record; snapshots add versions only for tracked changes.",
             "07 / Data evolution", 8)
    rows = [
        ["ENTITY", "BATCH 1", "BATCH 2", "RAW TOTAL", "STAGING / MARTS", "HISTORY"],
        ["Products", "200", "200 redelivered", "400", "200 current", "38 changed versions"],
        ["Machines", "100", "100 redelivered", "200", "100 current", "No snapshot"],
        ["Suppliers", "50", "50 redelivered", "100", "50 current", "16 changed versions"],
        ["Production orders", "3,000", "1,000 new", "4,000", "4,000 fact rows", "Event rows retained"],
        ["Supplier deliveries", "1,650", "550 new", "2,200", "2,200 fact rows", "Event rows retained"],
    ]
    add_table(s, 0.65, 1.92, [1.78, 1.48, 1.85, 1.5, 2.6, 2.65], rows,
              row_h=0.68, font_size=8.5, first_col_fill="EAF3F1")
    rect(s, 0.85, 6.35, 11.5, 0.4, INK, radius=True)
    textbox(s, 1.0, 6.43, 11.2, 0.22,
            "Dimension history is selective: batch 2 re-delivery alone does not mean every column gets SCD history.",
            size=9, color=WHITE, bold=True, align=PP_ALIGN.CENTER, margin=0)


def slide_dashboard(prs):
    s = base(prs, "A single dashboard gives each team a starting point",
             "Streamlit reads the five MARTS tables and provides filters across date, category, line, machine and supplier.",
             "08 / Dashboard", 9)
    # Dashboard frame
    rect(s, 0.72, 1.75, 11.95, 4.75, WHITE, line=LINE)
    rect(s, 0.72, 1.75, 1.8, 4.75, INK, radius=False)
    textbox(s, 0.9, 1.98, 1.45, 0.26, "FILTERS", size=9,
            color=LIME, bold=True, margin=0)
    for i, text in enumerate(["Date range", "Category", "Line", "Machine", "Supplier"]):
        rect(s, 0.9, 2.45 + i * 0.58, 1.42, 0.38, "294453", line="526A75")
        textbox(s, 1.0, 2.54 + i * 0.58, 1.22, 0.2, text, size=8,
                color=WHITE, margin=0)
    textbox(s, 2.82, 1.98, 8.9, 0.3, "Manufacturing360 | Operating Overview", size=16,
            color=INK, bold=True, font="Aptos Display", margin=0)
        metrics = [
                ("Efficiency", "--", TEAL),
                ("Yield", "--", BLUE),
                ("Downtime", "--", CORAL),
                ("Low stock", "--", GOLD),
        ]
    for i, (name, value, accent) in enumerate(metrics):
        x = 2.84 + i * 2.34
        rect(s, x, 2.52, 2.12, 0.88, PAPER, line=LINE)
        textbox(s, x + 0.12, 2.63, 1.87, 0.18, name.upper(), size=7.5,
                color=MUTED, bold=True, margin=0)
        textbox(s, x + 0.12, 2.91, 1.87, 0.3, value, size=19,
                color=accent, bold=True, font="Aptos Display", margin=0)
    # Chart surfaces, no fabricated chart values or performance claims.
    rect(s, 2.84, 3.65, 4.72, 2.3, "F8FAF8", line=LINE)
    textbox(s, 3.02, 3.82, 4.3, 0.2, "Production trend (illustrative layout)",
            size=9, color=INK2, bold=True, margin=0)
    for i, height in enumerate([0.72, 1.08, 0.88, 1.34, 1.2, 1.53, 1.26]):
        rect(s, 3.18 + i * 0.53, 5.65 - height, 0.27, height, [TEAL, BLUE][i % 2], radius=False)
    line(s, 3.05, 5.66, 7.35, 5.66, LINE, 0.7)
    rect(s, 7.82, 3.65, 4.2, 2.3, "F8FAF8", line=LINE)
    textbox(s, 8.0, 3.82, 3.8, 0.2, "Alerts and action list", size=9,
            color=INK2, bold=True, margin=0)
    alerts = [("Maintenance", "Due soon", GOLD), ("Inventory", "Reorder", CORAL),
              ("Supplier", "At risk", BLUE)]
    for i, (a, b, color) in enumerate(alerts):
        y = 4.28 + i * 0.48
        rect(s, 8.02, y, 3.78, 0.34, WHITE, line=LINE)
        textbox(s, 8.14, y + 0.06, 1.68, 0.2, a, size=8, color=INK, bold=True, margin=0)
        label(s, 10.25, y + 0.03, b, fill=color, width=1.2)
    textbox(s, 0.86, 6.63, 11.6, 0.25,
            "Dashboard figures above are layout placeholders, not measured project results. The real app shows a sample-data banner when not connected to Snowflake.",
            size=8.5, color=CORAL, bold=True, align=PP_ALIGN.CENTER, margin=0)


def slide_trust(prs):
    s = base(prs, "Trust comes from checks, auditability and controlled access",
             "The project pairs useful metrics with operational controls that help explain where the data came from.",
             "09 / Reliability", 10)
    controls = [
        ("dbt tests", "Keys, relationships, allowed values and business rules", TEAL),
        ("Audit trail", "Rows loaded / rejected, source file, status and load time", BLUE),
        ("Access roles", "Engineer builds; analyst reads curated MARTS and snapshots", GOLD),
        ("Recovery demos", "Time Travel reads prior state; clone supports isolated testing", CORAL),
    ]
    for i, (head, body, accent) in enumerate(controls):
        x = 0.74 + (i % 2) * 6.02
        y = 1.85 + (i // 2) * 1.72
        rect(s, x, y, 5.72, 1.35, WHITE, line=LINE)
        label(s, x + 0.18, y + 0.2, f"0{i+1}", fill=accent, width=0.55)
        textbox(s, x + 0.95, y + 0.17, 4.4, 0.28, head, size=13,
                color=INK, bold=True, font="Aptos Display", margin=0)
        textbox(s, x + 0.95, y + 0.56, 4.42, 0.5, body, size=10,
                color=INK2, margin=0)
    rect(s, 0.83, 5.75, 11.6, 0.8, "F8E7DF", line=CORAL)
    textbox(s, 1.03, 5.91, 11.2, 0.47,
            "The scheduled task loads RAW only. The documented process runs dbt separately and reviews test results before analysts consume refreshed marts.",
            size=10, color=INK, bold=True, align=PP_ALIGN.CENTER,
            valign=MSO_ANCHOR.MIDDLE, margin=0)


def slide_status(prs):
    s = base(prs, "What is complete, and what should happen next",
             "The project is prepared for a live demo, but the live-account step is still an explicit verification gate.",
             "10 / Close", 11)
    card(s, 0.76, 1.9, 5.7, 2.5, "Built and locally checked",
         "Synthetic batch generator and validation\nSnowflake SQL setup and ingestion scripts\n14 dbt models, two snapshots, 101 tests\nFour-tab Streamlit dashboard\nPipeline dry-run and documentation",
         accent=TEAL, body_size=10)
    card(s, 6.75, 1.9, 5.7, 2.5, "Next validation steps",
         "Run setup and load against a Snowflake account\nExecute dbt build and inspect test results\nVerify batch counts and SCD2 versions live\nDeploy Streamlit in Snowsight\nConfirm KPI assumptions with business owners",
         accent=CORAL, body_size=10)
    rect(s, 0.85, 5.05, 11.55, 1.02, INK, radius=True)
    textbox(s, 1.12, 5.28, 11.0, 0.56,
            "Manufacturing360 turns operational records into shared, traceable signals for production, maintenance, inventory and procurement.",
            size=16, color=WHITE, bold=True, font="Aptos Display",
            align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=0)
    textbox(s, 0.95, 6.47, 11.4, 0.28,
            "Counts and example changes are expected from synthetic batches; no live Snowflake results are claimed.",
            size=9, color=CORAL, bold=True, align=PP_ALIGN.CENTER, margin=0)


def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = "Manufacturing360 Project Showcase"
    prs.core_properties.subject = "Business-facing capstone presentation and architecture overview"
    prs.core_properties.author = "Manufacturing360 project review"

    cover(prs)
    slide_problem(prs)
    slide_solution(prs)
    slide_architecture(prs)
    slide_model(prs)
    slide_metrics(prs)
    slide_history(prs)
    slide_evolution(prs)
    slide_dashboard(prs)
    slide_trust(prs)
    slide_status(prs)

    prs.save(OUTPUT)
    print(f"Created {OUTPUT}")
    print(f"Slides: {len(prs.slides)}")
    print(f"Bytes: {OUTPUT.stat().st_size}")


if __name__ == "__main__":
    main()