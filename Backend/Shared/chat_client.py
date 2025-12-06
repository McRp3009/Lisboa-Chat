"""
ChatClient - centralized client for ChatService
"""
import aiohttp
import os

CHAT_SERVICE_URL = os.environ.get("CHAT_SERVICE_URL", "http://chat-service:8000")


class ChatClient:
    """Client for interacting with ChatService APIs"""

    def __init__(self, base_url: str = None):
        self.base_url = base_url or CHAT_SERVICE_URL

    async def get_last_message(self, conversation_id: str):
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{self.base_url}/conversations/{conversation_id}/last-message") as resp:
                if resp.status == 200:
                    return await resp.json()
                return None

    async def get_unread_count(self, conversation_id: str, user_id: str, last_read_at: str):
        params = {'last_read_at': last_read_at}
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{self.base_url}/conversations/{conversation_id}/unread/{user_id}", params=params
            ) as resp:
                if resp.status == 200:
                    return await resp.json()
                return {"unread_count": 0}
