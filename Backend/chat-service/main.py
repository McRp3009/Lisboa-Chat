"""
Chat Microservice (Refactored for Prometheus)
Handles real-time messaging, WebSocket connections, and message delivery
"""
import os
import sys
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Body, Query, status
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

from chat_service import ChatService

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://chatuser:chatpass@postgres:5432/chatdb")
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379")
PORT = int(os.getenv("PORT", 8002))

start_time = time.time()
chat_service = None

# Prometheus metrics
chat_service_uptime_seconds = Gauge('chat_service_uptime_seconds', 'Service uptime in seconds')
chat_service_database_connected = Gauge('chat_service_database_connected', 'Database connection status (1=connected, 0=disconnected)')
chat_service_redis_connected = Gauge('chat_service_redis_connected', 'Redis connection status (1=connected, 0=disconnected)')
chat_service_health_status = Gauge('chat_service_health_status', 'Service health status (1=healthy, 0=unhealthy)')
chat_service_total_messages = Gauge('chat_service_total_messages', 'Total number of messages sent')
chat_service_messages_sent = Counter('chat_service_messages_sent', 'Number of messages sent')
chat_service_messages_failed = Counter('chat_service_messages_failed', 'Number of failed message sends')
chat_service_message_latency = Histogram('chat_service_message_latency_seconds', 'Time taken to send a message')

# Initialize metrics so they show up in Prometheus
chat_service_messages_sent.inc(0)
chat_service_messages_failed.inc(0)
chat_service_message_latency.observe(0)

class SendMessageRequest(BaseModel):
    sender_id: str
    content: str

@asynccontextmanager
async def lifespan(app: FastAPI):
    global chat_service, start_time
    start_time = time.time()
    print("🚀 Starting Chat Service...")
    chat_service = ChatService()
    await chat_service.setup()
    print("✅ Chat Service ready!")
    # Start metrics update task
    metrics_task = asyncio.create_task(update_metrics_async())
    yield
    metrics_task.cancel()
    await chat_service.cleanup()
    print("✅ Chat Service shutdown complete")

async def get_total_messages_count():
    """Get total number of messages sent"""
    try:
        if chat_service and hasattr(chat_service, 'db_manager') and chat_service.db_manager:
            async with chat_service.db_manager.get_pg_connection() as conn:
                result = await conn.fetchval("SELECT COUNT(*) FROM messages")
                return result or 0
    except Exception:
        pass
    return 0

async def update_metrics_async():
    while True:
        uptime = time.time() - start_time
        chat_service_uptime_seconds.set(uptime)
        db_status = 0
        redis_status = 0
        health_status = 0
        # Check DB
        if chat_service and hasattr(chat_service, 'db_manager') and chat_service.db_manager:
            try:
                async with chat_service.db_manager.get_pg_connection() as conn:
                    await conn.fetchval("SELECT 1")
                db_status = 1
            except Exception:
                db_status = 0
        # Check Redis
        if chat_service and hasattr(chat_service, 'redis_helper') and chat_service.redis_helper:
            try:
                await chat_service.redis_helper.redis.ping()
                redis_status = 1
            except Exception:
                redis_status = 0
        health_status = 1 if db_status == 1 and redis_status == 1 else 0
        chat_service_database_connected.set(db_status)
        chat_service_redis_connected.set(redis_status)
        chat_service_health_status.set(health_status)
        # Total messages
        try:
            count = await get_total_messages_count()
            chat_service_total_messages.set(count)
        except Exception:
            chat_service_total_messages.set(0)
        await asyncio.sleep(10)

app = FastAPI(
    title="Chat Service",
    description="Handles real-time messaging, WebSocket connections, and message delivery",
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
    """Enhanced health check endpoint with database and Redis connectivity"""
    try:
        if not chat_service:
            return JSONResponse(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                content={
                    "status": "unhealthy",
                    "service": "chat-service",
                    "version": "1.0.0",
                    "timestamp": time.time(),
                    "error": "Service not initialized"
                }
            )
        db_status = "healthy"
        redis_status = "healthy"
        try:
            if hasattr(chat_service, 'db_manager') and chat_service.db_manager:
                async with chat_service.db_manager.get_pg_connection() as conn:
                    await conn.fetchval("SELECT 1")
        except Exception:
            db_status = "unhealthy"
        try:
            if hasattr(chat_service, 'redis_helper') and chat_service.redis_helper:
                await chat_service.redis_helper.redis.ping()
        except Exception:
            redis_status = "unhealthy"
        overall_status = "healthy" if db_status == "healthy" and redis_status == "healthy" else "unhealthy"
        health_data = {
            "status": overall_status,
            "service": "chat-service",
            "version": "1.0.0",
            "timestamp": time.time(),
            "uptime_seconds": time.time() - start_time,
            "database": db_status,
            "redis": redis_status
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
                "service": "chat-service",
                "version": "1.0.0",
                "timestamp": time.time(),
                "uptime_seconds": time.time() - start_time,
                "error": str(e)
            }
        )

@app.get("/")
async def root():
    return {"service": "chat-service", "status": "running", "version": "1.0.0"}

@app.get("/status")
async def get_status():
    return {"status": "ok", "service": "chat-service"}

@app.get("/conversations/{conversation_id}/messages")
async def get_conversation_messages(conversation_id: str, user_id: str = Query(...)):
    if chat_service is None:
        raise HTTPException(status_code=500, detail="Chat service not initialized")
    try:
        messages = await chat_service.get_conversation_messages(conversation_id, user_id)
        return {"messages": messages}
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to get messages")

@app.post("/conversations/{conversation_id}/messages")
async def send_message(conversation_id: str, request: SendMessageRequest):
    try:
        if not request.sender_id or not request.content:
            raise HTTPException(status_code=400, detail="Missing sender or content")
        if chat_service is None:
            raise HTTPException(status_code=500, detail="Chat service not initialized")
        with chat_service_message_latency.time():
            message = await chat_service.send_message_to_conversation(
                request.sender_id, conversation_id, request.content
            )
        chat_service_messages_sent.inc()
        return message
    except Exception as e:
        print(f"Error sending message: {e}")
        chat_service_messages_failed.inc()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/conversations/{conversation_id}/last-message")
async def get_last_message(conversation_id: str):
    if chat_service is None:
        raise HTTPException(status_code=500, detail="Chat service not initialized")
    try:
        message = await chat_service.get_last_message(conversation_id)
        if message:
            return message
        return {"message": None}
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to get last message")

@app.get("/conversations/{conversation_id}/unread/{user_id}")
async def get_unread_count(conversation_id: str, user_id: str, last_read_at: str = Query(...)):
    if chat_service is None:
        raise HTTPException(status_code=500, detail="Chat service not initialized")
    try:
        unread_count = await chat_service.get_unread_count(conversation_id, last_read_at, user_id)
        return {"unread_count": unread_count}
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to get unread count")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app, 
        host="0.0.0.0", 
        port=PORT, 
        log_level="info"
    )