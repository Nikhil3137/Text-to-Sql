"""Redis database adapter."""
from typing import Dict, List, Any, Optional
import logging
import json

try:
    import redis
    from redis.exceptions import RedisError, ConnectionError as RedisConnectionError
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False

from backend.adapters.base_adapter import DatabaseAdapter

logger = logging.getLogger(__name__)


class RedisAdapter(DatabaseAdapter):
    """Adapter for Redis key-value store."""
    
    def __init__(self, connection_id: str, connection_string: str, name: Optional[str] = None):
        super().__init__(connection_id, connection_string, name)
        self.client: Optional[redis.Redis] = None
        self.database_type = "redis"
        
        if not REDIS_AVAILABLE:
            raise ImportError("redis is not installed. Install it with: pip install redis")
    
    def connect(self) -> bool:
        """Establish connection to Redis."""
        try:
            # Parse connection string: redis://host:port/db
            self.client = redis.from_url(self.connection_string, decode_responses=True)
            # Test connection
            self.client.ping()
            
            logger.info(f"Connected to Redis database: {self.connection_id}")
            return True
        except (RedisError, RedisConnectionError) as e:
            logger.error(f"Failed to connect to Redis: {str(e)}")
            return False
    
    def disconnect(self):
        """Close Redis connection."""
        if self.client:
            self.client.close()
            logger.info(f"Disconnected from Redis: {self.connection_id}")
    
    def get_table_names(self) -> List[str]:
        """
        Get list of key patterns in Redis.
        Returns unique prefixes (before ':') as 'table' names.
        """
        if not self.client:
            raise RuntimeError("Database not connected")
        
        # Get all keys (limited to 1000 for safety)
        keys = self.client.keys('*')[:1000]
        
        # Extract unique prefixes
        prefixes = set()
        for key in keys:
            if ':' in key:
                prefix = key.split(':')[0]
                prefixes.add(prefix)
            else:
                prefixes.add('_no_prefix')
        
        return sorted(list(prefixes))
    
    def get_table_schema(self, table_name: str) -> Dict[str, Any]:
        """
        Get schema information for a key pattern.
        For Redis, this shows sample keys and their types.
        """
        if not self.client:
            raise RuntimeError("Database not connected")
        
        # Get keys matching this prefix
        if table_name == '_no_prefix':
            pattern = '*'
        else:
            pattern = f"{table_name}:*"
        
        keys = self.client.keys(pattern)[:100]  # Sample first 100
        
        # Analyze key types
        type_counts = {}
        sample_keys = []
        
        for key in keys[:10]:  # Sample 10 keys
            key_type = self.client.type(key)
            type_counts[key_type] = type_counts.get(key_type, 0) + 1
            sample_keys.append({
                "key": key,
                "type": key_type
            })
        
        return {
            "name": table_name,
            "columns": [
                {
                    "name": "key",
                    "type": "string",
                    "nullable": False,
                    "primary_key": True
                },
                {
                    "name": "value",
                    "type": "varies",
                    "nullable": False,
                    "primary_key": False
                }
            ],
            "sample_keys": sample_keys,
            "type_distribution": type_counts
        }
    
    def get_full_schema(self) -> List[Dict[str, Any]]:
        """Get schema information for all key patterns."""
        prefixes = self.get_table_names()
        return [self.get_table_schema(prefix) for prefix in prefixes]
    
    def execute_query(self, query: str, limit: int = 1000) -> List[Dict[str, Any]]:
        """
        Execute a Redis command and return results.
        Query should be a Redis command like: KEYS pattern, GET key, etc.
        """
        if not self.client:
            raise RuntimeError("Database not connected")
        
        try:
            # Parse the command
            parts = query.strip().split(maxsplit=1)
            command = parts[0].upper()
            args = parts[1] if len(parts) > 1 else ''
            
            results = []
            
            if command == 'KEYS':
                # Get keys matching pattern
                pattern = args or '*'
                keys = self.client.keys(pattern)[:limit]
                
                for key in keys:
                    key_type = self.client.type(key)
                    value = self._get_value_by_type(key, key_type)
                    results.append({
                        "key": key,
                        "type": key_type,
                        "value": value
                    })
            
            elif command == 'GET':
                # Get single key
                value = self.client.get(args)
                results.append({
                    "key": args,
                    "type": "string",
                    "value": value
                })
            
            elif command == 'SCAN':
                # Scan keys
                cursor = 0
                pattern = args or '*'
                keys = []
                
                while len(keys) < limit:
                    cursor, batch = self.client.scan(cursor, match=pattern, count=100)
                    keys.extend(batch)
                    if cursor == 0:
                        break
                
                for key in keys[:limit]:
                    key_type = self.client.type(key)
                    value = self._get_value_by_type(key, key_type)
                    results.append({
                        "key": key,
                        "type": key_type,
                        "value": value
                    })
            
            else:
                # For other commands, try to execute directly
                result = self.client.execute_command(command, args)
                results.append({
                    "command": query,
                    "result": str(result)
                })
            
            return results
            
        except Exception as e:
            logger.error(f"Redis command execution failed: {str(e)}")
            raise
    
    def _get_value_by_type(self, key: str, key_type: str) -> Any:
        """Get value based on Redis data type."""
        try:
            if key_type == 'string':
                return self.client.get(key)
            elif key_type == 'list':
                return self.client.lrange(key, 0, 9)  # First 10 items
            elif key_type == 'set':
                return list(self.client.smembers(key))[:10]
            elif key_type == 'hash':
                return self.client.hgetall(key)
            elif key_type == 'zset':
                return self.client.zrange(key, 0, 9, withscores=True)
            else:
                return None
        except Exception as e:
            logger.warning(f"Could not get value for key {key}: {str(e)}")
            return None
    
    def validate_query(self, query: str) -> Dict[str, Any]:
        """
        Validate Redis command for safety.
        Only allow read operations.
        """
        command = query.strip().split()[0].upper()
        
        # Allowed read commands
        allowed_commands = ['KEYS', 'GET', 'SCAN', 'MGET', 'HGETALL', 'LRANGE', 
                           'SMEMBERS', 'ZRANGE', 'TYPE', 'TTL', 'EXISTS']
        
        if command not in allowed_commands:
            return {
                "valid": False,
                "error": f"Command '{command}' is not allowed. Only read operations are permitted."
            }
        
        return {
            "valid": True,
            "error": None
        }
    
    def get_query_language(self) -> str:
        """Get the query language used by this adapter."""
        return "Redis"
