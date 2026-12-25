# Initial Threat Model
Date: 2026-12-25
Status: Living Document

## Assets
- Patient conversation data and medical intake information.
- Uploaded files (photographs, documents).
- AI Provider API keys and Meta Webhook secrets.
- System integrity and availability.

## Threat Vectors & Mitigations
1. **Webhook Spoofing**: Mitigated by strict Meta signature verification before processing.
2. **Prompt Injection**: Mitigated by treating all user input as untrusted data, enforcing strict system prompts, and using application-level output guards (deterministic price checks).
3. **Data Leakage (Logs/Storage)**: Mitigated by strict .gitignore, PII/PHI redaction in logs, and private bucket storage with short-lived signed URLs.
4. **Unauthorized Access**: Mitigated by least-privilege database roles, Row-Level Security (RLS), and MFA on all provider accounts.
5. **AI Provider Data Retention**: Mitigated by configuring the AI adapter to disable training/data retention (Zero Data Retention policy) and never sending medical files/images to the model.
6. **Denial of Service / Cost Exhaustion**: Mitigated by rate limiting, bounded retries, and AI token/daily spend limits.

## Next Steps
- Formalize GDPR and Tunisia-specific data protection review.
- Implement and test RLS and storage authorization rules.
