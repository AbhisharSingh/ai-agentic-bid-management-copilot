# Compliance Tool

## Input

RFP summary and retrieved company/workspace evidence chunks.

## Output

A compliance matrix with requirement, status, confidence, evidence, missing evidence, suggested action, and overall compliance score.

## Workflow

The service expands RFP requirement fields, compares them against retrieved evidence text, assigns deterministic statuses, and returns a structured matrix. The executor stores it in `BidCopilotState.business_analysis.compliance_matrix`.

## Failure Cases

The service raises `ComplianceError` when no RFP requirements are available.
