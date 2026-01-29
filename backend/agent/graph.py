"""LangGraph workflow definition for Text2SQL agent."""
from langgraph.graph import StateGraph, END
from backend.agent.state import AgentState
from backend.agent.nodes import (
    understand_query_node,
    retrieve_schema_node,
    generate_sql_node,
    validate_sql_node,
    execute_query_node,
    error_recovery_node
)
import logging

logger = logging.getLogger(__name__)


def should_retry(state: AgentState) -> str:
    """Determine if we should retry after an error."""
    if state.get("error") and state.get("retry_count", 0) < 2:
        return "retry"
    elif state.get("error"):
        return "end"
    else:
        return "continue"


def is_sql_valid(state: AgentState) -> str:
    """Check if SQL validation passed."""
    validation_result = state.get("validation_result", {})
    if validation_result.get("valid", False):
        return "valid"
    else:
        return "invalid"


def create_text2sql_graph():
    """Create and compile the Text2SQL LangGraph workflow."""
    
    # Initialize the graph
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("understand_query", understand_query_node)
    workflow.add_node("retrieve_schema", retrieve_schema_node)
    workflow.add_node("generate_sql", generate_sql_node)
    workflow.add_node("validate_sql", validate_sql_node)
    workflow.add_node("execute_query", execute_query_node)
    workflow.add_node("error_recovery", error_recovery_node)
    
    # Set entry point
    workflow.set_entry_point("understand_query")
    
    # Add edges
    workflow.add_edge("understand_query", "retrieve_schema")
    workflow.add_edge("retrieve_schema", "generate_sql")
    workflow.add_edge("generate_sql", "validate_sql")
    
    # Conditional edge after validation
    workflow.add_conditional_edges(
        "validate_sql",
        is_sql_valid,
        {
            "valid": "execute_query",
            "invalid": "error_recovery"
        }
    )
    
    # Conditional edge after error recovery
    workflow.add_conditional_edges(
        "error_recovery",
        should_retry,
        {
            "retry": "generate_sql",
            "end": END,
            "continue": END
        }
    )
    
    # Conditional edge after query execution (check for errors)
    workflow.add_conditional_edges(
        "execute_query",
        should_retry,
        {
            "retry": "error_recovery",
            "end": END,
            "continue": END
        }
    )
    
    # Compile the graph
    app = workflow.compile()
    
    logger.info("Text2SQL LangGraph workflow compiled successfully")
    
    return app


# Create the graph instance
text2sql_graph = create_text2sql_graph()
