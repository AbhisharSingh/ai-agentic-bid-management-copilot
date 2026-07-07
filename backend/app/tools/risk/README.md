# Risk Tool

## Input

RFP summary, compliance matrix, and optional gap analysis.

## Output

Risk categories for technical, commercial, legal, timeline, delivery, operational, financial, and customer dependency risks, plus overall score and recommendations.

## Workflow

The service applies deterministic scoring rules and weighted aggregation to produce a reproducible risk report.

## Failure Cases

The service raises `RiskAnalysisError` when RFP summary or compliance matrix inputs are missing.
