FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y gcc curl && rm -rf /var/lib/apt/lists/*

# Copy requirements and install dependencies
COPY Gateway/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy shared modules (from Backend context)
COPY Shared/ ./Shared/

# Copy gateway code (from Backend context)
COPY Gateway/ ./

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

# Run the gateway application
CMD ["python", "gateway_main.py"]