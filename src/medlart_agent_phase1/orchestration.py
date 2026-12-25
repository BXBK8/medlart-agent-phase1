import json
import logging

from pydantic import BaseModel, Field, ValidationError

from medlart_agent_phase1.ai_adapter import get_ai_adapter
from medlart_agent_phase1.analytics import record_anonymous_metric
from medlart_agent_phase1.config import Settings

logger = logging.getLogger(__name__)


class AIOrchestrationResponse(BaseModel):
    intent: str = Field(description="Classified intent: greeting, pricing_inquiry, medical_concern, human_request, booking, other")
    response_text: str = Field(description="The exact text response to send to the user.")
    requires_human: bool = Field(
        description="True if the user explicitly asked for a human, has a medical concern, or the AI is uncertain."
    )
    extracted_procedure: str | None = Field(default=None, description="The name of the procedure the user is asking about, if any.")


ORCHESTRATION_PROMPT = """You are Sarah, MedlArt's virtual assistant. 
You must respond in valid JSON format only, matching this exact schema:
{
  "intent": "greeting" | "pricing_inquiry" | "medical_concern" | "human_request" | "booking" | "other",
  "response_text": "Your response to the user in Standard French, English, or Modern Standard Arabic.",
  "requires_human": true or false,
  "extracted_procedure": "string or null"
}

Rules:
- NEVER use Tunisian Derja or local dialects.
- NEVER diagnose, interpret medical documents, or guarantee results.
- If the user mentions urgent symptoms, complaints, or asks for a human, set requires_human to true.
- Do not invent prices. If asked for pricing, state that a coordinator will provide a personalized quote.
- Output ONLY valid JSON. Do not include markdown formatting (like ```json) or any other text.
"""


async def orchestrate_response(
    user_message: str,
    conversation_history: list[dict[str, str]],
    settings: Settings,
) -> AIOrchestrationResponse:
    adapter = get_ai_adapter(
        provider=settings.ai_provider,
        openai_key=settings.openai_api_key,
        openai_model=settings.openai_model,
        anthropic_key=settings.anthropic_api_key,
        anthropic_model=settings.anthropic_model,
    )

    messages = conversation_history + [{"role": "user", "content": user_message}]

    try:
        raw_response = await adapter.generate_response(messages=messages, system_prompt=ORCHESTRATION_PROMPT)

        # Clean up markdown code blocks if the model adds them despite instructions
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
        )
