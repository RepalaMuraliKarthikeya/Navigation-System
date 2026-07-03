from langgraph.graph import StateGraph, START, END
from typing import Dict, Any

from backend.app.agents.state import AgentState
from backend.app.agents.nodes import (
    input_validation_node,
    retrieval_node,
    context_analyzer_node,
    reasoning_node,
    recommendation_node,
    response_formatter_node,
    safety_checker_node
)
from backend.app.utils.logging import get_logger

logger = get_logger("backend.agents.graph")

# ------------------------------------------------------------------------------
# Conditional Routing Functions
# ------------------------------------------------------------------------------
def route_after_validation(state: AgentState) -> str:
    """
    Determines whether to proceed to context retrieval or end the workflow early 
    if the input query is invalid.
    """
    result = state.get("validation_result", {})
    if result.get("is_valid", True):
        logger.info("Validation passed. Routing flow to 'retrieval' node.")
        return "retrieval"
    else:
        logger.warning("Validation failed: %s. Routing directly to END.", result.get("reason"))
        return END

def route_after_safety(state: AgentState) -> str:
    """
    Determines whether to complete the flow or route to a safety fallback node 
    if the safety checker flags the formatted response.
    """
    result = state.get("safety_result", {})
    if result.get("is_safe", True):
        logger.info("Safety check passed. Routing flow to END.")
        return END
    else:
        logger.warning("Safety violation detected: %s. Routing to safety handler.", result.get("reason"))
        return "handle_unsafe_response"

# ------------------------------------------------------------------------------
# Fallback Node
# ------------------------------------------------------------------------------
async def handle_unsafe_response(state: AgentState) -> Dict[str, Any]:
    """
    Fallback node executed when safety checks fail, replacing toxic or sensitive 
    outputs with a generic, safe response.
    """
    logger.info("Executing safety violation handler...")
    return {
        "formatted_response": "I apologize, but my safety filters flagged the generated response. I cannot answer this query.",
        "current_step": "handle_unsafe_response"
    }

# ------------------------------------------------------------------------------
# Graph Compilation
# ------------------------------------------------------------------------------
# Instantiate StateGraph with our custom State schema
workflow = StateGraph(AgentState)

# 1. Add all agent nodes
workflow.add_node("input_validation", input_validation_node)
workflow.add_node("retrieval", retrieval_node)
workflow.add_node("context_analyzer", context_analyzer_node)
workflow.add_node("reasoning", reasoning_node)
workflow.add_node("recommendation", recommendation_node)
workflow.add_node("response_formatter", response_formatter_node)
workflow.add_node("safety_checker", safety_checker_node)
workflow.add_node("handle_unsafe_response", handle_unsafe_response)

# 2. Add edges and conditional paths
workflow.add_edge(START, "input_validation")

workflow.add_conditional_edges(
    "input_validation",
    route_after_validation,
    {
        "retrieval": "retrieval",
        END: END
    }
)

# Linear execution path
workflow.add_edge("retrieval", "context_analyzer")
workflow.add_edge("context_analyzer", "reasoning")
workflow.add_edge("reasoning", "recommendation")
workflow.add_edge("recommendation", "response_formatter")
workflow.add_edge("response_formatter", "safety_checker")

# Conditional path after safety review
workflow.add_conditional_edges(
    "safety_checker",
    route_after_safety,
    {
        END: END,
        "handle_unsafe_response": "handle_unsafe_response"
    }
)

workflow.add_edge("handle_unsafe_response", END)

# Compile the workflow graph
compiled_graph = workflow.compile()
logger.info("LangGraph agent workflow successfully compiled.")
