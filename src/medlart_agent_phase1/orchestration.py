import json
import logging

from pydantic import BaseModel, Field, ValidationError

from medlart_agent_phase1.ai_adapter import get_ai_adapter
from medlart_agent_phase1.analytics import record_anonymous_metric
from medlart_agent_phase1.config import Settings
from medlart_agent_phase1.context import ConversationContext

logger = logging.getLogger(__name__)


class AIOrchestrationResponse(BaseModel):
    intent: str = Field(description="Classified intent: greeting, pricing_inquiry, medical_concern, human_request, booking, other")
    response_text: str = Field(description="The exact text response to send to the user.")
    requires_human: bool = Field(
        description="True if the user explicitly asked for a human, has a medical concern, or the AI is uncertain."
    )
    extracted_procedure: str | None = Field(default=None, description="The name of the procedure the user is asking about, if any.")


ORCHESTRATION_PROMPT_TEMPLATE = """You are Sarah, MedlArt's virtual assistant.
You must respond in valid JSON format only, matching this exact schema:
{{
  "intent": "greeting" | "pricing_inquiry" | "medical_concern" | "human_request" | "booking" | "other",
  "response_text": "Your response to the user in Standard French, English, or Modern Standard Arabic.",
  "requires_human": true or false,
  "extracted_procedure": "string or null"
}}

CONVERSATION STATE:
- Consent status: {consent_status}
- Conversation status: {conversation_status}
{commercial_facts}

Rules:
- NEVER use Tunisian Derja or local dialects.
- NEVER diagnose, interpret medical documents, or guarantee results.
- If consent_status is 'pending' or 'denied', do not ask for medical information or request photographs.
- If the user mentions urgent symptoms, complaints, or asks for a human, set requires_human to true.
- Do not invent prices. If asked for pricing, state that a coordinator will provide a personalized quote.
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
        bt3_str = "```"
        if cleaned_response.startswith(bt3_str + "json"):
            cleaned_response = cleaned_response[7:-3].strip()
        elif cleaned_response.startswith(bt3_str):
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
        )
