import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient

@pytest.fixture(autouse=True)
def mock_management_service():
    """Mock the management service globally."""
    mock_service = MagicMock()
    mock_service.setup = AsyncMock()
    mock_service.cleanup = AsyncMock()
    mock_service.get_user_conversations = AsyncMock(return_value=[])
    mock_service.create_conversation_with_emails = AsyncMock(return_value={
        "id": "1", "name": "Test Conv", "type": "group", "members": [], "is_new": True
    })
    mock_service.get_conversation_info = AsyncMock(return_value={
        "conversation": {"id": "1", "name": "Test", "type": "group"}, "members": []
    })
    mock_service.mark_conversation_read = AsyncMock()
    mock_service.is_user_in_conversation = AsyncMock(return_value=True)
    mock_service.get_conversation_members = AsyncMock(return_value=["user1"])
    mock_service.get_conversation_metadata = AsyncMock(return_value={
        "id": "1", "name": "Test", "type": "group"
    })
    
    mock_db_manager = MagicMock()
    mock_conn = AsyncMock()
    mock_conn.fetchval = AsyncMock(return_value=1)
    
    async_context = AsyncMock()
    async_context.__aenter__ = AsyncMock(return_value=mock_conn)
    async_context.__aexit__ = AsyncMock(return_value=None)
    
    mock_db_manager.get_pg_connection.return_value = async_context
    mock_service.db_manager = mock_db_manager
    
    with patch('main.management_service', mock_service):
        with patch('main.ManagementService', return_value=mock_service):
            yield mock_service

@pytest.fixture
def client(mock_management_service):
    """Create test client with mocked service."""
    from main import app
    return TestClient(app)

def test_health_check(client):
    """Tests the health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] in ["healthy", "unhealthy"]

def test_metrics(client):
    """Tests the Prometheus metrics endpoint."""
    response = client.get("/metrics")
    assert response.status_code == 200

def test_get_user_conversations(client):
    """Tests fetching user conversations."""
    response = client.get("/conversations/test_user")
    assert response.status_code == 200
    assert "conversations" in response.json()

def test_create_conversation(client):
    """Tests creating a new conversation."""
    response = client.post(
        "/conversations",
        json={"participant_emails": ["user1@test.com", "user2@test.com"]}
    )
    assert response.status_code == 200
    assert "conversation" in response.json()

def test_get_conversation_info(client):
    """Tests fetching conversation info."""
    response = client.get("/conversations/1/info?user_id=test_user")
    assert response.status_code == 200
    assert "conversation" in response.json()

def test_mark_conversation_read(client):
    """Tests marking a conversation as read."""
    response = client.post("/conversations/1/read", json={"user_id": "test_user"})
    assert response.status_code == 200
    assert response.json()["success"] is True

def test_check_user_membership(client):
    """Tests checking if a user is a member of a conversation."""
    response = client.get("/conversations/1/members/test_user")
    assert response.status_code == 200
    assert response.json()["is_member"] is True

def test_get_conversation_members(client):
    """Tests fetching all members of a conversation."""
    response = client.get("/conversations/1/members")
    assert response.status_code == 200
    assert "members" in response.json()

def test_get_conversation_metadata(client):
    """Tests fetching conversation metadata."""
    response = client.get("/conversations/1/metadata")
    assert response.status_code == 200
    assert "name" in response.json()