#!/bin/bash

# Docker Startup Script for ENT Dashboard

echo "================================"
echo "ENT Dashboard - Docker Startup"
echo "================================"

# Check if Docker is running
echo "Checking Docker daemon..."
if ! docker ps > /dev/null 2>&1; then
    echo "✗ Docker is not running. Please start Docker."
    exit 1
fi
echo "✓ Docker is running"

# Setup environment
echo ""
echo "Setting up environment..."

if [ ! -f ".env" ]; then
    if [ -f ".env.docker" ]; then
        echo "Creating .env from .env.docker template..."
        cp .env.docker .env
        echo "✓ .env created. Update it with your API keys if needed."
    else
        echo "Warning: .env file not found and .env.docker not available"
    fi
else
    echo "✓ .env file already exists"
fi

# Create data and logs directories
echo "Creating data and logs directories..."
mkdir -p data logs
echo "✓ Directories created"

# Build images
echo ""
echo "Building Docker images..."
echo "This may take a few minutes on first run..."
docker-compose build

if [ $? -ne 0 ]; then
    echo "✗ Docker build failed"
    echo "Troubleshooting steps:"
    echo "1. Check your .env file for required API keys"
    echo "2. Ensure Docker has sufficient disk space"
    echo "3. Run: docker system prune"
    exit 1
fi

echo "✓ Docker images built successfully"

# Start containers
echo ""
echo "Starting containers..."
docker-compose up -d

if [ $? -ne 0 ]; then
    echo "✗ Failed to start containers"
    echo "Checking logs..."
    docker-compose logs
    exit 1
fi

echo "✓ Containers started"

# Wait for services to be healthy
echo ""
echo "Waiting for services to start..."

for i in {1..30}; do
    backend_health=$(docker inspect ent-backend --format='{{.State.Health.Status}}' 2>/dev/null)

    if [ "$backend_health" = "healthy" ]; then
        echo "✓ Backend is healthy"
        break
    fi

    if [ $i -eq 1 ]; then
        echo "Waiting for backend to start..."
    fi

    sleep 1
    echo -n "."
done

if [ "$backend_health" != "healthy" ]; then
    echo ""
    echo "⚠ Backend did not become healthy in time. Checking logs..."
    echo ""
    echo "Backend logs:"
    docker-compose logs backend --tail 50
    echo ""
    echo "Frontend logs:"
    docker-compose logs frontend --tail 50
    exit 1
fi

echo ""
echo ""

# Display service information
echo "================================"
echo "Services Started Successfully!"
echo "================================"
echo ""
echo "Frontend: http://localhost:3000"
echo "Backend API: http://localhost:8000"
echo "API Docs: http://localhost:8000/api/docs"
echo ""
echo "Useful commands:"
echo "  View logs: docker-compose logs -f"
echo "  Backend logs: docker-compose logs -f backend"
echo "  Frontend logs: docker-compose logs -f frontend"
echo "  Stop services: docker-compose stop"
echo "  Restart services: docker-compose restart"
echo "  Down (remove containers): docker-compose down"
echo ""
