"""Dynamic database connection manager supporting multiple database types."""
import uuid
from typing import Dict, Optional, List, Any
import logging

from backend.adapters.base_adapter import DatabaseAdapter
from backend.adapters.sql_adapter import SQLAdapter
from backend.adapters.mongodb_adapter import MongoDBAdapter
from backend.adapters.redis_adapter import RedisAdapter
from backend.adapters.cassandra_adapter import CassandraAdapter

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Manages multiple database connections using adapters."""
    
    def __init__(self):
        self.connections: Dict[str, DatabaseAdapter] = {}
    
    def _detect_database_type(self, connection_string: str) -> str:
        """
        Detect database type from connection string.
        
        Returns:
            Database type identifier
        """
        conn_lower = connection_string.lower()
        
        if conn_lower.startswith('mongodb://') or conn_lower.startswith('mongodb+srv://'):
            return 'mongodb'
        elif conn_lower.startswith('redis://'):
            return 'redis'
        elif conn_lower.startswith('cassandra://'):
            return 'cassandra'
        elif any(conn_lower.startswith(prefix) for prefix in 
                ['sqlite://', 'postgresql://', 'mysql://', 'mariadb://', 'mssql://', 'oracle://']):
            return 'sql'
        else:
            # Default to SQL for unknown types
            return 'sql'
    
    def _create_adapter(self, connection_id: str, connection_string: str, 
                       name: Optional[str] = None) -> DatabaseAdapter:
        """
        Create appropriate adapter based on connection string.
        
        Args:
            connection_id: Unique connection identifier
            connection_string: Database connection string
            name: Optional friendly name
            
        Returns:
            DatabaseAdapter instance
        """
        db_type = self._detect_database_type(connection_string)
        
        if db_type == 'mongodb':
            return MongoDBAdapter(connection_id, connection_string, name)
        elif db_type == 'redis':
            return RedisAdapter(connection_id, connection_string, name)
        elif db_type == 'cassandra':
            return CassandraAdapter(connection_id, connection_string, name)
        else:  # sql
            return SQLAdapter(connection_id, connection_string, name)
    
    def create_connection(self, connection_string: str, name: Optional[str] = None) -> tuple[str, bool, str]:
        """
        Create a new database connection.
        
        Args:
            connection_string: Database connection string
            name: Optional friendly name
        
        Returns:
            tuple: (connection_id, success, message)
        """
        connection_id = str(uuid.uuid4())
        
        try:
            adapter = self._create_adapter(connection_id, connection_string, name)
            success = adapter.connect()
            
            if success:
                self.connections[connection_id] = adapter
                db_type = adapter.database_type or "unknown"
                query_lang = adapter.get_query_language()
                message = f"Successfully connected to {db_type} database (Query Language: {query_lang})"
            else:
                message = "Failed to connect to database. Please check your connection string."
            
            return connection_id, success, message
            
        except ImportError as e:
            logger.error(f"Missing dependency: {str(e)}")
            return connection_id, False, f"Missing dependency: {str(e)}"
        except Exception as e:
            logger.error(f"Error creating connection: {str(e)}")
            return connection_id, False, f"Error: {str(e)}"
    
    def get_connection(self, connection_id: str) -> Optional[DatabaseAdapter]:
        """Get a database connection by ID."""
        return self.connections.get(connection_id)
    
    def disconnect(self, connection_id: str) -> bool:
        """Disconnect and remove a database connection."""
        if connection_id in self.connections:
            self.connections[connection_id].disconnect()
            del self.connections[connection_id]
            return True
        return False
    
    def list_connections(self) -> List[Dict[str, str]]:
        """List all active connections."""
        return [
            {
                "connection_id": conn_id,
                "name": adapter.name,
                "database_type": adapter.database_type or "unknown",
                "query_language": adapter.get_query_language()
            }
            for conn_id, adapter in self.connections.items()
        ]
    
    def disconnect_all(self):
        """Disconnect all database connections."""
        for adapter in self.connections.values():
            adapter.disconnect()
        self.connections.clear()


# Global database manager instance
db_manager = DatabaseManager()
