# Quick Start Guide

Get AI Code Analyzer up and running in 5 minutes!

## Prerequisites

Ensure you have the following installed:
- Python 3.10+
- Node.js 18+
- Docker & Docker Compose
- Git

## Installation

### Option 1: Automated Setup (Recommended)

```bash
# Clone the repository
git clone <repository-url>
cd ai-code-analyzer

# Run the setup script
./scripts/setup.sh
```

This script will:
- ✅ Create Python virtual environment
- ✅ Install all backend dependencies
- ✅ Install all frontend dependencies
- ✅ Start Docker services (PostgreSQL, Redis)
- ✅ Setup pre-commit hooks
- ✅ Create environment files

### Option 2: Manual Setup

#### 1. Backend Setup

```bash
cd backend

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements-dev.txt

# Create environment file
cp .env.example .env
```

#### 2. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Create environment file
cp .env.example .env
```

#### 3. Start Docker Services

```bash
# From project root
docker-compose up -d
```

## Running the Application

### Start Backend

```bash
cd backend
source venv/bin/activate  # On Windows: venv\Scripts\activate
python main.py
```

Backend will be available at: **http://localhost:8000**

API Documentation: **http://localhost:8000/docs**

### Start Frontend

```bash
cd frontend
npm run dev
```

Frontend will be available at: **http://localhost:3000**

## Verify Setup

Run the verification script to check everything is configured correctly:

```bash
./scripts/verify-setup.sh
```

## Testing

### Backend Tests

```bash
cd backend
source venv/bin/activate
pytest
```

### Frontend Tests

```bash
cd frontend
npm test
```

## Development Workflow

### 1. Code Formatting

**Backend:**
```bash
cd backend
black src/
isort src/
```

**Frontend:**
```bash
cd frontend
npm run format
```

### 2. Linting

**Backend:**
```bash
cd backend
pylint src/
mypy src/
```

**Frontend:**
```bash
cd frontend
npm run lint
```

### 3. Running Tests

**Backend:**
```bash
cd backend
pytest --cov=src
```

**Frontend:**
```bash
cd frontend
npm run test:coverage
```

## Common Issues

### Port Already in Use

If ports 8000 or 3000 are already in use:

**Backend:** Edit `backend/main.py` and change the port
**Frontend:** Edit `frontend/vite.config.ts` and change the port

### Docker Services Not Starting

```bash
# Stop all containers
docker-compose down

# Remove volumes
docker-compose down -v

# Start fresh
docker-compose up -d
```

### Python Virtual Environment Issues

```bash
# Remove existing venv
rm -rf backend/venv

# Create new venv
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt
```

### Node Modules Issues

```bash
# Remove node_modules
rm -rf frontend/node_modules

# Clear npm cache
npm cache clean --force

# Reinstall
cd frontend
npm install
```

## Next Steps

1. **Read the Documentation**: Check out [docs/README.md](docs/README.md)
2. **Explore the API**: Visit http://localhost:8000/docs
3. **Run Tests**: Ensure everything works with `pytest` and `npm test`
4. **Start Developing**: Check [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines

## Getting Help

- Check the [README.md](README.md) for detailed information
- Review [CONTRIBUTING.md](CONTRIBUTING.md) for development guidelines
- Open an issue on GitHub for bugs or questions

## Project Structure Overview

```
ai-code-analyzer/
├── backend/           # Python/FastAPI backend
│   ├── src/          # Source code
│   ├── tests/        # Tests
│   └── main.py       # Entry point
├── frontend/         # React/TypeScript frontend
│   ├── src/          # Source code
│   └── tests/        # Tests
├── docs/             # Documentation
├── scripts/          # Utility scripts
└── docker-compose.yml # Docker services
```

Happy coding! 🚀
