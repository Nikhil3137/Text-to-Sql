"""MongoDB database adapter."""
from typing import Dict, List, Any, Optional
import logging
import json
from datetime import datetime

try:
    from pymongo import MongoClient
    from pymongo.errors import PyMongoError, ConnectionFailure
    from bson import ObjectId, json_util
    PYMONGO_AVAILABLE = True
except ImportError:
    PYMONGO_AVAILABLE = False

from backend.adapters.base_adapter import DatabaseAdapter

logger = logging.getLogger(__name__)


class MongoDBAdapter(DatabaseAdapter):
    """Adapter for MongoDB databases."""
    
    def __init__(self, connection_id: str, connection_string: str, name: Optional[str] = None):
        super().__init__(connection_id, connection_string, name)
        self.client: Optional[MongoClient] = None
        self.db = None
        self.database_type = "mongodb"
        
        if not PYMONGO_AVAILABLE:
            raise ImportError("pymongo is not installed. Install it with: pip install pymongo")
    
    def connect(self) -> bool:
        """Establish connection to MongoDB."""
        try:
            self.client = MongoClient(self.connection_string, serverSelectionTimeoutMS=5000)
            # Test connection
            self.client.admin.command('ping')
            
            # Extract database name from connection string
            # Format: mongodb://host:port/database
            if '/' in self.connection_string.split('://')[-1]:
                db_name = self.connection_string.split('/')[-1].split('?')[0]
                if db_name:
                    self.db = self.client[db_name]
                else:
                    # Use default database
                    self.db = self.client.get_database()
            else:
                # Use default database
                self.db = self.client.get_database()
            
            logger.info(f"Connected to MongoDB database: {self.connection_id}")
            return True
        except (PyMongoError, ConnectionFailure) as e:
            logger.error(f"Failed to connect to MongoDB: {str(e)}")
            return False
    
    def disconnect(self):
        """Close MongoDB connection."""
        if self.client:
            self.client.close()
            logger.info(f"Disconnected from MongoDB: {self.connection_id}")
    
    def get_table_names(self) -> List[str]:
        """Get list of all collections in the database."""
        if not self.db:
            raise RuntimeError("Database not connected")
        
        return self.db.list_collection_names()
    
    def get_table_schema(self, table_name: str) -> Dict[str, Any]:
        """
        Get schema information for a specific collection.
        MongoDB is schemaless, so we sample documents to infer schema.
        """
        if not self.db:
            raise RuntimeError("Database not connected")
        
        collection = self.db[table_name]
        
        # Sample first 100 documents to infer schema
        sample_docs = list(collection.find().limit(100))
        
        if not sample_docs:
            return {
                "name": table_name,
                "columns": []
            }
        
        # Collect all unique fields
        fields = set()
        field_types = {}
        
        for doc in sample_docs:
            for key, value in doc.items():
                fields.add(key)
                # Track type (use first occurrence)
                if key not in field_types:
                    field_types[key] = type(value).__name__
        
        columns = [
            {
                "name": field,
                "type": field_types.get(field, "unknown"),
                "nullable": True,  # MongoDB fields are always optional
                "primary_key": field == "_id"
            }
            for field in sorted(fields)
        ]
        
        return {
            "name": table_name,
            "columns": columns
        }
    
    def get_full_schema(self) -> List[Dict[str, Any]]:
        """Get schema information for all collections."""
        collection_names = self.get_table_names()
        return [self.get_table_schema(coll) for coll in collection_names]
    
    def execute_query(self, query: str, limit: int = 1000) -> List[Dict[str, Any]]:
        """
        Execute a MongoDB query and return results.
        Query should be in MongoDB query format (JSON).
        """
        if not self.db:
            raise RuntimeError("Database not connected")
        
        try:
            # Parse the query - expect format like:
            # db.collection.find({filter})
            # or just the collection name for find all
            
            query = query.strip()
            
            # Simple parsing - if it's just a collection name, find all
            if '.' not in query and '{' not in query:
                collection_name = query
                filter_query = {}
            else:
                # Try to extract collection and filter
                # Format: db.collection.find({...})
                if query.startswith('db.'):
                    parts = query.split('.find')
                    collection_name = parts[0].replace('db.', '')
                    
                    if len(parts) > 1 and '(' in parts[1]:
                        # Extract filter from find(...)
                        filter_str = parts[1].split('(')[1].split(')')[0]
                        filter_query = json.loads(filter_str) if filter_str else {}
                    else:
                        filter_query = {}
                else:
                    # Assume it's just collection name
                    collection_name = query.split('.')[0]
                    filter_query = {}
            
            collection = self.db[collection_name]
            results = list(collection.find(filter_query).limit(limit))
            
            # Convert BSON to JSON-serializable format
            json_results = json.loads(json_util.dumps(results))
            
            return json_results
            
        except Exception as e:
            logger.error(f"MongoDB query execution failed: {str(e)}")
            raise
    
    def validate_query(self, query: str) -> Dict[str, Any]:
        """
        Validate MongoDB query for safety.
        MongoDB queries are generally safer than SQL, but we still check.
        """
        query_lower = query.lower()
        
        # Check for dangerous operations
        dangerous_ops = ["drop", "delete", "update", "insert", "remove", "create"]
        for op in dangerous_ops:
            if op in query_lower:
                return {
                    "valid": False,
                    "error": f"Query contains forbidden operation: {op}"
                }
        
        return {
            "valid": True,
            "error": None
        }
    
    def get_query_language(self) -> str:
        """Get the query language used by this adapter."""
        return "MQL"  # MongoDB Query Language
