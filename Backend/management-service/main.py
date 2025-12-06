"""
Management Microservice
Handles conversation creation, user management, and administrative functions
"""
import os
import sys
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, status, Body, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel
from typing import Optional, List
import time
import asyncio

from prometheus_client import Gauge, Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

# Add parent directory to path for shared imports
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)

from management_service import ManagementService

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://managementuser:managementpass@postgres:5432/managementdb")
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379")
PORT = int(os.getenv("PORT", 8003))

start_time = time.time()
management_service = None

# Prometheus metrics
management_service_uptime_seconds = Gauge('management_service_uptime_seconds', 'Service uptime in seconds')
management_service_database_connected = Gauge('management_service_database_connected', 'Database connection status (1=connected, 0=disconnected)')
management_service_health_status = Gauge('management_service_health_status', 'Service health status (1=healthy, 0=unhealthy)')
management_service_total_conversations = Gauge('management_service_total_conversations', 'Total number of conversations created')
management_service_conversations_created = Counter('management_service_conversations_created', 'Number of conversations created')
management_service_conversation_creation_latency = Histogram('management_service_conversation_creation_latency_seconds', 'Time taken to create a conversation')
management_service_failed_conversation_creations = Counter('management_service_failed_conversation_creations', 'Number of failed conversation creations')

# Initialize metrics so they show up in Prometheus
management_service_conversations_created.inc(0)
management_service_failed_conversation_creations.inc(0)
management_service_conversation_creation_latency.observe(0)

class CreateConversationRequest(BaseModel):
    participant_emails: List[str]
    group_name: Optional[str] = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global management_service, start_time
    start_time = time.time()
    print("🚀 Starting Management Service...")
    management_service = ManagementService()
    await management_service.setup()
    print("✅ Management Service ready")
    # Start metrics update task
    metrics_task = asyncio.create_task(update_metrics_async())
    yield
    metrics_task.cancel()
    await management_service.cleanup()
    print("✅ Management Service shutdown complete")

async def get_total_conversations_count():
    """Get total number of conversations"""
    try:
        if management_service and hasattr(management_service, 'db_manager') and management_service.db_manager:
            async with management_service.db_manager.get_pg_connection() as conn:
                result = await conn.fetchval("SELECT COUNT(*) FROM conversations")
                return result or 0
    except Exception:
        pass
    return 0

async def update_metrics_async():
    while True:
        uptime = time.time() - start_time
        management_service_uptime_seconds.set(uptime)
        db_status = 0
        health_status = 0
        # Check DB
        if management_service and hasattr(management_service, 'db_manager') and management_service.db_manager:
            try:
                async with management_service.db_manager.get_pg_connection() as conn:
                    await conn.fetchval("SELECT 1")
                db_status = 1
            except Exception:
                db_status = 0
        health_status = 1 if db_status == 1 else 0
        management_service_database_connected.set(db_status)
        management_service_health_status.set(health_status)
        # Total conversations
        try:
            count = await get_total_conversations_count()
            management_service_total_conversations.set(count)
        except Exception:
            management_service_total_conversations.set(0)
        await asyncio.sleep(10)

app = FastAPI(
    title="Management Service",
    description="Handles conversation creation, user management, and administrative functions",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

@app.get("/metrics")
async def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.get("/health")
async def health_check():
    """Enhanced health check endpoint with database connectivity"""
    try:
        if not management_service:
            return JSONResponse(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                content={
                    "status": "unhealthy",
                    "service": "management-service",
                    "version": "1.0.0",
                    "timestamp": time.time(),
                    "error": "Service not initialized"
                }
            )
        db_status = "healthy"
        try:
            if hasattr(management_service, 'db_manager') and management_service.db_manager:
                async with management_service.db_manager.get_pg_connection() as conn:
                    await conn.fetchval("SELECT 1")
        except Exception:
            db_status = "unhealthy"
        overall_status = "healthy" if db_status == "healthy" else "unhealthy"
        health_data = {
            "status": overall_status,
            "service": "management-service",
            "version": "1.0.0",
            "timestamp": time.time(),
            "uptime_seconds": time.time() - start_time,
            "database": db_status
        }
        return JSONResponse(
            status_code=status.HTTP_200_OK if overall_status == "healthy" else status.HTTP_503_SERVICE_UNAVAILABLE,
            content=health_data
        )
    except Exception as e:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "unhealthy",
                "service": "management-service",
                "version": "1.0.0",
                "timestamp": time.time(),
                "uptime_seconds": time.time() - start_time,
                "error": str(e)
            }
        )

@app.get("/")
async def root():
    return {"service": "management-service", "status": "running", "version": "1.0.0"}

@app.get("/status")
async def get_status():
    return {"status": "ok", "service": "management-service"}

@app.get("/conversations/{user_id}")
async def get_user_conversations(user_id: str):
    """Get all conversations for user (for sidebar)"""
    if management_service is None:
        raise HTTPException(status_code=500, detail="Management service not initialized")
    try:
        conversations = await management_service.get_user_conversations(user_id)
        return {"conversations": conversations}
    except Exception as e:
        print(f"❌ Error getting conversations for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get conversations")

@app.post("/conversations")
async def create_conversation(request: CreateConversationRequest):
    print(f"Creating conversation with participants: {request.participant_emails}, group_name: {request.group_name}")
    """Create a new conversation (DM or group) based on participant emails"""
    try:
        if not request.participant_emails or len(request.participant_emails) < 2:
            raise HTTPException(status_code=400, detail="At least two participant emails required")
        if management_service is None:
            print("❌ Management service not initialized")
            raise HTTPException(status_code=500, detail="Management service not initialized")
        with management_service_conversation_creation_latency.time():
            conversation = await management_service.create_conversation_with_emails(request.participant_emails, request.group_name)
        management_service_conversations_created.inc()
        return {"conversation": conversation}
    except Exception as e:
        management_service_failed_conversation_creations.inc()
        print(f"❌ Error creating conversation: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/conversations/{conversation_id}/info")
async def get_conversation_info(conversation_id: str, user_id: str):
    try:
        if management_service is None:
            raise HTTPException(status_code=500, detail="Management service not initialized")
        info = await management_service.get_conversation_info(conversation_id, user_id)
        return info
    except Exception as e:
        print(f"❌ Error getting conversation info: {e}")
        raise HTTPException(status_code=500, detail="Failed to get conversation info")

@app.post("/conversations/{conversation_id}/read")
async def mark_conversation_read(conversation_id: str, user_id: str = Body(..., embed=True)):
    """Mark all messages in a conversation as read for a user"""
    if not user_id:
        raise HTTPException(status_code=400, detail="Missing user_id in body")
    if management_service is None:
        raise HTTPException(status_code=500, detail="Management service not initialized")
    await management_service.mark_conversation_read(conversation_id, user_id)
    return {"success": True}

@app.get("/conversations/{conversation_id}/members/{user_id}")
async def check_user_membership(conversation_id: str, user_id: str):
    """Check if a user is a member of a conversation"""
    if management_service is None:
        raise HTTPException(status_code=500, detail="Management service not initialized")
    try:
        is_member = await management_service.is_user_in_conversation(user_id, conversation_id)
        return {"is_member": is_member}
    except Exception as e:
        print(f"❌ Error checking membership for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to check membership")

@app.get("/conversations/{conversation_id}/members")
async def get_conversation_members(conversation_id: str):
    """Get all member IDs for a conversation"""
    if management_service is None:
        raise HTTPException(status_code=500, detail="Management service not initialized")
    try:
        members = await management_service.get_conversation_members(conversation_id)
        return {"members": members}
    except Exception as e:
        print(f"❌ Error getting members for conversation {conversation_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get members")

@app.get("/conversations/{conversation_id}/metadata")
async def get_conversation_metadata(conversation_id: str):
    print(f"Fetching metadata for conversation {conversation_id}")
    """Get conversation metadata (id, name, type)"""
    if management_service is None:
        raise HTTPException(status_code=500, detail="Management service not initialized")
    try:
        info = await management_service.get_conversation_metadata(conversation_id)
        return info
    except Exception as e:
        print(f"❌ Error getting metadata for conversation {conversation_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to get metadata")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app, 
        host="0.0.0.0", 
        port=PORT, 
        log_level="info"
    )