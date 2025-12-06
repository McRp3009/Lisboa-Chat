FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y gcc curl && rm -rf /var/lib/apt/lists/*

# Copy requirements and install dependencies
COPY chat-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy shared modules (from Backend context)
COPY Shared/ ./Shared/

# Copy chat service code (from Backend context)
COPY chat-service/main.py chat-service/chat_service.py ./

# Expose port
EXPOSE 8002

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8002/health || exit 1

# Run the application
CMD ["python", "main.py"]