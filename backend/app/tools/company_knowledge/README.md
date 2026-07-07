# Company Knowledge Tool

## Input

A search query, workspace id, optional metadata categories, and result limit.

## Output

Retrieved chunks, source document names, similarity scores, and citations.

## Workflow

The service searches Chroma through the vector repository abstraction, applies metadata filters, normalizes distances into similarity scores, and returns ranked citations. It does not access Chroma directly.

## Failure Cases

The service raises `CompanyKnowledgeError` for missing queries or repository retrieval failures.
