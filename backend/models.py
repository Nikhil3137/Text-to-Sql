"""Pydantic models for API requests and responses."""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class ConnectionRequest(BaseModel):
    """Request to connect to a database."""
    connection_string: str = Field(..., description="Database connection string (SQLite, PostgreSQL, MySQL)")
    name: Optional[str] = Field(None, description="Optional name for this connection")


class ConnectionResponse(BaseModel):
    """Response after connecting to a database."""
    connection_id: str = Field(..., description="Unique identifier for this connection")
    status: str = Field(..., description="Connection status (connected/failed)")
    database_type: str = Field(..., description="Type of database (sqlite/postgresql/mysql/mongodb/redis/cassandra)")
    query_language: Optional[str] = Field(None, description="Query language used (SQL/MQL/CQL/Redis)")
    table_count: int = Field(..., description="Number of tables in the database")
    message: Optional[str] = Field(None, description="Additional information or error message")
    
    # Database analysis fields
    database_domain: Optional[str] = Field(None, description="Detected domain (E-commerce, HR, Sales, etc.)")
    database_description: Optional[str] = Field(None, description="Natural language description of database")
    suggested_queries: Optional[List[Dict[str, str]]] = Field(None, description="Smart query suggestions")
    key_metrics: Optional[List[str]] = Field(None, description="Available key metrics")
    capabilities: Optional[List[str]] = Field(None, description="What user can do with this database")
    table_statistics: Optional[List[Dict[str, Any]]] = Field(None, description="Table statistics, e.g., row counts per table")


class QueryRequest(BaseModel):
    """Request to execute a natural language query."""
    query: str = Field(..., description="Natural language query")
    connection_id: str = Field(..., description="Connection ID to query against")


class ReasoningStep(BaseModel):
    """A single reasoning step in the agent's workflow."""
    step: str = Field(..., description="Step name")
    description: str = Field(..., description="What happened in this step")
    details: Optional[Dict[str, Any]] = Field(None, description="Additional details")


class QueryResponse(BaseModel):
    """Response after executing a query."""
    success: bool = Field(..., description="Whether the query was successful")
    sql: Optional[str] = Field(None, description="Generated SQL query")
    query_language: Optional[str] = Field(None, description="Query language used (SQL/MQL/CQL/Redis)")
    
    # Natural language fields for HITL
    natural_summary: Optional[str] = Field(None, description="Human-friendly summary of what was found")
    approval_message: Optional[str] = Field(None, description="Message asking for user approval")
    suggested_actions: Optional[List[str]] = Field(None, description="Suggested next actions")
    visualization_prompt: Optional[str] = Field(None, description="Prompt asking if user wants visualization")
    
    # Results
    results: Optional[List[Dict[str, Any]]] = Field(None, description="Query results as list of dictionaries")
    row_count: Optional[int] = Field(None, description="Number of rows returned")
    execution_time: Optional[float] = Field(None, description="Query execution time in seconds")
    
    # Visualization
    chart_config: Optional[Dict[str, Any]] = Field(None, description="Plotly chart configuration")
    chart_type: Optional[str] = Field(None, description="Type of chart (bar/line/pie/scatter/histogram)")
    
    # Reasoning and errors
    reasoning_steps: List[ReasoningStep] = Field(default_factory=list, description="Agent reasoning steps")
    error: Optional[str] = Field(None, description="Error message if query failed")


class TableInfo(BaseModel):
    """Information about a database table."""
    name: str = Field(..., description="Table name")
    columns: List[Dict[str, str]] = Field(..., description="List of columns with name and type")
    row_count: Optional[int] = Field(None, description="Approximate number of rows")


class SchemaInfo(BaseModel):
    """Database schema information."""
    connection_id: str = Field(..., description="Connection ID")
    database_type: str = Field(..., description="Type of database")
    tables: List[TableInfo] = Field(..., description="List of tables in the database")


class DisconnectResponse(BaseModel):
    """Response after disconnecting from a database."""
    success: bool = Field(..., description="Whether disconnection was successful")
    message: str = Field(..., description="Status message")
