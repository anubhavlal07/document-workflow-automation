# ADR-001: Python/FastAPI + Supabase (Postgres) + Gemini as the "or equivalent"

## Status
Accepted.

## Context
The assessment suggests n8n + (Airtable | Notion | NocoDB) + an LLM, but explicitly
states: *"You are free to choose your implementation approach"* and asks for the
exported workflow as **"JSON or equivalent."** We must decide the implementation stack.

## Decision
Implement the workflows as a **pure Python 3.12 / FastAPI** application, backed by
**Supabase / PostgreSQL (+ pgvector + Storage)**, using **Google Gemini** for all LLM work.

The "exported workflow" deliverable is satisfied by:
1. Mermaid flowcharts per workflow ([`docs/workflows/`](../workflows/)), and
2. the orchestrator code itself ([`core/pipeline.py`](../../src/anthrasync/core/pipeline.py))
   as the executable workflow definition.

## Rationale
- **Code quality & maintainability** are explicit evaluation criteria; a typed,
  tested Python codebase demonstrates them far better than a visual graph.
- **Business logic** (the PO match engine, priority escalation, shortlisting) is
  deterministic, unit-testable Python — the LLM extracts, code decides.
- **Supabase is a superset** of the suggested datastores: managed Postgres gives a
  real, inspectable SQL schema ([`db/schema.sql`](../../db/schema.sql)), `pgvector`
  enables RAG (Task 4) and semantic matching (Task 3), and Storage holds originals.
- **Gemini** offers native structured output (`response_schema`) for guaranteed-valid
  JSON, plus multimodal PDF reading and embeddings.

## Consequences
- We build our own triggers/scheduling (APScheduler, a poller) and review UI (HTMX)
  rather than getting them from n8n. This is a modest, well-contained cost.
- To keep the door open, all storage/record access sits behind interfaces
  (`ObjectStore`, `Repository`); a NocoDB/Airtable adapter could be added without
  touching workflow code — but **none is shipped**: Postgres is the sole datastore.
- The whole system runs **offline** (replayed LLM, file email, `.ics`/outbox side
  effects) so it is demonstrable and testable without any credentials.
