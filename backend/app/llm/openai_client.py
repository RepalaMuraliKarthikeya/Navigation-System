from openai import AsyncOpenAI
from backend.app.config.config import get_settings
from backend.app.utils.logging import get_logger

logger = get_logger("backend.llm.openai_client")

class OpenAIClient:
    """
    Wrapper for OpenAI's AsyncOpenAI client, exposing utilities for async chat 
    completions and structured JSON generation.
    """
    def __init__(self) -> None:
        self.settings = get_settings()
        # Initialize client. Falls back to a dummy key to prevent immediate boot errors.
        api_key = self.settings.OPENAI_API_KEY if self.settings.has_openai_credentials else "dummy-key"
        self.client = AsyncOpenAI(api_key=api_key)

    async def generate_completion(
        self,
        system_prompt: str,
        user_prompt: str,
        json_mode: bool = False
    ) -> str:
        """
        Submits messages to OpenAI's Chat Completions API.
        
        Args:
            system_prompt: Guidelines instructing the model's behavior.
            user_prompt: The user query or context data.
            json_mode: If True, forces the API response format to be a valid JSON object.
            
        Returns:
            The raw text or JSON string response from the model.
        """
        if not self.settings.has_openai_credentials:
            logger.error("API invocation failed: OPENAI_API_KEY is not configured.")
            raise ValueError("OPENAI_API_KEY is not configured in settings.")

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        logger.info("Submitting completion request to %s (JSON mode=%s)", self.settings.OPENAI_MODEL_NAME, json_mode)
        
        try:
            kwargs = {
                "model": self.settings.OPENAI_MODEL_NAME,
                "messages": messages,
                "temperature": 0.2,  # Low temperature for factual, deterministic agent reasoning
            }
            
            if json_mode:
                # Force OpenAI response format to JSON
                kwargs["response_format"] = {"type": "json_object"}

            response = await self.client.chat.completions.create(**kwargs)
            result = response.choices[0].message.content
            logger.info("Successfully received response from OpenAI.")
            return result or ""
        except Exception as e:
            logger.error("OpenAI completion request failed: %s", str(e), exc_info=True)
            raise RuntimeError(f"OpenAI API error: {str(e)}") from e
