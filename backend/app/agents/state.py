from typing import TypedDict, List, Dict, Any

class AgentState(TypedDict):
    """
    Schema representing the state maintained across the multi-agent graph workflow.
    Each node/agent reads from this state and returns values to update specific fields.
    """
    # Primary Inputs
    user_query: str                         # Raw text input from the user (microphone transcript)
    chat_history: List[Dict[str, str]]      # Summary or log of previous dialogue turns: [{"role": "user"|"assistant", "content": "..."}]
    
    # Retrieval Augmented Context
    retrieved_context: List[str]            # Documents/segments retrieved from FAISS
    
    # Pipeline Intermediaries & Agent Outputs
    validation_result: Dict[str, Any]       # Output of Input Validation: {"is_valid": bool, "reason": str}
    reasoning_output: str                   # Analytical reasoning draft compiled by Reasoning Agent
    recommendation_output: str              # Output answer drafted by Recommendation Agent
    formatted_response: str                 # Conversational, TTS-optimized text output from Response Formatter
    safety_result: Dict[str, Any]           # Output of Safety Checker: {"is_safe": bool, "reason": str}
    
    # Flow Control & Debug logs
    current_step: str                       # Name of the active/last node run in the sequence
    error: str                              # Holds exception descriptions if any node encounters a failure
