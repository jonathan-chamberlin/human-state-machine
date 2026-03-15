# CLAUDE.md — Notion State Tracker

## What This Project Is
A Python CLI tool that writes structured event rows to a Notion database.
It tracks activity + energy state transitions throughout the day.
Notion is the display layer only. All logic is in Python.

## Architecture
- `notion_client.py` — raw HTTP calls to Notion API. No business logic here.
- `functions.py` — the 4 core functions. Import from notion_client only.
- `main.py` — CLI entrypoint via argparse. Calls functions.py only.
- `test_functions.py` — all tests. Uses pytest.

## Coding Rules
- Never put business logic in notion_client.py
- Never put API calls in functions.py directly — always go through notion_client
- Never hardcode NOTION_TOKEN or DATABASE_ID — always read from .env via python-dotenv
- All datetime values must be ISO 8601 format with timezone (use datetime.now(timezone.utc).isoformat())
- "Most recent row" is always determined by sorting on the `timestamp` property descending, limit=1
- Functions must be idempotent where specified (stop() does nothing if end_time already set)
- Every function must print a single clear confirmation line to stdout on success
- Every function must raise a descriptive RuntimeError on failure, never silently pass

## Notion API Rules
- Use requests library only, no third-party Notion SDKs
- Base URL: https://api.notion.com/v1
- Always include headers: Authorization: Bearer {token}, Notion-Version: 2022-06-28, Content-Type: application/json
- All property names in Notion are case-sensitive — match exactly as defined in schema

## Testing Rules
- Phase 1: mock tests must cover all logic branches without hitting the API
- Phase 2: live tests hit a real Notion test database (separate from production DB)
- Live test DATABASE_ID stored in .env as TEST_DATABASE_ID
- Every live test must clean up after itself (archive created rows)
- Run tests with: pytest test_functions.py -v

## Running the CLI
python main.py add_activity "coding"
python main.py set_state "high_energy"
python main.py transition_state "medium_energy"
python main.py stop

## Do Not
- Do not use async/await — keep everything synchronous
- Do not add dependencies beyond requirements.txt without asking
- Do not modify the Notion database schema — work with what exists
- Do not catch and swallow exceptions — let them surface with context
