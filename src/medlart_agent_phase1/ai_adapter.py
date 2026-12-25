from abc import ABC, abstractmethod
from typing import List, Dict, Any
from openai import AsyncOpenAI
from anthropic import AsyncAnthropic

class AIProviderAdapter(ABC):
    """Abstract base class for AI provider integrations to ensure provider-agnostic architecture."""
    
    @abstractmethod
    async def generate_response(self, messages: List[Dict[str, str]], system_prompt: str) -> str:
        pass

class OpenAIAdapter(AIProviderAdapter):
    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model

    async def generate_response(self, messages: List[Dict[str, str]], system_prompt: str) -> str:
        full_messages = [{"role": "system", "content": system_prompt}] + messages
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=full_messages,
            temperature=0.7,
        )
        return response.choices[0].message.content or ""

class AnthropicAdapter(AIProviderAdapter):
    def __init__(self, api_key: str, model: str = "claude-3-5-sonnet-20241022"):
        self.client = AsyncAnthropic(api_key=api_key)
        self.model = model

    async def generate_response(self, messages: List[Dict[str, str]], system_prompt: str) -> str:
        response = await self.client.messages.create(
            model=self.model,
            system=system_prompt,
            messages=messages,
            max_tokens=1000,
            temperature=0.7,
        )
        return response.content[0].text if response.content else ""

def get_ai_adapter(provider: str, openai_key: str, openai_model: str, anthropic_key: str, anthropic_model: str) -> AIProviderAdapter:
    if provider.lower() == "anthropic":
        return AnthropicAdapter(api_key=anthropic_key, model=anthropic_model)
    return OpenAIAdapter(api_key=openai_key, model=openai_model)
