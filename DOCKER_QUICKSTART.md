# Docker Quick Start Guide

Get the AI Code Analyzer running with Docker in 5 minutes!

## Prerequisites

- Docker Desktop installed ([Download](https://www.docker.com/products/docker-desktop))
- At least 8GB RAM available
- 10GB free disk space

## Quick Start (3 Steps)

### 1. Clone and Configure

```bash
# Clone the repository
git clone https://github.com/your-org/ai-code-analyzer.git
cd ai-code-analyzer

# Create environment file
cp .env.example .env

# (Optional) Edit .env with your preferences
nano .env
```

### 2. Start the Application

**For Development (with hot-reload):**
```bash
make dev
# or
docker-compose -f docker-compose.dev.yml up -d
```

**For Production:**
```bash
make prod
# or
docker-compose up -d
```

### 3. Access the Application

- **Web Interface:** http://localhost (production) or http://localhost:5173 (development)
- **API Documentation:** http://localhost:8000/docs
- **API Endpoint:** http://localhost:8000

## Verify Installation

```bash
# Check all services are running
make ps

# Check health status
make health

# View logs
make dev-logs  # or make prod-logs
```

Expected output:
```
NAME                              STATUS    PORTS
ai-code-analyzer-backend-dev      Up        0.0.0.0:8000->8000/tcp
ai-code-analyzer-frontend-dev     Up        0.0.0.0:5173->5173/tcp
ai-code-analyzer-postgres-dev     Up        0.0.0.0:5432->5432/tcp
ai-code-analyzer-redis-dev        Up        0.0.0.0:6379->6379/tcp
```

## Common Commands

```bash
# Start services
make dev              # Development mode
make prod             # Production mode

# Stop services
make dev-down         # Stop development
make prod-down        # Stop production

# View logs
make dev-logs         # Development logs
make logs-backend     # Backend logs only
make logs-frontend    # Frontend logs only

# Run tests
make test             # All tests
make test-backend     # Backend tests only
make test-frontend    # Frontend tests only

# Database operations
make db-migrate       # Run migrations
make db-shell         # Open database shell
make db-backup        # Backup database

# Shell access
make shell-backend    # Backend container shell
make shell-frontend   # Frontend container shell

# Clean up
make clean            # Remove containers and volumes
make clean-all        # Remove everything including images
```

## First Time Setup

### 1. Run Database Migrations

```bash
make db-migrate
```

### 2. (Optional) Load Sample Data

```bash
docker-compose exec backend python scripts/load_sample_data.py
```

### 3. Access the Application

Open your browser and navigate to:
- Development: http://localhost:5173
- Production: http://localhost

## Troubleshooting

### Port Already in Use

If you see "port is already allocated" error:

```bash
# Check what's using the port
lsof -i :8000  # macOS/Linux
netstat -ano | findstr :8000  # Windows

# Change the port in .env
echo "BACKEND_PORT=8001" >> .env
```

### Services Not Starting

```bash
# Check Docker is running
docker ps

# Check logs for errors
make dev-logs

# Restart services
make restart
```

### Database Connection Issues

```bash
# Check PostgreSQL is running
docker-compose ps postgres

# Check PostgreSQL logs
make logs-postgres

# Reset database
make clean
make dev
make db-migrate
```

### Out of Memory

```bash
# Check memory usage
docker stats

# Increase Docker memory (Docker Desktop)
# Settings > Resources > Memory > Set to 8GB+

# Or reduce workers in .env
echo "MAX_WORKERS=2" >> .env
```

## Development Workflow

### 1. Start Development Environment

```bash
make dev
```

### 2. Make Code Changes

Code changes will automatically reload:
- Backend: Uvicorn auto-reload
- Frontend: Vite HMR (Hot Module Replacement)

### 3. Run Tests

```bash
# Run all tests
make test

# Run specific tests
make test-backend
make test-frontend
```

### 4. View Logs

```bash
# All services
make dev-logs

# Specific service
make logs-backend
```

### 5. Stop When Done

```bash
make dev-down
```

## Production Deployment

### 1. Configure Environment

```bash
# Edit .env with production values
nano .env
```

Important settings:
```bash
APP_ENV=production
DEBUG=false
SECRET_KEY=your-secure-random-key-here
POSTGRES_PASSWORD=secure-password
REDIS_PASSWORD=secure-password
ALLOWED_ORIGINS=https://yourdomain.com
```

### 2. Build and Start

```bash
make prod-build
```

### 3. Run Migrations

```bash
make db-migrate
```

### 4. Verify Deployment

```bash
make health
```

### 5. Monitor Logs

```bash
make prod-logs
```

## Backup and Restore

### Backup

```bash
# Backup database
make db-backup

# Backup models (manual)
docker run --rm \
  -v ai-analyzer-model-storage:/data \
  -v $(pwd)/backups:/backup \
  alpine tar czf /backup/models-backup-$(date +%Y%m%d).tar.gz /data
```

### Restore

```bash
# Restore database
docker run --rm \
  -v ai-analyzer-postgres-data:/data \
  -v $(pwd)/backups:/backup \
  alpine sh -c "cd / && tar xzf /backup/postgres-backup-YYYYMMDD.tar.gz"

# Restart services
make restart
```

## GPU Support (Optional)

### Enable GPU Acceleration

1. Install [NVIDIA Docker Runtime](https://github.com/NVIDIA/nvidia-docker)

2. Verify GPU is available:
```bash
docker run --rm --gpus all nvidia/cuda:11.8.0-base-ubuntu22.04 nvidia-smi
```

3. Start with GPU support:
```bash
docker-compose up -d --gpus all
```

4. Verify GPU is being used:
```bash
docker-compose exec backend python -c "import torch; print(f'CUDA available: {torch.cuda.is_available()}')"
```

## Next Steps

- Read the [Full Docker Documentation](DOCKER.md)
- Check the [User Manual](docs/user/USER_MANUAL.md)
- Review the [API Documentation](http://localhost:8000/docs)
- Join our [Community](https://github.com/your-org/ai-code-analyzer/discussions)

## Getting Help

- **Documentation:** [DOCKER.md](DOCKER.md)
- **Issues:** [GitHub Issues](https://github.com/your-org/ai-code-analyzer/issues)
- **Discussions:** [GitHub Discussions](https://github.com/your-org/ai-code-analyzer/discussions)

## Useful Links

- [Docker Documentation](https://docs.docker.com/)
- [Docker Compose Documentation](https://docs.docker.com/compose/)
- [Project README](README.md)
- [Contributing Guide](CONTRIBUTING.md)
