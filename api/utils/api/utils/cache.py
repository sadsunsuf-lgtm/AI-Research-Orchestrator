import redis
import json
from typing import Optional, Any, Union
from datetime import timedelta
import pickle
import os
from dotenv import load_dotenv

load_dotenv()

class RedisCache:
    """Redis cache manager for API responses and agent data"""
    
    def __init__(self):
        self.redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        self.client = redis.Redis.from_url(self.redis_url, decode_responses=True)
        self.default_ttl = 3600  # 1 hour
    
    def is_connected(self) -> bool:
        """Check Redis connection"""
        try:
            return self.client.ping()
        except:
            return False
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        try:
            value = self.client.get(key)
            if value:
                return pickle.loads(value.encode('latin1') if isinstance(value, str) else value)
        except:
            pass
        return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in cache with TTL"""
        try:
            serialized = pickle.dumps(value)
            ttl = ttl or self.default_ttl
            return self.client.setex(key, ttl, serialized)
        except:
            return False
    
    def delete(self, key: str) -> bool:
        """Delete key from cache"""
        try:
            return bool(self.client.delete(key))
        except:
            return False
    
    def clear_pattern(self, pattern: str) -> int:
        """Clear keys matching pattern"""
        try:
            keys = self.client.keys(pattern)
            if keys:
                return self.client.delete(*keys)
            return 0
        except:
            return 0
    
    def increment(self, key: str, amount: int = 1) -> Optional[int]:
        """Increment counter"""
        try:
            return self.client.incrby(key, amount)
        except:
            return None
    
    def get_stats(self) -> dict:
        """Get cache statistics"""
        try:
            info = self.client.info()
            return {
                "connected": True,
                "keys": self.client.dbsize(),
                "memory_used": info.get('used_memory_human', 'N/A'),
                "hit_rate": info.get('keyspace_hits', 0) / max(info.get('keyspace_misses', 0) + info.get('keyspace_hits', 1), 1)
            }
        except:
            return {"connected": False}
    
    # Cache keys patterns
    @staticmethod
    def research_key(research_id: int) -> str:
        return f"research:{research_id}"
    
    @staticmethod
    def user_key(user_id: int) -> str:
        return f"user:{user_id}"
    
    @staticmethod
    def agent_status_key(agent_name: str) -> str:
        return f"agent:status:{agent_name}"
    
    @staticmethod
    def api_request_key(endpoint: str, params_hash: str) -> str:
        return f"api:{endpoint}:{params_hash}"

# Global cache instance
cache = RedisCache()