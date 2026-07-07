# Case Study: AI Fraud Detection for ABC Insurance

## Client

ABC Insurance is a fictional general insurance provider offering motor, health, and commercial insurance products across India.

## Business Problem

The insurer experienced rising claims leakage in motor and health claims. Manual review teams could not prioritize suspicious claims quickly, and rule-based detection produced too many false positives. The client needed a explainable fraud detection platform that could assist investigators without automatically rejecting claims.

## Solution

TechNova delivered an AI-assisted fraud detection platform that scored claims based on structured claim attributes, historical claim patterns, provider behavior, repair invoice signals, document metadata, and network relationships. The solution included an investigator workbench with reason codes and case prioritization.

The system was designed as a human-in-the-loop decision support platform. Claims handlers received fraud risk indicators, evidence summaries, and recommended next-best actions, while final decisions stayed with authorized client staff.

## Architecture

- Data ingestion from claims core, policy admin, hospital network, garage network, and payment systems
- Feature store for claim, customer, provider, and behavioral signals
- Gradient boosting and anomaly detection models
- Rule overlay for regulatory and business constraints
- Explainability layer with top contributing factors
- Investigator dashboard with case queue and audit trail
- Batch scoring for historical claims and near-real-time scoring for new claims

## Timeline

The project ran for 7 months:

- 4 weeks for discovery and data assessment
- 8 weeks for data pipelines and feature engineering
- 10 weeks for model development and validation
- 6 weeks for dashboard, workflow integration, and pilot rollout

## Team Size

22 people, including data scientists, data engineers, backend engineers, frontend engineers, QA analysts, domain analysts, and a project manager.

## Technologies Used

Python, scikit-learn, XGBoost, Spark, Kafka, PostgreSQL, FastAPI, React, MLflow, Airflow, Docker, Kubernetes, and Grafana.

## Business Benefits

- Improved investigator prioritization for high-risk claims
- Reduced false positives compared with the legacy rules-only system
- Identified suspicious provider clusters for deeper review
- Created auditable reason codes for every model-assisted recommendation
- Enabled continuous model monitoring and periodic retraining
