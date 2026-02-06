.PHONY: help build up down restart logs clean test dev prod

# Default target
help:
	@echo "AI Code Analyzer - Docker Commands"
	@echo ""
	@echo "Development:"
	@echo "  make dev              - Start development environment"
	@echo "  make dev-build        - Build and start development environment"
	@echo "  make dev-down         - Stop development environment"
	@echo "  make dev-logs         - View development logs"
	@echo ""
	@echo "Production:"
	@echo "  make prod             - Start production environment"
	@echo "  make prod-build       - Build and start production environment"
	@echo "  make prod-down        - Stop production environment"
	@echo "  make prod-logs        - View production logs"
	@echo ""
	@echo "Common:"
	@echo "  make ps               - Show running containers"
	@echo "  make restart          - Restart all services"
	@echo "  make clean            - Remove containers and volumes"
	@echo "  make clean-all        - Remove everything including images"
	@echo ""
	@echo "Testing:"
	@echo "  make test             - Run all tests"
	@echo "  make test-backend     - Run backend tests"
	@echo "  make test-frontend    - Run frontend tests"
	@echo ""
	@echo "Database:"
	@echo "  make db-migrate       - Run database migrations"
	@echo "  make db-shell         - Open database shell"
	@echo "  make db-backup        - Backup database"
	@echo ""
	@echo "Utilities:"
	@echo "  make shell-backend    - Open backend shell"
	@echo "  make shell-frontend   - Open frontend shell"
	@echo "  make health           - Check service health"

# Development commands
dev:
	docker-compose -f docker-compose.dev.yml up -d

dev-build:
	docker-compose -f docker-compose.dev.yml up -d --build

dev-down:
	docker-compose -f docker-compose.dev.yml down

dev-logs:
	docker-compose -f docker-compose.dev.yml logs -f

# Production commands
prod:
	docker-compose up -d

prod-build:
	docker-compose up -d --build

prod-down:
	docker-compose down

prod-logs:
	docker-compose logs -f

# Common commands
ps:
	docker-compose ps

restart:
	docker-compose restart

clean:
	docker-compose down -v

clean-all:
	docker-compose down -v --rmi all
	docker system prune -af --volumes

# Testing commands
test: test-backend test-frontend

test-backend:
	docker-compose -f docker-compose.dev.yml exec backend pytest

test-frontend:
	docker-compose -f docker-compose.dev.yml exec frontend npm test

# Database commands
db-migrate:
	docker-compose exec backend alembic upgrade head

db-shell:
	docker-compose exec postgres psql -U analyzer -d ai_code_analyzer

db-backup:
	@mkdir -p backups
	docker run --rm \
		-v ai-analyzer-postgres-data:/data \
		-v $(PWD)/backups:/backup \
		alpine tar czf /backup/postgres-backup-$$(date +%Y%m%d-%H%M%S).tar.gz /data
	@echo "Backup created in backups/"

# Utility commands
shell-backend:
	docker-compose exec backend bash

shell-frontend:
	docker-compose exec frontend sh

health:
	@echo "Checking service health..."
	@docker-compose ps
	@echo ""
	@echo "Backend health:"
	@curl -s http://localhost:8000/health | jq || echo "Backend not responding"
	@echo ""
	@echo "PostgreSQL:"
	@docker-compose exec postgres pg_isready -U analyzer || echo "PostgreSQL not ready"
	@echo ""
	@echo "Redis:"
	@docker-compose exec redis redis-cli ping || echo "Redis not responding"

# Setup commands
setup:
	@echo "Setting up AI Code Analyzer..."
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		echo "Created .env file from .env.example"; \
		echo "Please edit .env with your configuration"; \
	else \
		echo ".env file already exists"; \
	fi

# Build individual services
build-backend:
	docker build -t ai-code-analyzer-backend:latest ./backend

build-frontend:
	docker build -t ai-code-analyzer-frontend:latest ./frontend

# View logs for specific services
logs-backend:
	docker-compose logs -f backend

logs-frontend:
	docker-compose logs -f frontend

logs-postgres:
	docker-compose logs -f postgres

logs-redis:
	docker-compose logs -f redis
