"""
Database connection management for PostgreSQL and Redis
Enhanced for microservices architecture
"""
import asyncpg
import redis.asyncio as redis
import os
from typing import Optional, Dict, Any
import json
import logging
from contextlib import asynccontextmanager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Database connection configuration
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://chatuser:chatpass@postgres:5432/chatdb")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")

class DatabaseConfig:
    """Configuration class for database connections"""
    
    def __init__(self):
        self._pg_dsn = DATABASE_URL
        self._redis_url = REDIS_URL
    
    @property
    def pg_dsn(self) -> str:
        """Get PostgreSQL connection DSN!"""
        return self._pg_dsn
    
    @property
    def redis_url(self) -> str:
        """Get Redis connection URL"""
        return self._redis_url


# Global database manager instance
_db_manager = None


async def get_database_pool() -> asyncpg.Pool:
    """Get PostgreSQL connection pool (microservice helper)"""
    config = DatabaseConfig()
    try:
        pool = await asyncpg.create_pool(
            dsn=config.pg_dsn,
            min_size=2,
            max_size=10,
            command_timeout=30
        )
        return pool
    except Exception as e:
        logger.error(f"Failed to create database pool: {e}")
        raise


async def get_redis_client() -> redis.Redis:
    """Get Redis client (microservice helper)"""
    config = DatabaseConfig()
    try:
        client = redis.from_url(
            config.redis_url,
            encoding="utf-8",
            decode_responses=True,
            max_connections=50
        )
        await client.ping()
        return client
    except Exception as e:
        logger.error(f"Failed to create Redis client: {e}")
        raise


class DatabaseManager:
    """Manages database connections and provides connection pools"""

    def __init__(self, config: DatabaseConfig, use_postgres: bool, use_redis: bool):
        self.config = config
        self.pg_pool: Optional[asyncpg.Pool] = None
        self.redis_client: Optional[redis.Redis] = None
        self._initialized = False
        self.use_postgres = use_postgres
        self.use_redis = use_redis
    
    async def initialize(self):
        if self._initialized:
            return
        try:
            if self.use_postgres:
                self.pg_pool = await asyncpg.create_pool(
                    dsn=self.config.pg_dsn,
                    min_size=5,
                    max_size=20,
                    command_timeout=30
                )
                logger.info("PostgreSQL connection pool initialized")
            if self.use_redis:
                self.redis_client = redis.from_url(
                    self.config.redis_url,
                    encoding="utf-8",
                    decode_responses=True,
                    max_connections=100
                )
                await self.redis_client.ping()
                logger.info("Redis connection initialized")
            self._initialized = True
            logger.info("Database connections initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize database connections: {e}")
            await self.close()
            raise
    
    async def close(self):
        """Close all database connections"""
        if self.pg_pool:
            await self.pg_pool.close()
            self.pg_pool = None
            logger.info("PostgreSQL connection pool closed")
        
        if self.redis_client:
            await self.redis_client.close()
            self.redis_client = None
            logger.info("Redis connection closed")
        
        self._initialized = False
    
    @asynccontextmanager
    async def get_pg_connection(self):
        """Get a PostgreSQL connection from the pool"""
        if not self.pg_pool:
            raise RuntimeError("PostgreSQL pool not initialized")
        
        async with self.pg_pool.acquire() as connection:
            yield connection
    
    def get_redis_client(self) -> redis.Redis:
        """Get the Redis client"""
        if not self.redis_client:
            raise RuntimeError("Redis client not initialized")
        return self.redis_client

class RedisHelper:
    """Helper class for Redis operations"""
    
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
    
    async def publish_message(self, channel: str, message: Dict[str, Any]):
        """Publish message to Redis pub/sub channel"""
        try:
            print(f"*** Publishing message to channel: {channel} - {message}")
            result = await self.redis.publish(channel, json.dumps(message))
            print(f"*** Published message with result {result}")
        except Exception as e:
            print(f"*** Failed to publish message to {channel}: {e}")
            raise
            
    async def subscribe_channel(self, channel: str):
        """Subscribe to a Redis channel"""
        try:
            pubsub = self.redis.pubsub()
            await pubsub.subscribe(channel)
            logger.info(f"Subscribed to Redis channel: {channel}")
            return pubsub
        except Exception as e:
            logger.error(f"Failed to subscribe to channel {channel}: {e}")
            raise
        
    async def add_online_user(self, user_id: str):
        """Add user to online set"""
        await self.redis.sadd("online_users", user_id)

    async def remove_online_user(self, user_id: str):
        """Remove user from online set"""
        await self.redis.srem("online_users", user_id)

    async def is_user_online(self, user_id: str) -> bool:
        """Check if user is online"""
        return await self.redis.sismember("online_users", user_id)

    async def get_online_users(self) -> list:
        """Get all online users"""
        return await self.redis.smembers("online_users")
        
    async def close(self):
        """Close the Redis connection"""
        if self.redis:
            await self.redis.close()
            logger.info("Redis connection closed")

# Global database manager instance
_db_manager: Optional[DatabaseManager] = None
_config: Optional[DatabaseConfig] = None


def get_database_manager(use_postgres: bool, use_redis: bool) -> DatabaseManager:
    """Get the global database manager instance"""
    global _db_manager, _config
    if _db_manager is None:
        _config = DatabaseConfig()
        _db_manager = DatabaseManager(_config, use_postgres=use_postgres, use_redis=use_redis)
    return _db_manager

async def initialize_database(use_postgres: bool = True, use_redis: bool = True):
    """Initialize the global database manager"""
    db_manager = get_database_manager(use_postgres=use_postgres, use_redis=use_redis)
    await db_manager.initialize()

async def cleanup_database():
    """Cleanup the global database manager"""
    global _db_manager
    if _db_manager:
        await _db_manager.close()
        _db_manager = None