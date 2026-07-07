# Gap Analysis Tool

## Input

Compliance matrix rows.

## Output

Gap items for missing certifications, documents, capabilities, and experience with severity, impact, owner, and recommendation.

## Workflow

The service reads non-compliant compliance rows, classifies the type of gap, assigns severity and owner, and returns a structured gap analysis.

## Failure Cases

The service raises `GapAnalysisError` when compliance rows are missing.
