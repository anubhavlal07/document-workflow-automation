"""Command-line entry point.

    anthrasync db init                 # create schema (pgvector + tables + RPC)
    anthrasync run invoice --input samples/invoice/emails/acme_001.json
    anthrasync ingest ticket           # poll source (offline: samples/ticket/emails)
    anthrasync seed                     # load POs / JD / KB reference data
    anthrasync serve                    # run the FastAPI app + dashboard
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import typer

from anthrasync.config import settings
from anthrasync.core.ingestion.file_source import FileSource
from anthrasync.core.logging import get_logger

app = typer.Typer(add_completion=False, help="Anthrasync AI automation platform")
db_app = typer.Typer(help="Database management")
app.add_typer(db_app, name="db")

log = get_logger(__name__)


@db_app.command("init")
def db_init() -> None:
    """Create the pgvector extension, all tables, and the match_kb RPC."""
    from anthrasync.core.persistence.db import init_models

    asyncio.run(init_models())
    typer.echo("Schema created.")


@db_app.command("reset")
def db_reset() -> None:
    """Drop and recreate all tables (destroys data)."""
    from anthrasync.core.persistence.db import drop_models, init_models

    async def _reset() -> None:
        await drop_models()
        await init_models()

    asyncio.run(_reset())
    typer.echo("Schema reset.")


@app.command()
def run(
    task: str = typer.Argument(..., help="invoice | po_match | ticket | resume"),
    input: Path = typer.Option(..., "--input", "-i", help="email .json/.eml file or directory"),
) -> None:
    """Process one or more sample emails through a workflow (offline-friendly)."""
    from anthrasync.core.pipeline import process_email
    from anthrasync.registry import get_workflow

    workflow = get_workflow(task)

    async def _run() -> None:
        for email in FileSource(input).fetch():
            result = await process_email(workflow, email)
            typer.echo(
                f"[{result.status}] {email.subject!r} -> "
                f"id={result.record_id} review={result.needs_review}"
                + (f" error={result.error}" if result.error else "")
            )

    asyncio.run(_run())


@app.command()
def ingest(
    task: str = typer.Argument(..., help="invoice | po_match | ticket | resume"),
) -> None:
    """Poll the configured email source once and process new messages."""
    from anthrasync.core.ingestion.factory import get_email_source
    from anthrasync.core.pipeline import process_email
    from anthrasync.registry import get_workflow

    workflow = get_workflow(task)
    offline_path = Path(settings.samples_dir) / task / "emails"
    source = get_email_source(offline_path)

    async def _run() -> None:
        count = 0
        for email in source.fetch():
            result = await process_email(workflow, email)
            count += 1
            typer.echo(f"[{result.status}] {email.subject!r} -> id={result.record_id}")
        typer.echo(f"Processed {count} message(s).")

    asyncio.run(_run())


@app.command()
def sweep(
    task: str = typer.Argument(..., help="workflow whose scheduled job to run, e.g. invoice"),
) -> None:
    """Run a workflow's scheduled job (e.g. the invoice approval sweep)."""
    from anthrasync.core.persistence.db import session_scope
    from anthrasync.registry import get_workflow

    workflow = get_workflow(task)

    async def _run() -> None:
        async with session_scope() as session:
            count = await workflow.run_scheduled(session)
        typer.echo(f"{task}: acted on {count} item(s).")

    asyncio.run(_run())


@app.command()
def seed() -> None:
    """Load reference data (purchase orders, job description, knowledge base)."""
    from anthrasync.seed import run_seed

    asyncio.run(run_seed())
    typer.echo("Seed data loaded.")


@app.command()
def serve(host: str = "127.0.0.1", port: int = 8000, reload: bool = False) -> None:
    """Run the FastAPI app (API + review dashboard)."""
    import uvicorn

    uvicorn.run("anthrasync.main:app", host=host, port=port, reload=reload)


if __name__ == "__main__":
    app()
