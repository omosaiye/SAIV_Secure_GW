# AGENTS.md

## Project
SAIV AI Security Gateway backend

## Mission
Build a contract-first, Dockerized backend for a security-first AI gateway with:
- document upload and PageIndex processing
- policy-based routing
- no-refusal local fallback
- optional sanitized frontier-model path
- audit logging
- structured artifact generation

## Non-negotiable rules
1. Do not define shared payloads outside `backend/app/contracts/`.
2. Do not modify `contracts/` unless the task explicitly allows it.
3. Do not import another domain's infrastructure implementation directly.
4. Long-running work must be async-ready.
5. All renderer inputs must be structured payloads, not freeform text.
6. Every major workflow stage must emit an audit event.
7. Keep changes scoped to the assigned domain and files.
8. Run validation commands before finishing.

## Domain ownership
- contracts: shared schemas, enums, events
- documents/pageindex: upload, parse, page extraction
- gateway: inspection, policy, routing
- retrieval/webfetch: retrieval and allowlisted source acquisition
- inference/sanitization: local model, frontier adapter, sanitization
- artifacts: summary, spreadsheet, presentation payloads and renderers
- platform: Docker, migrations, env wiring, CI

## Validation commands
- `pytest`
- `ruff check .`
- `python -m compileall backend/app`

## Current priority
Build the bootstrap package with one working vertical slice:
upload -> index -> request -> gateway decision -> local summary -> audit