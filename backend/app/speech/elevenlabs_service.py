import httpx
from typing import AsyncGenerator
from backend.app.config.config import get_settings
from backend.app.utils.logging import get_logger

logger = get_logger("backend.speech.elevenlabs_service")

class ElevenLabsService:
    """
    Service wrapper for ElevenLabs Text-to-Speech (TTS) capabilities.
    Provides standard audio rendering and low-latency audio chunk streaming.
    """
    def __init__(self) -> None:
        self.settings = get_settings()

    async def text_to_speech(self, text: str) -> bytes:
        """
        Converts text into static, pre-rendered audio bytes (MPEG).
        
        Args:
            text: Conversational text to read.
            
        Returns:
            The raw audio file bytes.
        """
        if not self.settings.has_elevenlabs_credentials:
            logger.error("TTS rendering failed: ELEVENLABS_API_KEY is missing.")
            raise ValueError("ELEVENLABS_API_KEY is not configured in settings.")

        logger.info("Synthesizing static text to audio (character count: %d)", len(text))
        
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{self.settings.ELEVENLABS_VOICE_ID}"
        headers = {
            "xi-api-key": self.settings.ELEVENLABS_API_KEY,
            "Content-Type": "application/json"
        }
        data = {
            "text": text,
            "model_id": "eleven_monolingual_v1",  # Standard model for high quality
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.75
            }
        }
        
        async with httpx.AsyncClient() as http_client:
            try:
                response = await http_client.post(url, headers=headers, json=data, timeout=30.0)
                response.raise_for_status()
                logger.info("TTS static rendering successful.")
                return response.content
            except Exception as e:
                logger.error("ElevenLabs HTTP request failed: %s", str(e), exc_info=True)
                raise RuntimeError(f"ElevenLabs TTS failed: {str(e)}") from e

    async def stream_text_to_speech(self, text: str) -> AsyncGenerator[bytes, None]:
        """
        Synthesizes text and streams back raw audio chunks in real time.
        
        Args:
            text: Conversational text to stream.
            
        Yields:
            Chunky audio byte blocks of size 4096 bytes.
        """
        if not self.settings.has_elevenlabs_credentials:
            logger.error("TTS streaming failed: ELEVENLABS_API_KEY is missing.")
            raise ValueError("ELEVENLABS_API_KEY is not configured in settings.")

        logger.info("Initiating TTS audio stream (character count: %d)", len(text))
        
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{self.settings.ELEVENLABS_VOICE_ID}/stream"
        headers = {
            "xi-api-key": self.settings.ELEVENLABS_API_KEY,
            "Content-Type": "application/json"
        }
        data = {
            "text": text,
            "model_id": "eleven_turbo_v2",  # Turbo model selected for ultra-low latency playback
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.75
            }
        }
        
        async with httpx.AsyncClient() as http_client:
            try:
                # Open an HTTP streaming connection
                async with http_client.stream("POST", url, headers=headers, json=data, timeout=60.0) as response:
                    response.raise_for_status()
                    logger.info("ElevenLabs audio stream connected. Consuming packets...")
                    
                    # Yield chunks as they arrive
                    async for chunk in response.aiter_bytes(chunk_size=4096):
                        yield chunk
                        
                logger.info("TTS audio stream consumption finished.")
            except Exception as e:
                logger.error("ElevenLabs audio streaming session failed: %s", str(e), exc_info=True)
                raise RuntimeError(f"ElevenLabs audio stream failed: {str(e)}") from e
