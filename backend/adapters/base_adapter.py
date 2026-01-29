"""Base adapter interface for all database types."""
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional


class DatabaseAdapter(ABC):
    """Abstract base class for database adapters."""
    
    def __init__(self, connection_id: str, connection_string: str, name: Optional[str] = None):
        self.connection_id = connection_id
        self.connection_string = connection_string
        self.name = name or connection_id
        self.database_type: Optional[str] = None
    
    @abstractmethod
    def connect(self) -> bool:
        """
        Establish connection to the database.
        
        Returns:
            bool: True if connection successful, False otherwise
        """
        pass
    
    @abstractmethod
    def disconnect(self):
        """Close database connection."""
        pass
    
    @abstractmethod
    def get_table_names(self) -> List[str]:
        """
        Get list of all tables/collections in the database.
        
        Returns:
            List of table/collection names
        """
        pass
    
    @abstractmethod
    def get_table_schema(self, table_name: str) -> Dict[str, Any]:
        """
        Get schema information for a specific table/collection.
        
        Args:
            table_name: Name of the table/collection
            
        Returns:
            Dictionary with schema information
        """
        pass
    
    @abstractmethod
    def get_full_schema(self) -> List[Dict[str, Any]]:
        """
        Get schema information for all tables/collections.
        
        Returns:
            List of schema dictionaries
        """
        pass
    
    @abstractmethod
    def execute_query(self, query: str, limit: int = 1000) -> List[Dict[str, Any]]:
        """
        Execute a query and return results.
        
        Args:
            query: Query string (SQL, MQL, CQL, etc.)
            limit: Maximum number of results to return
            
        Returns:
            List of result dictionaries
        """
        pass
    
    @abstractmethod
    def validate_query(self, query: str) -> Dict[str, Any]:
        """
        Validate a query for safety.
        
        Args:
            query: Query string to validate
            
        Returns:
            Dictionary with 'valid' (bool) and 'error' (str or None)
        """
        pass
    
    def get_query_language(self) -> str:
        """
        Get the query language used by this adapter.
        
        Returns:
            Query language name (e.g., 'SQL', 'MQL', 'CQL')
        """
        return "UNKNOWN"
