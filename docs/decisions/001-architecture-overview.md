# ADR 001: Initial Architecture Overview
Date: 2026-12-25
Status: Proposed

## Context
Phase 1 requires a secure, durable, and maintainable foundation for the MedlArt WhatsApp AI Sales Agent.

## Decision
Adopt a modular monolith architecture with clear logical boundaries:
1. **Channel Adapter**: WhatsApp Cloud API webhook ingress and signature verification.
2. **Event Persistence**: Durable storage of inbound events with deduplication.
3. **Job Queue**: Durable queue for sequential per-conversation processing, retries, and dead-letter handling.
4. **Domain Logic**: Conversation state, consent boundaries, and deterministic pricing engine.
5. **AI Adapter**: Provider-agnostic interface (OpenAI/Anthropic) enforcing structured output and strict input validation.
6. **Storage**: Private, encrypted object storage for sensitive uploads (if enabled), never passed to the AI model.

## Consequences
- Simplifies deployment and testing compared to microservices.
- Ensures deterministic control over business rules (pricing, safety) independent of AI generation.
- Facilitates future channel expansion (Phase 2) by isolating the Channel Adapter.
