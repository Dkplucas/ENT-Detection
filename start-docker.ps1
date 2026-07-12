# Docker Startup Script for ENT Dashboard

Write-Host "================================" -ForegroundColor Cyan
Write-Host "ENT Dashboard - Docker Startup" -ForegroundColor Cyan
Write-Host "================================" -ForegroundColor Cyan

# Check if Docker is running
Write-Host "Checking Docker daemon..." -ForegroundColor Yellow
try {
    docker ps | Out-Null
    Write-Host "✓ Docker is running" -ForegroundColor Green
} catch {
    Write-Host "✗ Docker is not running. Please start Docker Desktop." -ForegroundColor Red
    exit 1
}

# Setup environment
Write-Host "`nSetting up environment..." -ForegroundColor Yellow

if (-not (Test-Path ".env")) {
    if (Test-Path ".env.docker") {
        Write-Host "Creating .env from .env.docker template..."
        Copy-Item ".env.docker" ".env"
        Write-Host "✓ .env created. Update it with your API keys if needed." -ForegroundColor Green
    } else {
        Write-Host "Warning: .env file not found and .env.docker not available" -ForegroundColor Yellow
    }
} else {
    Write-Host "✓ .env file already exists" -ForegroundColor Green
}

# Create data and logs directories
Write-Host "Creating data and logs directories..." -ForegroundColor Yellow
if (-not (Test-Path "data")) {
    New-Item -ItemType Directory -Path "data" -Force | Out-Null
    Write-Host "✓ data directory created" -ForegroundColor Green
}

if (-not (Test-Path "logs")) {
    New-Item -ItemType Directory -Path "logs" -Force | Out-Null
    Write-Host "✓ logs directory created" -ForegroundColor Green
}

# Build images
Write-Host "`nBuilding Docker images..." -ForegroundColor Yellow
Write-Host "This may take a few minutes on first run..." -ForegroundColor Cyan
docker-compose build

if ($LASTEXITCODE -ne 0) {
    Write-Host "✗ Docker build failed" -ForegroundColor Red
    Write-Host "Troubleshooting steps:" -ForegroundColor Yellow
    Write-Host "1. Check your .env file for required API keys" -ForegroundColor Yellow
    Write-Host "2. Ensure Docker has sufficient disk space" -ForegroundColor Yellow
    Write-Host "3. Run: docker system prune" -ForegroundColor Yellow
    exit 1
}

Write-Host "✓ Docker images built successfully" -ForegroundColor Green

# Start containers
Write-Host "`nStarting containers..." -ForegroundColor Yellow
docker-compose up -d

if ($LASTEXITCODE -ne 0) {
    Write-Host "✗ Failed to start containers" -ForegroundColor Red
    Write-Host "Checking logs..." -ForegroundColor Yellow
    docker-compose logs
    exit 1
}

Write-Host "✓ Containers started" -ForegroundColor Green

# Wait for services to be healthy
Write-Host "`nWaiting for services to start..." -ForegroundColor Yellow
$maxAttempts = 30
$attempt = 0

while ($attempt -lt $maxAttempts) {
    $backendHealth = docker inspect ent-backend --format='{{.State.Health.Status}}' 2>$null

    if ($backendHealth -eq "healthy") {
        Write-Host "✓ Backend is healthy" -ForegroundColor Green
        break
    }

    if ($attempt -eq 0) {
        Write-Host "Waiting for backend to start..." -ForegroundColor Cyan
    }

    Start-Sleep -Seconds 1
    $attempt++
    Write-Host "." -NoNewline -ForegroundColor Cyan
}

if ($attempt -eq $maxAttempts) {
    Write-Host "`n⚠ Backend did not become healthy in time. Checking logs..." -ForegroundColor Yellow
    Write-Host "`nBackend logs:" -ForegroundColor Yellow
    docker-compose logs backend --tail 50
    Write-Host "`nFrontend logs:" -ForegroundColor Yellow
    docker-compose logs frontend --tail 50
    exit 1
}

Write-Host "`n"

# Display service information
Write-Host "================================" -ForegroundColor Green
Write-Host "Services Started Successfully!" -ForegroundColor Green
Write-Host "================================" -ForegroundColor Green
Write-Host ""
Write-Host "Frontend: http://localhost:3000" -ForegroundColor Cyan
Write-Host "Backend API: http://localhost:8000" -ForegroundColor Cyan
Write-Host "API Docs: http://localhost:8000/api/docs" -ForegroundColor Cyan
Write-Host ""
Write-Host "Useful commands:" -ForegroundColor Yellow
Write-Host "  View logs: docker-compose logs -f" -ForegroundColor Gray
Write-Host "  Backend logs: docker-compose logs -f backend" -ForegroundColor Gray
Write-Host "  Frontend logs: docker-compose logs -f frontend" -ForegroundColor Gray
Write-Host "  Stop services: docker-compose stop" -ForegroundColor Gray
Write-Host "  Restart services: docker-compose restart" -ForegroundColor Gray
Write-Host "  Down (remove containers): docker-compose down" -ForegroundColor Gray
Write-Host ""
