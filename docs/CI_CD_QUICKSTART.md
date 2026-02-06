# CI/CD Quick Start Guide

## Quick Reference

### Common Commands

```bash
# View workflow runs
gh run list

# View specific run
gh run view <run-id>

# Download artifacts
gh run download <run-id>

# Trigger workflow manually
gh workflow run <workflow-name>

# Cancel workflow run
gh run cancel <run-id>

# Re-run failed jobs
gh run rerun <run-id> --failed
```

### Workflow Files

| Workflow | File | Trigger |
|----------|------|---------|
| CI | `.github/workflows/ci.yml` | Push/PR |
| E2E Tests | `.github/workflows/e2e-tests.yml` | Push/PR/Schedule |
| Code Quality | `.github/workflows/code-quality.yml` | PR |
| Build & Push | `.github/workflows/build-and-push.yml` | Push to main/Tags |
| Deploy | `.github/workflows/deploy.yml` | Manual |
| Release | `.github/workflows/release.yml` | Tags |
| Maintenance | `.github/workflows/maintenance.yml` | Daily |

## Quick Tasks

### Run Tests Locally

```bash
# Backend
cd backend
pytest --cov=src --cov-report=term

# Frontend
cd frontend
npm test

# E2E
cd frontend
npm run test:e2e
```

### Build Docker Images

```bash
# Backend
docker build -t ai-analyzer-backend backend/

# Frontend
docker build -t ai-analyzer-frontend frontend/

# Using Docker Compose
docker-compose build
```

### Deploy to Environment

```bash
# Deploy to staging
gh workflow run deploy.yml \
  -f environment=staging \
  -f version=v1.2.3

# Deploy to production
gh workflow run deploy.yml \
  -f environment=production \
  -f version=v1.2.3
```

### Create a Release

```bash
# Create tag
git tag -a v1.2.3 -m "Release v1.2.3"
git push origin v1.2.3

# Or trigger manually
gh workflow run release.yml -f version=v1.2.3
```

### Check Code Quality

```bash
# Backend linting
cd backend
black --check src/
pylint src/
mypy src/

# Frontend linting
cd frontend
npm run lint
npx prettier --check "src/**/*.{ts,tsx}"
npx tsc --noEmit

# Complexity
pip install radon
radon cc backend/src/ -a -s
```

### Security Checks

```bash
# Python dependencies
cd backend
pip install safety
safety check

# Node dependencies
cd frontend
npm audit

# Trivy scan
trivy fs .
```

## Troubleshooting Quick Fixes

### Tests Failing

```bash
# Update dependencies
cd backend && pip install -r requirements-dev.txt
cd frontend && npm ci

# Clear cache
rm -rf backend/.pytest_cache
rm -rf frontend/node_modules/.cache

# Run specific test
cd backend && pytest tests/unit/test_specific.py -v
cd frontend && npm test -- specific.test.ts
```

### Build Failing

```bash
# Clean build
docker system prune -a
docker-compose build --no-cache

# Check Dockerfile
docker build --progress=plain backend/
```

### Coverage Below Threshold

```bash
# Generate detailed report
cd backend && pytest --cov=src --cov-report=html
cd frontend && npm run test:coverage

# View report
open backend/htmlcov/index.html
open frontend/coverage/index.html
```

## Status Badges

Add to your README.md:

```markdown
[![CI](https://github.com/username/ai-code-analyzer/workflows/CI/badge.svg)](https://github.com/username/ai-code-analyzer/actions/workflows/ci.yml)
[![E2E Tests](https://github.com/username/ai-code-analyzer/workflows/E2E%20Tests/badge.svg)](https://github.com/username/ai-code-analyzer/actions/workflows/e2e-tests.yml)
[![Code Quality](https://github.com/username/ai-code-analyzer/workflows/Code%20Quality/badge.svg)](https://github.com/username/ai-code-analyzer/actions/workflows/code-quality.yml)
[![codecov](https://codecov.io/gh/username/ai-code-analyzer/branch/main/graph/badge.svg)](https://codecov.io/gh/username/ai-code-analyzer)
```

## Environment Setup Checklist

- [ ] Create GitHub environments (development, staging, production)
- [ ] Add environment secrets (DATABASE_URL, REDIS_URL)
- [ ] Configure branch protection rules
- [ ] Set up Codecov integration
- [ ] Configure deployment targets (Kubernetes/Docker)
- [ ] Set up monitoring and alerts
- [ ] Add status badges to README

## Next Steps

1. Read the full [CI/CD Guide](./CI_CD_GUIDE.md)
2. Configure your environments
3. Set up secrets
4. Test workflows locally
5. Push code and watch workflows run
6. Monitor and optimize

## Resources

- [Full CI/CD Guide](./CI_CD_GUIDE.md)
- [GitHub Actions Docs](https://docs.github.com/en/actions)
- [Docker Docs](https://docs.docker.com/)
- [Project README](../README.md)
