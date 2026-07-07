# Case Study: Retail Data Platform for NorthStar Retail Group

## Client

NorthStar Retail Group is a fictional omnichannel retailer with 180 stores, an e-commerce marketplace, loyalty programs, and regional distribution centers.

## Business Problem

The client had fragmented sales, inventory, customer, promotion, and supplier data across point-of-sale systems, e-commerce platforms, spreadsheets, and legacy reporting databases. Business teams could not obtain consistent daily views of inventory, margin, customer retention, or promotion effectiveness.

## Solution

TechNova built a cloud-based retail data platform with curated data domains for sales, inventory, customer, product, promotion, and supply chain analytics. The platform included data quality rules, dimensional models, self-service dashboards, and controlled access for business users.

The program used an incremental rollout approach, starting with daily sales and store inventory, followed by customer segmentation, campaign performance, and supplier scorecards.

## Architecture

- Cloud data lake for raw and staged data
- Lakehouse processing using Spark and Delta-style curated layers
- Batch and streaming ingestion from POS, e-commerce, loyalty, and ERP systems
- Data quality checks for product codes, store hierarchy, tax treatment, and duplicate transactions
- Semantic layer for BI users
- Role-based access for finance, merchandising, store operations, and marketing

## Timeline

The engagement ran for 8 months:

- 5 weeks for source discovery and target architecture
- 12 weeks for ingestion and curated data models
- 8 weeks for dashboards and business validation
- 7 weeks for rollout, training, and support transition

## Team Size

24 people, including data architects, data engineers, cloud engineers, BI developers, QA engineers, business analysts, and a delivery lead.

## Technologies Used

AWS, S3, Glue, Spark, Redshift, Kafka, Airflow, dbt-style transformations, Power BI, Python, Terraform, and GitLab CI.

## Business Benefits

- Reduced daily sales reporting cycle from 18 hours to 90 minutes
- Improved inventory visibility across stores and distribution centers
- Enabled promotion effectiveness analysis by region and category
- Standardized customer segmentation for loyalty campaigns
- Reduced spreadsheet dependency for merchandising decisions
