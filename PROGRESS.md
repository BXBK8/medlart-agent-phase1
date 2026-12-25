# MedlArt AI Sales Agent - Phase 1 Progress

## Current Status
- **Milestone**: M1 Repository and Engineering Foundation (In Progress)
- **Date**: 2026-12-25

## Completed Evidence
- Environment inspected: Windows 11 Professionnel 10.0.26300
- Tools verified: PowerShell 7.7.1, Git 2.56.1, Python 3.15.2, uv 0.14.0, GitHub CLI 2.106.1
- Private repository cloned, initialized, and baseline pushed.
- Directory structure, strict .gitignore, and Python tooling (FastAPI, uvicorn, pydantic, pytest, ruff, mypy) configured.

## Critical Project Rules Integrated
1. **Zero-Loss Backup**: Git commits at every milestone, private remote repo, PROGRESS.md maintained, no secrets/patient data in Git. Separate backup strategies for DB and files.
2. **Quality-First Development**: Speed without quality loss. Paid services/tools can be requested with clear justification (what, why, improvement, price, essential/optional, alternatives, required action). No unauthorized spending.
3. **Strict Language Policy**: Agent MUST NEVER use Tunisian Arabic, Derja, or local dialects. Only standard French, standard English, Modern Standard Arabic, or other verified/approved languages.
4. **AI Provider Selection**: Confirmed to be OpenAI or Anthropic. Architecture must be provider-agnostic but optimized for these. Evaluation will compare response quality, standard language support, sales reasoning, latency, cost, and data-handling terms (privacy/data minimization).

## Decisions
- Git protocol: HTTPS via GitHub CLI (gh).
- Package manager: uv for Python dependency management.
- AI Provider: Pending final selection between OpenAI and Anthropic based on formal evaluation of MedlArt requirements.

## Unresolved Questions / External Approvals Needed
- Meta WhatsApp Business Platform: Confirm current API version, webhook eligibility, and app/API coexistence rules.
- Legal/Privacy: Confirm GDPR and Tunisia-specific data protection review status for medical data handling.
- Infrastructure: Confirm MedlArt-owned accounts for hosting, database, and AI provider.

## Exact Next Action
- Create initial architecture overview and threat model documents in docs/.
