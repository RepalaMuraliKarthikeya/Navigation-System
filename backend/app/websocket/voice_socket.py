import json
import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import Dict, Any

from backend.app.config.config import get_settings
from backend.app.utils.logging import get_logger
from backend.app.agents.graph import compiled_graph
from backend.app.speech.elevenlabs_service import ElevenLabsService

logger = get_logger("backend.websocket.voice_socket")

router = APIRouter(prefix="/ws", tags=["WebSockets"])
elevenlabs_service = ElevenLabsService()
settings = get_settings()

@router.websocket("/voice")
async def voice_websocket_endpoint(websocket: WebSocket):
    """
    Bi-directional WebSocket endpoint handling real-time microphone streaming, 
    agentic reasoning state updates, and synthesized audio stream delivery.
    """
    await websocket.accept()
    logger.info("Duplex voice WebSocket connection established.")

    try:
        while True:
            # Wait for any incoming payload (binary audio or control text)
            message = await websocket.receive()
            
            # Handle incoming binary audio data (microphone input stream)
            if "bytes" in message:
                audio_chunk = message["bytes"]
                # In production: forward audio_chunk to Deepgram live streaming WS.
                # In dev mode, we consume it silently. Real-time STT handles this context.
                logger.debug("Received binary audio frame from client microphone (%d bytes)", len(audio_chunk))
                continue
                
            # Handle incoming JSON control packets
            elif "text" in message:
                raw_text = message["text"]
                try:
                    data = json.loads(raw_text)
                except json.JSONDecodeError:
                    logger.warning("Received invalid non-JSON text message: %s", raw_text)
                    await websocket.send_json({"type": "error", "message": "Text payload must be JSON."})
                    continue
                    
                msg_type = data.get("type")
                logger.info("Received control event: %s", msg_type)

                if msg_type == "start_session":
                    await websocket.send_json({
                        "type": "status",
                        "status": "session_started",
                        "mode": "live" if settings.has_openai_credentials else "mock"
                    })
                    
                elif msg_type == "stop_speaking":
                    # Client finished streaming audio. Trigger transcription and agents.
                    user_query = data.get("text", "What does this platform do?").strip()
                    logger.info("Speech completion event triggered. Query text: '%s'", user_query)
                    
                    # 1. Send final confirmed transcript back to client
                    await websocket.send_json({
                        "type": "transcript", 
                        "text": user_query, 
                        "is_final": True
                    })
                    
                    # 2. Trigger LangGraph agents cognitive pipeline
                    await websocket.send_json({"type": "agent_start"})
                    
                    response_text = ""
                    if not settings.has_openai_credentials:
                        logger.warning("Bypassing Agent execution: OpenAI API key is missing. Running in Mock Mode.")
                        # Simulate agent updates with artificial delays
                        await websocket.send_json({"type": "agent_update", "step": "input_validation"})
                        await asyncio.sleep(0.3)
                        await websocket.send_json({"type": "agent_update", "step": "retrieval"})
                        await asyncio.sleep(0.3)
                        await websocket.send_json({"type": "agent_update", "step": "response_formatter"})
                        await asyncio.sleep(0.2)
                        
                        response_text = "You are running in sandbox mock mode. Please set your OpenAI API key in the environment to activate agent capabilities."
                    else:
                        # Invoke the actual compiled LangGraph
                        try:
                            await websocket.send_json({"type": "agent_update", "step": "processing"})
                            
                            initial_state = {
                                "user_query": user_query,
                                "chat_history": [],
                                "retrieved_context": [],
                                "validation_result": {"is_valid": True, "reason": ""},
                                "reasoning_output": "",
                                "recommendation_output": "",
                                "formatted_response": "",
                                "safety_result": {"is_safe": True, "reason": ""},
                                "current_step": "start",
                                "error": ""
                            }
                            
                            final_state = await compiled_graph.ainvoke(initial_state)
                            response_text = final_state.get("formatted_response", "")
                            
                            # Check validation status
                            validation = final_state.get("validation_result", {})
                            if not validation.get("is_valid", True):
                                response_text = f"Sorry, validation failed. {validation.get('reason', '')}"
                                
                        except Exception as graph_err:
                            logger.error("Agent graph execution failed: %s", str(graph_err), exc_info=True)
                            await websocket.send_json({"type": "agent_error", "message": str(graph_err)})
                            response_text = "I encountered an error executing my reasoning steps."

                    await websocket.send_json({
                        "type": "agent_response", 
                        "text": response_text
                    })
                    
                    # 3. Stream Speech audio output chunks back to client
                    await websocket.send_json({"type": "audio_start"})
                    
                    if not settings.has_elevenlabs_credentials:
                        logger.warning("Bypassing ElevenLabs TTS: API key is missing. Streaming mock audio packets.")
                        # Send 3 mock binary audio blocks
                        for i in range(1, 4):
                            await websocket.send_bytes(f"mock-audio-chunk-{i}-data-bytes".encode("utf-8"))
                            await asyncio.sleep(0.15)
                    else:
                        try:
                            # Stream actual ElevenLabs voice chunks
                            audio_generator = elevenlabs_service.stream_text_to_speech(response_text)
                            async for chunk in audio_generator:
                                await websocket.send_bytes(chunk)
                        except Exception as tts_err:
                            logger.error("ElevenLabs streaming failed: %s", str(tts_err), exc_info=True)
                            await websocket.send_json({"type": "audio_error", "message": str(tts_err)})
                            
                    await websocket.send_json({"type": "audio_end"})
                    
                else:
                    logger.warning("Unknown JSON control event type: %s", msg_type)

    except WebSocketDisconnect:
        logger.info("Voice WebSocket disconnected by client.")
    except RuntimeError as run_err:
        if "disconnect" in str(run_err):
            logger.info("Voice WebSocket connection closed by client.")
        else:
            logger.error("WebSocket runtime error occurred: %s", str(run_err), exc_info=True)
    except Exception as exc:
        logger.error("WebSocket session encountered an exception: %s", str(exc), exc_info=True)
        try:
            await websocket.send_json({"type": "error", "message": str(exc)})
        except Exception:
            pass
