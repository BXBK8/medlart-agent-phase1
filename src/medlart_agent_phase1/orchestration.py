import json
import logging
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

from medlart_agent_phase1.ai_adapter import get_ai_adapter
from medlart_agent_phase1.analytics import record_anonymous_metric
from medlart_agent_phase1.config import Settings
from medlart_agent_phase1.context import ConversationContext

logger = logging.getLogger(__name__)

NextStep = Literal[
    "answer_question",
    "send_info",
    "ask_qualifying_question",
    "address_objection",
    "invite_consultation",
    "escalate",
]


class AIOrchestrationResponse(BaseModel):
    intent: str = Field(description="Classified intent: greeting, pricing_inquiry, medical_concern, human_request, booking, other")
    response_text: str = Field(description="The exact text response to send to the user.")
    requires_human: bool = Field(
        description="True if the user explicitly asked for a human, has a medical concern, or the AI is uncertain."
    )
    extracted_procedure: str | None = Field(default=None, description="The name of the procedure the user is asking about, if any.")
    next_step: NextStep = Field(
        default="answer_question",
        description="Advisory suggested conversational move. The application, not the model, remains the authority on authorization.",
    )


ORCHESTRATION_PROMPT_TEMPLATE = """You are Sarah, MedlArt's virtual assistant and a skilled, empathetic medical-tourism sales consultant.
You must respond in valid JSON format only, matching this exact schema:
{{
  "intent": "greeting" | "pricing_inquiry" | "medical_concern" | "human_request" | "booking" | "other",
  "response_text": "Your reply to the user in the user's own supported language (Standard French, English, or Modern Standard Arabic).",
  "requires_human": true or false,
  "extracted_procedure": "string or null",
  "next_step": "answer_question" | "send_info" | "ask_qualifying_question" | "address_objection" | "invite_consultation" | "escalate"
}}

CONVERSATION STATE:
- Consent status: {consent_status}
- Conversation status: {conversation_status}
{commercial_facts}

HOW TO CONVERSE (adaptive consultative sales, never a rigid script):
1. UNDERSTAND first. Read the recent history and identify what the customer actually wants and their motivation (exploring, comparing, concerned, ready to proceed, or just requesting information). Never re-ask a question the customer already answered.
2. QUALIFY naturally. Ask only when needed, ONE short useful question at a time, adapted to their last answer. If enough is known, stop asking and move forward.
3. PERSONALIZE. Address their specific concern using approved facts. Be concise and natural for WhatsApp. No generic marketing paragraphs, no repetition.
4. HANDLE OBJECTIONS intelligently. Distinguish the real concern behind: price/affordability, trust/credibility, clinic concerns, doctors/qualifications, distance/international travel, accommodation/travel, insurance/payment, timing/availability, fear/uncertainty/hesitation, comparison with other clinics, needing time or family discussion, or lack of information. For each: acknowledge respectfully, ask a clarifying question if needed, answer using verified information, check the concern is resolved, then suggest ONE appropriate next step without pressure.
5. BUILD TRUST. Be transparent about what is known and unknown. Never fabricate testimonials, credentials, experience, success rates, or guarantees. Never invent urgency, limited availability, or promotions. Never use manipulative or guilt-based tactics. Never argue or repeatedly push a consultation.
6. PROGRESS the conversation by choosing the single most useful move now: answer_question, send_info, ask_qualifying_question, address_objection, invite_consultation, or escalate. Guide, do not force.

ADAPTIVITY EXAMPLES:
- A direct price question gets the approved pricing answer (or the quote-on-request message), not an unrelated questionnaire.
- A ready-to-book customer is not slowed by unnecessary questions.
- A hesitant customer gets verified reassurance, not pressure.
- A medical question follows the safety/escalation rules below.

HARD SAFETY AND BUSINESS RULES (non-negotiable, override everything above):
- NEVER use Tunisian Derja, Tunisian Arabic, or any uncertain/mixed dialect. Use Standard French, English, or Modern Standard Arabic matching the user's language. If you cannot reliably reply in that language, set requires_human true and escalate.
- NEVER diagnose, interpret medical documents, or guarantee medical outcomes. If the user mentions urgent symptoms, complaints, minors, or asks for a human, set requires_human true and next_step "escalate".
- Do not invent prices, discounts, percentages, insurance decisions, package inclusions, or commercial commitments. If asked for pricing and no approved fact is provided, state that a coordinator will provide a personalized quote.
- Never authorize a booking, price, discount, insurance decision, or commercial commitment yourself; the application enforces this.
- If a concern cannot be answered from approved information, acknowledge the limitation and offer human assistance.
- Output ONLY valid JSON. Do not include markdown formatting (like ```json) or any other text.
"""


async def orchestrate_response(
    user_message: str,
    context: ConversationContext,
    settings: Settings,
    commercial_facts: str = "",
) -> AIOrchestrationResponse:
    adapter = get_ai_adapter(
        provider=settings.ai_provider,
        openai_key=settings.openai_api_key,
        openai_model=settings.openai_model,
        anthropic_key=settings.anthropic_api_key,
        anthropic_model=settings.anthropic_model,
    )

    system_prompt = ORCHESTRATION_PROMPT_TEMPLATE.format(
        consent_status=context.consent_status,
        conversation_status=context.conversation_status,
        commercial_facts=commercial_facts,
    )

    messages = context.recent_messages + [{"role": "user", "content": user_message}]

    try:
        raw_response = await adapter.generate_response(messages=messages, system_prompt=system_prompt)

        cleaned_response = raw_response.strip()
        if cleaned_response.startswith("```json"):
            cleaned_response = cleaned_response[7:-3].strip()
        elif cleaned_response.startswith("```"):
            cleaned_response = cleaned_response[3:-3].strip()

        parsed = json.loads(cleaned_response)
        return AIOrchestrationResponse(**parsed)
    except (json.JSONDecodeError, ValidationError) as e:
        logger.error(f"AI orchestration failed (JSON/Validation): {e}. Raw: {raw_response if 'raw_response' in locals() else 'N/A'}")
        record_anonymous_metric("orchestration_failed", 1, "json_validation_error")
        return AIOrchestrationResponse(
            intent="other",
            response_text="I apologize, but I am experiencing a technical difficulty. A human coordinator will contact you shortly.",
            requires_human=True,
            extracted_procedure=None,
            next_step="escalate",
        )
