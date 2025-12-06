import pytest
from unittest.mock import AsyncMock, MagicMock
from chat_service import ChatService
from datetime import datetime

@pytest.fixture
def chat_service():
    """Fixture to initialize ChatService with mocked dependencies."""
    service = ChatService()
    
    # Mock database manager with proper async context manager
    service.db_manager = AsyncMock()
    mock_connection = AsyncMock()
    
    # Create a proper async context manager mock
    async_context_manager = AsyncMock()
    async_context_manager.__aenter__ = AsyncMock(return_value=mock_connection)
    async_context_manager.__aexit__ = AsyncMock(return_value=None)
    service.db_manager.get_pg_connection = MagicMock(return_value=async_context_manager)
    service.redis_helper = AsyncMock()
    service.auth_client = AsyncMock()
    service.management_client = AsyncMock()
    return service

@pytest.mark.asyncio
async def test_get_conversation_messages(chat_service):
    """Tests fetching messages from a conversation."""
    chat_service.management_client.is_user_in_conversation.return_value = True
    
    # Get the mock connection through the context manager
    context_manager = chat_service.db_manager.get_pg_connection()
    mock_connection = await context_manager.__aenter__()
    mock_connection.fetch.return_value = [
        {"id": 1, "sender_id": "user1", "content": "Hello", "timestamp": datetime.fromisoformat("2025-10-18T12:00:00")}
    ]
    chat_service.auth_client.get_user.return_value = {"username": "User1"}

    messages = await chat_service.get_conversation_messages("conversation1", "user1")
    assert len(messages) == 1
    assert messages[0]["content"] == "Hello"
    assert messages[0]["sender_name"] == "User1"

@pytest.mark.asyncio
async def test_get_conversation_messages_not_member(chat_service):
    """Tests fetching messages when the user is not a member of the conversation."""
    chat_service.management_client.is_user_in_conversation.return_value = False

    messages = await chat_service.get_conversation_messages("conversation1", "user1")
    assert messages == []

@pytest.mark.asyncio
async def test_send_message_to_conversation(chat_service):
    """Tests sending a message to a conversation."""
    # Get the mock connection through the context manager
    context_manager = chat_service.db_manager.get_pg_connection()
    mock_connection = await context_manager.__aenter__()
    mock_connection.fetchrow.return_value = {
        "id": 1, "timestamp": datetime.fromisoformat("2025-10-18T12:00:00")
    }
    chat_service.auth_client.get_user.return_value = {"username": "User1"}
    chat_service.management_client.get_conversation_members.return_value = ["user2", "user3"]
    chat_service.management_client.get_conversation_info.return_value = {"type": "group", "name": "Test Group"}

    message = await chat_service.send_message_to_conversation("user1", "conversation1", "Hello")
    assert message["message"]["content"] == "Hello"
    assert message["message"]["sender_name"] == "User1"
    chat_service.redis_helper.publish_message.assert_called()

@pytest.mark.asyncio
async def test_send_message_to_conversation_no_db(chat_service):
    """Tests sending a message when the database manager is not initialized."""
    chat_service.db_manager = None

    with pytest.raises(RuntimeError, match="Database manager is not initialized"):
        await chat_service.send_message_to_conversation("user1", "conversation1", "Hello")

@pytest.mark.asyncio
async def test_get_last_message(chat_service):
    """Tests fetching the last message from a conversation."""
    # Get the mock connection through the context manager
    context_manager = chat_service.db_manager.get_pg_connection()
    mock_connection = await context_manager.__aenter__()
    mock_connection.fetchrow.return_value = {
        "id": 1, "sender_id": "user1", "content": "Hello", "timestamp": datetime.fromisoformat("2025-10-18T12:00:00")
    }
    chat_service.auth_client.get_user.return_value = {"username": "User1"}

    message = await chat_service.get_last_message("conversation1")
    assert message["content"] == "Hello"
    assert message["sender_name"] == "User1"

@pytest.mark.asyncio
async def test_get_last_message_no_messages(chat_service):
    """Tests fetching the last message when there are no messages."""
    # Get the mock connection through the context manager
    context_manager = chat_service.db_manager.get_pg_connection()
    mock_connection = await context_manager.__aenter__()
    mock_connection.fetchrow.return_value = None

    message = await chat_service.get_last_message("conversation1")
    assert message is None

@pytest.mark.asyncio
async def test_get_unread_count(chat_service):
    """Tests fetching the unread message count."""
    # Get the mock connection through the context manager
    context_manager = chat_service.db_manager.get_pg_connection()
    mock_connection = await context_manager.__aenter__()
    mock_connection.fetchval.return_value = 5

    unread_count = await chat_service.get_unread_count("conversation1", "2025-10-18T10:00:00", "user1")
    assert unread_count == 5

@pytest.mark.asyncio
async def test_get_unread_count_no_unread(chat_service):
    """Tests fetching the unread message count when there are no unread messages."""
    # Get the mock connection through the context manager
    context_manager = chat_service.db_manager.get_pg_connection()
    mock_connection = await context_manager.__aenter__()
    mock_connection.fetchval.return_value = 0

    unread_count = await chat_service.get_unread_count("conversation1", "2025-10-18T10:00:00", "user1")
    assert unread_count == 0

@pytest.mark.asyncio
async def test_send_to_user(chat_service):
    """Tests sending a message to a user via Redis."""
    await chat_service.send_to_user("user1", {"message": "Hello"})
    chat_service.redis_helper.publish_message.assert_called_with("channel:user1", {"message": "Hello"})

@pytest.mark.asyncio
async def test_send_to_user_no_redis(chat_service):
    """Tests sending a message when Redis helper is not initialized."""
    chat_service.redis_helper = None

    with pytest.raises(RuntimeError, match="Redis helper is not initialized"):
        await chat_service.send_to_user("user1", {"message": "Hello"})