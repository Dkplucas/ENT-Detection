@echo off
REM Docker Startup Script for ENT Dashboard (Windows Batch)

echo.
echo ================================
echo ENT Dashboard - Docker Startup
echo ================================
echo.

REM Check if Docker is available
docker --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Docker is not installed or not in PATH
    echo Please install Docker Desktop: https://www.docker.com/products/docker-desktop
    pause
    exit /b 1
)

echo Checking Docker daemon...
docker ps >nul 2>&1
if errorlevel 1 (
    echo ERROR: Docker daemon is not running
    echo Please start Docker Desktop and try again
    pause
    exit /b 1
)
echo OK - Docker is running

REM Create directories
echo Creating data and logs directories...
if not exist "data" mkdir data
if not exist "logs" mkdir logs
echo OK

REM Create .env if needed
if not exist ".env" (
    if exist ".env.docker" (
        echo Creating .env from template...
        copy ".env.docker" ".env" >nul
        echo OK - .env created
    ) else (
        echo WARNING: .env template not found
    )
) else (
    echo OK - .env already exists
)

REM Build and start
echo.
echo Starting Docker build...
docker-compose build
if errorlevel 1 (
    echo ERROR: Docker build failed
    pause
    exit /b 1
)
echo OK - Build successful

echo.
echo Starting containers...
docker-compose up -d
if errorlevel 1 (
    echo ERROR: Failed to start containers
    docker-compose logs
    pause
    exit /b 1
)
echo OK - Containers started

REM Wait for backend
echo.
echo Waiting for backend to start...
set /a count=0
:wait_loop
docker inspect ent-backend --format="{{.State.Health.Status}}" >backend_status.txt 2>&1
set /p backend_status=<backend_status.txt
del backend_status.txt

if "%backend_status%"=="healthy" (
    echo OK - Backend is healthy
    goto success
)

if %count% geq 30 (
    echo WARNING: Backend did not start within 30 seconds
    echo Check logs:
    docker-compose logs backend
    pause
    exit /b 1
)

set /a count+=1
timeout /t 1 /nobreak >nul
goto wait_loop

:success
echo.
echo ================================
echo Services Started Successfully!
echo ================================
echo.
echo Frontend:        http://localhost:3000
echo Backend API:     http://localhost:8000
echo API Docs:        http://localhost:8000/api/docs
echo.
echo Useful commands:
echo   View logs:     docker-compose logs -f
echo   Backend logs:  docker-compose logs -f backend
echo   Frontend logs: docker-compose logs -f frontend
echo   Stop:          docker-compose stop
echo   Restart:       docker-compose restart
echo   Down:          docker-compose down
echo.
echo Press Ctrl+C to stop viewing logs (containers keep running)
echo.

REM Show logs
docker-compose logs -f
