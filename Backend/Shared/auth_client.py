import aiohttp
import os

AUTH_SERVICE_URL = os.environ.get("AUTH_SERVICE_URL", "http://auth-service:8000")

class AuthClient:
    """Client to fetch user information from the Auth Service"""
    def __init__(self):
        self.base_url = AUTH_SERVICE_URL

    async def get_user(self, user_id: str) -> dict:
        """Fetch user info by user_id"""
        url = f"{self.base_url}/users/{user_id}"
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                if resp.status == 200:
                    return await resp.json()
                else:
                    return {"id": user_id, "username": "Unknown", "email": None}
                
    async def get_users_by_ids(self, user_ids: list) -> list:
        """
        Fetch user info for a list of user IDs.
        Returns a list of dicts with keys: id, username, email.
        """
        return await self._fetch_from_auth_service("/users/by_ids", {"ids": user_ids})

    async def get_users_by_emails(self, emails: list) -> list:
        """
        Fetch user info for a list of emails.
        Returns a list of dicts with keys: id, username, email.
        """
        return await self._fetch_from_auth_service("/users/by_emails", {"emails": emails})

    async def _fetch_from_auth_service(self, endpoint: str, payload: dict) -> list:
        url = f"{self.base_url}{endpoint}"
        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(url, json=payload) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data.get("users", [])
                    else:
                        print(f"AuthService returned {resp.status} for {endpoint}")
                        return []
            except Exception as e:
                print(f"Failed to fetch from AuthService {endpoint}: {e}")
                return []
