"""Cassandra database adapter."""
from typing import Dict, List, Any, Optional
import logging

try:
    from cassandra.cluster import Cluster, NoHostAvailable
    from cassandra.auth import PlainTextAuthProvider
    CASSANDRA_AVAILABLE = True
except ImportError:
    CASSANDRA_AVAILABLE = False

from backend.adapters.base_adapter import DatabaseAdapter

logger = logging.getLogger(__name__)


class CassandraAdapter(DatabaseAdapter):
    """Adapter for Apache Cassandra databases."""
    
    def __init__(self, connection_id: str, connection_string: str, name: Optional[str] = None):
        super().__init__(connection_id, connection_string, name)
        self.cluster: Optional[Cluster] = None
        self.session = None
        self.keyspace = None
        self.database_type = "cassandra"
        
        if not CASSANDRA_AVAILABLE:
            raise ImportError("cassandra-driver is not installed. Install it with: pip install cassandra-driver")
    
    def connect(self) -> bool:
        """Establish connection to Cassandra."""
        try:
            # Parse connection string: cassandra://host:port/keyspace
            # or cassandra://username:password@host:port/keyspace
            conn_str = self.connection_string.replace('cassandra://', '')
            
            # Extract auth if present
            auth_provider = None
            if '@' in conn_str:
                auth_part, host_part = conn_str.split('@')
                if ':' in auth_part:
                    username, password = auth_part.split(':')
                    auth_provider = PlainTextAuthProvider(username=username, password=password)
            else:
                host_part = conn_str
            
            # Extract host, port, and keyspace
            if '/' in host_part:
                host_port, self.keyspace = host_part.split('/')
            else:
                host_port = host_part
                self.keyspace = None
            
            if ':' in host_port:
                host, port = host_port.split(':')
                port = int(port)
            else:
                host = host_port
                port = 9042  # Default Cassandra port
            
            # Connect to cluster
            self.cluster = Cluster([host], port=port, auth_provider=auth_provider)
            self.session = self.cluster.connect()
            
            # Set keyspace if specified
            if self.keyspace:
                self.session.set_keyspace(self.keyspace)
            
            logger.info(f"Connected to Cassandra database: {self.connection_id}")
            return True
        except (NoHostAvailable, Exception) as e:
            logger.error(f"Failed to connect to Cassandra: {str(e)}")
            return False
    
    def disconnect(self):
        """Close Cassandra connection."""
        if self.cluster:
            self.cluster.shutdown()
            logger.info(f"Disconnected from Cassandra: {self.connection_id}")
    
    def get_table_names(self) -> List[str]:
        """Get list of all tables in the keyspace."""
        if not self.session:
            raise RuntimeError("Database not connected")
        
        if not self.keyspace:
            # Get all keyspaces
            query = "SELECT keyspace_name FROM system_schema.keyspaces"
            rows = self.session.execute(query)
            return [row.keyspace_name for row in rows if not row.keyspace_name.startswith('system')]
        else:
            # Get tables in current keyspace
            query = f"SELECT table_name FROM system_schema.tables WHERE keyspace_name = '{self.keyspace}'"
            rows = self.session.execute(query)
            return [row.table_name for row in rows]
    
    def get_table_schema(self, table_name: str) -> Dict[str, Any]:
        """Get schema information for a specific table."""
        if not self.session:
            raise RuntimeError("Database not connected")
        
        if not self.keyspace:
            raise RuntimeError("No keyspace selected")
        
        # Get column information
        query = f"""
            SELECT column_name, type, kind 
            FROM system_schema.columns 
            WHERE keyspace_name = '{self.keyspace}' AND table_name = '{table_name}'
        """
        rows = self.session.execute(query)
        
        columns = [
            {
                "name": row.column_name,
                "type": row.type,
                "nullable": row.kind != 'partition_key' and row.kind != 'clustering',
                "primary_key": row.kind == 'partition_key' or row.kind == 'clustering'
            }
            for row in rows
        ]
        
        return {
            "name": table_name,
            "columns": columns
        }
    
    def get_full_schema(self) -> List[Dict[str, Any]]:
        """Get schema information for all tables."""
        table_names = self.get_table_names()
        return [self.get_table_schema(table) for table in table_names]
    
    def execute_query(self, query: str, limit: int = 1000) -> List[Dict[str, Any]]:
        """Execute a CQL query and return results."""
        if not self.session:
            raise RuntimeError("Database not connected")
        
        try:
            # Add LIMIT if not present
            if "LIMIT" not in query.upper() and "SELECT" in query.upper():
                query = f"{query.rstrip(';')} LIMIT {limit}"
            
            rows = self.session.execute(query)
            
            # Convert to list of dictionaries
            results = []
            for row in rows:
                row_dict = {}
                for key in row._fields:
                    value = getattr(row, key)
                    # Convert to JSON-serializable format
                    if hasattr(value, 'isoformat'):  # datetime
                        value = value.isoformat()
                    elif isinstance(value, (set, frozenset)):
                        value = list(value)
                    row_dict[key] = value
                results.append(row_dict)
            
            return results
            
        except Exception as e:
            logger.error(f"CQL query execution failed: {str(e)}")
            raise
    
    def validate_query(self, query: str) -> Dict[str, Any]:
        """Validate CQL query for safety (only allow SELECT statements)."""
        cql_upper = query.strip().upper()
        
        # Check if it's a SELECT statement
        if not cql_upper.startswith("SELECT"):
            return {
                "valid": False,
                "error": "Only SELECT queries are allowed for safety reasons"
            }
        
        # Check for dangerous keywords
        dangerous_keywords = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "CREATE", "TRUNCATE"]
        for keyword in dangerous_keywords:
            if keyword in cql_upper:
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
        return "CQL"  # Cassandra Query Language
