"""Task 4 — Customer Support Ticket Automation workflow."""

from anthrasync.workflows.ticket.workflow import TicketWorkflow

WORKFLOW = TicketWorkflow()

__all__ = ["WORKFLOW", "TicketWorkflow"]
