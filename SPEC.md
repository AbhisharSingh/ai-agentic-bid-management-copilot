# AI Bid Management Copilot

## Powered by an Agentic AI Orchestrator (LangGraph)

### Software Design Specification (Internship MVP)

**Version:** 3.0

---

# 1. Project Overview

## Objective

The AI Bid Management Copilot is an enterprise-inspired application that assists bid managers throughout the bid lifecycle: analyzing incoming Request for Proposal (RFP) documents, assessing qualification, comparing requirements against company capabilities, identifying gaps and risks, estimating pricing, generating proposal drafts, and supporting Go/No-Go decisions.

Unlike a traditional chatbot, the application is powered internally by an **Agentic AI Orchestrator**, implemented as a **LangGraph `StateGraph`**, that plans, reasons, invokes tools, observes results, and decides the next action before generating a response.

The user interacts with a **Copilot**; the graph and its reasoning loop are an internal implementation detail never exposed directly to the user.

---

# 2. Business Problem

Preparing bids is time-consuming. A bid team typically spends hours or days:

* Reading long RFPs
* Extracting requirements
* Checking company capabilities
* Searching for previous similar projects
* Finding proposal templates
* Preparing compliance matrices
* Assessing risks
* Estimating pricing
* Drafting proposal sections
* Deciding whether the opportunity is worth pursuing

Most of this work is repetitive document search and comparison. The Copilot automates it while keeping a human in control of every consequential decision (Go/No-Go, pricing sign-off, proposal submission).

---

# 3. Project Goals

The system should:

* Analyze uploaded RFPs and extract **schema-validated** structured data (not free text).
* Search company knowledge with citations.
* Generate compliance matrices.
* Identify capability gaps.
* Retrieve similar historical projects.
* Assess technical, contractual, and commercial risk using a **reproducible rubric**.
* Recommend Go/No-Go decisions with a confidence score.
* Estimate pricing using an **explicit formula**, not free-form LLM guessing.
* Generate proposal drafts and executive summaries.
* Maintain workspace memory that survives across turns and app restarts.
* Support conversational follow-up.
* Require human approval before saving any report.
* Maintain audit logs of every planner decision and tool execution.
* Expose planner/tool traces via Langfuse for monitoring and debugging.

---

# 4. Technology Stack

| Layer | Choice | Notes |
|---|---|---|
| Frontend | Streamlit | Single local web UI, multi-page (see 33.4) |
| Backend | FastAPI | REST layer between Streamlit and the graph |
| Agent Framework | LangGraph (`langgraph>=0.2`) | `StateGraph`, `ToolNode`, `SqliteSaver` checkpointer |
| LLM (planner + generation) | Ollama, **`qwen2.5:14b-instruct`** (or `llama3.1:8b-instruct` if hardware-constrained) | Must be a model with native tool-calling support in Ollama's `/api/chat` — do not use a base/non-instruct model |
| Embedding Model | Ollama, **`nomic-embed-text`** | 768-dim, good general-purpose retrieval quality, cheap to run locally |
| Parser | Docling | Handles PDF/DOCX; use `HybridChunker` for chunking (Section 18) |
| Vector Database | ChromaDB, **`PersistentClient`** (embedded, file-backed) | No separate Chroma server needed — simplifies local deployment |
| Relational Database | SQLite (WAL mode) | See Section 29 for schema |
| Monitoring | Langfuse (self-hosted or cloud free tier) | Traces planner steps and tool calls |
| Report Generation | Markdown → PDF via `weasyprint` or `md-to-pdf` | Pick one and pin it; both work offline |
| Language / Runtime | Python 3.11+ | Pin in `requirements.txt` / `pyproject.toml` |

**Why this matters for the build agent:** "Ollama (Local)" alone is not buildable — different models have wildly different tool-calling reliability. Pinning `qwen2.5:14b-instruct` (or the smaller `llama3.1:8b-instruct` fallback) and `nomic-embed-text` removes that ambiguity.

**Hardware-constrained fallback (8GB unified-memory machines):** `llama3.1:8b-instruct` at default Q4 quantization is already ~4.7GB on disk, and on an 8GB unified-memory Mac that leaves very little headroom once macOS, the Ollama runtime, ChromaDB, Streamlit, and FastAPI are all resident at once — expect swapping. On 8GB machines, pin **`qwen2.5:3b-instruct`** or **`llama3.2:3b-instruct`** instead (both support Ollama tool-calling); treat `llama3.1:8b-instruct`/`qwen2.5:14b-instruct` as the ≥16GB-RAM configuration. See Section 33 for the resulting latency/quality tradeoff this implies.

---

# 5. Product Architecture

```
                     User
                      │
                Streamlit UI
                      │
                  FastAPI API
                      │
             LangGraph StateGraph  ◄── Section 13
                      │
          Agentic Planner (LLM, tool-bound)
                      │
          Plan → Act → Observe Loop
                      │
 ┌────────────┬────────────┬────────────┬────────────┐
 │            │            │            │
 ▼            ▼            ▼            ▼
RFP Tool  Knowledge   Compliance   Gap Analysis
             Search
 │            │            │            │
 ▼            ▼            ▼            ▼
Risk Tool  Pricing    Proposal      Memory
                      │
                 Validation (Pydantic)
                      │
             Final Recommendation
                      │
             Human Approval Gate
                      │
             Save Report
                      │
      SQLite + ChromaDB + File System
                      │
                 Langfuse Trace
```

The precise executable version of the middle block is in Section 13.

---

# 6. Why Single Agent

One intelligent planner, not a multi-agent swarm:

* Easier to implement and debug for internship scope.
* Lower memory/latency overhead — no inter-agent message passing.
* Every business capability is still a clean, independent **tool** — the multi-agent path later is just "give some tools their own sub-planner," so nothing here is a dead end.

---

# 7. Core Principle — Layering

The planner never directly touches the database, files, or vector store. It only calls **tools**.

```
Planner → Tool → Business Service → Repository → Database / File System
```

This keeps every layer independently testable: a build agent can unit-test a Repository without a live LLM, and mock a Tool without a live database.

---

# 8. Knowledge Sources

### A. LLM Knowledge
General knowledge questions ("What is an RFP?"). No retrieval required — the planner should recognize these and skip tool calls entirely (see Section 13.3, routing).

### B. Company Knowledge Base (permanent)
Company Profile, Certifications, Historical RFPs, Historical Winning Proposals, Proposal Templates, Technical/Delivery Methodologies, Case Studies, Standard Contract, Pricing Guidelines, Clarification Responses. Stored in ChromaDB + File System, embedded once at setup time.

### C. Workspace Knowledge (per bid, ephemeral to that bid)
Uploaded RFP, Clarification Documents, Generated Reports, Parsed JSON, Chunks, Embeddings, Conversation Memory. Every workspace is isolated by a `workspace_id` used as both the ChromaDB collection namespace and the LangGraph checkpoint `thread_id`.

---

# 9. Workspace Structure

```
workspace/
   ABC_Bank_Bid/
      uploads/
      parsed/
      chunks/
      embeddings/
      reports/
      memory/
      logs/
```

Re-uploading an RFP to the same workspace overwrites `uploads/` and triggers a full re-parse/re-chunk/re-embed of that document only — it does not touch other documents already embedded in the same workspace collection.

---

# 10. Storage

**SQLite** — workspace metadata, conversation summaries, report metadata, pricing estimates, audit logs, RFP metadata, opportunity scores. Schema in Section 29.

**ChromaDB** — embeddings of company documents, historical proposals/RFPs, templates, certifications, methodologies, and current workspace documents. One collection per workspace (`workspace_{id}`) plus one shared collection (`company_knowledge`).

**File Storage** — original documents, generated PDFs, generated Markdown reports.

---

# 11. Company Dataset

Fictional company: **TechNova Solutions Pvt. Ltd.**

**No real company documents are provided by the user.** The implementing agent is responsible for authoring the entire fictional dataset itself, as part of the build — this is a synthetic seed dataset the agent writes, not something requested from the user.

Categories and required count (5 documents per category, except where a category is inherently a single document):

| Category | Count | Notes |
|---|---|---|
| Company Profile | 1 | Singular by nature |
| ISO Certificates | 5 | e.g. ISO 9001, 27001, 20000-1, 22301, 45001 — realistic fictional cert numbers/dates |
| CMMI Certificate | 1 | Singular by nature |
| Case Studies | 5 | Varied industries/project types so retrieval has real variety to match against |
| Historical Winning Proposals | 5 | Full proposal documents, not summaries |
| Historical RFPs | 5 | Matched 1:1 to the winning proposals above where possible, so the golden-path test (Section 35) has realistic RFP→proposal pairs |
| Proposal Template | 1 | Singular by nature |
| Executive Summary Template | 1 | Singular by nature |
| Delivery Methodology | 1 | Singular by nature |
| Technical Capability Document | 1 | Singular by nature |
| Pricing Guideline | 1 | Must include concrete `role_daily_rate` figures and a `default_margin` so Tool 7 (Section 16) has real numbers to retrieve, not placeholders |
| Standard Contract | 1 | Used as the baseline for Tool 5's contractual risk comparison |
| Clarification Responses | 5 | Sample Q&A pairs from past bids |

All documents should be internally consistent (same company name, same certifications referenced across documents, same delivery methodology referenced in case studies) so retrieval and compliance-matching produce coherent results rather than contradictory fictional facts.

These should be embedded into the shared `company_knowledge` ChromaDB collection as a one-time seed script run at first app startup (`scripts/seed_company_knowledge.py`), not on every boot.

---

# 12. User Workflow

Create Workspace → Upload RFP → Parse Document → Generate Chunks → Generate Embeddings → Store → Ask Question → Planner Executes Tools → LLM Reasons → Generate Report → Preview → Approve → Save

---

# 13. LangGraph Orchestration — Full Executable Definition

This section gives the build agent everything needed to write `graph.py` without guessing.

## 13.1 State Schema

```python
from typing import TypedDict, Annotated, Optional, Literal
from langgraph.graph.message import add_messages

class BidCopilotState(TypedDict):
    workspace_id: str
    messages: Annotated[list, add_messages]       # full chat history

    # populated as tools run — None until that tool has executed
    rfp_data: Optional[dict]
    compliance_matrix: Optional[dict]
    gap_analysis: Optional[dict]
    risk_assessment: Optional[dict]
    opportunity_score: Optional[dict]
    pricing_estimate: Optional[dict]
    proposal_draft: Optional[dict]

    # control-flow fields
    pending_tool_calls: list
    iteration_count: int                          # loop guard, see 13.5
    report_ready_for_approval: Optional[dict]      # set when a tool wants to write a file
    approval_decision: Optional[Literal["approved", "rejected"]]
```

## 13.2 Node List

| Node | Responsibility |
|---|---|
| `environment_check` | Checks workspace/RFP/company-knowledge availability (Section 14); injects this as context for the planner |
| `agent_planner` | The LLM, bound to all 10 tools via Ollama tool-calling; decides the next action |
| `tool_executor` | A LangGraph `ToolNode` that runs whichever tool(s) `agent_planner` requested |
| `observe_result` | Merges tool output into state, increments `iteration_count` |
| `response_generator` | Produces the final natural-language answer once the planner signals it's done |
| `memory_updater` | Writes a rolling conversation/workspace summary to SQLite |
| `human_approval_gate` | Surfaces any generated report to the UI and pauses the graph until the user approves/rejects |
| `save_report` | Persists an approved report to `reports/` and SQLite report metadata |
| `audit_logger` | Appends an audit entry for the action just taken |

## 13.3 Graph Diagram

```mermaid
flowchart TD
    START([START]) --> ENV[environment_check]
    ENV --> AGENT[agent_planner]

    AGENT -->|tool call requested| TOOLS[tool_executor]
    TOOLS --> OBSERVE[observe_result]
    OBSERVE -->|iteration_count < max| AGENT
    OBSERVE -->|max iterations reached| RESPOND

    AGENT -->|no further tools needed| RESPOND[response_generator]
    RESPOND --> MEMORY[memory_updater]

    MEMORY -->|report was generated this turn| APPROVAL[human_approval_gate]
    MEMORY -->|no report generated| END1([END])

    APPROVAL -->|approved| SAVE[save_report]
    APPROVAL -->|rejected: user edits and resubmits| RESPOND

    SAVE --> AUDIT[audit_logger]
    AUDIT --> END2([END])
```

## 13.4 Tool Dispatch and the Pricing Gate

`tool_executor` is one LangGraph `ToolNode` bound to 10 tool functions. This diagram shows the *logical* routing the planner follows, including the one hard business rule the planner must respect: **pricing only runs after a GO recommendation.**

```mermaid
flowchart LR
    AGENT[agent_planner] -->|chooses one or more| T1[Tool 1: RFP Analysis]
    AGENT --> T2[Tool 2: Company Knowledge Search]
    AGENT --> T3[Tool 3: Compliance Matrix]
    AGENT --> T4[Tool 4: Gap Analysis]
    AGENT --> T5[Tool 5: Risk Assessment]
    AGENT --> T6[Tool 6: Opportunity Qualification]
    T6 -->|GO| T7[Tool 7: Pricing Estimation]
    T6 -->|NO-GO| BLOCKED[Pricing blocked — planner must not call Tool 7]
    AGENT --> T8[Tool 8: Proposal Generator]
    AGENT --> T9[Tool 9: Executive Summary]
    AGENT --> T10[Tool 10: Memory]
```

This gate is enforced twice, not just hoped for:
1. **Prompt-level:** the planner's system prompt states the rule explicitly.
2. **Code-level:** Tool 7's function body checks `state["opportunity_score"]["recommendation"] == "GO"` and raises a caught `ToolPreconditionError` if not, which `observe_result` turns into a message back to the planner rather than a crash.

**Structured outputs:** Tools 1, 3, 4, 5, 6, 7 must return data matching a Pydantic model (defined per-tool in `models/tool_outputs.py`), passed to Ollama as a JSON schema via tool-calling `parameters`. The tool function validates the LLM's JSON against the Pydantic model and retries the LLM call once with a "your last output failed schema X, fix it" message if it fails. This is what makes the compliance matrix, risk score, and pricing numbers reproducible instead of prose that happens to look structured.

## 13.5 Loop Guard and Retry Policy

* `iteration_count` increments once per `agent_planner → tool_executor → observe_result` cycle.
* `max_iterations = 8` (configurable). If hit, the graph forces a transition to `response_generator` with a note that analysis is partial — this satisfies Section 31's "Insufficient Evidence" failure path.
* Each individual tool call gets **one retry** on exception (Section 31), implemented as a `try/except` inside the tool wrapper, not as a separate graph node.

## 13.6 Persistence / Checkpointing

Use `langgraph.checkpoint.sqlite.SqliteSaver` with `thread_id = workspace_id`. This means:
* Closing and reopening a workspace resumes exactly where the conversation left off.
* `human_approval_gate` can genuinely pause execution (LangGraph `interrupt`) and wait for a real user click in the Streamlit UI, rather than needing to fake synchronous approval.

---

# 14. Environment Check

Before planning, `environment_check` verifies:

* Is a workspace active?
* Is an RFP uploaded?
* Are clarification documents available?
* Does company knowledge exist (i.e., was the seed script run)?
* Is there previous conversation context (checkpoint present)?

Results are injected into the planner's context as a short system note, not as a separate LLM call.

---

# 15. Planner Responsibilities

Implemented as a **ReAct-style loop** (reason → act → observe, repeat) inside `agent_planner`/`tool_executor`/`observe_result`. The planner decides:

* Which tool(s) to call and in what order
* Whether another tool call is required or it has enough evidence
* Whether to ask the user a clarifying question instead of calling a tool
* Whether pricing is unlocked (Section 13.4 gate)
* Whether a report is ready to generate

---

# 16. Tool Catalog

## Tool 1 — RFP Analysis
**Output schema (`RFPAnalysis`):** client, project, scope, deliverables, timeline, budget, submission_deadline, mandatory_certifications (list), evaluation_criteria (list), eligibility_requirements (list), contract_clauses (list). Structured-output enforced (13.4).

## Tool 2 — Company Knowledge Search
Searches historical proposals, case studies, company profile, methodologies, templates, certifications. Returns relevant chunks with citations in the form `{source_doc, page_or_section, text_excerpt}`.

## Tool 3 — Compliance Matrix
Compares RFP requirements vs. company capabilities (retrieved via Tool 2). Produces rows of `{requirement, status: met|partial|not_met, evidence, gap}`.

## Tool 4 — Gap Analysis
Classifies each `not_met`/`partial` compliance row as `missing_certification | missing_capability | missing_documentation | missing_experience`, with a recommended action per gap.

## Tool 5 — Risk Assessment
Score each of the four risk categories 1 (low) – 5 (high):

* **Technical Risk** — complexity vs. company's documented technical capability
* **Timeline Risk** — RFP deadline vs. estimated effort from Tool 1 + historical delivery data
* **Commercial Risk** — payment terms, penalty clauses, budget ambiguity
* **Contractual Risk** — non-standard clauses vs. the Standard Contract on file

`overall_risk_score = round(0.3*technical + 0.25*timeline + 0.25*commercial + 0.2*contractual, 1)`

Map to level: **1.0–2.0 Low, 2.1–3.5 Medium, 3.6–5.0 High.** Each category score must be accompanied by a one-paragraph reasoning citing evidence, and each High/Medium category must include a mitigation recommendation.

## Tool 6 — Opportunity Qualification
Combines Compliance Matrix coverage %, Risk score (inverted), historical win-rate for similar projects (from Tool 2), and delivery feasibility into an `opportunity_score` (0–100) and a `recommendation: GO | NO-GO`, plus a `confidence: 0–1`. Weight suggestion: 35% compliance coverage, 30% inverse risk, 20% historical fit, 15% delivery feasibility — document the exact weights used in the tool's docstring so they're auditable.

## Tool 7 — Pricing Estimation
Runs only if `recommendation == "GO"` (Section 13.4).

```
estimated_effort_days = complexity_factor × base_effort_days(project_type)
estimated_cost = Σ (role_days × role_daily_rate)      # rates from Pricing Guideline doc
suggested_margin = pricing_guideline.default_margin   # e.g. 18–25%, adjusted by risk level
recommended_bid_price = estimated_cost × (1 + suggested_margin)
```

`role_daily_rate` and `default_margin` are retrieved from the Pricing Guideline document via Tool 2, not invented by the LLM. If the guideline can't be found, the tool must return an explicit `data_missing` flag rather than fabricate a number.

## Tool 8 — Proposal Generator
Uses Proposal Template, Company Profile, Methodologies, Compliance Results, Case Studies to generate Executive Summary, Technical Proposal, Scope, Solution Approach, Assumptions — as Markdown, ready to hand to the PDF renderer.

## Tool 9 — Executive Summary
Management-friendly summary of all analysis to date.

## Tool 10 — Memory Tool
Reads/writes Conversation Summary, Project Facts, Planner Decisions, Active Documents, Workspace Context to/from SQLite.

---

# 17. Memory Architecture

* **Conversation Memory** — last N turns kept verbatim in `state["messages"]`; older turns collapsed into a rolling summary by `memory_updater` and stored in SQLite (`workspace_memory.summary`).
* **Workspace Memory** — structured bid facts (`rfp_data`, `compliance_matrix`, etc.) kept in `BidCopilotState` and mirrored to SQLite so they survive process restarts even before the checkpointer is consulted.
* **Knowledge Memory** — the permanent `company_knowledge` ChromaDB collection; never mutated by a workspace session.

---

# 18. Document Processing Pipeline

Upload → Docling Parsing → Structured JSON → Chunking → Embedding Generation → ChromaDB → Metadata in SQLite

**Chunking:** use Docling's `HybridChunker`, which is token- and structure-aware. Target chunk size **512 tokens**, overlap **64 tokens**. Store `{chunk_id, workspace_id, source_doc, section_heading, text, token_count}` alongside the vector.

**Embedding:** `nomic-embed-text` via Ollama, batch-embedded per document.

**Supported input formats:** PDF and DOCX for the MVP. Scanned/image-only PDFs are out of scope for the MVP (Docling's OCR fallback is a Future Enhancement, not required for the internship demo) — state this explicitly to whoever is grading, so it isn't discovered as a surprise limitation during a live demo.

---

# 19. Retrieval Strategy

Search Workspace → Search Company Knowledge → Merge Results → Remove Duplicates → Rank by Cosine Similarity → Return Top-K (K=6 default)

Re-ranking/hybrid BM25+vector search is a reasonable Future Enhancement, not required for MVP — plain top-K vector similarity is sufficient and keeps the build scope realistic.

---

# 20. Compliance Matrix Workflow

Upload RFP → Extract Requirements (Tool 1) → Search Company Knowledge (Tool 2) → Compare → Generate Matrix (Tool 3) → Generate Gap Report (Tool 4) → Return Results

---

# 21. Gap Analysis Workflow

Compliance Matrix → Find Missing Requirements → Classify (missing certificate / experience / document / capability) → Suggest Action

---

# 22. Risk Workflow

Extract Timeline, Penalty, Eligibility (from Tool 1) → Calculate the four category scores (Section 16, Tool 5 rubric) → Generate weighted score → Explain reasoning per category

---

# 23. Opportunity Qualification Workflow

Compliance → Risk → Historical Experience → Delivery Capability → Technical Fit → Weighted Opportunity Score → GO/NO-GO → Confidence Score

---

# 24. Pricing Workflow

Runs only if recommendation is GO → Project Complexity → Estimate Effort → Apply Pricing Guideline rates → Suggest Margin → Estimate Bid Price (Section 16, Tool 7 formula) → Commercial Review (human)

---

# 25. Proposal Workflow

Planner gathers RFP Summary, Company Profile, Methodology, Case Studies, Compliance Matrix, Pricing Summary → Generate Proposal Draft → Human Review → Save

---

# 26. Executive Summary Workflow

Collect all analysis → Summarize → Business-friendly report → Management approval

---

# 27. Human Approval

Generate → Preview → Approve → Save, **or** Reject → Edit → Approve. Implemented via LangGraph `interrupt` at `human_approval_gate` (Section 13.6) so the graph genuinely pauses rather than the UI faking a synchronous wait.

---

# 28. API Contracts

All endpoints are under FastAPI, prefix `/api/v1`.

| Method | Path | Purpose | Key Request Fields | Key Response Fields |
|---|---|---|---|---|
| POST | `/workspaces` | Create workspace | `name` | `workspace_id` |
| GET | `/workspaces` | List workspaces | — | `[{workspace_id, name, created_at, status}]` |
| GET | `/workspaces/{id}` | Open workspace | — | full workspace state summary |
| DELETE | `/workspaces/{id}` | Delete workspace | — | `{deleted: true}` |
| POST | `/workspaces/{id}/upload/rfp` | Upload RFP | multipart file | `{document_id, parse_status}` |
| POST | `/workspaces/{id}/upload/clarification` | Upload clarification doc | multipart file | `{document_id}` |
| POST | `/workspaces/{id}/chat` | Send a user message into the graph | `{message: str}` | `{reply: str, tool_calls_made: [...], pending_approval: bool}` |
| GET | `/workspaces/{id}/analysis/rfp` | Get last RFP analysis | — | `RFPAnalysis` object |
| GET | `/workspaces/{id}/analysis/compliance` | Get compliance matrix | — | matrix rows |
| GET | `/workspaces/{id}/analysis/risk` | Get risk assessment | — | risk object |
| GET | `/workspaces/{id}/analysis/opportunity` | Get opportunity score | — | score object |
| GET | `/workspaces/{id}/analysis/pricing` | Get pricing estimate | — | pricing object (404 if not GO yet) |
| POST | `/workspaces/{id}/reports/generate` | Ask planner to generate a report | `{report_type}` | `{report_id, preview_markdown}` |
| POST | `/workspaces/{id}/reports/{report_id}/approve` | Approve pending report | `{decision: approved|rejected, edits?: str}` | `{status}` |
| GET | `/workspaces/{id}/reports/{report_id}/download` | Download saved PDF | — | file stream |
| GET | `/workspaces/{id}/memory` | Read workspace memory | — | memory object |
| GET | `/workspaces/{id}/audit-log` | Read audit trail | — | `[{timestamp, actor, action, details}]` |

---

# 29. Data Models (SQLite — sketch for the build agent)

```python
# Pydantic + SQLAlchemy-style sketch, not exhaustive

class Workspace(Base):
    id: str            # PK, also ChromaDB collection suffix + LangGraph thread_id
    name: str
    created_at: datetime
    status: str         # active | archived

class RFPDocument(Base):
    id: str
    workspace_id: str   # FK
    filename: str
    parsed_json_path: str
    uploaded_at: datetime

class AnalysisRecord(Base):
    id: str
    workspace_id: str
    kind: str            # rfp_analysis | compliance | gap | risk | opportunity | pricing
    payload_json: str     # the Pydantic-validated tool output, serialized
    created_at: datetime

class Report(Base):
    id: str
    workspace_id: str
    report_type: str      # proposal | executive_summary
    markdown_path: str
    pdf_path: Optional[str]
    status: str           # draft | approved | rejected
    created_at: datetime
    approved_at: Optional[datetime]

class AuditLogEntry(Base):
    id: str
    workspace_id: str
    timestamp: datetime
    actor: str             # "user" | "planner" | "tool:<name>"
    action: str
    details_json: str

class ConversationSummary(Base):
    workspace_id: str    # PK
    rolling_summary: str
    updated_at: datetime
```

---

# 30. Monitoring

Langfuse traces: planner reasoning steps, tool executions, tool latency, token usage, retrieval quality (top-K scores), failures, and full session history — one trace per `/chat` call, nested spans per graph node.

---

# 31. Audit Logging

Recorded events: Workspace Created, Document Uploaded, Planner Decisions, Tool Executions, Reports Generated, Approvals, Downloads. Written by the `audit_logger` node (Section 13.2) and, for non-graph events (upload, download), directly by the FastAPI route handler.

---

# 32. Failure Handling

| Condition | Response |
|---|---|
| No Workspace | Ask user to create one |
| No RFP | Request upload |
| Retrieval Failure | Continue with available information, note the gap in the reply |
| Tool Failure | Retry once (Section 13.5), then surface a clear error to the planner |
| Parser Failure | Return a parsing error with the filename and reason |
| Insufficient Evidence | Explain the limitation and request additional documents |
| Loop guard tripped (`iteration_count` ≥ max) | Force `response_generator` with a "partial analysis" note (Section 13.5) |

---

# 33. Non-Functional Requirements & Assumptions

1. **Single-user, local-only MVP.** No authentication/authorization in this phase (matches Section 37's Future Enhancements) — this is a deliberate scope decision for an internship demo, not an oversight; state it plainly to evaluators.
2. **Concurrency:** SQLite in WAL mode is adequate for one Streamlit session hitting one FastAPI instance. This is not designed for concurrent multi-user writes — flag as a known limitation rather than something to silently work around.
3. **File limits:** RFP uploads capped at 25 MB, PDF/DOCX only (Section 18).
4. **Performance target:** a single `/chat` turn involving 2–3 tool calls should complete in well under 60 seconds on a machine capable of running a 14B model locally; set user expectations accordingly since local LLM latency is the dominant cost.
5. **Streamlit UI pages:** Workspace List → Workspace Chat (main copilot view) → Analysis Dashboard (compliance/risk/opportunity/pricing tabs) → Reports (preview/approve/download) → Audit Log viewer.
6. **Deployment:** everything runs locally via `docker-compose` (FastAPI + Streamlit containers) or plain `python` processes; Ollama runs as its own local service the app connects to over `localhost:11434`. No cloud dependency, which is itself a legitimate story to tell in an internship demo about data confidentiality.
7. **Minimum/recommended hardware:** Recommended is 16GB+ unified/system memory, comfortably running `llama3.1:8b-instruct` or `qwen2.5:14b-instruct`. Tested floor is 8GB unified memory (e.g. base 8GB Mac Air) — on that tier, use `qwen2.5:3b-instruct` or `llama3.2:3b-instruct` (Section 4) instead. Disclose to evaluators that the 8GB tier trades away some reasoning quality on complex multi-tool turns and will typically miss the <60s target above, landing closer to 1–3 minutes per turn — this is a real tradeoff, not a config detail to bury.

---

# 34. Demo Scenarios

1. Explain bid management concepts.
2. Search company knowledge.
3. Upload a new RFP.
4. Generate RFP summary.
5. Create compliance matrix.
6. Identify capability gaps.
7. Retrieve similar projects.
8. Assess risks.
9. Generate opportunity score.
10. Recommend GO/NO-GO.
11. Estimate pricing.
12. Draft proposal.
13. Generate executive summary.
14. Approve and save report.

---

# 35. Testing & Evaluation

* **Unit tests** for each Repository and Business Service (no LLM needed — pure data logic, e.g., the risk-scoring formula and pricing formula in Section 16 are pure functions and should be tested as such).
* **Schema tests** confirming every tool's output validates against its Pydantic model on a handful of fixture LLM responses (including deliberately malformed ones, to test the one-retry path).
* **Golden-path integration test:** run the five shipped Historical RFPs (Section 11) end-to-end through the graph and manually sanity-check the compliance matrix and opportunity score against what a human would expect — this doubles as your demo rehearsal.
* **Langfuse review:** after a test run, check trace latency and token usage per node to catch an accidentally chatty tool early.

---

# 36. Future Enhancements

* Multi-agent architecture
* SAP integration
* SharePoint integration
* Microsoft Teams integration
* Email workflow
* Authentication and role-based access control
* Dashboard analytics
* Win probability prediction (ML model, not LLM guess)
* Live ERP integration
* OCR fallback for scanned RFPs
* Hybrid (BM25 + vector) retrieval and re-ranking

---

# 37. Final Outcome

The AI Bid Management Copilot demonstrates how enterprise AI can automate bid qualification while keeping humans in control. It combines Agentic AI planning (a concretely-defined LangGraph `StateGraph`), Retrieval-Augmented Generation, schema-validated structured tools, workspace memory, document intelligence, explainable reasoning, and human approval into a lightweight local application suitable for an internship demonstration.

Rather than functioning as a chatbot, it behaves like a miniature enterprise bid management platform: it understands RFPs, reasons over company knowledge, performs structured business analysis, and produces explainable, reproducible recommendations.

---

# 38. Build Order for the Implementing Agent

1. **Scaffold** the repo: FastAPI app, Streamlit app, `requirements.txt`/`pyproject.toml` pinning Python 3.11, `langgraph`, `chromadb`, `docling`, `langfuse`, `fastapi`, `streamlit`.
2. **Data layer first:** implement the SQLite models (Section 29) and Repository classes with unit tests, before any LLM code exists.
3. **Author the synthetic company dataset:** write the full fictional TechNova document set per Section 11 (5 docs per category, 1 for inherently-singular categories) as plain Markdown/text files under a `data/company_knowledge/` folder. Do this before the ingestion pipeline step so there is real content to ingest.
4. **Ingestion pipeline:** Docling parsing → `HybridChunker` → `nomic-embed-text` embeddings → ChromaDB `PersistentClient`. Test this against the five shipped Historical RFPs.
5. **Seed script:** embed the TechNova company dataset into the shared `company_knowledge` collection.
6. **Graph skeleton:** implement `BidCopilotState` and the nodes in Section 13.2 with **stubbed tool logic** (return hardcoded fixture data) so the graph shape and conditional edges can be tested independently of prompt quality.
7. **Wire up real tool logic one at a time**, in this order, since each depends on the last: RFP Analysis → Company Knowledge Search → Compliance Matrix → Gap Analysis → Risk Assessment → Opportunity Qualification → Pricing Estimation → Proposal Generator → Executive Summary → Memory.
8. **Structured-output validation** (Section 13.4) added per tool as it's wired up, not retrofitted at the end.
9. **FastAPI routes** (Section 28) calling the graph via `SqliteSaver`-checkpointed `thread_id=workspace_id`.
10. **Streamlit pages** (Section 33.5) consuming the FastAPI routes.
11. **Langfuse instrumentation** and **audit logging** last, once the happy path works — they should wrap, not block, the core loop.
12. **Run the golden-path test** (Section 35) against all five shipped Historical RFPs before calling it done.

---

# 39. Open Gaps — Assessment for the Next Revision

This section is a critical read-through of the spec above, flagging what a build agent would still have to invent on its own. None of these block starting the build, but each one is a place where two implementers would currently make different, incompatible choices.

## 39.1 Graph / async plumbing

* **`interrupt`-to-approve round trip isn't wired to the API contract.** Section 13.6/27 says `human_approval_gate` uses LangGraph's `interrupt`, but Section 28's `POST /reports/{id}/approve` doesn't say it must resume the graph via a `Command(resume=...)` call against the checkpointed thread. Without that detail, an implementer may build a parallel "approval" path outside the graph entirely, which defeats the point of using `interrupt`.
* **Streamlit is synchronous; FastAPI + `interrupt` is not.** There's no description of how the UI discovers that a turn is paused pending approval versus still running a tool loop (polling? long-poll? the `pending_approval` flag in the `/chat` response is a hint but isn't specified as the mechanism).
* **Per-tool precondition checks are only defined for pricing.** Tool 7 explicitly checks for a prior GO. Tools 3–6 all implicitly depend on Tool 1 (and on each other) but have no equivalent `ToolPreconditionError` behavior specified — worth generalizing the pattern rather than special-casing pricing.

## 39.2 Data lifecycle

* **Re-analysis versioning is undefined.** `AnalysisRecord` stores rows by `kind`, but the `BidCopilotState` fields (`rfp_data`, `risk_assessment`, etc.) are single values. If the user asks to redo the risk assessment after uploading a clarification doc, does it overwrite the state field and insert a new `AnalysisRecord`, or version both? "Get last RFP analysis" (Section 28) implies history exists, but nothing writes or reads "history" vs. "current."
* **Re-upload invalidation isn't addressed.** Section 9 covers re-parsing an overwritten RFP, but not what happens to *already-generated* analysis (compliance matrix, risk, pricing) that was based on the old version — should it be flagged stale, or does the planner just not know it's now inconsistent with the new RFP?
* **`DELETE /workspaces/{id}` scope is unspecified.** Does it cascade to the ChromaDB collection, the SQLite rows, the checkpoint thread, and `workspace/<name>/` on disk? Right now it's just a route with no defined side effects.
* **Report edit/resubmit path doesn't specify storage.** Section 27's "Reject → Edit → Approve" loop — does editing create a new `Report` row, or mutate the draft in place? Matters for the audit trail's completeness.

## 39.3 Reproducibility

* **No temperature/decoding parameters specified.** Section 35's golden-path test asks for sanity-checking outputs against "what a human would expect," but reproducibility across runs (a stated goal in Section 3) depends on sampling settings for the structured-output tool calls that are never pinned down (e.g., low/zero temperature for Tools 1, 3–7).
* **Tool 6's `confidence` score has no formula.** Tool 5 and Tool 7 got explicit formulas; Tool 6's `opportunity_score` weighting is specified but the accompanying `confidence: 0–1` value is not — currently just LLM vibes, which undercuts the "reproducible rubric" goal.
* **Context-window budgeting isn't addressed.** Retrieval returns top-K=6 chunks (Section 19) plus prior tool outputs plus rolling conversation history, all fed to a 3B–14B model — there's no stated ceiling on total tokens per planner turn, which is a real risk for the 3B/8GB configuration silently truncating context.
* **"Last N turns kept verbatim" (Section 17) never defines N**, nor the trigger condition for when `memory_updater` folds a turn into the rolling summary.

## 39.4 Operational gaps

* **No configuration/secrets story.** Model names, Ollama host, ChromaDB path, SQLite path, Langfuse keys — nothing says these live in `.env` / `config.py`, so an implementer might hardcode them.
* **Idempotency of the seed script isn't addressed.** Running `seed_company_knowledge.py` twice — does it duplicate embeddings in `company_knowledge`, or is there an upsert/existence check?
* **File-upload validation is unspecified beyond size/type.** No mention of filename sanitization or path handling for `uploads/`, even for a local single-user tool — worth at least a one-line note so it isn't an unstated assumption.
* **API/integration tests aren't in the test plan.** Section 35 covers unit tests, schema tests, and the golden-path graph test, but nothing exercises the FastAPI layer itself (e.g., `TestClient` hitting `/chat`, `/reports/.../approve`).
* **`weasyprint`'s system dependencies aren't flagged.** It needs Pango/Cairo/GDK-PixBuf on the host; on a from-scratch machine this is a common first-run failure that's worth a one-line callout in the build order.

## 39.5 Scope questions worth a deliberate answer (not necessarily a fix)

* Multi-file RFPs (a main document plus annexes) — single-file upload is assumed throughout; is that an acceptable MVP limitation to state explicitly, like the scanned-PDF limitation already is?
* Non-English RFPs — `nomic-embed-text` and the chosen Ollama models are strongest in English; worth a one-line disclosure if the demo could plausibly involve another language.

None of the above requires re-architecting anything already defined — they're additions/clarifications a v3.1 pass could fold in, roughly in the order: reproducibility settings (cheap, high-value) → approval round-trip mechanics (needed for the human-in-the-loop story to actually work end-to-end) → data lifecycle rules (needed before the golden-path test can be trusted across repeated runs) → the operational/config items (cheap, low-risk to add any time).