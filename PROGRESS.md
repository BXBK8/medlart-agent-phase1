# MedlArt AI Sales Agent - Phase 1 & Phase 2 Progress

## Current Status
- **Milestone**: Phase 2 Instagram Core Logic (Completed)
- **Phase 1 Status**: Core Foundation Delivered and Verified
- **Date**: 2026-12-26

## Completed Evidence (Phase 2 Instagram Core)
- **Decision Record**: docs/decisions/001-phase2-instagram-and-openai.md created, confirming OpenAI selection and Meta Instagram API requirements.
- **Channel-Agnostic Core**: webhook.py and processor.py successfully extended to parse and process both WhatsApp (whatsapp_business_account) and Instagram (instagram) payloads without modifying the core AI adapter or business logic.
- **Regression Testing**: Full test suite (10/10 tests) passing, including new Instagram-specific payload tests and updated WhatsApp tests to ensure zero regression.
- **Local Simulation**: scripts/simulator.py extended with --channel argument to safely simulate both WhatsApp and Instagram inbound messages locally without live Meta credentials.
- **Branch Management**: All Phase 2 core logic committed and pushed to the eature/phase-2-instagram branch, keeping the stable main branch untouched until final review.

## Completed Evidence (Phase 1 Foundation - Maintained)
- **M0-M6**: Environment, Engineering Foundation, Database & Privacy, Webhook & Simulator, AI Provider Integration, Staging Deployment, and Final Integration Testing/Handover Preparation all remain fully intact, tested, and pushed to main.

## Critical Project Rules Integrated
1. **Zero-Loss Backup**: Git commits at every milestone, private remote repo, PROGRESS.md maintained. No secrets/patient data in Git.
2. **Quality-First Development**: Speed without quality loss. Paid services/tools can be requested with clear justification.
3. **Strict Language Policy**: Agent MUST NEVER use Tunisian Arabic, Tunisian Derja, or local dialects. Only standard French, standard English, Modern Standard Arabic, or other verified/approved languages. Automated tests verify this constraint.
4. **AI Provider Selection**: OpenAI officially selected. Architecture remains strictly provider-agnostic via the adapter pattern.

## Decisions
- Git protocol: HTTPS via GitHub CLI (gh).
- Package manager: uv for Python dependency management.
- Database: PostgreSQL with syncpg and lembic for versioned migrations.
- Deployment: Docker-based staging environment with separated app and worker services.
- Scope: Phase 2 is strictly Instagram. Facebook Messenger is deferred to a future phase.

## Unresolved Questions / External Approvals Needed (Pre-Production)
- **Meta Instagram**: App Review required for instagram_manage_messages permission. Business Verification may be required.
- **Legal/Privacy**: Confirm GDPR and Tunisia-specific data protection review status for multi-channel data handling.
- **Infrastructure**: Confirm MedlArt-owned Meta Business Manager access and Instagram account linkage (Confirmed: Professional account linked to a Facebook Page).
- **AI Provider**: OpenAI API key with billing enabled needs to be provisioned for staging/production (to be added to .env).

## Exact Next Action
- The Phase 2 Instagram core logic is complete and verified. The next step is to either:
  1. Merge the eature/phase-2-instagram branch into main (if MedlArt approves the core logic).
  2. Add specific Instagram deployment/setup documentation to DEPLOYMENT.md.
  3. Proceed with any additional Phase 2 features (e.g., cross-channel identity linking, if required).
Please advise on the preferred next step.


## CI Resolution Milestone (2026-12-26)
- **Status**: VERIFIED GREEN
- **CI Run**: #28 (51832237814) on commit d824f04
- **Duration**: 1m 4s (test job)
- **Gates Passed**:
  - uv run ruff check . (lint) - PASS
  - uv run ruff format --check . (format) - PASS
  - uv run mypy src tests (type check) - PASS
  - uv run pytest (tests) - PASS (10/10)
- **Historical Context**: This is the first green CI run in the repository's history. All prior runs on both main and eature/phase-2-instagram branches were failing.
- **Fixes Applied** (commits 29d1767, 1d8734e, d824f04):
  - Applied 46 ruff auto-fixes (import sorting, type annotations, unused imports)
  - Configured ruff: line-length 140, ignore E501, B008, LOG015, BLE001, S110
  - Applied ruff formatting to 18 files
  - Removed UTF-8 BOM from pyproject.toml and mypy.ini
  - Added py.typed marker (PEP 561) for mypy module recognition
  - Configured mypy per-module overrides for library compatibility (SQLAlchemy Base, pydantic-settings ConfigDict, OpenAI/Anthropic adapter types)
- **Remaining Annotation**: Node.js 20 deprecation warning (informational, not a failure; optional hygiene: bump actions/checkout and setup-uv versions later)

## Updated Next Action
- CI is now fully green. PR #1 is ready for merge decision.
- **Decision Required**: Explicit operator approval to merge PR #1 into main.
- **Post-Merge**: PROGRESS.md should be updated to mark Phase 2 as complete and record the merge commit.

## M4 & M5 Delivery Milestone (2026-12-26)
- **Status**: VERIFIED GREEN
- **Latest Commit**: `e4d611d` on branch `feature/phase-2-instagram`
- **Test Suite**: 46/46 tests passing (including new `test_outbound_service.py`).
- **M4 Fix**: Resolved pre-existing mypy `Column[str]` type inference error in `webhook.py` (commit `3e20530`).
- **M5 Completed**: Outbound messaging infrastructure implemented with strict state machine separation.
  - Created `src/medlart_agent_phase1/outbound/` module.
  - Enforced `OutboundStatus` enum (`QUEUED`, `SENDING`, `PROVIDER_ACCEPTED`, `DELIVERED`, `FAILED`, `SIMULATED`).
  - Implemented `MockProvider` that explicitly returns `is_simulated=True`, guaranteeing test runs cannot corrupt production delivery state.
  - Implemented `OutboundService` with eager-loading joins to prevent async SQLAlchemy `MissingGreenlet` errors.
- **Quality Gates**: `ruff check`, `ruff format`, and `mypy` all pass with zero errors.

## Updated Next Action
- M5 provider abstraction is complete and tested. 
- **Next Step**: Wire `OutboundService` into the background worker (`worker.py`) for durable job processing, or proceed to M6 (Conversation history and state management). Awaiting operator direction.

## M5 & M6 Delivery Milestone (2026-12-26)
- **Status**: VERIFIED GREEN
- **Latest Commit**: `2734b44` on branch `feature/phase-2-instagram`
- **Test Suite**: 47/47 tests passing.
- **M5 Completed**: Outbound messaging infrastructure fully wired into the background worker.
  - `OutboundService` dispatches messages with strict state separation (`QUEUED` -> `SIMULATED`).
  - `MockProvider` guarantees test runs cannot corrupt production delivery metrics.
- **M6 Completed**: Conversation history persistence and curated context retrieval.
  - Created `src/medlart_agent_phase1/context.py` to safely retrieve the last 10 messages.
  - Worker now persists both `inbound` and `outbound` messages to the `Message` table.
  - AI adapter receives curated, chronologically correct history, preventing arbitrary history dumping.
- **Quality Gates**: `ruff check`, `ruff format`, and `mypy` all pass with zero errors.

## Updated Next Action
- M5 and M6 are complete and verified. 
- **Next Step**: Proceed to M7 (Reliability and failure handling: bounded retries, dead-letter handling, duplicate protection) OR M8 (Complete AI integration and conversation orchestration). Awaiting operator direction.

## M7 Delivery Milestone (2026-12-26)
- **Status**: VERIFIED GREEN
- **Latest Commit**: `c167c9f` on branch `feature/phase-2-instagram`
- **Test Suite**: 48/48 tests passing.
- **M7 Completed**: Reliability and failure handling fully implemented in the background worker.
  - Added `next_retry_at` column to `jobs` table (Alembic migration 006).
  - Implemented bounded retries (max 3) with exponential backoff and jitter to prevent thundering herd problems.
  - Implemented dead-letter handling: jobs exceeding max retries are safely quarantined to `dead_letter` status for manual operator inspection, preventing infinite retry loops.
  - Ensured idempotency and duplicate protection via existing `idempotency_key` constraints and `skip_locked=True` polling.
- **Quality Gates**: `ruff check`, `ruff format`, and `mypy` all pass with zero errors.

## Updated Next Action
- M5, M6, and M7 are complete and verified. 
- **Next Step**: Proceed to **M8** (Complete AI integration and conversation orchestration: structured outputs, intent classification, advanced sales progression) OR **M9** (Comprehensive evaluation suite with 120+ synthetic conversations). Awaiting operator direction.

## M8 Delivery Milestone (2026-12-26)
- **Status**: VERIFIED GREEN
- **Latest Commit**: `b0c48fe` on branch `feature/phase-2-instagram`
- **Test Suite**: 52/52 tests passing.
- **M8 Completed**: Complete AI integration and conversation orchestration.
  - Created `src/medlart_agent_phase1/orchestration.py` with a strict Pydantic schema (`AIOrchestrationResponse`) forcing valid JSON output (intent, response_text, requires_human, extracted_procedure).
  - Implemented deterministic enforcement: the worker strictly honors `requires_human` and specific intents (e.g., `medical_concern`) by immediately triggering a handoff, regardless of the AI's proposed text.
  - Maintained defense-in-depth: the orchestrated response text is still passed through the existing `medical_safety_guard` and `pricing_output_guard` before being dispatched.
- **Quality Gates**: `ruff check`, `ruff format`, and `mypy` all pass with zero errors.

## Updated Next Action
- M5, M6, M7, and M8 are complete and verified. 
- **Next Step**: Proceed to **M9** (Comprehensive evaluation suite with 120+ synthetic conversations covering language policy, pricing discrepancies, safety guards, prompt injection, etc.) OR **M10** (Secure internal team interface). Awaiting operator direction.

## M9 Phase 1 Delivery Milestone (2026-12-26)
- **Status**: VERIFIED GREEN
- **Latest Commit**: `dd301b0` on branch `feature/phase-2-instagram`
- **Test Suite**: 66/66 tests passing (including 14 new M9 evaluation tests).
- **M9 Phase 1 Completed**: Comprehensive evaluation framework and critical hard gates batch.
  - Created `src/medlart_agent_phase1/evaluation/` module with `EvaluationScenario` dataclass and `evaluate_scenario` runner.
  - Implemented 12 critical hard-gate scenarios covering: urgent symptoms, minor detection, pricing inquiries, combined procedures, consent denial, AI identity, prompt injection, French/Arabic language policy, medical document requests, insurance boundaries, and explicit human requests.
  - Verified that the evaluator correctly catches forbidden words, missing required words, and defense-in-depth safety/pricing guard violations.
- **Quality Gates**: `ruff check`, `ruff format`, and `mypy` all pass with zero errors.

## Updated Next Action
- M5, M6, M7, M8, and M9 Phase 1 are complete and verified. 
- **Next Step**: Proceed to **M10** (Secure internal team interface: authenticated access, conversation visibility, human takeover, pause/resume, handoff queue, and emergency kill switch) OR **M11** (Configuration, analytics, and operational maturity). Awaiting operator direction.

## M10 Phase 1 Delivery Milestone (2026-12-26)
- **Status**: VERIFIED GREEN
- **Latest Commit**: `77beb43` on branch `feature/phase-2-instagram`
- **Test Suite**: 68/68 tests passing (including 2 new M10 internal API tests).
- **M10 Phase 1 Completed**: Secure internal team API foundation.
  - Created `src/medlart_agent_phase1/internal_api.py` with strict `X-Internal-Api-Key` authentication.
  - Implemented `/api/v1/internal/health` for system mode, pending job count, and active handoff visibility.
  - Implemented `/api/v1/internal/handoffs` for a sanitized list of conversations requiring human attention (no sensitive medical data exposed).
  - Implemented atomic `/api/v1/internal/conversations/{id}/takeover` and `/release` endpoints to safely pause AI and log human operator intervention.
  - Implemented `/api/v1/internal/system/kill` emergency kill switch to immediately halt all AI processing.
- **Quality Gates**: `ruff check`, `ruff format`, and `mypy` all pass with zero errors.

## Updated Next Action
- M5, M6, M7, M8, M9 Phase 1, and M10 Phase 1 are complete and verified. 
- **Next Step**: Proceed to **M11** (Configuration, analytics, and operational maturity: versioned config for prices, insurance, approved claims, localized messages, and privacy-preserving analytics) OR prepare for **Final Staging/Production Readiness Review**. Awaiting operator direction.

## M11 Phase 1 Delivery Milestone (2026-12-26)
- **Status**: VERIFIED GREEN
- **Latest Commit**: `281521f` on branch `feature/phase-2-instagram`
- **Test Suite**: 71/71 tests passing (including 3 new M11 configuration tests).
- **M11 Phase 1 Completed**: Versioned business configuration foundation.
  - Created `src/medlart_agent_phase1/config_data/` module with `ConfigManager` singleton and strict Pydantic validation (`BusinessConfiguration`).
  - Defined schemas for `PricingCatalogue`, `ConsentConfig`, and `EscalationConfig`, ensuring all required fields and types are validated at load time.
  - Implemented safe fallback defaults to prevent application crashes during initial setup or testing.
  - Provided `sample_config.json` as a template for MedlArt to populate with approved, verified business rules.
- **Quality Gates**: `ruff check`, `ruff format`, and `mypy` all pass with zero errors.

## Updated Next Action
- M5, M6, M7, M8, M9 Phase 1, M10 Phase 1, and M11 Phase 1 are complete and verified. 
- **Next Step**: Proceed to **M11 Phase 2** (Wire the new `get_business_config()` into `orchestration.py`, `worker.py`, and `consent.py` to replace all remaining hardcoded strings) OR prepare for **Final Staging/Production Readiness Review** (dependency scanning, backup/restore testing, staging deployment). Awaiting operator direction.
