"""
ManagementService - handles conversation creation, user management, and administrative functions
"""
import json
import os
import sys
from datetime import datetime
from typing import Optional, Dict, Set
import asyncio

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)

try:
    from Shared.database import get_database_manager, RedisHelper
    from Shared.auth_client import AuthClient
    from Shared.chat_client import ChatClient
except ImportError:
    sys.path.append('/app')
    from Shared.database import get_database_manager, RedisHelper

class ManagementService:
    """Management service handling conversation creation and user management"""
    def __init__(self):
        self.db_manager = None
        self.redis_helper = None
        self.auth_client = AuthClient()
        self.chat_client = ChatClient()

    async def setup(self):
        try:
            self.db_manager = get_database_manager(use_postgres=True, use_redis=False)
            await self.db_manager.initialize()
            print("✅ Chat service database connection established")
        except Exception as e:
            print(f"❌ Failed to connect to database: {e}")
            raise

    async def cleanup(self):
        if self.db_manager:
            await self.db_manager.close()
            
    async def mark_conversation_read(self, conversation_id: str, user_id: str):
        if self.db_manager is None:
            raise RuntimeError("Database manager is not initialized. Call setup() before using this method.")
        async with self.db_manager.get_pg_connection() as conn:
            await conn.execute("""
                UPDATE conversation_members 
                SET last_read_at = NOW() 
                WHERE conversation_id = $1 AND user_id = $2
            """, conversation_id, user_id)
    
    async def get_user_conversations(self, user_id: str) -> list:
        """Fetch all conversations for a user using AuthClient for members and ChatClient for messages"""
        if self.db_manager is None:
            raise RuntimeError("Database manager is not initialized. Call setup() before using this method.")
        if not hasattr(self, 'chat_client'):
            raise RuntimeError("Chat client is not initialized. Assign self.chat_client before calling this method.")

        async with self.db_manager.get_pg_connection() as conn:
            # Fetch basic conversation info
            conversations = await conn.fetch("""
                SELECT c.id, c.type, c.name, c.updated_at, cm.last_read_at
                FROM conversations c
                JOIN conversation_members cm ON c.id = cm.conversation_id
                WHERE cm.user_id = $1
                ORDER BY c.updated_at DESC
            """, user_id)

            result = []
            for conv in conversations:
                conv_data = dict(conv)

                # Fetch member IDs
                member_rows = await conn.fetch("""
                    SELECT user_id
                    FROM conversation_members
                    WHERE conversation_id = $1
                """, conv['id'])
                member_ids = [str(m['user_id']) for m in member_rows]

                # Fetch member info from AuthClient
                members_info = await self.auth_client.get_users_by_ids(member_ids)
                conv_data['members'] = members_info

                # Handle DM conversation name
                if conv['type'] == 'dm' and not conv['name']:
                    other_members = [m for m in members_info if m['id'] != user_id]
                    conv_data['name'] = other_members[0]['username'] if other_members else 'Unknown User'

                # Get last message from ChatClient
                last_msg = await self.chat_client.get_last_message(conv['id'])
                if last_msg:
                    conv_data['last_message'] = last_msg['content']
                    conv_data['last_sender_id'] = last_msg['sender_id']
                    sender_info = next((m for m in members_info if m['id'] == last_msg['sender_id']), None)
                    conv_data['last_sender_name'] = sender_info['username'] if sender_info else 'Unknown'
                    conv_data['last_message_time'] = last_msg['timestamp']

                # Get unread count from ChatClient
                unread_count_json = await self.chat_client.get_unread_count(conv['id'], user_id, conv['last_read_at'].isoformat() if conv['last_read_at'] else None)
                
                print(f"Unread count json: {unread_count_json}")
                
                conv_data['unread_count'] = unread_count_json.get('unread_count', 0)
                
                print(f"Conversation {conv['id']} data: {conv_data}")
                
                result.append(conv_data)
                print(f"Conversation {conv['id']} unread count: {conv_data['unread_count']}")

            print(f"Fetched {len(result)} conversations for user {user_id}")
            return result
    
    async def create_conversation_with_emails(self, participant_emails: list, group_name: str = None) -> dict:
        """Create a conversation using emails (user info fetched via auth_client)"""
        if self.db_manager is None:
            raise RuntimeError("Database manager is not initialized. Call setup() before using this method.")
        try:
            # Resolve emails to user IDs via auth_client
            users_info = await self.auth_client.get_users_by_emails(participant_emails)
            if len(users_info) != len(participant_emails):
                missing = set(participant_emails) - {u['email'] for u in users_info}
                raise Exception(f"Users not found for emails: {missing}")
            user_ids = [str(u['id']) for u in users_info]

            conv_type = "dm" if len(user_ids) == 2 else "group"
            name = group_name.strip() if group_name and group_name.strip() else ("Group Chat" if conv_type == 'group' else None)

            async with self.db_manager.get_pg_connection() as conn:
                is_new_conversation = True
                conv_id = None

                if conv_type == 'dm':
                    existing = await conn.fetchval("""
                        SELECT c.id
                        FROM conversations c
                        JOIN conversation_members cm1 ON c.id = cm1.conversation_id AND cm1.user_id = $1
                        JOIN conversation_members cm2 ON c.id = cm2.conversation_id AND cm2.user_id = $2
                        WHERE c.type = 'dm' AND (SELECT COUNT(*) FROM conversation_members WHERE conversation_id = c.id) = 2
                    """, user_ids[0], user_ids[1])
                    if existing:
                        conv_id = str(existing)
                        is_new_conversation = False
                    else:
                        conv_id = await conn.fetchval("INSERT INTO conversations (type) VALUES ('dm') RETURNING id")
                        await conn.execute("""
                            INSERT INTO conversation_members (conversation_id, user_id)
                            VALUES ($1, $2), ($1, $3)
                        """, conv_id, user_ids[0], user_ids[1])
                else:
                    conv_id = await conn.fetchval("INSERT INTO conversations (type, name) VALUES ('group', $1) RETURNING id", name)
                    for uid in user_ids:
                        await conn.execute("INSERT INTO conversation_members (conversation_id, user_id) VALUES ($1, $2)", conv_id, uid)

                conv_info = await conn.fetchrow("SELECT id, type, name, created_at, updated_at FROM conversations WHERE id = $1", conv_id)

                return {
                    **dict(conv_info),
                    "members": users_info,
                    "messages": [],
                    "is_new": is_new_conversation
                }
        except Exception as e:
            print(f"❌ Exception in create_conversation_with_emails: {e}, participants: {participant_emails}, group_name: {group_name}")
            raise
            
    async def get_conversation_info(self, conversation_id: str, user_id: str) -> dict:
        """Get conversation info including members"""
        if self.db_manager is None:
            raise RuntimeError("Database manager not initialized")

        async with self.db_manager.get_pg_connection() as conn:
            # Verify membership
            is_member = await conn.fetchval("""
                SELECT EXISTS(
                    SELECT 1 FROM conversation_members
                    WHERE conversation_id = $1 AND user_id = $2
                )
            """, conversation_id, user_id)
            if not is_member:
                raise Exception("Not a member of this conversation")

            conv_info = await conn.fetchrow("SELECT id, type, name, created_at, updated_at FROM conversations WHERE id = $1", conversation_id)

            # Get member IDs and resolve via auth_client
            member_rows = await conn.fetch("SELECT user_id FROM conversation_members WHERE conversation_id = $1", conversation_id)
            member_ids = [str(m['user_id']) for m in member_rows]
            members_info = await self.auth_client.get_users_by_ids(member_ids)

            return {
                "conversation": dict(conv_info),
                "members": members_info
            }
            
    async def is_user_in_conversation(self, user_id: str, conversation_id: str) -> bool:
        """Check if a user is part of a given conversation"""
        if self.db_manager is None:
            raise RuntimeError("Database manager not initialized")

        async with self.db_manager.get_pg_connection() as conn:
            result = await conn.fetchval("""
                SELECT EXISTS(
                    SELECT 1 FROM conversation_members
                    WHERE user_id = $1 AND conversation_id = $2
                )
            """, user_id, conversation_id)
            return bool(result)

    async def get_conversation_members(self, conversation_id: str) -> list:
        """Return list of user IDs for all members of a conversation"""
        if self.db_manager is None:
            raise RuntimeError("Database manager not initialized")

        async with self.db_manager.get_pg_connection() as conn:
            rows = await conn.fetch("""
                SELECT user_id FROM conversation_members
                WHERE conversation_id = $1
            """, conversation_id)
            return [r["user_id"] for r in rows]

    async def get_conversation_metadata(self, conversation_id: str) -> dict:
        """Return basic conversation metadata (id, name, type)"""
        if self.db_manager is None:
            raise RuntimeError("Database manager not initialized")
        
        print(f"Fetching metadata for conversation {conversation_id}")

        async with self.db_manager.get_pg_connection() as conn:
            convo = await conn.fetchrow("""
                SELECT id, name, type, created_at, updated_at
                FROM conversations
                WHERE id = $1
            """, conversation_id)
            if not convo:
                print(f"Conversation {conversation_id} not found")
                return {"id": conversation_id, "name": "Unknown", "type": None}
            return dict(convo)
