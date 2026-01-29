"""SQL database adapter using SQLAlchemy."""
from typing import Dict, List, Any, Optional
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
import logging

from backend.adapters.base_adapter import DatabaseAdapter

logger = logging.getLogger(__name__)


class SQLAdapter(DatabaseAdapter):
    """Adapter for SQL databases (SQLite, PostgreSQL, MySQL, etc.)."""
    
    def __init__(self, connection_id: str, connection_string: str, name: Optional[str] = None):
        super().__init__(connection_id, connection_string, name)
        self.engine: Optional[Engine] = None
    
    def connect(self) -> bool:
        """Establish connection to the SQL database."""
        try:
            self.engine = create_engine(self.connection_string, pool_pre_ping=True)
            # Test connection
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            
            # Detect database type
            self.database_type = self.engine.dialect.name
            logger.info(f"Connected to {self.database_type} database: {self.connection_id}")
            return True
        except SQLAlchemyError as e:
            logger.error(f"Failed to connect to SQL database: {str(e)}")
            return False
    
    def disconnect(self):
        """Close database connection."""
        if self.engine:
            self.engine.dispose()
            logger.info(f"Disconnected from database: {self.connection_id}")
    
    def get_table_names(self) -> List[str]:
        """Get list of all table names in the database."""
        if not self.engine:
            raise RuntimeError("Database not connected")
        
        inspector = inspect(self.engine)
        return inspector.get_table_names()
    
    def get_table_schema(self, table_name: str) -> Dict[str, Any]:
        """Get schema information for a specific table."""
        if not self.engine:
            raise RuntimeError("Database not connected")
        
        inspector = inspect(self.engine)
        columns = inspector.get_columns(table_name)
        
        # Get foreign keys
        foreign_keys = inspector.get_foreign_keys(table_name)
        
        # Get sample rows
        sample_rows = []
        try:
            with self.engine.connect() as conn:
                # Safe query for sample data
                query = text(f"SELECT * FROM {table_name} LIMIT 3")
                result = conn.execute(query)
                if result.returns_rows:
                    columns_names = result.keys()
                    # Convert to list of dicts, converting non-serializable types to str
                    for row in result.fetchall():
                        row_dict = {}
                        for col, val in zip(columns_names, row):
                            # Convert bytes/binary to string placeholder
                            if isinstance(val, (bytes, bytearray)):
                                row_dict[col] = "<BINARY>"
                            else:
                                row_dict[col] = str(val) if val is not None else None
                        sample_rows.append(row_dict)
        except Exception as e:
            logger.warning(f"Could not fetch sample data for {table_name}: {str(e)}")

        # Get row count for context
        row_count = 0
        try:
            row_count = self.get_table_row_count(table_name)
        except Exception as e:
            logger.warning(f"Could not get row count for {table_name}: {str(e)}")

        return {
            "name": table_name,
            "columns": [
                {
                    "name": col["name"],
                    "type": str(col["type"]),
                    "nullable": col.get("nullable", True),
                    "primary_key": col.get("primary_key", False)
                }
                for col in columns
            ],
            "foreign_keys": [
                {
                    "constrained_columns": fk["constrained_columns"],
                    "referred_table": fk["referred_table"],
                    "referred_columns": fk["referred_columns"]
                }
                for fk in foreign_keys
            ],
            "sample_rows": sample_rows,
            "row_count": row_count
        }
    
    def get_full_schema(self) -> List[Dict[str, Any]]:
        """Get schema information for all tables."""
        table_names = self.get_table_names()
        return [self.get_table_schema(table) for table in table_names]
    
    def execute_query(self, query: str, limit: int = 1000) -> List[Dict[str, Any]]:
        """Execute a SQL query and return results."""
        if not self.engine:
            raise RuntimeError("Database not connected")
        
        try:
            with self.engine.connect() as conn:
                # Add LIMIT if not present (for safety)
                if "LIMIT" not in query.upper() and "SELECT" in query.upper():
                    query = f"{query.rstrip(';')} LIMIT {limit}"
                
                result = conn.execute(text(query))
                
                # Convert to list of dictionaries
                if result.returns_rows:
                    columns = result.keys()
                    rows = [dict(zip(columns, row)) for row in result.fetchall()]
                    return rows
                else:
                    return []
        except SQLAlchemyError as e:
            logger.error(f"Query execution failed: {str(e)}")
            raise
    
    def validate_query(self, query: str) -> Dict[str, Any]:
        """Validate SQL query for safety (only allow SELECT statements)."""
        sql_upper = query.strip().upper()
        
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
    
    def get_query_language(self) -> str:
        """Get the query language used by this adapter."""
        return "SQL"
    
    def get_table_row_count(self, table_name: str) -> int:
        """Get approximate row count for a table."""
        try:
            query = f"SELECT COUNT(*) as count FROM {table_name}"
            result = self.execute_query(query)
            return result[0]["count"] if result else 0
        except Exception as e:
            logger.warning(f"Could not get row count for {table_name}: {str(e)}")
            return 0
