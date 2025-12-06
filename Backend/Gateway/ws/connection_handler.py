"""
WebSocketHandler - handles user WebSocket connections and Redis subscriptions
"""
import asyncio
import json
import logging
import sys
import os
from typing import Dict, Set, Optional, Any
import redis.asyncio as redis
from fastapi import WebSocket

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))

from Shared.database import RedisHelper, get_database_manager

logger = logging.getLogger(__name__)

class WebSocketConnection:
    """Represents a single WebSocket connection"""
    def __init__(self, websocket: WebSocket, user_id: str):
        self.websocket = websocket
        self.user_id = user_id
        self.active = True

    async def send_message(self, message: Dict[str, Any]):
        try:
            await self.websocket.send_text(json.dumps(message))
        except Exception as e:
            logger.warning(f"Failed to send message to {self.user_id}: {e}")

class ConnectionManager:
    """Manages WebSocket connections and listens to Redis channels"""
    def __init__(self):
        self.redis_helper = None
        self.connections: Dict[str, Set[WebSocketConnection]] = {}  # user_id -> set of connections
        self._subscription_tasks: Dict[str, asyncio.Task] = {}

    async def start(self):
        try:
            db_manager = get_database_manager(use_postgres=False, use_redis=True)
            await db_manager.initialize()
            redis_client = db_manager.get_redis_client()
            self.redis_helper = RedisHelper(redis_client)
            print("✅ Chat service database connection established")
        except Exception as e:
            print(f"❌ Failed to connect to database: {e}")
            raise
        logger.info("ConnectionHandler started with Redis")

    async def stop(self):
        for task in self._subscription_tasks.values():
            task.cancel()
        await asyncio.gather(*self._subscription_tasks.values(), return_exceptions=True)
        for conns in self.connections.values():
            for conn in conns:
                await conn.websocket.close()
        self.connections.clear()
        if self.redis_helper:
            await self.redis_helper.close()
        logger.info("ConnectionHandler stopped")

    # Register a new WebSocket connection and start Redis subscription
    async def register_connection(self, connection: WebSocketConnection):
        if connection.user_id not in self.connections:
            self.connections[connection.user_id] = set()
            # Start Redis subscription for this user
            print(f"Starting Redis subscription for user {connection.user_id}")
            task = asyncio.create_task(self._subscribe_to_user_channel(connection.user_id))
            self._subscription_tasks[connection.user_id] = task
            await self.redis_helper.add_online_user(connection.user_id)
        self.connections[connection.user_id].add(connection)
        print(f"Registered WS connection for {connection.user_id}")
        
    # Unregister a WebSocket connection and stop Redis subscription if no connections left
    async def unregister_connection(self, connection: WebSocketConnection):
        print(f"Unregistering WS connection for {connection.user_id}")
        conns = self.connections.get(connection.user_id, set())
        conns.discard(connection)
        if not conns:
            # Cancel Redis subscription if no connections left
            if connection.user_id in self._subscription_tasks:
                self._subscription_tasks[connection.user_id].cancel()
                del self._subscription_tasks[connection.user_id]
            del self.connections[connection.user_id]
            
        print(f"Stopping Redis subscription for user {connection.user_id}")
        await self.redis_helper.remove_online_user(connection.user_id)
        print(f"Unregistered WS connection for {connection.user_id}")
        
    # Subscribe to Redis channel for a specific user and forward messages to their WebSocket connections
    async def _subscribe_to_user_channel(self, user_id: str):
        try:
            """Subscribe to Redis channel: channel:{user_id}"""
            channel = f"channel:{user_id}"
            if self.redis_helper is None:
                raise RuntimeError("Redis helper is not initialized")
            pubsub = await self.redis_helper.subscribe_channel(channel)
            try:
                async for message in pubsub.listen():
                    if message["type"] == "message":
                        data = json.loads(message["data"])
                        await self._send_to_user(user_id, data)
            except asyncio.CancelledError:
                print(f"Redis subscription for {user_id} cancelled")
            finally:
                await pubsub.unsubscribe(channel)
                await pubsub.close()
                print(f"Unsubscribed from Redis channel for {user_id}")
        except Exception as e:
            print(f"Error in Redis subscription for {user_id}: {e}")

    async def _send_to_user(self, user_id: str, message: dict):
        conns = self.connections.get(user_id, set())
        for conn in list(conns):
            await conn.send_message(message)
    
    def get_active_connections_count(self) -> int:
        """Get total number of active WebSocket connections"""
        total = 0
        for user_connections in self.connections.values():
            total += len(user_connections)
        return total
