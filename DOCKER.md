# Docker Deployment Guide

This guide covers how to deploy the AI Code Analyzer using Docker and Docker Compose.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Development Setup](#development-setup)
- [Production Deployment](#production-deployment)
- [Configuration](#configuration)
- [Docker Images](#docker-images)
- [Volumes and Data Persistence](#volumes-and-data-persistence)
- [Networking](#networking)
- [Health Checks](#health-checks)
- [Troubleshooting](#troubleshooting)
- [Advanced Usage](#advanced-usage)

## Prerequisites

- Docker Engine 20.10+ ([Install Docker](https://docs.docker.com/get-docker/))
- Docker Compose 2.0+ ([Install Docker Compose](https://docs.docker.com/compose/install/))
- At least 8GB RAM available for Docker
- (Optional) NVIDIA GPU with CUDA support for AI acceleration

### GPU Support (Optional)

For GPU acceleration, install:
- [NVIDIA Docker Runtime](https://github.com/NVIDIA/nvidia-docker)
- CUDA 11.8+ compatible GPU

## Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/your-org/ai-code-analyzer.git
cd ai-code-analyzer
```

### 2. Configure Environment

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your configuration
nano .env  # or use your preferred editor
```

### 3. Start Services

**Development Mode:**
```bash
docker-compose -f docker-compose.dev.yml up -d
```

**Production Mode:**
```bash
docker-compose up -d
```

### 4. Access the Application

- **Frontend:** http://localhost (production) or http://localhost:5173 (development)
- **Backend API:** http://localhost:8000
- **API Documentation:** http://localhost:8000/docs

### 5. Stop Services

```bash
# Development
docker-compose -f docker-compose.dev.yml down

# Production
docker-compose down
```

## Development Setup

Development mode includes hot-reload for both frontend and backend.

### Start Development Environment

```bash
# Start all services
docker-compose -f docker-compose.dev.yml up -d

# View logs
docker-compose -f docker-compose.dev.yml logs -f

# View specific service logs
docker-compose -f docker-compose.dev.yml logs -f backend
docker-compose -f docker-compose.dev.yml logs -f frontend
```

### Development Features

- **Hot Reload:** Code changes automatically reload the application
- **Debug Mode:** Detailed logging and error messages
- **Source Mounting:** Local code is mounted into containers
- **Permissive CORS:** All origins allowed for easier development

### Accessing Development Services

- Frontend: http://localhost:5173 (Vite dev server)
- Backend: http://localhost:8000 (Uvicorn with reload)
- PostgreSQL: localhost:5432
- Redis: localhost:6379

### Running Commands in Development

```bash
# Backend shell
docker-compose -f docker-compose.dev.yml exec backend bash

# Frontend shell
docker-compose -f docker-compose.dev.yml exec frontend sh

# Run backend tests
docker-compose -f docker-compose.dev.yml exec backend pytest

# Run frontend tests
docker-compose -f docker-compose.dev.yml exec frontend npm test

# Database migrations
docker-compose -f docker-compose.dev.yml exec backend alembic upgrade head
```

## Production Deployment

Production mode uses optimized builds and security best practices.

### Pre-Deployment Checklist

- [ ] Update `.env` with secure passwords and secrets
- [ ] Set `APP_ENV=production`
- [ ] Set `DEBUG=false`
- [ ] Configure `ALLOWED_ORIGINS` with your domain
- [ ] Review resource limits in `docker-compose.yml`
- [ ] Ensure SSL/TLS certificates are configured (if using HTTPS)

### Deploy to Production

```bash
# Build and start services
docker-compose up -d --build

# Check service status
docker-compose ps

# View logs
docker-compose logs -f
```

### Production Features

- **Multi-stage Builds:** Optimized image sizes
- **Non-root Users:** Enhanced security
- **Health Checks:** Automatic service monitoring
- **Resource Limits:** CPU and memory constraints
- **Restart Policies:** Automatic recovery from failures

### Scaling Services

```bash
# Scale backend workers
docker-compose up -d --scale backend=3

# Note: Frontend should not be scaled (use load balancer instead)
```

### Production Monitoring

```bash
# Check container health
docker-compose ps

# View resource usage
docker stats

# Check logs for errors
docker-compose logs --tail=100 backend | grep ERROR
```

## Configuration

### Environment Variables

Key environment variables (see `.env.example` for complete list):

#### Database
- `POSTGRES_USER`: Database username (default: analyzer)
- `POSTGRES_PASSWORD`: Database password (change in production!)
- `POSTGRES_DB`: Database name (default: ai_code_analyzer)
- `POSTGRES_PORT`: Database port (default: 5432)

#### Redis
- `REDIS_PASSWORD`: Redis password (change in production!)
- `REDIS_PORT`: Redis port (default: 6379)

#### Application
- `APP_ENV`: Environment (development/production)
- `SECRET_KEY`: Application secret key (change in production!)
- `DEBUG`: Enable debug mode (true/false)

#### Ports
- `BACKEND_PORT`: Backend API port (default: 8000)
- `FRONTEND_PORT`: Frontend port (default: 80)

#### AI/ML
- `CUDA_VISIBLE_DEVICES`: GPU device ID (0 for first GPU, -1 for CPU)
- `MAX_VRAM_GB`: Maximum VRAM usage in GB (default: 8)

#### Performance
- `MAX_WORKERS`: Number of backend worker processes (default: 4)

#### Security
- `ALLOWED_ORIGINS`: Comma-separated list of allowed CORS origins

### Custom Configuration

Create a `.env` file with your custom values:

```bash
# Production example
APP_ENV=production
DEBUG=false
SECRET_KEY=your-very-long-random-secret-key-here
POSTGRES_PASSWORD=secure-database-password
REDIS_PASSWORD=secure-redis-password
ALLOWED_ORIGINS=https://yourdomain.com
```

## Docker Images

### Backend Image

**Base:** `python:3.10-slim`

**Features:**
- Multi-stage build for smaller image size
- Non-root user for security
- Health check endpoint
- Optimized for production with 4 workers

**Size:** ~800MB (includes PyTorch and dependencies)

### Frontend Image

**Base:** `node:18-alpine` (build) + `nginx:1.25-alpine` (runtime)

**Features:**
- Multi-stage build (build + runtime)
- Optimized Nginx configuration
- Static asset caching
- API proxy configuration
- Non-root user

**Size:** ~25MB (runtime only)

### Building Images Manually

```bash
# Build backend
cd backend
docker build -t ai-code-analyzer-backend:latest .

# Build frontend
cd frontend
docker build -t ai-code-analyzer-frontend:latest .

# Build with specific Dockerfile
docker build -f Dockerfile.dev -t ai-code-analyzer-backend:dev .
```

## Volumes and Data Persistence

### Named Volumes

The application uses named volumes for data persistence:

| Volume | Purpose | Size Estimate |
|--------|---------|---------------|
| `postgres_data` | Database data | 1-10GB |
| `redis_data` | Cache data | 100MB-1GB |
| `backend_cache` | AI model cache | 2-5GB |
| `model_storage` | Trained models | 1-10GB |
| `analysis_data` | Analysis results | 1-100GB |

### Backup Volumes

```bash
# Backup PostgreSQL data
docker run --rm \
  -v ai-analyzer-postgres-data:/data \
  -v $(pwd)/backups:/backup \
  alpine tar czf /backup/postgres-backup-$(date +%Y%m%d).tar.gz /data

# Backup models
docker run --rm \
  -v ai-analyzer-model-storage:/data \
  -v $(pwd)/backups:/backup \
  alpine tar czf /backup/models-backup-$(date +%Y%m%d).tar.gz /data
```

### Restore Volumes

```bash
# Restore PostgreSQL data
docker run --rm \
  -v ai-analyzer-postgres-data:/data \
  -v $(pwd)/backups:/backup \
  alpine sh -c "cd / && tar xzf /backup/postgres-backup-YYYYMMDD.tar.gz"
```

### Clean Up Volumes

```bash
# Remove all volumes (WARNING: deletes all data!)
docker-compose down -v

# Remove specific volume
docker volume rm ai-analyzer-postgres-data
```

## Networking

### Network Architecture

```
┌─────────────────────────────────────────┐
│         ai-analyzer-network             │
│                                         │
│  ┌──────────┐    ┌──────────┐         │
│  │ Frontend │───▶│ Backend  │         │
│  │  :80     │    │  :8000   │         │
│  └──────────┘    └────┬─────┘         │
│                       │                │
│                  ┌────┴─────┐         │
│                  │          │         │
│            ┌─────▼────┐ ┌──▼────┐    │
│            │ Postgres │ │ Redis │    │
│            │  :5432   │ │ :6379 │    │
│            └──────────┘ └───────┘    │
└─────────────────────────────────────────┘
```

### Port Mapping

| Service | Internal Port | External Port | Protocol |
|---------|--------------|---------------|----------|
| Frontend | 80 | 80 (prod) / 5173 (dev) | HTTP |
| Backend | 8000 | 8000 | HTTP/WS |
| PostgreSQL | 5432 | 5432 | TCP |
| Redis | 6379 | 6379 | TCP |

### Custom Network Configuration

```yaml
# In docker-compose.yml
networks:
  ai-analyzer-network:
    driver: bridge
    ipam:
      config:
        - subnet: 172.28.0.0/16
```

## Health Checks

All services include health checks for monitoring:

### Backend Health Check

```bash
# Check backend health
curl http://localhost:8000/health

# Expected response
{
  "status": "healthy",
  "version": "1.0.0",
  "database": "connected",
  "redis": "connected"
}
```

### Service Health Status

```bash
# View health status
docker-compose ps

# Detailed health check logs
docker inspect --format='{{json .State.Health}}' ai-code-analyzer-backend | jq
```

### Manual Health Checks

```bash
# PostgreSQL
docker-compose exec postgres pg_isready -U analyzer

# Redis
docker-compose exec redis redis-cli ping

# Backend
docker-compose exec backend python -c "import requests; print(requests.get('http://localhost:8000/health').json())"
```

## Troubleshooting

### Common Issues

#### 1. Port Already in Use

```bash
# Find process using port
lsof -i :8000  # macOS/Linux
netstat -ano | findstr :8000  # Windows

# Change port in .env
BACKEND_PORT=8001
```

#### 2. Database Connection Failed

```bash
# Check PostgreSQL is running
docker-compose ps postgres

# Check PostgreSQL logs
docker-compose logs postgres

# Verify connection
docker-compose exec postgres psql -U analyzer -d ai_code_analyzer -c "SELECT 1;"
```

#### 3. Out of Memory

```bash
# Check memory usage
docker stats

# Increase Docker memory limit (Docker Desktop)
# Settings > Resources > Memory > Increase to 8GB+

# Reduce MAX_WORKERS in .env
MAX_WORKERS=2
```

#### 4. GPU Not Detected

```bash
# Check NVIDIA Docker runtime
docker run --rm --gpus all nvidia/cuda:11.8.0-base-ubuntu22.04 nvidia-smi

# Set CPU-only mode
CUDA_VISIBLE_DEVICES=-1
```

#### 5. Frontend Can't Connect to Backend

```bash
# Check CORS settings
ALLOWED_ORIGINS=http://localhost:5173,http://localhost:3000

# Check backend is accessible
curl http://localhost:8000/health

# Check network connectivity
docker-compose exec frontend ping backend
```

### Viewing Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend

# Last 100 lines
docker-compose logs --tail=100 backend

# With timestamps
docker-compose logs -f -t backend
```

### Debugging Containers

```bash
# Enter container shell
docker-compose exec backend bash
docker-compose exec frontend sh

# Run commands in container
docker-compose exec backend python -c "import torch; print(torch.cuda.is_available())"

# Check environment variables
docker-compose exec backend env
```

### Reset Everything

```bash
# Stop and remove containers, networks, volumes
docker-compose down -v

# Remove images
docker-compose down --rmi all

# Clean up Docker system
docker system prune -a --volumes
```

## Advanced Usage

### Using GPU Acceleration

Add GPU support to docker-compose.yml:

```yaml
services:
  backend:
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
```

Or use docker-compose command:

```bash
docker-compose up -d --gpus all
```

### Custom Nginx Configuration

Edit `frontend/nginx.conf` for custom routing, caching, or security headers.

### Database Migrations

```bash
# Run migrations
docker-compose exec backend alembic upgrade head

# Create new migration
docker-compose exec backend alembic revision --autogenerate -m "description"

# Rollback migration
docker-compose exec backend alembic downgrade -1
```

### Running Tests in Docker

```bash
# Backend tests
docker-compose exec backend pytest

# Frontend tests
docker-compose exec frontend npm test

# With coverage
docker-compose exec backend pytest --cov=src --cov-report=html
```

### Production Deployment with Traefik

Example Traefik configuration for production:

```yaml
services:
  frontend:
    labels:
      - "traefik.enable=true"
      - "traefik.http.routers.frontend.rule=Host(`yourdomain.com`)"
      - "traefik.http.routers.frontend.entrypoints=websecure"
      - "traefik.http.routers.frontend.tls.certresolver=letsencrypt"
```

### Monitoring with Prometheus

Add Prometheus metrics endpoint:

```yaml
services:
  prometheus:
    image: prom/prometheus:latest
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
    ports:
      - "9090:9090"
```

## Security Best Practices

1. **Change Default Passwords:** Update all passwords in `.env`
2. **Use Secrets Management:** Consider Docker secrets or external secret managers
3. **Enable HTTPS:** Use reverse proxy (Nginx, Traefik) with SSL/TLS
4. **Restrict Network Access:** Use firewall rules to limit exposed ports
5. **Regular Updates:** Keep Docker images and dependencies updated
6. **Scan Images:** Use `docker scan` to check for vulnerabilities
7. **Non-root Users:** All containers run as non-root users
8. **Resource Limits:** Set appropriate CPU and memory limits

## Performance Tuning

### Backend Optimization

```yaml
services:
  backend:
    environment:
      MAX_WORKERS: 4  # Adjust based on CPU cores
      MAX_VRAM_GB: 8  # Adjust based on GPU memory
    deploy:
      resources:
        limits:
          cpus: '4'
          memory: 8G
```

### Database Optimization

```yaml
services:
  postgres:
    command: postgres -c shared_buffers=256MB -c max_connections=200
```

### Redis Optimization

```yaml
services:
  redis:
    command: redis-server --maxmemory 2gb --maxmemory-policy allkeys-lru
```

## Support

For issues and questions:
- GitHub Issues: https://github.com/your-org/ai-code-analyzer/issues
- Documentation: https://docs.yourdomain.com
- Email: support@yourdomain.com

## License

See [LICENSE](LICENSE) file for details.
