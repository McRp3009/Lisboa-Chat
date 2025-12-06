"""
ChatService class for handling real-time messaging and Redis-based delivery
"""
import os
import sys
from datetime import datetime

# Add parent directory to path for shared imports
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)

try:
    from Shared.database import get_database_manager, RedisHelper
    from Shared.auth_client import AuthClient
    from Shared.management_client import ManagementClient
except ImportError:
    
    sys.path.append('/app')
    from Shared.database import get_database_manager, RedisHelper
    from Shared.auth_client import AuthClient
    from Shared.management_client import ManagementClient


class ChatService:
    """Chat service handling messaging and Redis-based delivery"""
    def __init__(self):
        self.db_manager = None
        self.redis_helper = None
        self.auth_client = AuthClient()
        self.management_client = ManagementClient()

    async def setup(self):
        try:
            self.db_manager = get_database_manager(use_postgres=True, use_redis=True)
            await self.db_manager.initialize()
            redis_client = self.db_manager.get_redis_client()
            self.redis_helper = RedisHelper(redis_client)
            print("✅ Chat service database connection established")
        except Exception as e:
            print(f"❌ Failed to connect to database: {e}")
            raise

    async def cleanup(self):
        if self.db_manager:
            await self.db_manager.close()

    # =========== CONVERSATION MANAGEMENT METHODS ===========

    async def get_conversation_messages(self, conversation_id: str, user_id: str):
        # Check if user is a member via Management Service
        is_member = await self.management_client.is_user_in_conversation(user_id, conversation_id)
        if not is_member:
            return []

        # Fetch messages from chat DB
        if self.db_manager is None:
            raise RuntimeError("Database manager is not initialized. Call setup() before using this method.")
        async with self.db_manager.get_pg_connection() as conn:
            messages = await conn.fetch("""
                SELECT id, sender_id, content, timestamp
                FROM conversation_messages
                WHERE conversation_id = $1
                ORDER BY timestamp DESC
            """, conversation_id)

        # Fetch sender info via Auth Service
        messages_with_sender = []
        for msg in messages:
            sender_info = await self.auth_client.get_user(msg['sender_id'])
            messages_with_sender.append({
                "id": str(msg['id']),
                "conversation_id": conversation_id,
                "sender_id": msg['sender_id'],
                "sender_name": sender_info.get("username"),
                "content": msg['content'],
                "timestamp": msg['timestamp'].isoformat()
            })

        return list(reversed(messages_with_sender))

    async def send_message_to_conversation(self, sender_id: str, conversation_id: str, content: str):
        """Send message to conversation and notify users via Redis"""
        if self.db_manager is None:
            raise RuntimeError("Database manager is not initialized. Call setup() before using this method.")

        try:
            async with self.db_manager.get_pg_connection() as conn:
                # Save message in DB
                message_data = await conn.fetchrow("""
                    INSERT INTO conversation_messages (conversation_id, sender_id, content) 
                    VALUES ($1, $2, $3) 
                    RETURNING id, timestamp
                """, conversation_id, sender_id, content)

                # Fetch sender username from Auth Service
                sender_info = await self.auth_client.get_user(sender_id)
                sender_name = sender_info.get("username", "Unknown")

                # Get conversation members via Management Service
                members = await self.management_client.get_conversation_members(conversation_id)
                members = [m for m in members if m != sender_id]

                # Get conversation metadata
                conv_info = await self.management_client.get_conversation_info(conversation_id)

                message_obj = {
                    "message": {
                        "id": str(message_data['id']),
                        "conversation_id": conversation_id,
                        "sender_id": sender_id,
                        "sender_name": sender_name,
                        "content": content,
                        "timestamp": message_data['timestamp'].isoformat()
                    },
                    "conversation_type": conv_info.get('type'),
                    "conversation_name": conv_info.get('name')
                }

                # Publish to Redis channels for all members (except sender)
                if self.redis_helper is None:
                    raise RuntimeError("Redis helper is not initialized. Call setup() before using this method.")

                for user_id in members:
                    channel = f"channel:{user_id}"
                    print(f"🔴 About to publish to channel: {channel}")
                    try:
                        await self.send_to_user(user_id, message_obj)
                        print(f"🔴 Message published to {channel}")
                        if await self.redis_helper.is_user_online(str(user_id)):
                            print(f"User {user_id} is online, message sent via Redis")
                        else:
                            print(f"User {user_id} is offline - message will be unread until next login")
                    except Exception as e:
                        print(f"❌ Failed to send message to user {user_id}: {e}")

                return message_obj
        except Exception as e:
            print(f"❌ Exception in send_message_to_conversation: {e}")
            raise
        
    async def get_last_message(self, conversation_id: str):
        """Return the most recent message in a conversation"""
        if self.db_manager is None:
            raise RuntimeError("Database manager is not initialized. Call setup() before using this method.")
        async with self.db_manager.get_pg_connection() as conn:
            msg = await conn.fetchrow("""
                SELECT id, sender_id, content, timestamp
                FROM conversation_messages
                WHERE conversation_id = $1
                ORDER BY timestamp DESC
                LIMIT 1
            """, conversation_id)
            if not msg:
                return None
            
            sender_info = await self.auth_client.get_user(msg["sender_id"])
            return {
                "id": str(msg["id"]),
                "conversation_id": conversation_id,
                "sender_id": msg["sender_id"],
                "sender_name": sender_info.get("username", "Unknown"),
                "content": msg["content"],
                "timestamp": msg["timestamp"].isoformat()
            }
    
    async def get_unread_count(self, conversation_id: str, last_read_at: str, user_id: str) -> int:
        """Return count of unread messages for a user in a conversation (excluding user's own messages)"""
        if last_read_at:
            last_read_at_dt = datetime.fromisoformat(last_read_at)
        else:
            return 0
        
        if self.db_manager is None:
            raise RuntimeError("Database manager is not initialized. Call setup() before using this method.")
        async with self.db_manager.get_pg_connection() as conn:
            count = await conn.fetchval("""
                SELECT COUNT(*) FROM conversation_messages
                WHERE conversation_id = $1
                AND timestamp > $2
                AND sender_id != $3
            """, conversation_id, last_read_at_dt, user_id)
            return count or 0


        # =========== REDIS MESSAGE DELIVERY ===========

    async def send_to_user(self, user_id: str, message: dict):
        """Publish message to user's Redis channel"""
        if self.redis_helper is None:
            raise RuntimeError("Redis helper is not initialized. Call setup() before using this method.")
        await self.redis_helper.publish_message(f"channel:{user_id}", message)
