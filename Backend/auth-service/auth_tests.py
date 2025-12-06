import pytest
from unittest.mock import AsyncMock, MagicMock
from auth_service import AuthService
from datetime import timedelta

@pytest.fixture
def auth_service():
    """Fixture to initialize AuthService with a mocked database."""
    service = AuthService("mock_db_url")
    
    # Create a mock connection
    mock_connection = AsyncMock()
    mock_connection.fetchrow = AsyncMock(return_value=None)
    mock_connection.execute = AsyncMock(return_value=None)
    mock_connection.fetch = AsyncMock(return_value=[])

    # Create a proper async context manager mock
    class MockAcquire:
        def __init__(self, connection):
            self.connection = connection
            
        async def __aenter__(self):
            return self.connection
            
        async def __aexit__(self, exc_type, exc_val, exc_tb):
            return None
    
    service.db_pool = AsyncMock()
    service.db_pool.acquire = MagicMock(return_value=MockAcquire(mock_connection))
    
   
    service._test_mock_connection = mock_connection # type: ignore

    return service

def test_verify_password(auth_service):
    """Tests password verification."""
    password = "securepassword"
    hashed = auth_service.hash_password(password)
    assert auth_service.verify_password(password, hashed)
    assert not auth_service.verify_password("wrongpassword", hashed)

@pytest.mark.asyncio
async def test_register_user_success(auth_service):
    """Tests successful user registration."""
    # Mock that user doesn't exist
    auth_service._test_mock_connection.fetchrow.return_value = None
    auth_service._test_mock_connection.execute.return_value = None

    result = await auth_service.register_user("test@example.com", "password", "Test User")
    assert result is True

@pytest.mark.asyncio
async def test_register_user_existing(auth_service):
    """Tests registration of an already existing user."""
    # Mock that user already exists
    auth_service._test_mock_connection.fetchrow.return_value = {"id": 1}

    result = await auth_service.register_user("test@example.com", "password", "Test User")
    assert result is False

@pytest.mark.asyncio
async def test_login_user_success(auth_service):
    """Tests successful user login."""
    hashed_password = auth_service.hash_password("password")
    auth_service._test_mock_connection.fetchrow.return_value = {
        "id": 1,
        "username": "Test User",
        "email": "test@example.com",
        "password_hash": hashed_password,
    }

    result = await auth_service.login_user("test@example.com", "password")
    assert result is not None
    assert result["user"]["email"] == "test@example.com"

@pytest.mark.asyncio
async def test_login_user_invalid(auth_service):
    """Tests login with invalid credentials."""
    auth_service._test_mock_connection.fetchrow.return_value = None

    result = await auth_service.login_user("test@example.com", "wrongpassword")
    assert result is None

def test_create_access_token(auth_service):
    """Tests creation of an access token."""
    data = {"sub": "user_id"}
    token = auth_service.create_access_token(data, expires_delta=timedelta(minutes=15))
    assert token is not None

def test_verify_access_token(auth_service):
    """Tests verification of a valid access token."""
    data = {"sub": "user_id"}
    token = auth_service.create_access_token(data, expires_delta=timedelta(minutes=15))
    payload = auth_service.verify_access_token(token)
    assert payload is not None
    assert payload["user_id"] == "user_id"

def test_verify_access_token_invalid(auth_service):
    """Tests verification of an invalid access token."""
    token = "invalid_token"
    payload = auth_service.verify_access_token(token)
    assert payload is None

@pytest.mark.asyncio
async def test_get_current_user(auth_service):
    """Tests fetching the current user from a valid token."""
    # Mock verify_access_token to return valid user_id
    auth_service.verify_access_token = MagicMock(return_value={"user_id": "1"})
    
    # Mock database response
    auth_service._test_mock_connection.fetchrow.return_value = {
        "id": 1,
        "username": "Test User",
        "email": "test@example.com",
    }

    user = await auth_service.get_current_user("valid_token")
    assert user is not None
    assert user["email"] == "test@example.com"

@pytest.mark.asyncio
async def test_get_current_user_invalid(auth_service):
    """Tests fetching the current user with an invalid token."""
    # Mock verify_access_token to return None for invalid token
    auth_service.verify_access_token = MagicMock(return_value=None)

    user = await auth_service.get_current_user("invalid_token")
    assert user is None