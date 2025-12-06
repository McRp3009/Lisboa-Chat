# Project - Lisboa Chat

## Team Members
Martim Pereira - ist1112272
João Pereira - ist1112175
Leon Cena - 117014

## Project Description

For this year's project, the application is an instant messaging application (similar to WhatsApp, Skype, etc). The goal is that users can register in the system, login, and then can send messages to other users. The developed platform should allow users to not only exchange messages directly but to also have support for group chats. It should also support holding messages to users that are not online when the message is sent and notifying them of the messages when they come back online.

The project is open-ended and we do not specify features that the application should have as long as it can be used to exchange messages among users without crashing. The application should expose a web interface that could be used from a normal browser. Focus on functionality rather than aesthetics.

## 🚀 Quick Start (Docker)

The entire application is containerized and can be run with a single command:

```bash
# Clone the repository
git clone <repository-url>
cd agisit25-g3

# Start all services
docker-compose up --build
```

**Access the application:**
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **Database**: localhost:5432

**Stop the application:**
```bash
docker-compose down
```

## 🎨 Frontend

### Technology Stack
- **React 19** + **TypeScript** (UI & type safety)
- **Vite** (fast dev/build)
- **Tailwind CSS** (utility styling)
- **Shadcn/ui** & **Radix UI** (UI components)
- **React Router** (routing)
- **React Hook Form** (form state)
- **Zod** (form/schema validation)
- **Lucide React** (icons)
- **React Query** (data fetching/cache)
- **ESLint** (code quality)

### Containerized Deployment
The frontend is served via **Nginx** in a Docker container with:
- Multi-stage build for optimized production bundle
- Nginx configuration for React Router support
- API proxy to backend services
- WebSocket proxy for real-time messaging
- Gzip compression and security headers

### Development (Local)
```bash
cd frontend
npm install
npm run dev
```

### Production Build
```bash
cd frontend
npm run build
```

## 🔧 Backend

### Technology Stack
- **Python FastAPI** – API framework
- **PostgreSQL** – Primary database
- **Redis** – Pub/Sub for messaging and caching
- **WebSocket** – Real-time client communication
- **Docker** – Containerization for services
- **httpx** – Async HTTP client

### Architecture
The backend follows a **microservices architecture** with the following services:

#### 🌐 Gateway Service (Port 8000)
- **Purpose:** Entry point for all client connections and API requests
- **Responsibilities:**
    - Manages WebSocket connections for real-time messaging
    - Handles HTTP API endpoints for authentication, chat management, and message history
    - Forwards messages and events to other microservices
    - Subscribes to Redis channels to deliver messages instantly to connected clients

#### 🔐 Authentication Service (Port 8001)
- **Purpose:** Handles user authentication and management
- **Responsibilities:**
    - User registration, login, and logout
    - JWT token management
    - User profile management

#### 💬 Chat Service (Port 8002)
- **Purpose:** Manages chat messages and delivery
- **Responsibilities:**
    - Stores and retrieves chat messages (groups and DMs)
    - Tracks message delivery and read status
    - Publishes new messages to Redis for real-time delivery
    - Handles offline message storage and retrieval

#### 🗄️ Database Services
- **PostgreSQL (Port 5432):** Primary database for persistent data
- **Redis (Port 6379):** Pub/Sub messaging and caching

### Containerized Deployment
All services are containerized with:
- Individual Dockerfiles for each microservice
- Health checks for service monitoring
- Environment-based configuration
- Shared database and Redis connections
- Automatic service discovery via Docker networking

## 🐳 Docker Services

The application consists of 6 containerized services:

| Service | Port | Description |
|---------|------|-------------|
| **frontend** | 3000 | React app served by Nginx |
| **gateway** | 8000 | API Gateway and WebSocket handler |
| **auth-service** | 8001 | User authentication microservice |
| **chat-service** | 8002 | Chat and messaging microservice |
| **postgres** | 5432 | PostgreSQL database |
| **redis** | 6379 | Redis cache and pub/sub |

## 📋 Prerequisites

- [Docker](https://www.docker.com/get-started) and [Docker Compose](https://docs.docker.com/compose/)
- At least ~4GB of available RAM
- Ports 3000, 8000, 8001, 8002, 5432, 6379 available

## 🔧 Development

### Running Individual Services
```bash
# Backend only
docker-compose up postgres redis auth-service chat-service gateway

# Frontend only (requires backend running)
docker-compose up frontend

# Specific service
docker-compose up auth-service
```

### Viewing Logs
```bash
# All services
docker-compose logs

# Specific service
docker-compose logs frontend
docker-compose logs gateway
```

### Database Access
```bash
# Connect to PostgreSQL
docker-compose exec postgres psql -U chatuser -d chatdb

# Connect to Redis
docker-compose exec redis redis-cli
```

## For Cloud Deployment

For the deployment on GCP, the user needs to adapt ``main.tf`` file the `` credentials = file("credentials.json") `` with the actual credential file of their GCP credentials. They also need to adapt ``terraform.tfvars``, the ``project_id = "project-id"`` with the actual GCP project id.

After that, the user can run the ``deploy.sh`` script to execute the terraform then the ansible commands for the full deployment on the cloud.

After the deployment, the user needs to go to a GCP machine and do ``kubectl get svc -n ingress-nginx`` and copy the port that is on the controller service, for example: **Controller: 80:12345**, the port is **12345**.

Now that we have the port, the user can use any GCP VM IP on the browser using the port that we gather. Example:

- Machine IP: 123.123.123.123
- Port:12345
- Aplication link: 123.123.123.123:12345

For the destruction of the infrastructure, the user only needs to do ``terraform destroy`` inside the terrraform folder.
