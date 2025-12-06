# Backend ReadMe

This is the readme for the backend of the agisit25-g3 instant messaging application.

## Overview

The backend is composed of several microservices:
- **Gateway**: Entry point for client connections and API requests.
- **Auth Service**: Handles user authentication and management.
- **Chat Service**: Manages chat messages, groups, and delivery.
- **Shared**: Shared utilities and database logic.

Each microservice runs in its own container using Docker Compose.

## 🚀 Quick Start

### Prerequisites

- [Docker](https://www.docker.com/get-started) and [Docker Compose](https://docs.docker.com/compose/) installed.

### Running the Backend

1. Navigate to the project root directory:

   ```bash
   cd agisit25-g3
   ```

2. Start all services (including frontend) using Docker Compose:

   ```bash
   docker-compose up --build
   ```

   This will build and start all services: PostgreSQL, Redis, Gateway, Auth Service, Chat Service, and Frontend.

3. **Access points:**
   - **Frontend**: http://localhost:3000
   - **Backend API**: http://localhost:8000
   - **Auth Service**: http://localhost:8001
   - **Chat Service**: http://localhost:8002

### Running Backend Only

If you want to run only the backend services:

```bash
docker-compose up postgres redis auth-service chat-service gateway
```

### Stopping the Services

To stop all services, press `Ctrl+C` in the terminal or run:

```bash
docker-compose down
```

## 🏗️ Microservice Structure

```
backend/
├── Gateway/                 # API Gateway and WebSocket handler
│   ├── Dockerfile
│   ├── gateway_main.py
│   ├── requirements.txt
│   └── ws/                  # WebSocket connection handlers
├── auth-service/            # User authentication microservice
│   ├── Dockerfile
│   ├── main.py
│   ├── auth_service.py
│   └── requirements.txt
├── chat-service/            # Chat and messaging microservice
│   ├── Dockerfile
│   ├── main.py
│   ├── chat_service.py
│   └── requirements.txt
└── Shared/                  # Shared utilities and database logic
    ├── Dockerfile.init
    ├── database.py
    └── __init__.py
```

## 🗄️ Database

The backend uses **PostgreSQL** as its primary database for storing users, messages, and group information.

### Configuration
- PostgreSQL is defined as a service in `docker-compose.yml`
- Connection settings are managed via environment variables
- Database initialization is handled by `init.sql` in the project root

### Database Schema
The database includes tables for:
- **Users**: User accounts and authentication
- **Conversations**: Chat conversations (DM and group)
- **Messages**: Chat messages with timestamps
- **Room Management**: Group chat rooms and memberships

### Accessing the Database
```bash
# Connect to PostgreSQL
docker-compose exec postgres psql -U chatuser -d chatdb

# List tables
\dt

# View users
SELECT * FROM users;
```

## 🔧 Development

### Individual Service Development
Each microservice has its own `requirements.txt` for Python dependencies. You can run individual services locally for development:

```bash
# Run specific service
docker-compose up auth-service

# View logs for specific service
docker-compose logs auth-service

# Rebuild specific service
docker-compose up --build auth-service
```

### Environment Variables
Key environment variables used across services:
- `DATABASE_URL`: PostgreSQL connection string
- `REDIS_URL`: Redis connection string
- `PORT`: Service port number
- `AUTH_SERVICE_URL`: Internal service communication
- `CHAT_SERVICE_URL`: Internal service communication

### Health Checks
All services include health check endpoints:
- Gateway: http://localhost:8000/health
- Auth Service: http://localhost:8001/health
- Chat Service: http://localhost:8002/health
