"""Database tools for the LangGraph agent."""
from typing import List, Dict, Any
from backend.db_manager import db_manager
import logging

logger = logging.getLogger(__name__)


def list_tables_tool(connection_id: str) -> List[str]:
    """
    Get list of all tables in the database.
    
    Args:
        connection_id: Database connection ID
        
    Returns:
        List of table names
    """
    conn = db_manager.get_connection(connection_id)
    if not conn:
        raise ValueError(f"No connection found with ID: {connection_id}")
    
    try:
        tables = conn.get_table_names()
        logger.info(f"Found {len(tables)} tables in database")
        return tables
    except Exception as e:
        logger.error(f"Error listing tables: {str(e)}")
        raise


def get_schema_tool(connection_id: str, table_names: List[str]) -> Dict[str, Any]:
    """
    Get schema information for specified tables.
    
    Args:
        connection_id: Database connection ID
        table_names: List of table names to get schema for
        
    Returns:
        Dictionary mapping table names to their schema information
    """
    conn = db_manager.get_connection(connection_id)
    if not conn:
        raise ValueError(f"No connection found with ID: {connection_id}")
    
    try:
        schema_info = {}
        for table_name in table_names:
            schema = conn.get_table_schema(table_name)
            schema_info[table_name] = schema
        
        logger.info(f"Retrieved schema for {len(table_names)} tables")
        return schema_info
    except Exception as e:
        logger.error(f"Error getting schema: {str(e)}")
        raise


def execute_query_tool(connection_id: str, sql_query: str) -> Dict[str, Any]:
    """
    Execute a SQL query and return results.
    
    Args:
        connection_id: Database connection ID
        sql_query: SQL query to execute
        
    Returns:
        Dictionary with query results and metadata
    """
    conn = db_manager.get_connection(connection_id)
    if not conn:
        raise ValueError(f"No connection found with ID: {connection_id}")
    
    try:
        import time
        start_time = time.time()
        
        results = conn.execute_query(sql_query)
        
        execution_time = time.time() - start_time
        
        logger.info(f"Query executed successfully, returned {len(results)} rows in {execution_time:.2f}s")
        
        return {
            "results": results,
            "row_count": len(results),
            "execution_time": execution_time
        }
    except Exception as e:
        logger.error(f"Error executing query: {str(e)}")
        raise


def validate_sql_tool(sql_query: str) -> Dict[str, Any]:
    """
    Validate SQL query for safety (only allow SELECT statements).
    
    Args:
        sql_query: SQL query to validate
        
    Returns:
        Dictionary with validation result
    """
    sql_upper = sql_query.strip().upper()
    
    # Check if it's a SELECT statement
    if not sql_upper.startswith("SELECT"):
        return {
            "valid": False,
            "error": "Only SELECT queries are allowed for safety reasons"
        }
    
    # Check for dangerous keywords
    dangerous_keywords = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "CREATE", "TRUNCATE", "EXEC"]
    for keyword in dangerous_keywords:
        if keyword in sql_upper:
            return {
                "valid": False,
                "error": f"Query contains forbidden keyword: {keyword}"
            }
    
    return {
        "valid": True,
        "error": None
    }
