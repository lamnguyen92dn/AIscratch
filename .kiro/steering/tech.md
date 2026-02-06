# Technology Stack

## Backend

- **Framework**: FastAPI (Python 3.10+)
- **AI/ML**: PyTorch with custom neural network architecture
- **Database**: PostgreSQL 14+
- **Cache**: Redis 6+
- **Code Parsing**: Language-specific parsers for AST generation
- **Static Analysis**: Compiler-based detectors (mypy, TypeScript compiler, etc.)

## Frontend

- **Framework**: React 18+
- **Language**: TypeScript
- **Styling**: TailwindCSS 3+
- **State Management**: Redux Toolkit
- **Routing**: React Router v6
- **Build Tool**: Vite
- **API Client**: Axios
- **Charts**: Recharts
- **Forms**: React Hook Form + Zod validation
- **Notifications**: React Hot Toast

## AI Architecture

- **Model Type**: Hybrid Graph Neural Network + Transformer
- **Optimization**: Gradient checkpointing, mixed precision (FP16), model sharding
- **Training**: AdamW optimizer with cosine annealing and warmup
- **Inference**: Optimized for <8GB VRAM with CPU fallback mode

## Development Tools

- **Python Formatter**: Black
- **Python Linter**: Pylint
- **JS/TS Linter**: ESLint
- **Code Formatter**: Prettier
- **Pre-commit Hooks**: Automated code quality checks

## Common Commands

### Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate  # macOS/Linux
pip install -r requirements.txt
```

### Backend Development
```bash
# Run development server
cd backend
uvicorn main:app --reload

# Run tests
pytest

# Run linter
pylint src/

# Format code
black src/
```

### Frontend Setup
```bash
cd frontend
npm install
```

### Frontend Development
```bash
# Run development server
npm run dev

# Build for production
npm run build

# Run tests
npm test

# Run linter
npm run lint

# Format code
npm run format
```

### Database
```bash
# Start PostgreSQL (if using Docker)
docker-compose up -d postgres

# Run migrations
cd backend
alembic upgrade head
```

### Redis
```bash
# Start Redis (if using Docker)
docker-compose up -d redis
```

## Performance Requirements

- Analysis time: <30 seconds for projects <100MB
- VRAM usage: <8GB when GPU available
- Memory optimization: Gradient checkpointing, mixed precision, model sharding
- Caching: Intermediate results cached to avoid recomputation
