from abc import ABC, abstractmethod
from typing import List, Dict, Any

class AIProviderAdapter(ABC):
    """Abstract base class for AI provider integrations to ensure provider-agnostic architecture."""
    
    @abstractmethod
    async def generate_response(self, messages: List[Dict[str, str]], system_prompt: str) -> str:
        """
        Generate a response based on the conversation history and system prompt.
        
        Args:
            messages: List of message dictionaries (e.g., {"role": "user", "content": "..."})
            system_prompt: The core system instructions (enforcing safety, language, and role).
            
        Returns:
            The generated text response from the AI provider.
        """
        pass

class OpenAIAdapter(AIProviderAdapter):
    """OpenAI implementation of the AI provider adapter. To be implemented."""
    pass

class AnthropicAdapter(AIProviderAdapter):
    """Anthropic (Claude) implementation of the AI provider adapter. To be implemented."""
    pass
