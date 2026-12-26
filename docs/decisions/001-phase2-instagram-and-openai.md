# Decision Record: Phase 2 Instagram Integration & AI Provider Selection

## Date
2026-12-26

## Context
Phase 2 requires extending the MedlArt AI Sales Agent to support Instagram Messaging, while maintaining the stable WhatsApp foundation. Additionally, a final decision on the AI provider was required.

## Decision
1. **AI Provider**: OpenAI has been officially selected by MedlArt. The system will use the official OpenAI API. The architecture remains provider-agnostic via the adapter pattern, but OpenAI is the configured default.
2. **Instagram Account Type**: Confirmed as a Professional (Business/Creator) account linked to a Facebook Page under a Meta Business Manager.
3. **Meta API Requirements**: 
   - Permission: instagram_manage_messages (requires App Review for live traffic).
   - Webhook Object: instagram
   - Webhook Fields: messages, messaging_postbacks
   - Messaging Window: 24-hour standard window applies.

## Consequences
- The config.py will default to OpenAI settings.
- The webhook router (webhook.py) will be extended to parse the instagram webhook object, distinct from the whatsapp_business_account object.
- No changes to the core conversation logic or safety rules; they remain channel-agnostic.
- App Review and Business Verification must be completed by MedlArt before production activation.

## References
- Meta Instagram Messaging API Overview (developers.facebook.com/docs/business-messaging/instagram-messaging/overview)
- Meta Instagram Webhooks Documentation (developers.facebook.com/docs/instagram-platform/webhooks)
