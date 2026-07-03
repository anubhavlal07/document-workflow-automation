"""Task 1 — Invoice Automation workflow."""

from anthrasync.workflows.invoice.workflow import InvoiceWorkflow

WORKFLOW = InvoiceWorkflow()

__all__ = ["WORKFLOW", "InvoiceWorkflow"]
