# SAIV AI Security Gateway

This repository contains the backend for the SAIV AI Security Gateway POC.

## Current phase
Bootstrap / contract-first backend foundation

## Core architecture
- FastAPI API layer
- PostgreSQL system of record
- Redis-backed async workers
- PageIndex-based document handling
- AI Security Gateway for routing and sanitization
- Trusted local model fallback
- Optional sanitized frontier-model path

## Repo rules
- Shared payloads live only in `backend/app/contracts/`
- Long-running work must be async-ready
- External integrations must be wrapped in adapter ports
- Renderers must consume structured payloads only

## Important docs
- `AGENTS.md` — instructions for Codex and agent contributors
- `docs/` — architecture and planning notes