set shell := ["bash", "-cu"]

# List available recipes
default:
    @just --list

# Install dependencies (app + dev)
setup:
    uv sync --extra dev

# Start Postgres (pgvector) in Docker
db-up:
    docker compose up -d db

# Create the schema (extension + tables + match_kb RPC)
db-init:
    uv run anthrasync db init

# Load reference data: purchase orders, job description, knowledge base
seed:
    uv run anthrasync seed

# Full clean slate: drop + recreate schema, then reseed
reset:
    uv run anthrasync db reset
    uv run anthrasync seed

# --- Offline demos (no credentials required) ---------------------------
demo-invoice:
    uv run anthrasync run invoice --input samples/invoice/emails/

demo-po:
    uv run anthrasync run po_match --input samples/po_match/emails/

demo-ticket:
    uv run anthrasync run ticket --input samples/ticket/emails/

demo-resume:
    uv run anthrasync run resume --input samples/resume/emails/

# Run the approval sweep (Task 1) — emails department approvers
sweep-invoice:
    uv run anthrasync sweep invoice

# Run the API + review dashboard at http://127.0.0.1:8000
serve:
    uv run anthrasync serve --reload

# --- Quality -----------------------------------------------------------
test:
    uv run pytest -q

test-unit:
    uv run pytest tests/unit -q

lint:
    uv run ruff check src tests
