from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from contextlib import asynccontextmanager
from typing import Optional, List
import os
import time
import asyncio
from fastapi import status, Query
from fastapi.responses import JSONResponse, Response
from prometheus_client import Gauge, Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

from auth_service import AuthService

# Configuration
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://authuser:authpass@postgres:5432/authdb")
PORT = int(os.getenv("PORT", 8001))

# Initialize auth service
auth_service = AuthService(DATABASE_URL)
security = HTTPBearer()
start_time = time.time()

# Prometheus metrics
auth_service_uptime_seconds = Gauge('auth_service_uptime_seconds', 'Service uptime in seconds')
auth_service_database_connected = Gauge('auth_service_database_connected', 'Database connection status (1=connected, 0=disconnected)')
auth_service_health_status = Gauge('auth_service_health_status', 'Service health status (1=healthy, 0=unhealthy)')
auth_service_total_users = Gauge('auth_service_total_users', 'Total number of registered users')
auth_service_failed_logins = Counter('auth_service_failed_logins', 'Number of failed login attempts')
auth_service_successful_logins = Counter('auth_service_successful_logins', 'Number of successful login attempts')
auth_service_registration_latency = Histogram('auth_service_registration_latency_seconds', 'Time taken to register a user')

# Starting Values
auth_service_failed_logins.inc(0)
auth_service_successful_logins.inc(0)
auth_service_registration_latency.observe(0)

async def get_total_users_count():
    """Get total number of registered users"""
    try:
        if auth_service.db_pool:
            async with auth_service.db_pool.acquire() as conn:
                result = await conn.fetchval("SELECT COUNT(*) FROM users")
                return result or 0
    except Exception as e:
        print(f"Failed to fetch total users count: {e}")
        raise
    return 0

async def update_metrics_async():
    while True:
        uptime = time.time() - start_time
        auth_service_uptime_seconds.set(uptime)
        db_status = 1 if auth_service.db_pool else 0
        auth_service_database_connected.set(db_status)
        auth_service_health_status.set(db_status)
        try:
            count = await get_total_users_count()
            auth_service_total_users.set(count)
        except Exception as e:
            print(f"Failed to fetch total users count: {e}")
            auth_service_total_users.set(0)
        await asyncio.sleep(10)

@asynccontextmanager
async def lifespan(app: FastAPI):
    global start_time
    start_time = time.time()
    # Setup auth service (DB pool, etc.)
    await auth_service.setup()
    print("Auth service started !!!")
    # Start metrics update task
    metrics_task = asyncio.create_task(update_metrics_async())
    yield
    # Shutdown logic
    metrics_task.cancel()
    await auth_service.cleanup()
    print("Auth service stopped")

class RegisterRequest(BaseModel):
    email: str
    password: str
    name: str

class LoginRequest(BaseModel):
    email: str
    password: str

async def getCurrentUser(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    user = await auth_service.get_current_user(token)
    if not user:
        raise HTTPException(status_code=401,
                            detail="Invalid authentication credentials",
                            headers={"WWW-Authenticate": "Bearer"})
    return user

class LoginResponse(BaseModel):
    user: dict
    access_token: str
    token_type: str

class AuthResponse(BaseModel):
    success: bool
    message: str
    username: Optional[str] = None

app = FastAPI(
    title="Auth Service", 
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/metrics")
async def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.get("/health")
async def health_check():
    """Enhanced health check endpoint with database connectivity"""
    try:
        if auth_service.db_pool:
            async with auth_service.db_pool.acquire() as conn:
                await conn.fetchval("SELECT 1")
            db_status = "healthy"
        else:
            db_status = "disconnected"
        
        health_data = {
            "status": "healthy" if db_status == "healthy" else "unhealthy",
            "service": "auth-service",
            "version": "1.0.0",
            "timestamp": time.time(),
            "uptime_seconds": time.time() - start_time,
            "database": db_status
        }
        
        print("Health check data:", health_data)
        
        if db_status == "healthy":
            return JSONResponse(
                status_code=status.HTTP_200_OK,
                content=health_data
            )
        else:
            return JSONResponse(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                content=health_data
            )
            
    except Exception as e:
        print(f"Health check failed: {e}")
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "unhealthy",
                "service": "auth-service",
                "version": "1.0.0",
                "timestamp": time.time(),
                "uptime_seconds": time.time() - start_time,
                "error": str(e)
            }
        )

@app.post("/register", response_model=AuthResponse)
async def register(request: RegisterRequest):
    """Register a new user"""
    with auth_service_registration_latency.time():
        success = await auth_service.register_user(request.email, request.password, request.name)
    if success:
        return AuthResponse(
            success=True,
            message="User registered successfully",
            username=request.name
        )
    else:
        raise HTTPException(
            status_code=400,
            detail="Registration failed - user may already exist"
        )

@app.post("/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    """Login user"""
    response = await auth_service.login_user(request.email, request.password)
    print("Response to login: ", response)
    if response:
        auth_service_successful_logins.inc()
        return LoginResponse(user=response["user"],
                             access_token=response["access_token"],
                             token_type=response["token_type"])
    else:
        auth_service_failed_logins.inc()
        raise HTTPException(
            status_code=401,
            detail=response["message"] if response and "message" in response else "Invalid email or password"
        )

@app.get("/check-user/{username}")
async def check_user(username: str):
    """Check if username exists"""
    exists = await auth_service.user_exists(username)
    return {"exists": exists}

@app.get("/me")
async def get_me(current_user: dict = Depends(getCurrentUser)):
    """Get current user info"""
    return {"user": current_user}

@app.post("/verify-token")
async def verify_token(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    full: bool = Query(False, description="If true, fetch full user from DB")
):
    """Verify JWT token and optionally check user exists in DB."""
    token = credentials.credentials

    # Fast JWT validation
    payload = auth_service.verify_access_token(token)
    if not payload:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    user_id = payload.get("user_id")
    if not user_id:
        raise HTTPException(
            status_code=401,
            detail="Token missing user_id",
            headers={"WWW-Authenticate": "Bearer"}
        )

    if not full:
        # Just return user_id (fast, no DB)
        return {"valid": True, "user": {"id": user_id}}

    # Optionally check user exists in DB
    user = await auth_service.get_user_by_id(user_id)
    if user:
        return {"valid": True, "user": user}
    else:
        raise HTTPException(
            status_code=401,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"}
        )
        
@app.get("/users/{user_id}")
async def get_user_by_id(user_id: str):
    """Return user info by user ID"""
    user = await auth_service.get_user_by_id(user_id)
    if user:
        return user
    raise HTTPException(status_code=404, detail="User not found")

class UserIdsRequest(BaseModel):
    ids: List[str]

@app.post("/users/by_ids")
async def get_users_by_ids(request: UserIdsRequest):
    """Fetch multiple users by their IDs"""
    users = await auth_service.get_users_by_ids(request.ids)
    return {"users": users}

class UserEmailsRequest(BaseModel):
    emails: List[str]

@app.post("/users/by_emails")
async def get_users_by_emails(request: UserEmailsRequest):
    """Fetch multiple users by their email addresses"""
    users = await auth_service.get_users_by_emails(request.emails)
    return {"users": users}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)