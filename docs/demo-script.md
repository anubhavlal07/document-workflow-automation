# Demo script (5–10 minutes)

Everything runs **offline** — no credentials needed (`APP_MODE=offline`,
`GEMINI_MODE=replay`). Have two things open: a terminal and a browser on
`http://127.0.0.1:8000/dashboard`.

## 0. Setup (once, before recording)
```bash
just setup && just db-up
just db-init && just seed
just serve         # leave running in a second terminal
```
`outbox/` (sent emails + .ics) and `storage/` (stored originals) are created as the
demo runs — open them to show side effects.

## 1. Intro (~45s)
- One Python/FastAPI app, four workflows on a shared pipeline
  (ingest → extract → Gemini → validate → domain step → persist → review).
- Postgres + pgvector datastore; Gemini for extraction; runs offline via replay.
- Show `docs/architecture.md` diagram briefly.

## 2. Task 1 — Invoice (~1.5 min)
```bash
just demo-invoice
```
- Point out: `acme_001` → processed (Draft), `globex_002` → **needs review** (gross≠net+VAT
  anomaly detected), `no_attachment` → **ignored**.
- Dashboard → Invoice Automation → open Globex: show extracted fields, line items,
  the **anomaly** banner, and the audit trail.
- Open Acme: set departments = Finance, `send_for_approval` = true → Save.
- `just sweep-invoice` → open `outbox/` to show the approval email.
- Back in the dashboard, click **approve** → status flips to **Fully Approved**; show
  the growing audit trail.

## 3. Task 2 — PO Matching (~2 min) — the flagship
```bash
just demo-po
```
- Three outcomes: `northwind_ok` → **Ready for Payment**, `northwind_minor` →
  **Procurement Review**, `northwind_bad` → **Rejected**.
- Dashboard → PO Matching → open the rejected one: walk through the
  **discrepancy summary** (quantity mismatch = major, unit-price = minor,
  net mismatch, invoice total exceeds PO). Emphasise: **the LLM extracts, deterministic
  code compares** (± tolerance), unit-tested.
- Open the "minor" one: single small quantity shortfall → routed to review, not rejected.
- Show a procurement **override** on the rejected invoice → Ready for Payment (audited).

## 4. Task 4 — Support Tickets (~2 min)
```bash
just demo-ticket
```
- `billing_dup` → Billing/**Critical** (escalated by the "charged twice" rule)/Finance;
  `account_locked` → Critical/Technical Support; `feature_request` → **Low**/Product Team
  (note the "not urgent" negation is handled); `bug_sync` → High.
- Dashboard → open the sync bug: show category/priority/sentiment/tags, the **assigned
  team**, and the **RAG suggested reply** grounded in the "Troubleshooting sync errors"
  KB article (pgvector retrieval).
- `outbox/` → show the customer **acknowledgement** email (ticket id + ETA).
- Move the ticket through the lifecycle: start → resolve → close.

## 5. Task 3 — Resume Screening (~2 min)
```bash
just demo-resume
```
- `alice_strong` (PDF) → score 92 → **Shortlisted → Interview Scheduled**;
  `bob_partial` (**DOCX**) → 66 → Manual Review; `carol_weak` → 28 → Rejected.
- `outbox/` → show the **interview invitation** email and the attached **`.ics`**.
- Dashboard → open Alice: match score, matching/missing skills, AI summary, semantic
  similarity score, and status = Interview Scheduled.

## 6. Error handling & quality (~1 min)
- Show `processing_errors` handling / `/errors` endpoint (dead-letter).
- `just test` → unit + integration suite green.
- Mention: idempotency (re-running skips duplicates), retries, structured logs,
  guaranteed-valid JSON via Gemini `response_schema` + repair fallback.

## Talking points to close
- Shared core → each task is ~30% new code; adding a 5th workflow is a small plugin.
- Offline replay = reproducible demos + CI without spending on the LLM.
- One command to go live: set `APP_MODE=live`, `GEMINI_MODE=live`, and the provider keys.
