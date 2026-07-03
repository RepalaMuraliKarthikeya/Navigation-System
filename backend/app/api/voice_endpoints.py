from fastapi import APIRouter, UploadFile, File, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from backend.app.speech.deepgram_service import DeepgramService
from backend.app.speech.elevenlabs_service import ElevenLabsService
from backend.app.utils.logging import get_logger

logger = get_logger("backend.api.voice_endpoints")

router = APIRouter(prefix="/voice", tags=["Speech Services"])
deepgram_service = DeepgramService()
elevenlabs_service = ElevenLabsService()

# ------------------------------------------------------------------------------
# Pydantic Schemas
# ------------------------------------------------------------------------------
class SynthesizeRequest(BaseModel):
    text: str = Field(..., min_length=1, description="The plain text content to convert to audio stream")

# ------------------------------------------------------------------------------
# API Routes
# ------------------------------------------------------------------------------
@router.post(
    "/transcribe",
    summary="Transcribe uploaded audio file",
    description="Accepts pre-recorded audio files (WAV, MP3, WEBM, etc.) and returns text using Deepgram."
)
async def transcribe_audio_file(file: UploadFile = File(...)):
    # Validate extension type (for basic safety)
    file_name = file.filename
    logger.info("Received audio file for transcription: %s", file_name)
    
    # Read audio bytes
    try:
        audio_content = await file.read()
        mime_type = file.content_type or "audio/wav"
        
        # Call Deepgram service
        transcript = await deepgram_service.transcribe_audio(audio_content, mime_type)
        return {
            "file_name": file_name,
            "transcript": transcript
        }
    except ValueError as val_err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(val_err)
        )
    except Exception as exc:
        logger.error("Audio transcription failed: %s", str(exc), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Transcription failed: {str(exc)}"
        )

@router.post(
    "/synthesize",
    summary="Convert text to streaming audio response",
    description="Synthesizes text into a stream of MPEG audio chunks in real time using ElevenLabs."
)
async def synthesize_text_to_stream(request: SynthesizeRequest):
    logger.info("Received request to synthesize text of length: %d", len(request.text))
    
    # Pre-check credentials to return a clean JSON error rather than closing connection mid-stream
    if not elevenlabs_service.settings.has_elevenlabs_credentials:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="ELEVENLABS_API_KEY is not configured in settings."
        )
        
    try:
        # Obtain async generator of audio chunks
        audio_generator = elevenlabs_service.stream_text_to_speech(request.text)
        
        # Return StreamingResponse carrying MPEG audio stream
        return StreamingResponse(
            audio_generator,
            media_type="audio/mpeg",
            headers={
                "Content-Disposition": "attachment; filename=synthesized_voice.mp3"
            }
        )
    except ValueError as val_err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(val_err)
        )
    except Exception as exc:
        logger.error("Audio synthesis streaming failed: %s", str(exc), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Synthesis failed: {str(exc)}"
        )
