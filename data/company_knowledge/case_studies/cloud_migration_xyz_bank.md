# Case Study: Cloud Migration for XYZ Bank

## Client

XYZ Bank is a fictional mid-sized private bank with 320 branches and a growing digital banking portfolio across mobile, internet banking, payments, and lending.

## Business Problem

The bank operated key customer-facing workloads on aging virtual infrastructure in two leased data centers. Release cycles were slow, disaster recovery tests were inconsistent, and infrastructure capacity planning delayed new digital product launches. The bank wanted to move eligible workloads to a secure cloud landing zone while retaining tight controls for regulated data.

## Solution

TechNova designed and executed a phased migration to Microsoft Azure. The program covered application dependency discovery, landing zone setup, network segmentation, IAM integration, migration factory planning, test migration waves, performance validation, and production cutover.

Workloads were grouped into rehost, replatform, and refactor categories. Payment switch components and core banking integrations stayed on-premises, while digital channels, reporting services, customer notification services, and selected API workloads moved to Azure.

## Architecture

- Azure landing zone with hub-and-spoke network architecture
- ExpressRoute connectivity to the bank data center
- Azure Kubernetes Service for containerized digital services
- Azure SQL Managed Instance for selected application databases
- Azure Monitor, Log Analytics, and SIEM forwarding
- Key Vault for secrets and certificate management
- Backup and disaster recovery automation

## Timeline

The engagement ran for 9 months:

- 6 weeks for discovery and migration planning
- 8 weeks for landing zone and controls implementation
- 14 weeks for migration waves
- 6 weeks for performance testing, DR validation, and production stabilization

## Team Size

28 people, including cloud architects, migration engineers, security specialists, database engineers, application SMEs, QA engineers, and a delivery manager.

## Technologies Used

Azure, Azure Kubernetes Service, Azure SQL Managed Instance, Terraform, Azure DevOps, GitHub, Prometheus, Grafana, Key Vault, ExpressRoute, Python automation scripts, and ServiceNow integration.

## Business Benefits

- Reduced infrastructure provisioning time from 4 weeks to 2 days
- Improved release frequency from monthly to biweekly for digital services
- Achieved audited DR recovery test within agreed recovery time objectives
- Reduced data center dependency for 38 workloads
- Improved observability across application and infrastructure layers
- Established a repeatable migration factory for future cloud adoption
