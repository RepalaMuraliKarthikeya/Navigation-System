from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

from backend.app.agents.graph import compiled_graph
from backend.app.utils.logging import get_logger

logger = get_logger("backend.api.chat_endpoints")

router = APIRouter(prefix="/chat", tags=["Agentic Chat"])

# ------------------------------------------------------------------------------
# Pydantic Schemas
# ------------------------------------------------------------------------------
class ChatMessage(BaseModel):
    role: str = Field(..., description="Role of the speaker: 'user' or 'assistant'")
    content: str = Field(..., description="Content of the message")

class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1, description="The user query (e.g. speech transcription)")
    chat_history: Optional[List[ChatMessage]] = Field(default=None, description="Previous session conversation history")

class ChatResponse(BaseModel):
    response: str = Field(..., description="The final formatted voice-ready text response")
    is_valid: bool = Field(..., description="True if the input validation checker approved the query")
    validation_reason: Optional[str] = Field(None, description="The reason for rejection if validation failed")
    is_safe: bool = Field(..., description="True if safety validation checker approved the output")
    safety_reason: Optional[str] = Field(None, description="The reason if safety checker flagged the output")
    retrieved_chunks: List[str] = Field(..., description="Retrieved documents used to ground the answers")
    diagnostics: Dict[str, Any] = Field(..., description="Intermediate agent logs for debugging and enterprise auditing")

# ------------------------------------------------------------------------------
# API Routes
# ------------------------------------------------------------------------------
@router.post(
    "/query", 
    response_model=ChatResponse,
    summary="Submit query to LangGraph agents",
    description="Submits the query to the multi-agent cognitive loop. Evaluates input, retrieves documents, reasons, formats, and checks safety."
)
async def submit_chat_query(request: ChatRequest):
    logger.info("Received chat query request. Character count: %d", len(request.query))
    
    # Map chat history list to list of dicts for AgentState
    history_dicts = []
    if request.chat_history:
        history_dicts = [{"role": msg.role, "content": msg.content} for msg in request.chat_history]
        
    # Construct initial graph state
    initial_state = {
        "user_query": request.query,
        "chat_history": history_dicts,
        "retrieved_context": [],
        "validation_result": {"is_valid": True, "reason": ""},
        "reasoning_output": "",
        "recommendation_output": "",
        "formatted_response": "",
        "safety_result": {"is_safe": True, "reason": ""},
        "current_step": "start",
        "error": ""
    }
    
    try:
        # Asynchronously execute the compiled LangGraph agent workflow
        logger.info("Invoking compiled LangGraph workflow...")
        final_state = await compiled_graph.ainvoke(initial_state)
        logger.info("LangGraph workflow completed successfully at node: %s", final_state.get("current_step"))
        
        # Build structured API response
        validation = final_state.get("validation_result", {"is_valid": True, "reason": ""})
        safety = final_state.get("safety_result", {"is_safe": True, "reason": ""})
        
        # If input validation failed, we return the validation error as the response
        final_response = final_state.get("formatted_response", "")
        if not validation.get("is_valid", True):
            final_response = f"Sorry, I cannot process that request. {validation.get('reason', '')}"
            
        return ChatResponse(
            response=final_response,
            is_valid=validation.get("is_valid", True),
            validation_reason=validation.get("reason"),
            is_safe=safety.get("is_safe", True),
            safety_reason=safety.get("reason"),
            retrieved_chunks=final_state.get("retrieved_context", []),
            diagnostics={
                "reasoning_output": final_state.get("reasoning_output", ""),
                "recommendation_output": final_state.get("recommendation_output", ""),
                "last_step": final_state.get("current_step", ""),
                "error": final_state.get("error", "")
            }
        )
        
    except Exception as exc:
        logger.error("LangGraph execution failed: %s", str(exc), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Agent workflow execution failed: {str(exc)}"
        )
