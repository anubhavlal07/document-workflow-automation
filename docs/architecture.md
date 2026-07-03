# Architecture

Anthrasync is a single Python/FastAPI application that runs **four** email-driven AI
automation workflows on one shared core. Each workflow is a small plugin (~30% of its
code); the other ~70% — ingestion, extraction, the LLM client, validation, persistence,
audit, review, lifecycle — is shared.

## Shared pipeline

Every workflow runs through the same orchestrator
([`core/pipeline.py`](../src/anthrasync/core/pipeline.py)); only the bracketed steps vary.

```mermaid
flowchart LR
  IN["ingest\n(email + attachments)"] --> EX["extract text\n(PDF/DOCX/body)"]
  EX --> AN["analyze\nGemini structured JSON"]
  AN --> VA["validate / clean"]
  VA --> DO["[domain step]\nper task"]
  DO --> PE["persist\n(record + audit)"]
  PE --> PP["[post-persist]\nper task side-effects"]
  PP --> RV["human review\n+ status lifecycle"]
```

- **domain step** — Task 1: none · Task 2: PO retrieval + match engine · Task 3: JD scoring · Task 4: classify + route + RAG
- **post-persist** — Task 1/2: none · Task 3: interview email + calendar · Task 4: acknowledgement email

Everything that touches the outside world is an interface with an **offline** and a **live**
implementation, selected by `APP_MODE` / `GEMINI_MODE`:

| Boundary | Offline (default) | Live |
|----------|-------------------|------|
| Email in | `FileSource` (sample JSON/EML) | `ImapSource` (Gmail) |
| Email out | `OutboxSender` (writes `.eml`/`.html`) | `SmtpSender` |
| Calendar | `IcsFileCalendar` (`.ics`) | `GoogleCalendar` |
| Storage | local `storage/` dir | Supabase Storage |
| LLM | replay cache (fixtures) + local embedder | Gemini API |

## Layers

```
src/anthrasync/
  core/            shared platform (ingestion, extraction, llm, validation,
                   persistence, audit, statemachine, notifications, scheduling, pipeline)
  workflows/       four plugins: invoice, po_match, ticket, resume
  api/             generic REST (list/detail/review/action/sweep/ingest/errors)
  web/dashboard/   HTMX review UI (shared, generic over any workflow)
  registry.py      workflow discovery + enable flags
  cli.py           db / run / ingest / seed / sweep / serve
```

## Per-workflow diagrams

Raw sources live in [`docs/workflows/`](workflows/). Rendered below:

### Task 1 — Invoice Automation
```mermaid
flowchart TD
  A["Email inbox (IMAP / file)"] -->|new email| B{"PDF attachment?"}
  B -- no --> Z["Ignore (logged)"]
  B -- yes --> C["Extract PDF text (PyMuPDF)"]
  C --> D["Gemini structured extraction"]
  D --> E["Clean & validate (Decimal, dates, dedupe)"]
  E --> F{"Duplicate / anomaly / low confidence?"}
  F -->|yes| R["needs_review = true"]
  E --> G["Store PDF + invoice (status = Draft)"]
  R --> G
  G --> H["Manual review: edit, departments, Send for Approval"]
  H --> J[["Approval sweep (scheduled)"]]
  J --> K["Email department approver(s)"]
  K --> L{"Approve / Reject"}
  L -->|approve| M["Fully Approved"]
  L -->|reject| N["Rejected"]
  M --> O["Audit trail"]
  N --> O
```

### Task 2 — PO Matching & Validation
```mermaid
flowchart TD
  C["Extract invoice PDF"] --> D["Gemini extraction (incl. PO number)"]
  D --> F["Retrieve Purchase Order from DB"]
  F --> G["Deterministic MATCH ENGINE (± tolerance)"]
  G --> H["Discrepancy summary (severity-tagged)"]
  H --> I{"Business rules"}
  I -->|none| J["Ready for Payment"]
  I -->|minor| K["Procurement Review"]
  I -->|major / no PO| L["Rejected"]
  J --> M["Store + audit"]
  K --> M
  L --> M
  M --> N["Procurement review: override / approve / reject"]
```

### Task 4 — Support Ticket Automation
```mermaid
flowchart TD
  A["Support email (body)"] --> D["Gemini triage"]
  D --> P["Priority escalation (AI + rules)"]
  P --> R["Configurable routing -> team"]
  R --> RAG["RAG (pgvector): top-k KB -> suggested reply"]
  RAG --> G["Create ticket (Open, TKT-#####)"]
  G --> ACK["Acknowledgement email"]
  ACK --> H["Agent review + lifecycle\nOpen->In Progress->Waiting->Resolved->Closed"]
  H --> O["Audit trail"]
```

### Task 3 — Resume Screening & Scheduling
```mermaid
flowchart TD
  C["Extract PDF/DOCX"] --> D["Gemini parse candidate"]
  D --> F["JD match (2nd pass): score 0-100"]
  F --> S["Semantic similarity (embeddings)"]
  S --> G{"Shortlisting rule"}
  G -->|>= 80| SH["Shortlisted -> interview invite + .ics"]
  G -->|60-79| MR["Manual Review"]
  G -->|< 60| RJ["Rejected"]
  SH --> AU["Audit trail"]
  MR --> AU
  RJ --> AU
```

## Reliability & scale

- **Guaranteed-valid JSON**: Gemini `response_schema` + Pydantic, with strip-fence /
  repair fallback ([`core/llm/gemini_client.py`](../src/anthrasync/core/llm/gemini_client.py)).
- **Idempotency**: dedupe on email `message_id` and per-domain hashes.
- **Dead-letter**: failures recorded in `processing_errors`; a batch never crashes.
- **Retries**: `tenacity` backoff on transient LLM/network errors only.
- **Observability**: `structlog` JSON logs with a per-run `correlation_id`.
- **Human-in-the-loop**: low confidence / anomalies / discrepancies route to review.
