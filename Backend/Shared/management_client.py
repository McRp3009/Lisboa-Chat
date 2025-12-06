import aiohttp
import os

MANAGEMENT_SERVICE_URL = os.environ.get("MANAGEMENT_SERVICE_URL", "http://management-service:8000")


class ManagementClient:
    """Client to fetch conversation info from the Management Service"""
    def __init__(self):
        self.base_url = MANAGEMENT_SERVICE_URL

    async def is_user_in_conversation(self, user_id: str, conversation_id: str) -> bool:
        """Check if a user is a member of a conversation"""
        url = f"{self.base_url}/conversations/{conversation_id}/members/{user_id}"
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return data.get("is_member", False)
                return False

    async def get_conversation_members(self, conversation_id: str) -> list:
        """Get all member IDs of a conversation"""
        url = f"{self.base_url}/conversations/{conversation_id}/members"
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return data.get("members", [])
                return []

    async def get_conversation_info(self, conversation_id: str) -> dict:
        print(f"Fetching metadata for conversation {conversation_id}")
        """Get conversation metadata like name and type"""
        url = f"{self.base_url}/conversations/{conversation_id}/metadata"
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                if resp.status == 200:
                    return await resp.json()
                return {"id": conversation_id, "name": "Unknown", "type": None}
