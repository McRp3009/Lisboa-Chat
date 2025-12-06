#!/bin/bash
set -e  # stop if any command fails

# Your Docker Hub username
DOCKER_USER="${DOCKER_USER:-agisitchatapp}"

# Fail fast se não estiver definido
if [ -z "$DOCKER_USER" ]; then
    echo "ERROR: DOCKER_USER not defined."
    exit 1
fi

docker login -u $DOCKER_USER -p agisitChatApp

# List of microservices (folders at root)
BACKEND_SERVICES=("auth-service" "chat-service" "gateway" "management-service")
FRONTEND_SERVICES=("frontend")

# Function to remove dangling images
clean_dangling_images() {
    DANGLING=$(docker images -f "dangling=true" -q)
    if [ -n "$DANGLING" ]; then
        echo "Removing dangling images..."
        docker rmi -f $DANGLING
    else
        echo "No dangling images to remove."
    fi
}

# Clean dangling images before starting
clean_dangling_images

cd ../Backend

# Loop through each backend service
for SERVICE in "${BACKEND_SERVICES[@]}"; do
    # tenta encontrar diretório com match case-insensitive
    SERVICE_DIR=$(find . -maxdepth 1 -type d -iname "$SERVICE" -printf "%f\n" | head -n1 || true)
    if [ -z "$SERVICE_DIR" ]; then
        echo "ERROR: backend service directory not found (case-insensitive): Backend/$SERVICE"
        echo "Existing entries in Backend:"
        ls -la
        exit 1
    fi

    echo "=============================="
    echo "Building and pushing: $SERVICE (using dir: $SERVICE_DIR)"
    echo "=============================="

    IMAGE="$DOCKER_USER/$SERVICE:latest"

    # Remove image if it exists locally
    if docker image inspect $IMAGE >/dev/null 2>&1; then
        echo "Removing existing image: $IMAGE"
        docker rmi -f $IMAGE
    fi

    # Build (context = root, dockerfile = service's Dockerfile)
    docker build -t $IMAGE -f "$SERVICE_DIR/Dockerfile" .

    # Push

    docker push $IMAGE

    echo "✅ Finished: $IMAGE"
    echo
done

cd ../frontend
ls
echo "=============================="
echo "Building and pushing: Frontend"
echo "=============================="
IMAGE="$DOCKER_USER/frontend:latest"

# Remove image if it exists locally
if docker image inspect $IMAGE >/dev/null 2>&1; then
    echo "Removing existing image: $IMAGE"
    docker rmi -f $IMAGE
fi

docker build -t $IMAGE -f Dockerfile .
docker push $IMAGE
echo "✅ Finished: $IMAGE"
echo

# Clean dangling images after building everything
clean_dangling_images

echo "🎉 All services built and pushed successfully!"
