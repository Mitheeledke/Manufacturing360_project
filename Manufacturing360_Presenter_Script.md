# Manufacturing360 Project Showcase: Presenter Script

Use this as a short, natural talk track alongside `Manufacturing360_Project_Showcase.pptx`. The deck is designed for about 5-7 minutes. The exact counts below are expected from the synthetic datasets; they are not live Snowflake query results.

## Opening

"Good morning. My project is called Manufacturing360. It brings together manufacturing and supplier data so teams can get a clearer view of production efficiency, machine downtime, inventory health and supplier performance. I built the pipeline with Snowflake, dbt and Streamlit, and used two synthetic data batches to demonstrate refreshes and historical change tracking."

## Slide 1: Manufacturing360

"This is an end-to-end analytics capstone. The goal was to take operational CSV data and turn it into consistent metrics and an interactive dashboard. I will walk through the business problem, the data flow, the transformations and what is ready to verify next."

Transition: "First, here are the business questions that shaped the design."

## Slide 2: The challenge

"The project covers five related entities: products, machines, production orders, suppliers and supplier deliveries. Each tells only part of the story. For example, an order tells us what was produced, while machine and product records give us context. The pipeline connects these records so the questions on screen can be answered from one analytical model."

Transition: "I addressed that by building a layered data pipeline."

## Slide 3: What we built

"The solution starts with reproducible synthetic CSV batches. Snowflake stores the raw inputs, dbt cleans and transforms them, and Streamlit presents the resulting marts. The project includes 14 dbt models, two history snapshots and four dashboard tabs. These are project artifacts and local checks; the live Snowflake deployment is still a verification step."

Transition: "Here is how those pieces connect."

## Slide 4: Architecture

"The Python generator creates the source data. Snowflake loads it into RAW and records file-level outcomes in an audit table. dbt builds staging views, intermediate business logic and final dimension and fact tables. The Streamlit app reads those curated marts. The daily task is designed to load RAW; dbt runs separately after ingestion in the documented workflow."

Transition: "The marts are organized around the manufacturing workflows."

## Slide 5: Data model

"There are two main event flows. Production orders connect products to machines. Supplier deliveries connect products to suppliers. The dimensions add context, such as inventory status, utilization and supplier performance. This lets users analyze each event at its natural grain while still grouping results by product, machine or supplier."

Transition: "The intermediate dbt models calculate the measures that support those decisions."

## Slide 6: Business metrics

"For production, the models compare produced units with planned units and calculate yield and defects. For machines, they estimate run time, downtime and utilization from order durations. For inventory, they classify stock and calculate a reorder quantity. For suppliers, they combine delivery timing and incoming quality into a performance score. The score weights and thresholds are project assumptions, so they should be confirmed with business owners before operational use."

Transition: "One important design choice is how selected changes are preserved."

## Slide 7: SCD Type 2 history

"The marts show the latest product and supplier values. The dbt snapshots preserve selected history: product cost and category, plus supplier contracted lead time and rating. When a tracked value changes, the old row is closed and a new current version is created. The example counts, 38 product changes and 16 supplier changes, are expected from batch 2 rather than verified live results."

Transition: "The two batches also show why raw history and current state are different."

## Slide 8: Data evolution

"Batch 2 re-delivers the product, machine and supplier master files, and adds new production orders and deliveries. RAW keeps every delivered row. Staging selects the latest master row by business key, so dimensions remain at 200 products, 100 machines and 50 suppliers. The facts grow to 4,000 orders and 2,200 deliveries. Snapshots add history only for the attributes configured for tracking."

Transition: "The dashboard puts those curated outputs in front of business users."

## Slide 9: Dashboard

"The dashboard has four areas: production efficiency, machines and maintenance, inventory and reorder planning, and supplier scorecards. Users can filter by date and operational dimensions. This slide is a layout illustration, not a screenshot or measured dashboard output. The app can use Snowflake data, and it also has a clearly labeled sample-data fallback for development."

Transition: "The pipeline also includes controls to make refreshes easier to trust."

## Slide 10: Reliability

"dbt tests check keys, relationships, accepted values and business rules such as defects not exceeding production. Snowflake's audit log records loading outcomes. Roles separate engineering from analyst access. The project also includes Time Travel and zero-copy clone examples for recovery and isolated testing. The loader task does not run dbt; the workflow treats those as separate steps."

Transition: "To finish, I will separate what is built from what remains to validate."

## Slide 11: Close and next steps

"The project includes the data generator, Snowflake setup and load scripts, dbt transformations and tests, snapshots, a Streamlit dashboard, and documentation. The next step is to run it against a Snowflake account, verify the expected row counts and snapshot versions, and deploy the dashboard in Snowsight. I would also confirm the KPI definitions with the teams who would use them. The main outcome is a traceable path from operational records to shared decision signals. Thank you."

## Short project description

"Manufacturing360 is a Snowflake, dbt and Streamlit analytics pipeline for manufacturing operations. It connects product, machine, production-order, supplier and delivery data, transforms them into tested metrics and marts, tracks selected product and supplier changes with SCD Type 2 snapshots, and presents the results in an interactive dashboard."

## If asked about validation

"The repository documents local dbt parsing and compilation, Streamlit AppTest coverage and a full pipeline dry-run. It also explicitly says the SQL has not yet been executed against a live Snowflake account, so the batch counts and snapshot changes in this presentation are expected values derived from the synthetic files."

## If asked about business assumptions

"The metric formulas are implemented in dbt and mirrored in the dashboard, but some policy choices, such as supplier score weights, tier thresholds and the stock-health curve, are project-defined. Those should be reviewed and approved before anyone uses them for operational decisions."