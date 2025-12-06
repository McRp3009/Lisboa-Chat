"""
API Gateway for Chat Application Microservices
Handles HTTP forwarding and WebSocket connections with Redis pub/sub
"""
import asyncio
import json
import os
import sys
from contextlib import asynccontextmanager
from ws.connection_handler import ConnectionManager, WebSocketConnection
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect, Body, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
import httpx
import time
from fastapi import Depends

# Token validation dependency
security = HTTPBearer()

async def validate_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    headers = {"Authorization": f"Bearer {token}"}
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(f"{AUTH_SERVICE_URL}/verify-token?full=false", headers=headers)
        if resp.status_code != 200:
            raise HTTPException(status_code=401, detail="Invalid or expired token")
    except httpx.RequestError as e:
        print(f"Auth service request failed: {e}")
        raise HTTPException(status_code=503, detail="Auth service unavailable")
    return token

# Add parent directory to path for shared imports
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)

try:
    from core.config import config, print_config_summary, validate_config
except ImportError:
    class Config:
        APP_NAME = "Chat Gateway"
        VERSION = "1.0.0"
        HOST = "0.0.0.0"
        PORT = 8000
        LOG_LEVEL = "INFO"
        HEALTH_CHECK_PATH = "/health"
        READINESS_PATH = "/ready"
        LIVENESS_PATH = "/live"

    config = Config()

# -------------------
# Microservice URLs
# -------------------
AUTH_SERVICE_URL = os.getenv("AUTH_SERVICE_URL", "http://auth-service:8001")
CHAT_SERVICE_URL = os.getenv("CHAT_SERVICE_URL", "http://chat-service:8002")
MANAGEMENT_SERVICE_URL = os.getenv("MANAGEMENT_SERVICE_URL", "http://management-service:8003")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")

REQUEST_TIMEOUT = 30.0

# Service start time for uptime tracking
start_time = time.time()

# -------------------
# Gateway HTTP forwarder
# -------------------
class Gateway:
    def __init__(self):
        self.auth_base_url = AUTH_SERVICE_URL
        self.chat_base_url = CHAT_SERVICE_URL

    async def forward_request(self, method, service_url, path, headers=None, params=None, json_data=None, data=None):
        url = f"{service_url}{path}"
        try:
            async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
                response = await client.request(
                    method=method,
                    url=url,
                    headers=headers,
                    params=params,
                    json=json_data,
                    content=data
                )
            return response.status_code, response.json() if response.content else {}
        except httpx.TimeoutException:
            return 504, {"error": "Service timeout"}
        except httpx.ConnectError:
            return 503, {"error": "Service unavailable"}
        except Exception as e:
            return 500, {"error": str(e)}

    async def check_service_health(self, service_url: str) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                r = await client.get(f"{service_url}/health")
                return r.status_code == 200
        except Exception:
            return False

gateway = Gateway()
ws_handler = ConnectionManager()

# -------------------
# FastAPI setup
# -------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    print("🚀 Starting API Gateway...")
    if hasattr(config, "print_config_summary"):
        print_config_summary()
        validate_config()
    
    await ws_handler.start()
    
    services = {
        "auth-service": AUTH_SERVICE_URL,
        "chat-service": CHAT_SERVICE_URL,
        "management-service": MANAGEMENT_SERVICE_URL,
    }
    for name, url in services.items():
        status = "✅" if await gateway.check_service_health(url) else "❌"
        print(f"{status} {name}: {url}")
    
    yield
    
    await ws_handler.stop()
    print("🛑 API Gateway shutdown complete!")

app = FastAPI(
    title=config.APP_NAME,
    description="API Gateway for microservices chat application",
    version=config.VERSION,
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# -------------------
# Health endpoints
# -------------------
@app.get(config.HEALTH_CHECK_PATH)
async def health_check():
    """Enhanced health check endpoint with dependent service checks"""
    try:
        # Check dependent services
        auth_healthy = await gateway.check_service_health(AUTH_SERVICE_URL)
        chat_healthy = await gateway.check_service_health(CHAT_SERVICE_URL)
        management_healthy = await gateway.check_service_health(MANAGEMENT_SERVICE_URL)
        
        overall_status = "healthy" if auth_healthy and chat_healthy and management_healthy else "unhealthy"
        
        health_data = {
            "status": overall_status,
            "service": "api-gateway",
            "version": config.VERSION,
            "timestamp": time.time(),
            "uptime_seconds": time.time() - start_time,
            "services": {
                "auth_service": "healthy" if auth_healthy else "unhealthy",
                "chat_service": "healthy" if chat_healthy else "unhealthy",
                "management_service": "healthy" if management_healthy else "unhealthy"
            }
        }
        
        return JSONResponse(
            status_code=200 if overall_status == "healthy" else 503,
            content=health_data
        )
        
    except Exception as e:
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "service": "api-gateway",
                "version": config.VERSION,
                "timestamp": time.time(),
                "uptime_seconds": time.time() - start_time,
                "error": str(e)
            }
        )

@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    uptime = time.time() - start_time
    
    # Check service status
    auth_status = 1 if await gateway.check_service_health(AUTH_SERVICE_URL) else 0
    chat_status = 1 if await gateway.check_service_health(CHAT_SERVICE_URL) else 0
    management_status = 1 if await gateway.check_service_health(MANAGEMENT_SERVICE_URL) else 0
    
    metrics_data = f"""# HELP gateway_uptime_seconds Service uptime in seconds
# TYPE gateway_uptime_seconds gauge
gateway_uptime_seconds {uptime}

# HELP gateway_auth_service_available Auth service availability (1=available, 0=unavailable)
# TYPE gateway_auth_service_available gauge
gateway_auth_service_available {auth_status}

# HELP gateway_chat_service_available Chat service availability (1=available, 0=unavailable)
# TYPE gateway_chat_service_available gauge
gateway_chat_service_available {chat_status}

# HELP gateway_management_service_available Management service availability (1=available, 0=unavailable)
# TYPE gateway_management_service_available gauge
gateway_management_service_available {management_status}

# HELP gateway_health_status Service health status (1=healthy, 0=unhealthy)
# TYPE gateway_health_status gauge
gateway_health_status {1 if auth_status == 1 and chat_status == 1 and management_status == 1 else 0}

# HELP gateway_websocket_connections_active Active WebSocket connections
# TYPE gateway_websocket_connections_active gauge
gateway_websocket_connections_active {ws_handler.get_active_connections_count()}
"""
    
    return Response(content=metrics_data, media_type="text/plain")

@app.get(config.READINESS_PATH)
async def readiness_check():
    services_health = {
        "auth": await gateway.check_service_health(AUTH_SERVICE_URL),
        "chat": await gateway.check_service_health(CHAT_SERVICE_URL),
    }
    all_healthy = all(services_health.values())
    return {"status": "ready" if all_healthy else "not_ready", "services": services_health}

@app.get(config.LIVENESS_PATH)
async def liveness_check():
    return {"status": "alive"}

@app.get("/api")
async def root(token: str = Depends(validate_token)):
    return {"message": "Chat API Gateway is running!", "version": config.VERSION}

@app.get("/api/status")
async def get_status(token: str = Depends(validate_token)):
    services_health = {
        "auth": await gateway.check_service_health(AUTH_SERVICE_URL),
        "chat": await gateway.check_service_health(CHAT_SERVICE_URL),
    }
    return {"gateway": "healthy", "services": services_health, "version": config.VERSION}

# -------------------
# AUTH SERVICE ROUTES
# -------------------
@app.post("/api/register")
async def register(request: Request):
    body = await request.body()
    status, resp = await gateway.forward_request("POST", AUTH_SERVICE_URL, "/register", headers=dict(request.headers), data=body)
    if status != 200:
        raise HTTPException(status_code=status, detail=resp.get("detail", "Registration failed"))
    return resp

@app.post("/api/login")
async def login(request: Request):
    body = await request.body()
    status, resp = await gateway.forward_request("POST", AUTH_SERVICE_URL, "/login", headers=dict(request.headers), data=body)
    if status != 200:
        raise HTTPException(status_code=status, detail=resp.get("detail", "Login failed"))
    return resp

@app.get("/api/check-user/{username}")
async def check_user(username: str, token: str = Depends(validate_token)):
    status, resp = await gateway.forward_request("GET", AUTH_SERVICE_URL, f"/check-user/{username}")
    return JSONResponse(content=resp, status_code=status)

@app.get("/api/user/{username}")
async def get_user(username: str, token: str = Depends(validate_token)):
    status, resp = await gateway.forward_request("GET", AUTH_SERVICE_URL, f"/user/{username}")
    if status != 200:
        raise HTTPException(status_code=status, detail=resp.get("detail", "User not found"))
    return resp

# @app.get("/logout/{userId}")
# async def logout(userId: str):
#     await ws_handler.disconnect_user(userId)
#     return JSONResponse(content={"detail": "Logout successful"}, status_code=200)

# -------------------
# CHAT SERVICE ROUTES
# -------------------

@app.post("/api/conversations/{conversation_id}/read")
async def mark_conversation_read(conversation_id: str, payload: dict = Body(...), token: str = Depends(validate_token)):
    user_id = payload.get("user_id")
    if not user_id:
        raise HTTPException(status_code=400, detail="Missing user_id in body")
    status, resp = await gateway.forward_request(
        "POST",
        MANAGEMENT_SERVICE_URL,
        f"/conversations/{conversation_id}/read",
        json_data={"user_id": user_id}
    )
    return JSONResponse(content=resp, status_code=status)

# Get all conversations associated with a user
@app.get("/api/conversations/{user_id}")
async def get_user_conversations(user_id: str, token: str = Depends(validate_token)):
    status, resp = await gateway.forward_request("GET", MANAGEMENT_SERVICE_URL, f"/conversations/{user_id}")
    return JSONResponse(content=resp, status_code=status)

# Get messages from a specific conversation
@app.get("/api/conversations/{conversation_id}/messages")
async def get_conversation_messages(conversation_id: str, request: Request, token: str = Depends(validate_token)):
    print(f"Fetching messages for conversation {conversation_id}...")
    params = dict(request.query_params)
    status, resp = await gateway.forward_request(
        "GET", CHAT_SERVICE_URL, f"/conversations/{conversation_id}/messages", params=params
    )
    return JSONResponse(content=resp, status_code=status)

@app.post("/api/conversations/{conversation_id}/messages")
async def send_message(conversation_id: str, request: Request, token: str = Depends(validate_token)):
    body = await request.body()
    status, resp = await gateway.forward_request("POST", CHAT_SERVICE_URL, f"/conversations/{conversation_id}/messages", headers=dict(request.headers), data=body)
    return JSONResponse(content=resp, status_code=status)

# Get conversation info
@app.get("/api/conversations/{conversation_id}/info")
async def get_conversation_info(conversation_id: str, request: Request, token: str = Depends(validate_token)):
    params = dict(request.query_params)
    status, resp = await gateway.forward_request("GET", MANAGEMENT_SERVICE_URL, f"/conversations/{conversation_id}/info", params=params)
    return JSONResponse(content=resp, status_code=status)


# create a new conversation (group and dm)
@app.post("/api/conversations")
async def create_conversation(request: Request, token: str = Depends(validate_token)):
    print("Creating conversation...")
    body = await request.body()
    status, resp = await gateway.forward_request("POST", MANAGEMENT_SERVICE_URL, "/conversations", headers=dict(request.headers), data=body)
    return JSONResponse(content=resp, status_code=status)

@app.post("/api/messages/history")
async def get_message_history(request: Request, token: str = Depends(validate_token)):
    body = await request.body()
    status, resp = await gateway.forward_request("POST", CHAT_SERVICE_URL, "/messages/history", headers=dict(request.headers), data=body)
    return JSONResponse(content=resp, status_code=status)

@app.get("/api/chat/status")
async def get_chat_status(token: str = Depends(validate_token)):
    status, resp = await gateway.forward_request("GET", CHAT_SERVICE_URL, "/status")
    return JSONResponse(content=resp, status_code=status)

@app.post("/api/verify-token")
async def verify_token(request: Request):
    # Forward the Authorization header and body to auth-service
    headers = {"Authorization": request.headers.get("authorization", "")}
    body = await request.body()
    async with httpx.AsyncClient() as client:
        resp = await client.post(f"{AUTH_SERVICE_URL}/verify-token", headers=headers, content=body)
    return JSONResponse(status_code=resp.status_code, content=resp.json())

# -------------------
# WebSocket endpoint
# -------------------

# WebSocket endpoint for real-time messaging (used by gateway to respond to the client)
@app.websocket("/api/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=4401)
        print(f"WebSocket rejected for {user_id}: missing token")
        return

    # Validate token with auth-service
    headers = {"Authorization": f"Bearer {token}"}
    async with httpx.AsyncClient() as client:
        resp = await client.post(f"{AUTH_SERVICE_URL}/verify-token?full=false", headers=headers)
        if resp.status_code != 200:
            await websocket.close(code=4401)
            print(f"WebSocket rejected for {user_id}: invalid token")
            return

    await websocket.accept()
    print(f"Connection open for {user_id}")
    connection = WebSocketConnection(websocket, user_id)
    await ws_handler.register_connection(connection)
    try:
        while True:
            try:
                await asyncio.wait_for(websocket.receive_text(), timeout=3)
            except asyncio.TimeoutError:
                continue
    except WebSocketDisconnect:
        print(f"Connection closed for {user_id}")
    finally:
        await ws_handler.unregister_connection(connection)

# -------------------
# Run server
# -------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=config.HOST, port=config.PORT, log_level=config.LOG_LEVEL.lower())