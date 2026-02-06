# Development Setup Guide

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Initial Setup](#initial-setup)
3. [Backend Setup](#backend-setup)
4. [Frontend Setup](#frontend-setup)
5. [Database Setup](#database-setup)
6. [Running the Application](#running-the-application)
7. [Development Workflow](#development-workflow)
8. [Testing](#testing)
9. [Troubleshooting](#troubleshooting)

## Prerequisites

### Required Software

| Software | Minimum Version | Purpose |
|----------|----------------|---------|
| Python | 3.10+ | Backend development |
| Node.js | 18+ | Frontend development |
| PostgreSQL | 14+ | Database |
| Redis | 6+ | Caching |
| Git | 2.30+ | Version control |
| Docker | 20+ (optional) | Containerization |

### Hardware Requirements

**Minimum:**
- CPU: 4 cores
- RAM: 8GB
- Storage: 20GB free space

**Recommended:**
- CPU: 8+ cores
- RAM: 16GB+
- GPU: NVIDIA GPU with 8GB+ VRAM (optional, for training)
- Storage: 50GB+ free space

### Operating System

- **Linux**: Ubuntu 20.04+ (recommended)
- **macOS**: 11.0+ (Big Sur or later)
- **Windows**: 10/11 with WSL2

## Initial Setup

### 1. Clone the Repository

```bash
git clone https://github.com/your-org/ai-code-analyzer.git
cd ai-code-analyzer
```

### 2. Run Setup Script

The automated setup script will install all dependencies and configure the environment:

```bash
# Linux/macOS
chmod +x scripts/setup.sh
./scripts/setup.sh

# Windows (WSL2)
bash scripts/setup.sh
```

The setup script will:
- Check for required software
- Install Python dependencies
- Install Node.js dependencies
- Setup PostgreSQL database
- Configure Redis
- Create environment files
- Initialize pre-commit hooks

### 3. Verify Setup

```bash
./scripts/verify-setup.sh
```

This will check that all components are properly installed and configured.

## Backend Setup

### 1. Create Python Virtual Environment

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Linux/macOS:
source venv/bin/activate

# Windows:
venv\Scripts\activate
```

### 2. Install Dependencies

```bash
# Install production dependencies
pip install -r requirements.txt

# Install development dependencies
pip install -r requirements-dev.txt
```

### 3. Configure Environment Variables

Create a `.env` file in the `backend/` directory:

```bash
cp .env.example .env
```

Edit `.env` with your configuration:

```env
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/ai_code_analyzer
DATABASE_POOL_SIZE=10
DATABASE_MAX_OVERFLOW=20

# Redis
REDIS_URL=redis://localhost:6379/0
REDIS_MAX_CONNECTIONS=50

# Security
SECRET_KEY=your-secret-key-here
ENCRYPTION_KEY=your-encryption-key-here

# AI Model
MODEL_PATH=./models/code_analyzer_v1.pth
MAX_VRAM_GB=8
USE_GPU=true
ENABLE_MIXED_PRECISION=true

# Analysis
MAX_PROJECT_SIZE_MB=1024
ANALYSIS_TIMEOUT_SECONDS=300
CONFIDENCE_THRESHOLD=0.5

# Privacy
OFFLINE_MODE=false
AUTO_DELETE_PROJECTS=true
ENCRYPT_DATA=true

# Logging
LOG_LEVEL=INFO
LOG_FILE=./logs/app.log
```

### 4. Initialize Database

```bash
# Run database migrations
alembic upgrade head

# Verify database connection
python -c "from src.storage.database import get_db; next(get_db())"
```

### 5. Download Pre-trained Models (Optional)

If you want to use pre-trained models instead of training from scratch:

```bash
# Download models
python scripts/download_models.py

# Verify models
python scripts/verify_models.py
```

### 6. Run Backend Server

```bash
# Development mode (with auto-reload)
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Production mode
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

The API will be available at:
- API: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Frontend Setup

### 1. Install Dependencies

```bash
cd frontend

# Install dependencies
npm install

# Or using yarn
yarn install
```

### 2. Configure Environment Variables

Create a `.env` file in the `frontend/` directory:

```bash
cp .env.example .env
```

Edit `.env`:

```env
# API Configuration
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_WS_BASE_URL=ws://localhost:8000/ws

# Feature Flags
VITE_ENABLE_TRAINING=true
VITE_ENABLE_MODEL_COMPARISON=true

# Analytics (optional)
VITE_ENABLE_ANALYTICS=false
```

### 3. Run Development Server

```bash
# Start development server
npm run dev

# Or using yarn
yarn dev
```

The frontend will be available at: http://localhost:3000

### 4. Build for Production

```bash
# Build production bundle
npm run build

# Preview production build
npm run preview
```

## Database Setup

### PostgreSQL Setup

#### Linux (Ubuntu/Debian)

```bash
# Install PostgreSQL
sudo apt update
sudo apt install postgresql postgresql-contrib

# Start PostgreSQL service
sudo systemctl start postgresql
sudo systemctl enable postgresql

# Create database and user
sudo -u postgres psql
```

```sql
CREATE DATABASE ai_code_analyzer;
CREATE USER analyzer_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE ai_code_analyzer TO analyzer_user;
\q
```

#### macOS

```bash
# Install PostgreSQL using Homebrew
brew install postgresql@14

# Start PostgreSQL service
brew services start postgresql@14

# Create database
createdb ai_code_analyzer
```

#### Windows

1. Download PostgreSQL installer from https://www.postgresql.org/download/windows/
2. Run installer and follow setup wizard
3. Use pgAdmin to create database

#### Docker (All Platforms)

```bash
# Start PostgreSQL container
docker run -d \
  --name ai-analyzer-postgres \
  -e POSTGRES_DB=ai_code_analyzer \
  -e POSTGRES_USER=analyzer_user \
  -e POSTGRES_PASSWORD=your_password \
  -p 5432:5432 \
  postgres:14

# Verify connection
docker exec -it ai-analyzer-postgres psql -U analyzer_user -d ai_code_analyzer
```

### Redis Setup

#### Linux (Ubuntu/Debian)

```bash
# Install Redis
sudo apt update
sudo apt install redis-server

# Start Redis service
sudo systemctl start redis-server
sudo systemctl enable redis-server

# Test connection
redis-cli ping
```

#### macOS

```bash
# Install Redis using Homebrew
brew install redis

# Start Redis service
brew services start redis

# Test connection
redis-cli ping
```

#### Windows

Use Docker or WSL2 for Redis on Windows.

#### Docker (All Platforms)

```bash
# Start Redis container
docker run -d \
  --name ai-analyzer-redis \
  -p 6379:6379 \
  redis:6

# Test connection
docker exec -it ai-analyzer-redis redis-cli ping
```

## Running the Application

### Option 1: Manual Start (Development)

**Terminal 1 - Backend:**
```bash
cd backend
source venv/bin/activate  # or venv\Scripts\activate on Windows
uvicorn main:app --reload
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm run dev
```

**Terminal 3 - PostgreSQL (if not running as service):**
```bash
# Linux/macOS
postgres -D /usr/local/var/postgres

# Or use Docker
docker start ai-analyzer-postgres
```

**Terminal 4 - Redis (if not running as service):**
```bash
# Linux/macOS
redis-server

# Or use Docker
docker start ai-analyzer-redis
```

### Option 2: Docker Compose (Recommended)

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop all services
docker-compose down

# Rebuild and start
docker-compose up -d --build
```

Services will be available at:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- PostgreSQL: localhost:5432
- Redis: localhost:6379

### Option 3: Production Deployment

See [DEPLOYMENT.md](./DEPLOYMENT.md) for production deployment instructions.

## Development Workflow

### 1. Create a Feature Branch

```bash
git checkout -b feature/your-feature-name
```

### 2. Make Changes

Follow the coding standards in [CONTRIBUTING.md](../../CONTRIBUTING.md).

### 3. Run Tests

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test

# E2E tests
cd frontend
npm run test:e2e
```

### 4. Run Linters

```bash
# Backend
cd backend
black src/
pylint src/

# Frontend
cd frontend
npm run lint
npm run format
```

### 5. Commit Changes

```bash
git add .
git commit -m "feat: add your feature description"
```

Pre-commit hooks will automatically:
- Format code (Black, Prettier)
- Run linters (Pylint, ESLint)
- Check types (mypy, TypeScript)
- Run quick tests

### 6. Push and Create Pull Request

```bash
git push origin feature/your-feature-name
```

Then create a pull request on GitHub.

## Testing

### Backend Testing

#### Unit Tests

```bash
cd backend

# Run all tests
pytest

# Run specific test file
pytest tests/unit/test_project_loader.py

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test
pytest tests/unit/test_project_loader.py::TestProjectLoader::test_load_zip_project
```

#### Property-Based Tests

```bash
# Run property tests (may take longer)
pytest tests/unit/test_properties.py -v

# Run with more examples
pytest tests/unit/test_properties.py --hypothesis-seed=12345
```

#### Integration Tests

```bash
# Run integration tests
pytest tests/integration/

# Run E2E workflow tests
pytest tests/integration/test_e2e_workflows.py
```

#### Load Tests

```bash
cd backend/tests/load

# Generate test data
python generate_test_data.py

# Run load tests
./run_load_tests.sh

# Or on Windows
run_load_tests.bat
```

### Frontend Testing

#### Unit Tests

```bash
cd frontend

# Run all tests
npm test

# Run in watch mode
npm test -- --watch

# Run with coverage
npm run test:coverage
```

#### Component Tests

```bash
# Run component tests
npm test -- src/components/

# Run specific component test
npm test -- src/components/ui/__tests__/Button.test.tsx
```

#### E2E Tests

```bash
# Install Playwright browsers (first time only)
npx playwright install

# Run E2E tests
npm run test:e2e

# Run in headed mode (see browser)
npm run test:e2e -- --headed

# Run specific test
npm run test:e2e -- tests/e2e/01-upload-and-analyze.spec.ts
```

### Performance Testing

#### Memory Profiling

```bash
cd backend/scripts

# Run memory profiler
python memory_profiler.py --project-path /path/to/test/project

# Detect memory leaks
python memory_leak_detector.py
```

#### Performance Benchmarking

```bash
cd backend/scripts

# Run benchmarks
python performance_benchmark.py

# Or use the shell script
./run_benchmarks.sh
```

## Troubleshooting

### Common Issues

#### 1. Database Connection Error

**Error:** `could not connect to server: Connection refused`

**Solution:**
```bash
# Check if PostgreSQL is running
sudo systemctl status postgresql

# Start PostgreSQL
sudo systemctl start postgresql

# Check connection
psql -U analyzer_user -d ai_code_analyzer
```

#### 2. Redis Connection Error

**Error:** `Error connecting to Redis`

**Solution:**
```bash
# Check if Redis is running
redis-cli ping

# Start Redis
sudo systemctl start redis-server

# Or using Docker
docker start ai-analyzer-redis
```

#### 3. Python Import Errors

**Error:** `ModuleNotFoundError: No module named 'src'`

**Solution:**
```bash
# Make sure virtual environment is activated
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt

# Add src to PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:$(pwd)/src"
```

#### 4. Frontend Build Errors

**Error:** `Module not found` or `Cannot find module`

**Solution:**
```bash
# Clear node_modules and reinstall
rm -rf node_modules package-lock.json
npm install

# Clear Vite cache
rm -rf node_modules/.vite
npm run dev
```

#### 5. CUDA/GPU Issues

**Error:** `CUDA out of memory`

**Solution:**
```python
# In .env file, reduce batch size or disable GPU
USE_GPU=false

# Or reduce VRAM usage
MAX_VRAM_GB=4
```

#### 6. Port Already in Use

**Error:** `Address already in use`

**Solution:**
```bash
# Find process using port 8000
lsof -i :8000

# Kill process
kill -9 <PID>

# Or use different port
uvicorn main:app --port 8001
```

#### 7. Pre-commit Hook Failures

**Error:** Pre-commit hooks fail

**Solution:**
```bash
# Update pre-commit hooks
pre-commit autoupdate

# Run manually
pre-commit run --all-files

# Skip hooks temporarily (not recommended)
git commit --no-verify
```

### Getting Help

1. **Check Documentation:**
   - [Architecture Overview](./ARCHITECTURE.md)
   - [Contributing Guidelines](../../CONTRIBUTING.md)
   - [API Documentation](../../backend/API_DOCUMENTATION.md)

2. **Search Issues:**
   - Check [GitHub Issues](https://github.com/your-org/ai-code-analyzer/issues)
   - Search for similar problems

3. **Ask for Help:**
   - Create a new issue with:
     - Clear description of the problem
     - Steps to reproduce
     - Error messages and logs
     - Environment details (OS, Python version, etc.)

4. **Community:**
   - Join our Discord/Slack channel
   - Ask questions in discussions

## Next Steps

After completing the setup:

1. **Read the Architecture:** Understand the system design in [ARCHITECTURE.md](./ARCHITECTURE.md)
2. **Review Contributing Guidelines:** Learn our development process in [CONTRIBUTING.md](../../CONTRIBUTING.md)
3. **Explore the Codebase:** Start with the main components:
   - Backend: `backend/src/core/`
   - Frontend: `frontend/src/pages/`
4. **Run Example Analysis:** Try analyzing a sample project
5. **Write Your First Test:** Add a test for a new feature
6. **Submit Your First PR:** Fix a bug or add a small feature

## Additional Resources

- [API Documentation](../../backend/API_DOCUMENTATION.md)
- [User Manual](../user/USER_MANUAL.md)
- [Testing Strategy](../../.kiro/steering/testing.md)
- [Code Style Guide](../../.kiro/steering/coding-standards.md)
- [Performance Benchmarking](../../backend/PERFORMANCE_BENCHMARKING.md)
- [Memory Profiling](../../backend/MEMORY_PROFILING.md)
