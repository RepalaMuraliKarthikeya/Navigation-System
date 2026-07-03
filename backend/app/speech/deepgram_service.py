import asyncio
import httpx
from backend.app.config.config import get_settings
from backend.app.utils.logging import get_logger

logger = get_logger("backend.speech.deepgram_service")

class DeepgramService:
    """
    Service wrapper for Deepgram's Speech-to-Text (STT) capabilities.
    Utilizes the Deepgram SDK with a robust direct-HTTP API fallback mechanism.
    """
    def __init__(self) -> None:
        self.settings = get_settings()

    async def transcribe_audio(self, audio_bytes: bytes, mime_type: str = "audio/wav") -> str:
        """
        Sends audio bytes to Deepgram and retrieves the text transcript.
        
        Args:
            audio_bytes: Binary contents of the audio file.
            mime_type: File content-type (e.g. audio/wav, audio/mpeg, audio/webm).
            
        Returns:
            The plain text transcript of the audio.
        """
        if not self.settings.has_deepgram_credentials:
            logger.error("Deepgram transcription failed: DEEPGRAM_API_KEY is missing.")
            raise ValueError("DEEPGRAM_API_KEY is not configured in settings.")

        logger.info("Transcribing audio packet (%d bytes, type: %s)", len(audio_bytes), mime_type)

        try:
            # Attempt to use the official SDK
            from deepgram import DeepgramClient, PrerecordedOptions
            client = DeepgramClient(self.settings.DEEPGRAM_API_KEY)
            
            payload = {"buffer": audio_bytes, "mimetype": mime_type}
            options = PrerecordedOptions(
                model="nova-2",
                smart_format=True,
            )
            
            # Resolve dynamic API structure depending on SDK minor version
            if hasattr(client, "listen"):
                transcribe_fn = client.listen.prerecorded.v("1").transcribe_file
            else:
                transcribe_fn = client.prerecorded.v("1").transcribe_file

            response = await asyncio.to_thread(transcribe_fn, payload, options)
            transcript = response.results.channels[0].alternatives[0].transcript
            logger.info("Deepgram SDK transcription successful.")
            return transcript or ""

        except Exception as sdk_err:
            logger.warning("Deepgram SDK failed (%s). Falling back to direct HTTP API call...", str(sdk_err))
            return await self._transcribe_via_http(audio_bytes, mime_type)

    async def _transcribe_via_http(self, audio_bytes: bytes, mime_type: str) -> str:
        """
        Performs transcription via direct REST API HTTP post request to Deepgram endpoints.
        """
        url = "https://api.deepgram.com/v1/listen"
        headers = {
            "Authorization": f"Token {self.settings.DEEPGRAM_API_KEY}",
            "Content-Type": mime_type
        }
        params = {
            "model": "nova-2",
            "smart_format": "true"
        }

        async with httpx.AsyncClient() as http_client:
            try:
                response = await http_client.post(
                    url,
                    headers=headers,
                    params=params,
                    content=audio_bytes,
                    timeout=30.0
                )
                response.raise_for_status()
                data = response.json()
                
                # Dig down to transcript alternatives
                transcript = data["results"]["channels"][0]["alternatives"][0]["transcript"]
                logger.info("Deepgram HTTP API transcription successful.")
                return transcript or ""
            except Exception as http_err:
                logger.error("Deepgram REST API fallback failed: %s", str(http_err), exc_info=True)
                raise RuntimeError(f"Deepgram transcription failed: {str(http_err)}") from http_err
