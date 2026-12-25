# MedlArt AI Sales Agent - Phase 1 Progress

## Current Status
- **Milestone**: M2 Database, Privacy Boundaries and Storage (Completed)
- **Date**: 2026-12-25

## Completed Evidence
- Environment inspected: Windows 11 Professionnel 10.0.26300
- Tools verified: PowerShell 7.7.1, Git 2.56.1, Python 3.15.2, uv 0.14.0, GitHub CLI 2.106.1
- Private repository cloned, initialized, and baseline pushed.
- Directory structure, strict .gitignore, and Python tooling (FastAPI, uvicorn, pydantic, pytest, ruff, mypy) configured.
- CI/CD pipeline established via GitHub Actions.
- Database dependencies added (sqlalchemy, syncpg, lembic, greenlet).
- SQLAlchemy models defined (Contact, Conversation, Message, ConsentRecord) with strict separation of sales and medical data.
- Alembic configured for async migrations; initial migration script generated offline.
- Database session isolation and private storage configuration tests implemented and passing (100%).

## Critical Project Rules Integrated
1. **Zero-Loss Backup**: Git commits at every milestone, private remote repo, PROGRESS.md maintained, no secrets/patient data in Git.
2. **Quality-First Development**: Speed without quality loss. Paid services/tools can be requested with clear justification.
3. **Strict Language Policy**: Agent MUST NEVER use Tunisian Arabic, Derja, or local dialects. Only standard French, standard English, Modern Standard Arabic, or other verified/approved languages.
4. **AI Provider Selection**: Confirmed to be OpenAI or Anthropic. Architecture is provider-agnostic but optimized for these.

## Decisions
- Git protocol: HTTPS via GitHub CLI (gh).
- Package manager: uv for Python dependency management.
- Database: PostgreSQL with syncpg and lembic for versioned migrations.
- Storage: Private, access-controlled object storage (signed URLs required, no public access).

## Unresolved Questions / External Approvals Needed
- Meta WhatsApp Business Platform: Confirm current API version, webhook eligibility, and app/API coexistence rules.
- Legal/Privacy: Confirm GDPR and Tunisia-specific data protection review status for medical data handling.
- Infrastructure: Confirm MedlArt-owned accounts for hosting, database, and AI provider.

## Exact Next Action
- M3: Implement webhook ingress, durable queue, and terminal simulator.
