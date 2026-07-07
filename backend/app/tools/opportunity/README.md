# Opportunity Score Tool

## Input

Compliance matrix, risk report, retrieved chunks, and optional RFP summary.

## Output

Technical fit, compliance, risk fit, historical experience, timeline feasibility, commercial viability, overall opportunity score, GO/NO-GO recommendation, confidence, and explanation.

## Workflow

The service applies documented weights across bid fit factors and returns a reproducible recommendation.

## Failure Cases

The service raises `OpportunityScoreError` when compliance or risk inputs are missing.
