from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "Manufacturing360_Architecture_Lineage.pptx"

SW, SH = 13.333, 7.5
INK = "172D3A"
INK2 = "294453"
MUTED = "657781"
PAPER = "F4F6F2"
WHITE = "FFFFFF"
TEAL = "168C83"
MINT = "CDEBE3"
BLUE = "387DA1"
SKY = "D7EAF2"
LIME = "D8E96A"
GOLD = "E8B94F"
PEACH = "F2D2C2"
CORAL = "D76C4D"
LINE = "CCD6D5"
SOFT = "E7ECE8"
FONT = "Aptos"
DISPLAY = "Aptos Display"


def rgb(value):
    return RGBColor.from_string(value)


def set_bg(slide, color=PAPER):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = rgb(color)


def textbox(slide, x, y, w, h, value, size=14, color=INK, bold=False,
            font=FONT, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP,
            margin=0.04, italic=False):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = shape.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = Inches(margin)
    frame.margin_right = Inches(margin)
    frame.margin_top = Inches(margin)
    frame.margin_bottom = Inches(margin)
    frame.vertical_anchor = valign
    for index, line in enumerate(str(value).split("\n")):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = align
        paragraph.space_after = Pt(3)
        run = paragraph.add_run()
        run.text = line
        run.font.name = font
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = rgb(color)
    return shape


def rect(slide, x, y, w, h, fill, line=None, radius=True, transparency=0):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.fill.transparency = transparency
    shape.line.color.rgb = rgb(line or fill)
    shape.line.width = Pt(0.8)
    return shape


def line(slide, x1, y1, x2, y2, color=LINE, width=1.5):
    shape = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)
    )
    shape.line.color.rgb = rgb(color)
    shape.line.width = Pt(width)
    return shape


def arrow(slide, x, y, direction="right", color=TEAL, scale=0.18):
    kind = MSO_SHAPE.CHEVRON if direction == "right" else MSO_SHAPE.DOWN_ARROW
    w, h = (scale, scale * 1.35) if direction == "right" else (scale * 1.25, scale)
    shape = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(color)
    shape.line.color.rgb = rgb(color)
    return shape


def label(slide, x, y, value, fill=TEAL, width=None, color=WHITE):
    width = width or max(0.85, len(value) * 0.075 + 0.34)
    rect(slide, x, y, width, 0.28, fill, radius=True)
    textbox(slide, x + 0.05, y + 0.01, width - 0.1, 0.23, value.upper(),
            size=8, color=color, bold=True, align=PP_ALIGN.CENTER,
            valign=MSO_ANCHOR.MIDDLE, margin=0)


def base(prs, title, subtitle, section, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide)
    rect(slide, 0, 0, 0.12, SH, TEAL, radius=False)
    textbox(slide, 0.62, 0.28, 8.8, 0.22, section.upper(), size=8,
            color=TEAL, bold=True, margin=0)
    textbox(slide, 0.62, 0.57, 12.1, 0.48, title, size=25,
            color=INK, bold=True, font=DISPLAY, margin=0)
    textbox(slide, 0.64, 1.08, 12.0, 0.34, subtitle, size=10,
            color=MUTED, margin=0)
    line(slide, 0.62, 7.12, 12.72, 7.12, LINE, 0.7)
    textbox(slide, 0.64, 7.18, 8.8, 0.16, "MANUFACTURING360  /  ARCHITECTURE + DATA LINEAGE",
            size=7, color=MUTED, bold=True, margin=0)
    textbox(slide, 12.15, 7.16, 0.48, 0.2, f"{page:02d}", size=8,
            color=MUTED, bold=True, align=PP_ALIGN.RIGHT, margin=0)
    return slide


def card(slide, x, y, w, h, title, body, accent=TEAL, fill=WHITE,
         title_size=14, body_size=10):
    rect(slide, x, y, w, h, fill, line=LINE)
    rect(slide, x, y, 0.07, h, accent, radius=False)
    if h <= 1.0:
        textbox(slide, x + 0.2, y + 0.08, w - 0.36, 0.22, title,
                size=min(title_size, 10), color=INK, bold=True,
                font=DISPLAY, margin=0)
        textbox(slide, x + 0.2, y + 0.34, w - 0.36, h - 0.4, body,
                size=min(body_size, 8.5), color=INK2, margin=0)
    else:
        textbox(slide, x + 0.2, y + 0.16, w - 0.36, 0.34, title,
                size=title_size, color=INK, bold=True, font=DISPLAY, margin=0)
        textbox(slide, x + 0.2, y + 0.58, w - 0.36, h - 0.68, body,
                size=body_size, color=INK2, margin=0)


def stat(slide, x, y, w, value, caption, fill=WHITE, accent=TEAL):
    rect(slide, x, y, w, 0.95, fill, line=LINE)
    textbox(slide, x + 0.16, y + 0.1, w - 0.3, 0.42, value,
            size=24, color=accent, bold=True, font=DISPLAY, margin=0)
    textbox(slide, x + 0.17, y + 0.59, w - 0.3, 0.2, caption.upper(),
            size=8, color=MUTED, bold=True, margin=0)


def add_table(slide, x, y, widths, rows, row_h=0.43, header_fill=INK,
              font_size=9, first_col_fill=None):
    for r_index, row in enumerate(rows):
        x_pos = x
        for c_index, value in enumerate(row):
            fill = header_fill if r_index == 0 else (first_col_fill if c_index == 0 else WHITE)
            border = WHITE if r_index == 0 else LINE
            rect(slide, x_pos, y + r_index * row_h, widths[c_index], row_h,
                 fill, line=border, radius=False)
            color = WHITE if r_index == 0 else INK2
            textbox(slide, x_pos + 0.08, y + r_index * row_h + 0.04,
                    widths[c_index] - 0.14, row_h - 0.08, str(value),
                    size=font_size if r_index else font_size - 0.2,
                    color=color, bold=(r_index == 0 or c_index == 0),
                    valign=MSO_ANCHOR.MIDDLE, margin=0)
            x_pos += widths[c_index]


def add_cover(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, INK)
    rect(slide, 0, 0, 0.16, SH, TEAL, radius=False)
    rect(slide, 9.05, 0, 4.28, SH, INK2, radius=False)
    for i, color in enumerate([TEAL, BLUE, GOLD, CORAL, LIME]):
        rect(slide, 9.3 + i * 0.42, 1.05 + i * 0.52, 2.1, 0.13,
             color, radius=False)
    textbox(slide, 0.85, 0.75, 4.2, 0.3, "DATA PLATFORM DEEP DIVE", size=10,
            color=LIME, bold=True, margin=0)
    textbox(slide, 0.82, 1.6, 8.1, 1.55, "Manufacturing\n360", size=48,
            color=WHITE, bold=True, font=DISPLAY, margin=0)
    textbox(slide, 0.88, 3.55, 7.3, 0.82,
            "Architecture, dbt transformations,\nSCD Type 2 history and table evolution",
            size=21, color="D5E1E3", font=DISPLAY, margin=0)
    line(slide, 0.9, 4.75, 7.65, 4.75, "526A75", 1.2)
    textbox(slide, 0.9, 5.0, 7.15, 0.55,
            "Snowflake  +  dbt  +  Streamlit  +  reproducible synthetic batches",
            size=12, color=WHITE, margin=0)
    label(slide, 0.9, 6.32, "Architecture", fill=TEAL, width=1.25)
    label(slide, 2.28, 6.32, "Lineage", fill=BLUE, width=1.05)
    label(slide, 3.47, 6.32, "Business metrics", fill=CORAL, width=1.52)
    textbox(slide, 9.55, 5.6, 3.2, 0.95,
            "Expected counts are derived from the checked-in datasets and project docs.\n\nLive Snowflake execution is not verified.",
            size=10, color="D5E1E3", margin=0)
    textbox(slide, 0.9, 7.12, 6.4, 0.18, "PROJECT REVIEW  /  06 DEC 2026",
            size=8, color="AFC2C7", bold=True, margin=0)


def slide_summary(prs):
    s = base(prs, "One platform, five operational domains",
             "A synthetic-data capstone that turns plant and supplier records into governed decision tables.",
             "01 / Executive view", 2)
    values = [("14", "dbt models", TEAL), ("2", "SCD2 snapshots", BLUE),
              ("101", "dbt tests", CORAL), ("5", "source entities", INK2)]
    for i, (value, caption, color) in enumerate(values):
        stat(s, 0.65 + i * 3.12, 1.7, 2.88, value, caption, accent=color)
    card(s, 0.65, 2.95, 5.85, 2.9, "Business questions",
         "01  Are orders meeting plan, yield and quality targets?\n"
         "02  Where are downtime and maintenance risks concentrated?\n"
         "03  Which products need replenishment or have trapped stock value?\n"
         "04  Which suppliers are late, defective or at risk?",
         accent=TEAL, body_size=12)
    card(s, 6.77, 2.95, 5.9, 2.9, "What the platform delivers",
         "Typed and de-duplicated current-state views\n"
         "Reusable business metrics at explicit grains\n"
         "Dimension / fact marts for dashboard analysis\n"
         "Historical versions for selected product and supplier attributes\n"
         "Load audit trail, tests and Snowflake recovery demonstrations",
         accent=GOLD, body_size=12)
    textbox(s, 0.7, 6.28, 11.9, 0.42,
            "Data note: all values are synthetic. Counts shown later are expected from batches, not live Snowflake query results.",
            size=10, color=CORAL, bold=True, margin=0)


def slide_architecture(prs):
    s = base(prs, "End-to-end architecture",
             "Files land in Snowflake RAW; dbt owns analytical transformations; Streamlit reads only the MARTS contract.",
             "02 / System architecture", 3)
    xs = [0.55, 3.1, 5.65, 8.2, 10.75]
    w, y, h = 2.08, 1.85, 3.75
    blocks = [
        ("01  SOURCE", "Python generator\n\nBatch 1 baseline\nBatch 2 refresh\n\n5 CSV entities", TEAL, MINT),
        ("02  INGEST", "SnowSQL PUT\nInternal stage\nFF_CSV\n\nSP_LOAD_RAW\nCOPY INTO + audit", BLUE, SKY),
        ("03  TRANSFORM", "dbt STAGING\n5 views\n\ndbt INTERMEDIATE\n4 views\n\ndbt MARTS\n3 dims + 2 facts", GOLD, "F5EBC8"),
        ("04  HISTORY", "SNAPSHOTS schema\n\n2 check-strategy SCD2s\n\nTime Travel\nZero-copy clone", CORAL, PEACH),
        ("05  CONSUME", "APP schema\n\nStreamlit in Snowflake\n4 dashboard tabs\n\nOptional BI reader", INK2, "DFE6E7"),
    ]
    for i, (title, body, accent, fill) in enumerate(blocks):
        rect(s, xs[i], y, w, h, fill, line=LINE)
        rect(s, xs[i], y, w, 0.48, accent, radius=False)
        textbox(s, xs[i] + 0.13, y + 0.12, w - 0.2, 0.22, title,
                size=9, color=WHITE, bold=True, margin=0)
        textbox(s, xs[i] + 0.15, y + 0.72, w - 0.3, h - 0.85, body,
                size=11, color=INK, bold=False, margin=0)
        if i < 4:
            arrow(s, xs[i] + w + 0.18, y + 1.7, color=TEAL, scale=0.18)
    rect(s, 0.65, 5.95, 12.0, 0.72, INK, radius=True)
    textbox(s, 0.9, 6.12, 11.5, 0.32,
            "Important orchestration boundary: TSK_LOAD_RAW_DAILY calls SP_LOAD_RAW only. dbt build runs separately after the load.",
            size=11, color=WHITE, bold=True, align=PP_ALIGN.CENTER,
            valign=MSO_ANCHOR.MIDDLE, margin=0)


def slide_snowflake(prs):
    s = base(prs, "Snowflake: ingestion, governance and recovery",
             "The SQL scripts provision the operating boundary around raw data and analytical access.",
             "03 / Snowflake", 4)
    card(s, 0.65, 1.72, 3.85, 2.1, "Platform foundation",
         "MANUFACTURING360 database\nRAW / STAGING / INTERMEDIATE / MARTS\nSNAPSHOTS / APP\nWH_MANUFACTURING360: X-Small, auto-suspend 60s\nROLE_ENGINEER and ROLE_ANALYST",
         accent=TEAL, body_size=10)
    card(s, 4.74, 1.72, 3.85, 2.1, "Load control",
         "FF_CSV + internal stage\n5 RAW tables; all business columns VARCHAR\nCOPY INTO adds _source_file and _loaded_at\nSP_LOAD_RAW validates path, catches per-table errors, logs AUDIT_LOG\nCOPY load history avoids recent file replay",
         accent=BLUE, body_size=10)
    card(s, 8.82, 1.72, 3.85, 2.1, "Access and operations",
         "Analyst: SELECT on MARTS; read snapshot history\nApp shared through Streamlit USAGE\nTask schedule: daily 06:00 UTC, initially suspended\nMonitoring: task / query / audit / credit history\nTime Travel + zero-copy clone demos",
         accent=CORAL, body_size=10)
    textbox(s, 0.72, 4.25, 11.8, 0.32, "SCRIPT SEQUENCE", size=9,
            color=TEAL, bold=True, margin=0)
    script_rows = [
        ("01", "Roles, warehouse, database, schemas, grants"),
        ("02-05", "File format, stage, RAW tables, initial COPY, SP_LOAD_RAW + audit"),
        ("06-07", "Time Travel / clone; scheduled task and monitoring"),
        ("08-09", "SNAPSHOTS and APP schemas + grants"),
    ]
    for i, (num, desc) in enumerate(script_rows):
        yy = 4.68 + i * 0.46
        label(s, 0.78, yy + 0.03, num, fill=[TEAL, BLUE, CORAL, INK2][i], width=0.78)
        textbox(s, 1.78, yy, 10.6, 0.31, desc, size=11, color=INK2,
                valign=MSO_ANCHOR.MIDDLE, margin=0)


def slide_dbt_layers(prs):
    s = base(prs, "dbt project: model inventory and layer contract",
             "14 models, 2 snapshots, 5 declared RAW sources; views preserve modular logic and marts materialize tables.",
             "04 / dbt architecture", 5)
    col_x = [0.68, 3.35, 6.02, 8.69]
    col_w = 2.34
    layer_data = [
        ("STAGING / VIEW", "stg_products\nstg_machines\nstg_suppliers\nstg_production_orders\nstg_supplier_deliveries", TEAL, MINT),
        ("INTERMEDIATE / VIEW", "int_production_efficiency\nint_machine_utilization\nint_stock_status\nint_supplier_performance", BLUE, SKY),
        ("MARTS / TABLE", "dim_products\ndim_machines\ndim_suppliers\nfct_production_orders\nfct_supplier_deliveries", GOLD, "F5EBC8"),
        ("SNAPSHOTS / TABLE", "snap_products\ncheck: unit_cost, category\n\nsnap_suppliers\ncheck: lead time, rating", CORAL, PEACH),
    ]
    for i, (heading, body, accent, fill) in enumerate(layer_data):
        rect(s, col_x[i], 1.82, col_w, 3.62, fill, line=LINE)
        rect(s, col_x[i], 1.82, col_w, 0.46, accent, radius=False)
        textbox(s, col_x[i] + 0.12, 1.96, col_w - 0.2, 0.2, heading,
                size=8, color=WHITE, bold=True, margin=0)
        textbox(s, col_x[i] + 0.15, 2.55, col_w - 0.28, 2.65,
                body, size=10, color=INK, margin=0)
        if i < 3:
            arrow(s, col_x[i] + col_w + 0.13, 3.2, color=TEAL, scale=0.16)
    card(s, 0.7, 5.78, 5.85, 0.88, "Declared source boundary",
         "MANUFACTURING360.RAW: products, machines, suppliers, production_orders, supplier_deliveries",
         accent=INK2, body_size=9, title_size=11)
    card(s, 6.75, 5.78, 5.85, 0.88, "Project configuration",
         "STAGING + INTERMEDIATE = views  |  MARTS = tables  |  dbt_utils.safe_divide protects zero denominators",
         accent=TEAL, body_size=9, title_size=11)


def slide_lineage(prs):
    s = base(prs, "Complete dbt lineage by business entity",
             "The direct path is shown left-to-right; cross-entity aggregation is called out in the final column.",
             "05 / dbt lineage", 6)
    rows = [
        ["SOURCE -> STAGING", "INTERMEDIATE", "MART / SNAPSHOT", "CROSS-LINEAGE / PURPOSE"],
        ["RAW.PRODUCTS -> stg_products", "int_stock_status", "dim_products\nsnap_products", "int_production_efficiency aggregates into dim_products"],
        ["RAW.MACHINES -> stg_machines", "int_machine_utilization", "dim_machines", "int_production_efficiency contributes order hours by machine"],
        ["RAW.SUPPLIERS -> stg_suppliers", "int_supplier_performance", "dim_suppliers\nsnap_suppliers", "Performance aggregates all linked supplier deliveries"],
        ["RAW.PRODUCTION_ORDERS -> stg_production_orders", "int_production_efficiency", "fct_production_orders", "Also feeds int_machine_utilization and product aggregates"],
        ["RAW.SUPPLIER_DELIVERIES -> stg_supplier_deliveries", "int_supplier_performance", "fct_supplier_deliveries", "One branch aggregates supplier KPIs; one keeps delivery grain"],
    ]
    add_table(s, 0.62, 1.75, [3.15, 2.25, 2.25, 4.35], rows,
              row_h=0.79, font_size=8.5, first_col_fill="EAF3F1")
    rect(s, 0.72, 6.68, 11.82, 0.24, SOFT, radius=False)
    textbox(s, 0.85, 6.69, 11.4, 0.2,
            "Fact-to-dimension keys are relationship-tested; dbt refs create build order and lineage metadata.",
            size=9, color=INK2, bold=True, align=PP_ALIGN.CENTER, margin=0)


def slide_staging(prs):
    s = base(prs, "Staging: the typed, current-state contract",
             "Each stg_* view standardizes one source entity and keeps the most recently loaded row per business key.",
             "06 / Transformation design", 7)
    steps = [
        ("01", "Read source", "{{ source('raw', table) }}", TEAL),
        ("02", "Normalize", "UPPER/TRIM IDs\ncollapse whitespace\nstandardize labels", BLUE),
        ("03", "Type", "TRY_CAST numeric, dates, timestamps\nBad values become NULL", GOLD),
        ("04", "Pick winner", "ROW_NUMBER by key\n_loaded_at DESC\n_source_file DESC", CORAL),
    ]
    for i, (num, title, body, accent) in enumerate(steps):
        x = 0.72 + i * 3.08
        rect(s, x, 1.9, 2.65, 1.65, WHITE, line=LINE)
        label(s, x + 0.17, 2.08, num, fill=accent, width=0.55)
        textbox(s, x + 0.17, 2.48, 2.3, 0.28, title, size=14, color=INK,
                bold=True, font=DISPLAY, margin=0)
        textbox(s, x + 0.17, 2.88, 2.32, 0.56, body, size=9, color=INK2, margin=0)
        if i < 3:
            arrow(s, x + 2.77, 2.54, color=TEAL, scale=0.16)
    card(s, 0.72, 4.05, 5.75, 2.05, "Why business users benefit",
         "One stable row per product, machine and supplier after refresh\n\nFacts retain transaction grain and become numeric/date-typed\n\nIDs and categories join consistently across domains",
         accent=TEAL, body_size=11)
    card(s, 6.72, 4.05, 5.75, 2.05, "Interpretation boundary",
         "RAW is append-only by delivered file; STAGING is latest-state, not a full row history\n\nOnly selected attributes are historized in snapshots\n\nTRY_CAST failures surface as NULL and are expected to fail required-field tests",
         accent=CORAL, body_size=11)


def slide_production(prs):
    s = base(prs, "Production: order signals become efficiency and quality",
             "Order grain preserves the event; product and machine views aggregate it for operating decisions.",
             "07 / dbt transformations", 8)
    card(s, 0.7, 1.78, 3.85, 3.95, "int_production_efficiency",
         "Grain: one row per production order\n\nEfficiency = produced / planned x 100\n\nYield = (produced - defective) / produced x 100\n\nDefect rate = defective / produced x 100\n\nGood quantity = produced - defective\n\nDuration and downtime hours are derived",
         accent=TEAL, body_size=11)
    card(s, 4.75, 1.78, 3.85, 3.95, "dim_products enrichment",
         "Aggregates order count, planned, produced and defective units by product\n\nEfficiency and defect rates are recalculated from totals (volume-weighted)\n\nPairs inventory position with production quality\n\nUse: prioritize products with weak yield or recurring defects",
         accent=GOLD, body_size=11)
    card(s, 8.8, 1.78, 3.85, 3.95, "fct_production_orders",
         "Grain: one row per order\n\nCarries product_id and machine_id for joins\n\nAdds start_date for dashboard filtering\n\nUse: trend by date, line, machine, product and order status\n\nQuality rules constrain defects and time order",
         accent=BLUE, body_size=11)
    rect(s, 0.75, 6.05, 11.82, 0.6, INK, radius=True)
    textbox(s, 0.95, 6.18, 11.4, 0.28,
            "Business use: spot plan shortfalls, compare yield by asset, and target process improvement with order-level evidence.",
            size=11, color=WHITE, bold=True, align=PP_ALIGN.CENTER, margin=0)


def slide_machines(prs):
    s = base(prs, "Machines: downtime and maintenance in one view",
             "Order durations provide scheduled hours; capped downtime produces machine-level run hours and utilization.",
             "08 / dbt transformations", 9)
    formula_rows = [
        ["MODEL OUTPUT", "RULE IN SQL", "DECISION VALUE"],
        ["Available hours", "SUM(order duration_hours)", "Workload / exposure baseline"],
        ["Downtime hours", "SUM(LEAST(downtime, order duration))", "Stops downtime exceeding order window from inflating loss"],
        ["Run hours", "Available hours - downtime hours", "Approximate productive operating time"],
        ["Utilization %", "Run hours / available hours x 100", "Compare asset use; NULL when no scheduled work"],
        ["Maintenance due", "last_maintenance + interval", "Overdue flag; due soon within 14 days"],
    ]
    add_table(s, 0.7, 1.78, [2.4, 4.25, 5.2], formula_rows,
              row_h=0.66, font_size=9, first_col_fill="EAF3F1")
    card(s, 0.72, 6.0, 5.65, 0.72, "Business action",
         "Schedule service and compare utilization / downtime by machine and line.",
         accent=TEAL, title_size=11, body_size=9)
    card(s, 6.62, 6.0, 5.65, 0.72, "Caveat",
         "Maintenance status uses CURRENT_DATE(); 99/100 batch-1 machines were overdue on 2026-12-04 per README.",
         accent=CORAL, title_size=11, body_size=9)


def slide_stock_supplier(prs):
    s = base(prs, "Inventory and suppliers: prioritize cash and supply risk",
             "Two intermediate models turn raw balances and delivery events into actionable scores and flags.",
             "09 / dbt transformations", 10)
    card(s, 0.7, 1.8, 5.85, 4.55, "int_stock_status -> dim_products",
         "LOW_STOCK when stock <= reorder level\nOVERSTOCK when stock > maximum\nOtherwise OK\n\nUnits to reorder = maximum - current stock (LOW_STOCK only)\nStock value = quantity x unit cost\nHealth score: 0-100 heuristic\n\nBusiness use: replenish priority, excess inventory and reorder cost estimate",
         accent=GOLD, body_size=11)
    card(s, 6.78, 1.8, 5.85, 4.55, "int_supplier_performance -> dim_suppliers",
         "On-time = actual date <= promised date\nDelay average floors early/on-time at 0\nSupplier defects / received units\n\nScore = 50% on-time + 30% quality + 20% punctuality\nTier: PREFERRED >= 90; STANDARD >= 75; else AT_RISK\n\nBusiness use: compare reliability and quality; target supplier follow-up",
         accent=BLUE, body_size=11)
    textbox(s, 0.78, 6.57, 11.8, 0.28,
            "Score weights, stock-health curve and tier thresholds are project-defined assumptions, not business-approved standards in the brief.",
            size=9, color=CORAL, bold=True, margin=0)


def slide_marts(prs):
    s = base(prs, "MARTS: an analytics constellation, not just cleaned tables",
             "Two transaction facts share dim_products; each fact joins to its own operational dimension(s).",
             "10 / Analytics model", 11)
    rect(s, 4.9, 1.95, 3.55, 1.45, "F5EBC8", line=GOLD)
    textbox(s, 5.15, 2.13, 3.05, 0.28, "dim_products", size=17,
            color=INK, bold=True, font=DISPLAY, align=PP_ALIGN.CENTER, margin=0)
    textbox(s, 5.15, 2.55, 3.05, 0.48,
            "product attributes + inventory + aggregated production", size=9,
            color=INK2, align=PP_ALIGN.CENTER, margin=0)
    rect(s, 0.8, 4.2, 3.55, 1.45, SKY, line=BLUE)
    textbox(s, 1.05, 4.39, 3.05, 0.28, "dim_machines", size=16,
            color=INK, bold=True, font=DISPLAY, align=PP_ALIGN.CENTER, margin=0)
    textbox(s, 1.05, 4.82, 3.05, 0.48,
            "machine, utilization, downtime, maintenance", size=9,
            color=INK2, align=PP_ALIGN.CENTER, margin=0)
    rect(s, 4.9, 4.2, 3.55, 1.45, "DFE6E7", line=INK2)
    textbox(s, 5.15, 4.39, 3.05, 0.28, "fct_production_orders", size=15,
            color=INK, bold=True, font=DISPLAY, align=PP_ALIGN.CENTER, margin=0)
    textbox(s, 5.15, 4.82, 3.05, 0.48,
            "one row per order; product_id + machine_id", size=9,
            color=INK2, align=PP_ALIGN.CENTER, margin=0)
    rect(s, 8.95, 4.2, 3.55, 1.45, PEACH, line=CORAL)
    textbox(s, 9.2, 4.39, 3.05, 0.28, "fct_supplier_deliveries", size=14,
            color=INK, bold=True, font=DISPLAY, align=PP_ALIGN.CENTER, margin=0)
    textbox(s, 9.2, 4.82, 3.05, 0.48,
            "one row per delivery; product_id + supplier_id", size=9,
            color=INK2, align=PP_ALIGN.CENTER, margin=0)
    rect(s, 8.95, 1.95, 3.55, 1.45, MINT, line=TEAL)
    textbox(s, 9.2, 2.13, 3.05, 0.28, "dim_suppliers", size=16,
            color=INK, bold=True, font=DISPLAY, align=PP_ALIGN.CENTER, margin=0)
    textbox(s, 9.2, 2.55, 3.05, 0.48,
            "supplier attributes + delivery performance", size=9,
            color=INK2, align=PP_ALIGN.CENTER, margin=0)
    line(s, 4.35, 4.9, 4.82, 4.9, BLUE, 2)
    line(s, 6.67, 3.48, 6.67, 4.08, GOLD, 2)
    line(s, 8.55, 2.67, 8.88, 2.67, TEAL, 2)
    line(s, 8.55, 4.9, 8.88, 4.9, CORAL, 2)
    line(s, 8.45, 3.22, 9.18, 4.05, TEAL, 1.2)
    textbox(s, 0.85, 6.15, 11.75, 0.44,
            "Declared grain: product / machine / supplier dimensions; one production order / delivery per fact row. Snowflake does not enforce these keys; dbt tests do.",
            size=10, color=INK2, bold=True, align=PP_ALIGN.CENTER, margin=0)


def evolution_slide(prs, page, title, subtitle, raw, stage, intermediate, mart,
                    meaning, change, accent=TEAL, snapshot=None):
    s = base(prs, title, subtitle, "11 / Table evolution", page)
    labels = ["BATCH 1", "BATCH 2", "RAW AFTER 2", "STAGING", "MART"]
    vals = [raw[0], raw[1], raw[2], stage, mart]
    colors = [MINT, SKY, "DFE6E7", "F5EBC8", PEACH]
    for i, (head, value, fill) in enumerate(zip(labels, vals, colors)):
        x = 0.72 + i * 2.47
        rect(s, x, 1.9, 2.02, 1.13, fill, line=LINE)
        textbox(s, x + 0.12, 2.08, 1.78, 0.18, head, size=8,
                color=MUTED, bold=True, align=PP_ALIGN.CENTER, margin=0)
        textbox(s, x + 0.12, 2.38, 1.78, 0.38, value, size=22,
                color=accent, bold=True, font=DISPLAY, align=PP_ALIGN.CENTER, margin=0)
        if i < 4:
            arrow(s, x + 2.13, 2.35, color=accent, scale=0.14)
    card(s, 0.76, 3.55, 5.78, 1.72, "What changes at each step", meaning,
         accent=accent, body_size=11)
    card(s, 6.78, 3.55, 5.78, 1.72, "Batch 2 semantics", change,
         accent=CORAL, body_size=11)
    if intermediate:
        textbox(s, 0.82, 5.72, 11.7, 0.28,
                f"Intermediate path: {intermediate}", size=10, color=INK2,
                bold=True, margin=0)
    if snapshot:
        rect(s, 0.78, 6.14, 11.78, 0.52, INK, radius=True)
        textbox(s, 0.98, 6.24, 11.35, 0.28, snapshot, size=10,
                color=WHITE, bold=True, align=PP_ALIGN.CENTER, margin=0)


def slide_scd(prs):
    s = base(prs, "SCD Type 2: preserve selected attribute history",
             "dbt check snapshots compare the current staged row with tracked columns on each dbt snapshot/build run.",
             "12 / Change history", 17)
    # Product timeline
    textbox(s, 0.8, 1.77, 2.4, 0.26, "PRODUCT KEY P0001", size=10,
            color=TEAL, bold=True, margin=0)
    rect(s, 0.88, 2.2, 4.65, 1.06, SKY, line=BLUE)
    textbox(s, 1.1, 2.39, 4.2, 0.55,
            "VERSION 1  |  unit_cost = old\nvalid_from = T1  /  valid_to = T2",
            size=11, color=INK, bold=True, valign=MSO_ANCHOR.MIDDLE, margin=0)
    rect(s, 5.9, 2.2, 4.65, 1.06, MINT, line=TEAL)
    textbox(s, 6.12, 2.39, 4.2, 0.55,
            "VERSION 2  |  unit_cost = new\nvalid_from = T2  /  valid_to = NULL",
            size=11, color=INK, bold=True, valign=MSO_ANCHOR.MIDDLE, margin=0)
    arrow(s, 5.56, 2.55, color=CORAL, scale=0.21)
    textbox(s, 10.85, 2.38, 1.6, 0.56, "Current\nversion", size=10,
            color=TEAL, bold=True, align=PP_ALIGN.CENTER, margin=0)
    # tracked scope cards
    card(s, 0.8, 3.8, 5.72, 1.45, "snap_products",
         "unique_key: product_id\ntracked: unit_cost, category\nExpected after batch 2: 238 rows = 200 current + 38 historical",
         accent=BLUE, body_size=10)
    card(s, 6.78, 3.8, 5.72, 1.45, "snap_suppliers",
         "unique_key: supplier_id\ntracked: contracted_lead_time_days, rating\nExpected after batch 2: 66 rows = 50 current + 16 historical",
         accent=TEAL, body_size=10)
    rect(s, 0.82, 5.74, 11.68, 0.84, "F8E7DF", line=CORAL)
    textbox(s, 1.03, 5.91, 11.25, 0.49,
            "Scope limit: names, stock levels, machine attributes and other non-check columns do not create new versions. Snapshots are separate from current-state MARTS dimensions.",
            size=10, color=INK, bold=True, align=PP_ALIGN.CENTER,
            valign=MSO_ANCHOR.MIDDLE, margin=0)


def slide_tests(prs):
    s = base(prs, "Data quality: tests encode the model contract",
             "The reported 101-test suite combines schema-level generic checks with four custom business-rule queries.",
             "13 / Reliability", 18)
    stat(s, 0.75, 1.78, 2.55, "97", "generic tests", accent=TEAL)
    stat(s, 3.48, 1.78, 2.55, "4", "singular rules", accent=CORAL)
    stat(s, 6.21, 1.78, 2.55, "14", "models under test", accent=BLUE)
    stat(s, 8.94, 1.78, 3.55, "2", "SCD snapshots", accent=GOLD)
    card(s, 0.75, 3.12, 5.78, 2.6, "Structural checks",
         "unique + not_null on business keys\nrelationships from facts to dimensions\naccepted_values for statuses, tiers and stock flags\naccepted_range for utilization, scores and quantities",
         accent=TEAL, body_size=11)
    card(s, 6.78, 3.12, 5.78, 2.6, "Custom business rules",
         "Defective units <= produced units\nOrder start_time <= end_time\nDelivery received >= 0 and defects <= received\nReorder level <= maximum stock level",
         accent=CORAL, body_size=11)
    textbox(s, 0.84, 6.12, 11.6, 0.35,
            "Tests do not replace operational monitoring: review failed rows and audit status before treating refreshed marts as publishable.",
            size=10, color=INK2, bold=True, margin=0)


def slide_streamlit(prs):
    s = base(prs, "Streamlit: the business-facing delivery layer",
             "The app queries five MARTS tables, caches reads for 10 minutes and exposes four focused operating views.",
             "14 / Analytics experience", 19)
    tabs = [
        ("Production", "Planned vs produced\nEfficiency / yield / defects\nTrends by date, line and machine", TEAL),
        ("Machines", "Utilization and hours\nRun vs downtime\nOverdue / due-soon maintenance", BLUE),
        ("Inventory", "Low / overstock counts\nStock and reorder value\nUnits-to-reorder planner", GOLD),
        ("Suppliers", "On-time and delay\nDefect rate and score\nRank and risk tier", CORAL),
    ]
    for i, (name, body, accent) in enumerate(tabs):
        x = 0.72 + i * 3.08
        rect(s, x, 1.82, 2.82, 2.12, WHITE, line=LINE)
        rect(s, x, 1.82, 2.82, 0.44, accent, radius=False)
        textbox(s, x + 0.17, 1.95, 2.45, 0.2, name.upper(), size=9,
                color=WHITE, bold=True, margin=0)
        textbox(s, x + 0.18, 2.55, 2.45, 1.0, body, size=10,
                color=INK2, margin=0)
    card(s, 0.76, 4.35, 5.72, 1.62, "Global filters",
         "Date range, product category, production line, machine, supplier. Empty multi-select means all.",
         accent=TEAL, body_size=11)
    card(s, 6.76, 4.35, 5.72, 1.62, "Runtime behavior",
         "Snowpark active session in Snowsight; st.connection locally; deterministic synthetic fallback when forced or Snowflake is unavailable.",
         accent=INK2, body_size=11)
    textbox(s, 0.83, 6.35, 11.6, 0.35,
            "Supplier score is recomputed on filtered delivery rows; this keeps filtered comparisons consistent, but must be reconciled with product-approved KPI definitions.",
            size=9, color=CORAL, bold=True, margin=0)


def slide_operations(prs):
    s = base(prs, "Operating controls and observability",
             "The repository includes load audit, scheduled ingestion, verification scripts and Snowflake recovery examples.",
             "15 / Run and govern", 20)
    rows = [
        ["CONTROL", "IMPLEMENTED MECHANISM", "WHAT IT HELPS ANSWER"],
        ["Load integrity", "COPY INTO + SP_LOAD_RAW + AUDIT_LOG", "Which file/table loaded, counts, errors, skipped work?"],
        ["Scheduling", "TSK_LOAD_RAW_DAILY at 06:00 UTC", "Did the ingestion task run? (task itself only calls loader)"],
        ["Refresh verification", "run_pipeline_simulation.py checks row counts + SCD continuity", "Did expected batch and snapshot changes appear?"],
        ["Recovery / rehearsal", "Time Travel and zero-copy clone examples", "Can we inspect prior state or isolate a test change?"],
        ["Cost / query visibility", "Warehouse query history and metering history", "What ran and what credits were consumed?"],
    ]
    add_table(s, 0.72, 1.82, [2.12, 4.2, 5.55], rows,
              row_h=0.69, font_size=9, first_col_fill="EAF3F1")
    rect(s, 0.78, 6.0, 11.75, 0.63, INK, radius=True)
    textbox(s, 0.98, 6.15, 11.35, 0.28,
            "Operational sequence: PUT files -> SP_LOAD_RAW -> dbt build + tests -> inspect marts / snapshots -> dashboard refresh.",
            size=10, color=WHITE, bold=True, align=PP_ALIGN.CENTER, margin=0)


def slide_value(prs):
    s = base(prs, "How the transformations help manufacturing decisions",
             "The value is not the SQL itself; it is a consistent, testable signal at the grain where teams act.",
             "16 / Business outcomes", 21)
    items = [
        ("PLANNING", "Order efficiency and yield", "Identify production shortfalls and quality loss by product, machine or line.", TEAL),
        ("MAINTENANCE", "Utilization and downtime", "Compare productive hours with scheduled order time; prioritize service windows.", BLUE),
        ("WORKING CAPITAL", "Stock status and reorder quantity", "See shortages, excess stock value and estimated replenishment spend.", GOLD),
        ("PROCUREMENT", "Supplier reliability and defects", "Compare lateness and incoming quality; focus supplier reviews on measurable risk.", CORAL),
        ("GOVERNANCE", "Tests, audit and SCD2", "Trace current values to inputs, catch invalid data and explain selected attribute changes over time.", INK2),
    ]
    for i, (tag, title, body, accent) in enumerate(items):
        y = 1.68 + i * 0.91
        label(s, 0.78, y + 0.08, tag, fill=accent, width=1.45)
        textbox(s, 2.48, y + 0.02, 3.22, 0.31, title, size=13,
                color=INK, bold=True, font=DISPLAY, margin=0)
        textbox(s, 5.8, y + 0.01, 6.55, 0.53, body, size=10,
                color=INK2, margin=0)
        if i < 4:
            line(s, 0.8, y + 0.73, 12.4, y + 0.73, LINE, 0.7)
    rect(s, 0.82, 6.45, 11.6, 0.38, "F5EBC8", line=GOLD, radius=True)
    textbox(s, 1.02, 6.52, 11.2, 0.22,
            "KPI ownership remains a business decision: validate scoring weights, stock-health logic and maintenance thresholds before operational adoption.",
            size=9, color=INK, bold=True, align=PP_ALIGN.CENTER, margin=0)


def slide_status(prs):
    s = base(prs, "Verification status and next evidence to collect",
             "A candid handoff: the codebase is well documented, but local checks and a live Snowflake run are different claims.",
             "17 / Evidence and next steps", 22)
    card(s, 0.72, 1.82, 5.75, 2.25, "Documented local checks",
         "dbt parse / compile: 14 models, 2 snapshots, 101 tests, 5 sources\nStreamlit AppTest with sample / fallback data\nPython syntax checks and simulation --dry-run\nGenerated CSV validation and expected row counts",
         accent=TEAL, body_size=10)
    card(s, 6.74, 1.82, 5.75, 2.25, "Not verified live",
         "Snowflake SQL scripts not run against an account\nNo live dbt build or snapshot execution\nStreamlit not deployed in Snowsight\nTask schedule, credits and Time Travel examples are unobserved",
         accent=CORAL, body_size=10)
    textbox(s, 0.82, 4.45, 11.6, 0.3, "RECOMMENDED DEMONSTRATION CHECKLIST", size=9,
            color=TEAL, bold=True, margin=0)
    steps = [
        "1  Load batch 1; verify RAW counts and AUDIT_LOG.",
        "2  Run dbt build; review tests and initial snapshot rows.",
        "3  Load batch 2; verify transaction growth and current-state dimensions.",
        "4  Verify 38 / 16 closed versions, one current row per key, no validity gaps.",
        "5  Deploy the app; validate filters, marts access and source banner with live data.",
    ]
    for i, step in enumerate(steps):
        y = 4.88 + i * 0.34
        textbox(s, 0.9, y, 11.6, 0.25, step, size=10,
                color=INK2, margin=0)


def main():
    prs = Presentation()
    prs.slide_width = Inches(SW)
    prs.slide_height = Inches(SH)
    prs.core_properties.title = "Manufacturing360 Architecture and Data Lineage"
    prs.core_properties.subject = "Snowflake, dbt, SCD Type 2, Streamlit, business transformation"
    prs.core_properties.author = "Manufacturing360 project review"

    add_cover(prs)
    slide_summary(prs)
    slide_architecture(prs)
    slide_snowflake(prs)
    slide_dbt_layers(prs)
    slide_lineage(prs)
    slide_staging(prs)
    slide_production(prs)
    slide_machines(prs)
    slide_stock_supplier(prs)
    slide_marts(prs)

    evolution_slide(
        prs, 12, "Product table evolution", "Current-state product records are overwritten logically; selected attributes are versioned separately.",
        ("200 rows", "200 redelivered", "400 rows"), "200", "200",
        "RAW.PRODUCTS -> stg_products -> int_stock_status -> dim_products",
        "Staging keeps the latest product row per product_id. dim_products enriches inventory with production aggregates.",
        "38 products change tracked unit_cost and/or category in batch 2. Other product edits are not guaranteed to create history.",
        TEAL, "snap_products: 238 total versions = 200 current + 38 closed historical rows (expected).",
    )
    evolution_slide(
        prs, 13, "Machine table evolution", "The machine master is re-delivered; latest state replaces prior state in staging and marts.",
        ("100 rows", "100 redelivered", "200 rows"), "100", "100",
        "RAW.MACHINES -> stg_machines -> int_machine_utilization -> dim_machines",
        "One current row per machine; order durations and downtime are aggregated into utilization and maintenance attributes.",
        "No machine snapshot exists. Batch 2 machine attribute changes are therefore not retained as SCD2 history.",
        BLUE, "No machine SCD snapshot: RAW has 200 delivered rows; STAGING and dim_machines remain at 100 current keys.",
    )
    evolution_slide(
        prs, 14, "Supplier table evolution", "Supplier attributes and delivery outcomes combine in the current supplier scorecard.",
        ("50 rows", "50 redelivered", "100 rows"), "50", "50",
        "RAW.SUPPLIERS -> stg_suppliers -> int_supplier_performance -> dim_suppliers",
        "Supplier delivery fact is aggregated by supplier_id; supplier dimension holds score, rank and tier.",
        "16 suppliers change tracked contracted_lead_time_days and/or rating. Name/country/material category are not check columns.",
        CORAL, "snap_suppliers: 66 total versions = 50 current + 16 closed historical rows (expected).",
    )
    evolution_slide(
        prs, 15, "Production order table evolution", "Production orders are append-only transactions with new keys in the second batch.",
        ("3,000 rows", "1,000 new", "4,000 rows"), "4,000", "4,000",
        "RAW.PRODUCTION_ORDERS -> stg_production_orders -> int_production_efficiency -> fct_production_orders",
        "All order IDs are distinct across batches; typed facts keep one row per order and derived efficiency, yield and quality.",
        "No order snapshot: the fact history is retained by transaction rows, not dimension-version tracking.",
        GOLD, "Also feeds int_machine_utilization and product-level order/quantity aggregates in dim_products.",
    )
    evolution_slide(
        prs, 16, "Supplier delivery table evolution", "Delivery events grow cumulatively and feed both event-level analysis and supplier rollups.",
        ("1,650 rows", "550 new", "2,200 rows"), "2,200", "2,200",
        "RAW.SUPPLIER_DELIVERIES -> stg_supplier_deliveries -> fct_supplier_deliveries",
        "Fact keeps each delivery, signed delay, fulfillment %, defect rate and on-time / late / early flags.",
        "The same delivery rows aggregate into int_supplier_performance and dim_suppliers; supplier changes are historical only for tracked fields.",
        BLUE, "Expected batch-2 MARTS: 2,200 delivery facts; 50 supplier dimension rows.",
    )

    slide_scd(prs)
    slide_tests(prs)
    slide_streamlit(prs)
    slide_operations(prs)
    slide_value(prs)
    slide_status(prs)

    prs.save(OUTPUT)
    print(f"Created {OUTPUT}")
    print(f"Slides: {len(prs.slides)}")
    print(f"Bytes: {OUTPUT.stat().st_size}")


if __name__ == "__main__":
    main()