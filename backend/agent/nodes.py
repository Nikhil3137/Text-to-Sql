"""Agent nodes for the LangGraph Text2SQL workflow."""
import os
from typing import Dict, Any
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage
from backend.agent.state import AgentState
from backend.db_manager import db_manager
from backend.agent.tools import (
    list_tables_tool,
    get_schema_tool,
    execute_query_tool,
    validate_sql_tool
)
from backend.agent.prompts import SQL_PREFIX, FEW_SHOT_EXAMPLES, ERROR_RECOVERY_PREFIX
import logging
import json

logger = logging.getLogger(__name__)

# Lazy initialization of Gemini LLM to ensure environment variables are loaded
_llm = None

def get_llm():
    """Get or initialize the Gemini LLM instance."""
    global _llm
    if _llm is None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY environment variable must be set")
        _llm = ChatGroq(
            model="llama-3.3-70b-versatile",
            temperature=0.1,
            groq_api_key=api_key,
            # base_url="https://api.groq.com/openai/v1"
        )
    return _llm


def understand_query_node(state: AgentState) -> Dict[str, Any]:
    """
    Analyze the user's natural language query and identify relevant tables.
    """
    logger.info("Understanding query and identifying relevant tables")
    
    user_query = state["user_query"]
    connection_id = state["connection_id"]
    
    # Get database type and query language
    from backend.db_manager import db_manager
    conn = db_manager.get_connection(connection_id)
    database_type = conn.database_type if conn else "unknown"
    query_language = conn.get_query_language() if conn else "SQL"
    
    # Get all tables
    try:
        all_tables = list_tables_tool(connection_id)
    except Exception as e:
        return {
            "error": f"Failed to list tables: {str(e)}",
            "database_type": database_type,
            "query_language": query_language,
            "reasoning_steps": [{
                "step": "understand_query",
                "description": "Failed to retrieve table list",
                "details": {"error": str(e)}
            }]
        }
    
    # Get basic schema info (column names only) for ALL tables to help with table selection
    table_hints = {}
    try:
        from backend.db_manager import db_manager
        conn = db_manager.get_connection(connection_id)
        if conn:
            for table in all_tables[:20]:  # Limit to first 20 tables to avoid overwhelming the LLM
                try:
                    schema = conn.get_table_schema(table)
                    # Extract just column names for hints
                    column_names = [col['name'] for col in schema.get('columns', [])]
                    table_hints[table] = column_names[:10]  # First 10 columns
                except:
                    pass
    except Exception as e:
        logger.warning(f"Could not fetch table hints: {str(e)}")
    
    # Format table hints for prompt
    table_list_with_hints = []
    for table in all_tables:
        if table in table_hints:
            cols = ", ".join(table_hints[table])
            table_list_with_hints.append(f"{table} (columns: {cols})")
        else:
            table_list_with_hints.append(table)
    
    # Use LLM to identify relevant tables
    system_prompt = f"""You are a SQL expert. Given a natural language query and a list of available tables with their columns, 
identify which tables are most relevant to answer the query.

Available tables:
{chr(10).join(table_list_with_hints)}

**Important Rules**:
1. Look at column names to understand what each table contains. For example:
   - If user asks for "tenants" and you see a table with columns like "role", "user_type", that table likely contains tenant data.
   - If user asks for "properties" and you see "property_id", "address", that's likely the right table.
2. If you see duplicate/similar table names, prefer the one with the clearer naming convention.
3. Focus on tables that directly relate to the user's question.
4. Include the main entity table (e.g., "users" for "tenants", "properties" for "buildings").

Respond with ONLY a JSON array of relevant table names. 
Example: ["table1", "table2"]"""
    
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"Query: {user_query}")
    ]
    
    try:
        response = get_llm().invoke(messages)
        # Parse the response to get table names
        relevant_tables = json.loads(response.content.strip())
        
        # Ensure all identified tables exist
        relevant_tables = [t for t in relevant_tables if t in all_tables]
        
        # If no tables identified, use all tables
        if not relevant_tables:
            relevant_tables = all_tables
        
        logger.info(f"Identified {len(relevant_tables)} relevant tables: {relevant_tables}")
        
        return {
            "all_tables": all_tables,
            "relevant_tables": relevant_tables,
            "database_type": database_type,
            "query_language": query_language,
            "messages": messages + [response],
            "reasoning_steps": [{
                "step": "understand_query",
                "description": f"Identified {len(relevant_tables)} relevant tables for {database_type} database",
                "details": {"tables": relevant_tables, "database_type": database_type}
            }]
        }
    except Exception as e:
        logger.warning(f"Failed to identify tables with LLM, using all tables: {str(e)}")
        return {
            "all_tables": all_tables,
            "relevant_tables": all_tables,
            "reasoning_steps": [{
                "step": "understand_query",
                "description": "Using all available tables",
                "details": {"tables": all_tables}
            }]
        }


def retrieve_schema_node(state: AgentState) -> Dict[str, Any]:
    """
    Retrieve schema information for relevant tables.
    """
    logger.info("Retrieving schema for relevant tables")
    
    connection_id = state["connection_id"]
    relevant_tables = state["relevant_tables"]
    
    try:
        schema_info = get_schema_tool(connection_id, relevant_tables)
        
        return {
            "schema_info": schema_info,
            "reasoning_steps": [{
                "step": "retrieve_schema",
                "description": f"Retrieved schema for {len(relevant_tables)} tables",
                "details": {"table_count": len(relevant_tables)}
            }]
        }
    except Exception as e:
        return {
            "error": f"Failed to retrieve schema: {str(e)}",
            "reasoning_steps": [{
                "step": "retrieve_schema",
                "description": "Failed to retrieve schema",
                "details": {"error": str(e)}
            }]
        }


def generate_sql_node(state: AgentState) -> Dict[str, Any]:
    """
    Generate SQL query using Gemini LLM.
    """
    logger.info("Generating SQL query")
    
    user_query = state["user_query"]
    schema_info = state["schema_info"]
    
    # Format schema for prompt
    schema_text = ""
    for table_name, table_schema in schema_info.items():
        columns = ", ".join([f"{col['name']} ({col['type']})" for col in table_schema["columns"]])
        
        # Add row count
        row_count = table_schema.get("row_count", 0)
        row_count_text = f" [{row_count} rows]" if row_count > 0 else ""
        
        # Add Foreign Keys info
        fks = table_schema.get("foreign_keys", [])
        fk_text = ""
        if fks:
            fk_list = [f"{fk['constrained_columns']} -> {fk['referred_table']}.{fk['referred_columns']}" for fk in fks]
            fk_text = f"\nForeign Keys: {', '.join(fk_list)}"
            
        # Add Sample Data info
        samples = table_schema.get("sample_rows", [])
        sample_text = ""
        if samples:
            sample_text = "\nSample Data (3 rows):\n"
            for row in samples:
                sample_text += f"{str(row)}\n"
        
        schema_text += f"\nTable: {table_name}{row_count_text}\nColumns: {columns}{fk_text}{sample_text}\n"
    
    # Get database type and query language
    database_type = state.get("database_type", "unknown")
    query_language = state.get("query_language", "SQL")
    
    # Check if this is a retry to fix an error
    current_error = state.get("error")
    failed_query = state.get("generated_sql")
    
    if current_error and failed_query:
        logger.info(f"Regenerating SQL to fix error: {current_error}")
        system_prompt = ERROR_RECOVERY_PREFIX.format(
            user_query=user_query,
            failed_query=failed_query,
            error_message=current_error
        )
        # Add schema context to recovery prompt as well
        system_prompt += f"\n\nDatabase Schema:\n{schema_text}"
        
        step_description = f"Fixing SQL query based on error: {current_error}"
    else:
        # Standard generation
        # Adapt prompt based on database type
        if query_language == "SQL":
            system_prompt = SQL_PREFIX.format(schema_text=schema_text) + FEW_SHOT_EXAMPLES
        else:
            # Fallback for non-SQL (keep existing logic or simple prompt)
            system_prompt = f"""You are an expert {query_language} query generator. 
            Schema: {schema_text}
            Question: {user_query}
            Return valid {query_language} query only."""

        step_description = f"Generated {query_language} query using Gemini"
    
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"Question: {user_query}")
    ]
    
    try:
        response = get_llm().invoke(messages)
        sql_query = response.content.strip()
        
        # Clean up the query
        if sql_query.startswith("```"):
            lines = sql_query.split("\n")
            sql_query = "\n".join(lines[1:-1]) if len(lines) > 2 else sql_query
        sql_query = sql_query.replace("```sql", "").replace("```", "").strip()
        
        logger.info(f"Generated {query_language} query: {sql_query}")
        
        return {
            "generated_sql": sql_query,
            "error": None,  # clear any previous error
            "messages": state.get("messages", []) + messages + [response],
            "reasoning_steps": [{
                "step": "generate_sql",
                "description": step_description,
                "details": {"sql": sql_query, "query_language": query_language}
            }]
        }
    except Exception as e:
        return {
            "error": f"Failed to generate SQL: {str(e)}",
            "reasoning_steps": [{
                "step": "generate_sql",
                "description": "Failed to generate SQL",
                "details": {"error": str(e)}
            }]
        }


def validate_sql_node(state: AgentState) -> Dict[str, Any]:
    """
    Validate the generated SQL query for safety.
    """
    logger.info("Validating SQL query")
    
    sql_query = state["generated_sql"]
    
    if not sql_query:
        return {
            "validation_result": {"valid": False, "error": "No SQL query generated"},
            "reasoning_steps": [{
                "step": "validate_sql",
                "description": "Validation failed: No SQL query",
                "details": {}
            }]
        }
    
    validation_result = validate_sql_tool(sql_query)
    
    return {
        "validation_result": validation_result,
        "reasoning_steps": [{
            "step": "validate_sql",
            "description": "SQL validation " + ("passed" if validation_result["valid"] else "failed"),
            "details": validation_result
        }]
    }


def execute_query_node(state: AgentState) -> Dict[str, Any]:
    """
    Execute the validated SQL query.
    """
    logger.info("Executing SQL query")
    
    connection_id = state["connection_id"]
    sql_query = state["generated_sql"]
    
    try:
        result = execute_query_tool(connection_id, sql_query)
        
        return {
            "query_result": result["results"],
            "row_count": result["row_count"],
            "execution_time": result["execution_time"],
            "reasoning_steps": [{
                "step": "execute_query",
                "description": f"Query executed successfully, returned {result['row_count']} rows",
                "details": {
                    "row_count": result["row_count"],
                    "execution_time": result["execution_time"]
                }
            }]
        }
    except Exception as e:
        return {
            "error": f"Query execution failed: {str(e)}",
            "reasoning_steps": [{
                "step": "execute_query",
                "description": "Query execution failed",
                "details": {"error": str(e)}
            }]
        }


def error_recovery_node(state: AgentState) -> Dict[str, Any]:
    """
    Attempt to recover from errors by regenerating SQL.
    """
    logger.info("Attempting error recovery")
    
    retry_count = state.get("retry_count", 0)
    error = state.get("error", "")
    
    if retry_count >= 2:
        return {
            "reasoning_steps": [{
                "step": "error_recovery",
                "description": "Max retries reached, giving up",
                "details": {"retry_count": retry_count}
            }]
        }
    
    # Increment retry count
    return {
        "retry_count": retry_count + 1,
        # "error": None,  <-- REMOVED: Keep error in state so generate_sql can see it!
        "reasoning_steps": [{
            "step": "error_recovery",
            "description": f"Retrying (attempt {retry_count + 1})",
            "details": {"previous_error": error}
        }]
    }
