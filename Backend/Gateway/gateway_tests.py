import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient
from gateway_main import app, gateway, validate_token, ws_handler

client = TestClient(app)

def mock_validate_token():
    """Mock token validation function that always returns a valid token."""
    return "test_token"

@pytest.fixture(autouse=True)
def mock_gateway_dependencies():
    """Mock dependencies for the Gateway."""
    gateway.forward_request = AsyncMock()
    gateway.check_service_health = AsyncMock(return_value=True)
    app.dependency_overrides[validate_token] = mock_validate_token
    yield
    app.dependency_overrides.clear()

def test_health_check():
    """Tests the health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_readiness_check():
    """Tests the readiness check endpoint."""
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"

def test_liveness_check():
    """Tests the liveness check endpoint."""
    response = client.get("/live")
    assert response.status_code == 200
    assert response.json()["status"] == "alive"

@pytest.mark.asyncio
async def test_register():
    """Tests the user registration endpoint."""
    gateway.forward_request = AsyncMock(return_value=(200, {"message": "User registered successfully"}))
    response = client.post("/api/register", json={"email": "test@example.com", "password": "password"})
    assert response.status_code == 200
    assert response.json()["message"] == "User registered successfully"

@pytest.mark.asyncio
async def test_login():
    """Tests the user login endpoint."""
    gateway.forward_request = AsyncMock(return_value=(200, {"access_token": "test_token"}))
    response = client.post("/api/login", json={"email": "test@example.com", "password": "password"})
    assert response.status_code == 200
    assert response.json()["access_token"] == "test_token"

@pytest.mark.asyncio
async def test_check_user():
    """Tests the check user endpoint."""
    gateway.forward_request = AsyncMock(return_value=(200, {"exists": True}))
    headers = {"Authorization": "Bearer test_token"}
    response = client.get("/api/check-user/testuser", headers=headers)
    assert response.status_code == 200
    assert response.json()["exists"] is True

@pytest.mark.asyncio
async def test_get_conversation_messages():
    """Tests fetching messages from a conversation."""
    gateway.forward_request = AsyncMock(return_value=(200, {"messages": [{"content": "Hello"}]}))
    headers = {"Authorization": "Bearer test_token"}
    response = client.get("/api/conversations/conversation1/messages", headers=headers)
    assert response.status_code == 200
    assert response.json()["messages"][0]["content"] == "Hello"

@pytest.mark.asyncio
async def test_send_message():
    """Tests sending a message to a conversation."""
    gateway.forward_request = AsyncMock(return_value=(200, {"message": "Message sent"}))
    headers = {"Authorization": "Bearer test_token"}
    response = client.post("/api/conversations/conversation1/messages", json={"content": "Hello"}, headers=headers)
    assert response.status_code == 200
    assert response.json()["message"] == "Message sent"

@pytest.mark.asyncio
async def test_websocket_connection():
    """Tests WebSocket connection."""
    mock_redis_helper = MagicMock()
    mock_redis_helper.add_online_user = AsyncMock()
    mock_redis_helper.remove_online_user = AsyncMock()
    mock_redis_helper.subscribe_channel = AsyncMock()
    
    ws_handler.redis_helper = mock_redis_helper
    
    with patch("httpx.AsyncClient") as mock_client:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_client.return_value.__aenter__.return_value.post.return_value = mock_response
        try:
            with client.websocket_connect("/api/ws/testuser?token=test_token") as websocket:
                websocket.send_text("Hello")
                connection_successful = True
        except Exception as e:
            connection_successful = False
            pytest.fail(f"WebSocket connection failed: {e}")
        assert connection_successful, "WebSocket connection should be successful"
        mock_redis_helper.add_online_user.assert_called_once_with("testuser")
        mock_redis_helper.remove_online_user.assert_called_once_with("testuser")
    ws_handler.redis_helper = None