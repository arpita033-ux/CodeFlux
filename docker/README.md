# Docker Setup for Sentinel X Omega

This directory contains the Docker configuration for running the Sentinel X Omega backend service.

## Prerequisites

- Docker installed on your system
- Docker Compose installed (for docker-compose.yml)

## Quick Start

### Using Docker Compose (Recommended)

1. Navigate to the docker directory:
```bash
cd docker
```

2. Build and start the service:
```bash
docker-compose up --build
```

3. The service will be available at `http://localhost:8000`

4. To stop the service:
```bash
docker-compose down
```

### Using Docker Build and Run

1. Build the Docker image:
```bash
docker build -t sentinel-backend .
```

2. Run the container:
```bash
docker run -p 8000:8000 \
  -v $(pwd)/database:/app/database \
  -v $(pwd)/models:/app/models \
  -v $(pwd)/logs:/app/logs \
  -v $(pwd)/temp:/app/temp \
  sentinel-backend
```

## Configuration

### Environment Variables

The following environment variables can be configured in `docker-compose.yml`:

- `DATABASE_PATH`: Path to SQLite database (default: `/app/database/sentinel_x_omega.db`)
- `MODELS_DIR`: Directory for model files (default: `/app/models`)
- `LOG_FILE`: Path to log file (default: `/app/logs/sentinel_x_omega.log`)
- `TEMP_DIR`: Directory for temporary files (default: `/app/temp`)
- `API_HOST`: API host (default: `0.0.0.0`)
- `API_PORT`: API port (default: `8000`)
- `LOG_LEVEL`: Logging level (default: `INFO`)
- `PYTHONUNBUFFERED`: Disable Python output buffering (default: `1`)

### Volume Mounts

The following directories are mounted as volumes:

- `./database`: SQLite database files
- `./models`: Model files for AI inference
- `./logs`: Application logs
- `./temp`: Temporary files for processing

## Features

### Python 3.10 Slim Base Image
- Lightweight base image for smaller container size
- Includes necessary system dependencies (build-essential, curl, libgomp1)

### SQLite Local Database
- No external database required
- Database stored locally in mounted volume
- Automatic initialization on startup

### Bcrypt Password Security
- Passwords truncated to 72 bytes (bcrypt limit)
- Secure password hashing implemented
- Default admin credentials:
  - Email: `admin@sentinel-x.com`
  - Password: `Admin@123!`

### Startup Script
- Automatic directory creation
- Database initialization
- Graceful error handling
- Prevents crashes on startup

### Health Checks
- Container health check every 30 seconds
- Checks `/health` endpoint
- 3 retries before marking unhealthy
- 40 second startup grace period

## Troubleshooting

### Container won't start
1. Check logs: `docker-compose logs backend`
2. Ensure port 8000 is not already in use
3. Check volume mount permissions

### Database errors
1. Ensure database directory has write permissions
2. Check that SQLite file is not corrupted
3. Try removing the database file and restarting

### Permission issues
1. Run with `sudo` if on Linux
2. Check directory permissions on mounted volumes
3. Ensure user has read/write access to volumes

## API Endpoints

Once running, the following endpoints are available:

- `GET /` - Root endpoint with API information
- `GET /health` - Health check endpoint
- `POST /analyze/image` - Image deepfake detection
- `POST /analyze/video` - Video deepfake detection
- `POST /analyze/audio` - Audio deepfake detection
- `POST /analyze/vlm` - VLM-based explanation
- `POST /analyze/reason` - Combined reasoning
- `POST /analyze/full` - Full agent pipeline
- `POST /analyze/optimized` - Edge-optimized analysis
- `GET /optimize/info` - Optimization configuration

## Default Admin Credentials

- **Email**: `admin@sentinel-x.com`
- **Password**: `Admin@123!`

**Important**: Change these credentials in production by modifying the `admin_credentials` in `backend/app/services/auth_service.py`.

## File Structure

```
docker/
├── Dockerfile              # Docker image definition
├── docker-compose.yml      # Docker Compose configuration
├── docker-entrypoint.sh    # Startup script
├── .env.example           # Environment variables template
└── README.md              # This file

database/                  # SQLite database (created on first run)
models/                    # AI model files
logs/                      # Application logs
temp/                      # Temporary files
```

## Building for Production

For production deployment:

1. Update environment variables in `.env` file
2. Change default admin credentials
3. Use secrets management for sensitive data
4. Enable HTTPS/TLS
5. Configure proper logging and monitoring

## Network Configuration

The service runs on a custom bridge network `sentinel-network` for isolation.

To expose the service externally, modify the ports mapping in `docker-compose.yml`:
```yaml
ports:
  - "8000:8000"  # Maps host port 8000 to container port 8000
```

## Resource Limits

To add resource limits, add to `docker-compose.yml`:
```yaml
deploy:
  resources:
    limits:
      cpus: '2'
      memory: 4G
    reservations:
      cpus: '1'
      memory: 2G
```
