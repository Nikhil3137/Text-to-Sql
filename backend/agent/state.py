"""Agent state definition for LangGraph workflow."""
from typing import TypedDict, List, Optional, Dict, Any, Annotated
from langchain_core.messages import BaseMessage
import operator


class AgentState(TypedDict):
    """State for the Text2SQL agent workflow."""
    
    # Input
    user_query: str
    connection_id: str
    database_type: Optional[str]  # 'sqlite', 'mongodb', 'redis', etc.
    query_language: Optional[str]  # 'SQL', 'MQL', 'CQL', 'Redis'
    
    # Messages for LLM conversation
    messages: Annotated[List[BaseMessage], operator.add]
    
    # Schema and table information
    all_tables: List[str]
    relevant_tables: List[str]
    schema_info: Dict[str, Any]
    
    # Query generation (SQL, MQL, CQL, etc.)
    generated_sql: Optional[str]  # Can be SQL, MQL, CQL, Redis command, etc.
    validation_result: Dict[str, Any]  # {"valid": bool, "error": str}
    
    # Query execution
    query_result: Optional[List[Dict[str, Any]]]
    row_count: Optional[int]
    execution_time: Optional[float]
    
    # Reasoning and error handling
    reasoning_steps: Annotated[List[Dict[str, Any]], operator.add]
    error: Optional[str]
    retry_count: int
