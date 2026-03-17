"""
Database connections for Sentinel AI
PostgreSQL + Redis async connections
"""

import asyncio
from typing import Optional, AsyncGenerator
from contextlib import asynccontextmanager
import json
import logging

logger = logging.getLogger(__name__)

# Try to import async database libraries, fallback to mock if not available
try:
    import asyncpg
    ASYNCPG_AVAILABLE = True
except ImportError:
    ASYNCPG_AVAILABLE = False
    logger.warning("asyncpg not installed, using mock database")

try:
    import redis.asyncio as aioredis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("redis not installed, using mock cache")

from app.config import settings


class MockDatabase:
    """Mock database for development without PostgreSQL"""
    
    def __init__(self):
        self.data = {
            "sentinel_messages": [],
            "sentinel_aspects": [],
            "sentinel_config": {},
            "sentinel_labels": [],
            "sentinel_alerts": []
        }
    
    async def execute(self, query: str, *args):
        logger.debug(f"Mock DB execute: {query[:100]}...")
        return "OK"
    
    async def fetch(self, query: str, *args):
        logger.debug(f"Mock DB fetch: {query[:100]}...")
        return []
    
    async def fetchrow(self, query: str, *args):
        logger.debug(f"Mock DB fetchrow: {query[:100]}...")
        return None
    
    async def fetchval(self, query: str, *args):
        return None
    
    async def close(self):
        pass


class MockRedis:
    """Mock Redis for development without Redis server"""
    
    def __init__(self):
        self.cache = {}
    
    async def get(self, key: str) -> Optional[str]:
        return self.cache.get(key)
    
    async def set(self, key: str, value: str, ex: int = None):
        self.cache[key] = value
    
    async def delete(self, key: str):
        self.cache.pop(key, None)
    
    async def publish(self, channel: str, message: str):
        logger.debug(f"Mock Redis publish to {channel}: {message[:100]}...")
    
    async def close(self):
        pass


class Database:
    """PostgreSQL database connection pool"""
    
    def __init__(self):
        self.pool: Optional[asyncpg.Pool] = None
        self._mock = None
    
    async def connect(self):
        """Create connection pool"""
        if not ASYNCPG_AVAILABLE:
            logger.info("Using mock database (asyncpg not available)")
            self._mock = MockDatabase()
            return
        
        try:
            self.pool = await asyncpg.create_pool(
                settings.DATABASE_URL,
                min_size=5,
                max_size=20,
                command_timeout=60
            )
            logger.info("PostgreSQL connection pool created")
        except Exception as e:
            logger.error(f"Failed to connect to PostgreSQL: {e}")
            logger.info("Falling back to mock database")
            self._mock = MockDatabase()
    
    async def disconnect(self):
        """Close connection pool"""
        if self.pool:
            await self.pool.close()
        if self._mock:
            await self._mock.close()
    
    @asynccontextmanager
    async def acquire(self) -> AsyncGenerator:
        """Acquire a connection from the pool"""
        if self._mock:
            yield self._mock
        elif self.pool:
            async with self.pool.acquire() as conn:
                yield conn
        else:
            raise RuntimeError("Database not connected")
    
    async def execute(self, query: str, *args):
        """Execute a query"""
        async with self.acquire() as conn:
            return await conn.execute(query, *args)
    
    async def fetch(self, query: str, *args):
        """Fetch multiple rows"""
        async with self.acquire() as conn:
            return await conn.fetch(query, *args)
    
    async def fetchrow(self, query: str, *args):
        """Fetch single row"""
        async with self.acquire() as conn:
            return await conn.fetchrow(query, *args)
    
    async def fetchval(self, query: str, *args):
        """Fetch single value"""
        async with self.acquire() as conn:
            return await conn.fetchval(query, *args)


class RedisCache:
    """Redis cache connection"""
    
    def __init__(self):
        self.client = None
        self._mock = None
    
    async def connect(self):
        """Connect to Redis"""
        if not REDIS_AVAILABLE:
            logger.info("Using mock Redis (redis not available)")
            self._mock = MockRedis()
            return
        
        try:
            self.client = await aioredis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True
            )
            logger.info("Redis connection established")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            logger.info("Falling back to mock Redis")
            self._mock = MockRedis()
    
    async def disconnect(self):
        """Close Redis connection"""
        if self.client:
            await self.client.close()
        if self._mock:
            await self._mock.close()
    
    async def get(self, key: str) -> Optional[str]:
        """Get value from cache"""
        client = self.client or self._mock
        return await client.get(key)
    
    async def get_json(self, key: str) -> Optional[dict]:
        """Get JSON value from cache"""
        value = await self.get(key)
        if value:
            return json.loads(value)
        return None
    
    async def set(self, key: str, value: str, ttl: int = 3600):
        """Set value in cache with TTL"""
        client = self.client or self._mock
        await client.set(key, value, ex=ttl)
    
    async def set_json(self, key: str, value: dict, ttl: int = 3600):
        """Set JSON value in cache"""
        await self.set(key, json.dumps(value), ttl)
    
    async def delete(self, key: str):
        """Delete key from cache"""
        client = self.client or self._mock
        await client.delete(key)
    
    async def publish(self, channel: str, message: str):
        """Publish message to channel"""
        client = self.client or self._mock
        await client.publish(channel, message)


# Singleton instances
db = Database()
cache = RedisCache()


async def init_connections():
    """Initialize all database connections"""
    await db.connect()
    await cache.connect()
    logger.info("All database connections initialized")


async def close_connections():
    """Close all database connections"""
    await db.disconnect()
    await cache.disconnect()
    logger.info("All database connections closed")
