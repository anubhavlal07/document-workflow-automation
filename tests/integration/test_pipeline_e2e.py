"""End-to-end pipeline test against a live Postgres (offline LLM replay).

Runs the full ingest→extract→analyze→validate→domain→persist→side-effect pipeline
for all four workflows in a single event loop. Skipped automatically if the
database cannot be reached.

    uv run pytest tests/integration -q
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from anthrasync.core.ingestion.file_source import FileSource
from anthrasync.core.persistence.db import (
    drop_models,
    init_models,
    reset_engine,
    session_scope,
)
from anthrasync.core.pipeline import process_email
from anthrasync.registry import get_workflow
from anthrasync.seed import run_seed
from anthrasync.workflows.invoice.models import Invoice
from anthrasync.workflows.po_match.models import POInvoice
from anthrasync.workflows.resume.models import Candidate
from anthrasync.workflows.ticket.models import Ticket

pytestmark = [pytest.mark.integration, pytest.mark.db]
SAMPLES = Path("samples")


async def _run(task: str, stem: str):
    wf = get_workflow(task)
    email = next(e for e in FileSource(SAMPLES / task / "emails").fetch() if e.ref == stem)
    return await process_email(wf, email)


async def test_all_workflows_end_to_end():
    reset_engine()  # ensure the engine is created in this test's event loop
    try:
        await drop_models()
        await init_models()
        await run_seed()
    except Exception as exc:  # noqa: BLE001
        if os.environ.get("CI"):
            raise
        pytest.skip(f"database unavailable: {exc}")

    # --- Task 1: invoice -> Draft, and no-attachment ignored ---
    inv_res = await _run("invoice", "acme_001")
    assert inv_res.status == "processed"
    assert (await _run("invoice", "no_attachment")).status == "ignored_no_attachment"
    assert (await _run("invoice", "acme_001")).status == "skipped_duplicate"  # idempotent

    # --- Task 2: PO matching outcomes ---
    ok = await _run("po_match", "northwind_ok")
    bad = await _run("po_match", "northwind_bad")
    minor = await _run("po_match", "northwind_minor")

    # --- Task 4: ticket triage/route/escalate + RAG ---
    tkt = await _run("ticket", "billing_dup")

    # --- Task 3: resume shortlist -> interview scheduled ---
    cand = await _run("resume", "alice_strong")

    async with session_scope() as s:
        invoice = await s.get(Invoice, inv_res.record_id)
        assert invoice.application_status == "Draft"
        assert invoice.vendor == "Acme Supplies GmbH"

        assert (await s.get(POInvoice, ok.record_id)).validation_status == "Ready for Payment"
        assert (await s.get(POInvoice, bad.record_id)).validation_status == "Rejected"
        assert (await s.get(POInvoice, minor.record_id)).validation_status == "Procurement Review"

        ticket = await s.get(Ticket, tkt.record_id)
        assert ticket.category == "Billing"
        assert ticket.assigned_team == "Finance"
        assert ticket.priority == "Critical"  # escalated from "charged twice"
        assert ticket.suggested_reply
        assert ticket.ticket_ref.startswith("TKT-")

        candidate = await s.get(Candidate, cand.record_id)
        assert candidate.match_score >= 80
        assert candidate.application_status == "Interview Scheduled"
        assert candidate.interview_at is not None
