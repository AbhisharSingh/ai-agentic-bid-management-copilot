# RFP Analysis Tool

## Input

Parsed document text and optional structured JSON from the ingestion pipeline.

## Output

An `RFPAnalysis` object containing client, industry, project name, goals, scope, deliverables, timeline, eligibility, evaluation criteria, certifications, commercial terms, support requirements, assumptions, dependencies, and confidence.

## Workflow

The tool adapter normalizes state/tool input, the service extracts structured fields with deterministic parsing rules, and the executor stores the result in `BidCopilotState.business_analysis.rfp_summary`.

## Failure Cases

The service raises `RFPAnalysisError` when parsed RFP text is missing.
