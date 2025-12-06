"""
Simple AuthService class for handling basic authentication operations
"""
from datetime import datetime, timedelta, timezone
import asyncpg
from passlib.context import CryptContext
from typing import Optional
import jwt
from jwt.exceptions import InvalidTokenError
from pydantic import BaseModel

SECRET_KEY = "0c185d94cd33e8ccf9a2da73b2e2da8ec6de3170705c14e67240824edb88bf4e"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

class Token(BaseModel):
    access_token: str
    token_type: str

class AuthService:
    
    def __init__(self, db_url: str):
        self.db_url = db_url
        self.db_pool: Optional[asyncpg.Pool] = None
        self.pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

    async def setup(self):
        """Initialize database connection pool"""
        try:
            self.db_pool = await asyncpg.create_pool(self.db_url)
            print("Auth service database connection established !")
        except Exception as e:
            print(f"Failed to connect to database: {e}")

    async def cleanup(self):
        """Close database connection pool"""
        if self.db_pool:
            await self.db_pool.close()
            print("Auth service database connection closed")

    def hash_password(self, password: str) -> str:
        """Hash a password using bcrypt """
        return self.pwd_context.hash(password)

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash"""
        return self.pwd_context.verify(plain_password, hashed_password)

    async def register_user(self, email: str, password: str, name: str) -> bool:
        """Register a new user - returns True if successful, False if user exists or error"""
        if self.db_pool is None:
            print("Database not connected")
            return False
            
        if not email or not password or not name:
            print("Username or password empty")
            return False

        async with self.db_pool.acquire() as conn:
            try:
                # Check if user already exists
                existing = await conn.fetchrow("SELECT id FROM users WHERE email = $1", email)
                if existing:
                    print(f"Email {email} is already associated with an existing user")
                    return False

                # Create new user
                hashed_password = self.hash_password(password)
                await conn.execute(
                    "INSERT INTO users (username, password_hash, email, created_at) VALUES ($1, $2, $3, NOW())",
                    name, hashed_password, email
                )
                print(f"Email {email} registered successfully")
                return True
                
            except Exception as e:
                print(f"Error registering user with email {email}: {e}")
                return False

    async def login_user(self, email: str, password: str) -> Optional[dict]:
        """Check if email/password combination is valid"""
        if self.db_pool is None:
            print("Database not connected")
            return None

        async with self.db_pool.acquire() as conn:
            try:
                user = await conn.fetchrow(
                    "SELECT id, username, email, password_hash FROM users WHERE email = $1",
                    email
                )
                if user and self.verify_password(password, user['password_hash']):
                    # Update last seen timestamp
                    await conn.execute(
                        "UPDATE users SET last_seen = NOW() WHERE email = $1",
                        email
                    )
                    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
                    access_token = self.create_access_token(
                        data={"sub": str(user["id"])},
                        expires_delta=access_token_expires
                    )
                    
                                        
                    print(f"User {email} logged in successfully")
                    return {
                        "user": {
                            "id": str(user["id"]),
                            "email": user["email"],
                            "name": user["username"]
                        },
                        "access_token": access_token,
                        "token_type": "bearer"
                    }
                else:
                    print(f"Invalid credentials for user {email}")
                    return None
                    
            except Exception as e:
                print(f"Error during login for {email}: {e}")
                return None
    
    async def get_current_user(self, token: str) -> Optional[dict]:
        """Get current user from token"""
        token_data = self.verify_access_token(token)
        if token_data is None:
            print("Invalid token data")
            return None
        if self.db_pool is None:
            print("Database not connected")
            return None
        async with self.db_pool.acquire() as conn:
            try:
                user = await conn.fetchrow(
                    "SELECT id, username, email FROM users WHERE id = $1",
                    token_data["user_id"]
                )
                if user:
                    return {
                        "id": str(user["id"]),
                        "email": user["email"],
                        "name": user["username"]
                    }
                print("User not found")
                return None
            except Exception as e:
                print(f"Error fetching current user: {e}")
                return None 
        
        
    async def user_exists(self, email: str) -> bool:
        """Check if an email exists in the database"""
        if self.db_pool is None:
            return False

        async with self.db_pool.acquire() as conn:
            try:
                user = await conn.fetchrow("SELECT id FROM users WHERE email = $1", email)
                return user is not None
            except Exception as e:
                print(f"Error checking if user exists: {e}")
                return False

    def create_access_token(self, data: dict, expires_delta: timedelta | None = None):
        """Create a JWT access token"""
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.now(timezone.utc) + expires_delta
        else:
            expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
        return encoded_jwt
    
    def verify_access_token(self, token: str) -> Optional[dict]:
        """Verify a JWT access token and return the payload if valid"""
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            user_id: str = payload.get("sub")
            if user_id is None:
                print("Token missing email or user_id")
                return None
            return {"user_id": user_id}
        except InvalidTokenError as e:
            print(f"Invalid token: {e}")
            return None
        
    async def get_user_by_id(self, user_id: str) -> Optional[dict]:
        if self.db_pool is None:
            return None
        async with self.db_pool.acquire() as conn:
            user = await conn.fetchrow("SELECT id, username, email FROM users WHERE id = $1", user_id)
            if user:
                return {"id": str(user["id"]), "username": user["username"], "email": user["email"]}
            return None
        
    async def get_users_by_ids(self, user_ids: list) -> list:
        """Fetch multiple users by IDs"""
        if not user_ids or self.db_pool is None:
            return []
        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch("SELECT id, username, email FROM users WHERE id = ANY($1::uuid[])", user_ids)
            return [{"id": str(r["id"]), "username": r["username"], "email": r["email"]} for r in rows]
        
    async def get_users_by_emails(self, emails: list) -> list:
        """Fetch multiple users by emails"""
        if not emails or self.db_pool is None:
            return []
        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch("SELECT id, username, email FROM users WHERE email = ANY($1::text[])", emails)
            return [{"id": str(r["id"]), "username": r["username"], "email": r["email"]} for r in rows]


