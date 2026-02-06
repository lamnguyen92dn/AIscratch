# CI/CD Pipeline Guide

## Overview

The AI Code Analyzer project uses GitHub Actions for continuous integration and continuous deployment. This guide explains the CI/CD pipeline architecture, workflows, and best practices.

## Table of Contents

- [Workflows Overview](#workflows-overview)
- [CI Workflow](#ci-workflow)
- [E2E Tests Workflow](#e2e-tests-workflow)
- [Code Quality Workflow](#code-quality-workflow)
- [Build and Push Workflow](#build-and-push-workflow)
- [Deployment Workflow](#deployment-workflow)
- [Release Workflow](#release-workflow)
- [Maintenance Workflow](#maintenance-workflow)
- [Environment Setup](#environment-setup)
- [Secrets Configuration](#secrets-configuration)
- [Best Practices](#best-practices)
- [Troubleshooting](#troubleshooting)

## Workflows Overview

### Workflow Triggers

| Workflow | Trigger | Purpose |
|----------|---------|---------|
| CI | Push/PR to main/develop | Run tests and linting |
| E2E Tests | Push/PR to main/develop, Nightly | End-to-end testing |
| Code Quality | PR to main/develop | Code quality checks |
| Build and Push | Push to main, Tags | Build Docker images |
| Deploy | Manual | Deploy to environments |
| Release | Tags (v*.*.*) | Create releases |
| Maintenance | Daily at 2 AM UTC | Maintenance tasks |

### Workflow Dependencies

```mermaid
graph TD
    A[Code Push] --> B[CI Workflow]
    A --> C[Code Quality]
    A --> D[E2E Tests]
    B --> E[Build and Push]
    E --> F[Deploy]
    G[Tag Push] --> H[Release Workflow]
    H --> I[Create GitHub Release]
    H --> J[Build Release Images]
    K[Schedule] --> L[Maintenance]
```

## CI Workflow

**File:** `.github/workflows/ci.yml`

### Jobs

#### 1. Backend Linting
- Format check with Black
- Lint with Pylint (minimum score: 8.0)
- Type check with mypy
- Security check with Bandit

#### 2. Backend Tests
- Unit tests with pytest
- Integration tests
- Code coverage (minimum: 80%)
- Upload coverage to Codecov

#### 3. Frontend Linting
- Lint with ESLint
- Format check with Prettier
- Type check with TypeScript

#### 4. Frontend Tests
- Unit tests with Vitest
- Integration tests
- Code coverage (minimum: 80%)
- Upload coverage to Codecov

#### 5. Security Scanning
- Trivy vulnerability scanner
- Python dependency check with Safety
- Node dependency check with npm audit

#### 6. Build Docker Images
- Build backend Docker image
- Build frontend Docker image
- Cache Docker layers for faster builds

#### 7. Test Summary
- Generate comprehensive test summary
- Upload all test results as artifacts

### Running Locally

```bash
# Backend tests
cd backend
pytest --cov=src --cov-report=term

# Frontend tests
cd frontend
npm run test:coverage

# Linting
cd backend && pylint src/
cd frontend && npm run lint
```

## E2E Tests Workflow

**File:** `.github/workflows/e2e-tests.yml`

### Features

- Multi-browser testing (Chromium, Firefox, WebKit)
- Mobile device testing (Mobile Chrome, Mobile Safari)
- Parallel test execution
- Video recording on failure
- Test report merging
- PR comments with results

### Test Matrix

| Browser | Desktop | Mobile |
|---------|---------|--------|
| Chromium | ✅ | ✅ (Mobile Chrome) |
| Firefox | ✅ | ❌ |
| WebKit | ✅ | ✅ (Mobile Safari) |

### Running Locally

```bash
cd frontend

# Install Playwright browsers
npx playwright install

# Run E2E tests
npm run test:e2e

# Run specific browser
npm run test:e2e -- --project=chromium

# Run in UI mode
npm run test:e2e -- --ui
```

## Code Quality Workflow

**File:** `.github/workflows/code-quality.yml`

### Checks

#### 1. Coverage Check
- Backend coverage threshold: 80%
- Frontend coverage threshold: 80%
- PR comments with coverage report

#### 2. Complexity Analysis
- Cyclomatic complexity check
- Maintainability index
- Average complexity threshold: 10

#### 3. Dependency Audit
- Python dependencies with pip-audit
- Node dependencies with npm audit
- Generate audit reports

#### 4. License Compliance
- Check Python package licenses
- Check Node package licenses
- Fail on GPL/AGPL licenses

#### 5. Code Duplication
- Detect duplicate code with jscpd
- Generate duplication reports

### Quality Metrics

```bash
# Check complexity
cd backend
pip install radon
radon cc src/ -a -s

# Check maintainability
radon mi src/ -s

# Check duplication
npm install -g jscpd
jscpd src/
```

## Build and Push Workflow

**File:** `.github/workflows/build-and-push.yml`

### Features

- Build Docker images for backend and frontend
- Push to GitHub Container Registry (ghcr.io)
- Multi-tag strategy (version, major.minor, major, latest)
- Image scanning with Trivy
- Build provenance attestation
- Cache optimization

### Image Tags

For version `v1.2.3`:
- `v1.2.3` - Full version
- `v1.2` - Major.minor
- `v1` - Major version
- `latest` - Latest stable (main branch only)
- `main-abc1234` - Branch + commit SHA

### Manual Trigger

```bash
# Trigger via GitHub CLI
gh workflow run build-and-push.yml -f environment=staging

# Or via GitHub UI
# Actions → Build and Push Docker Images → Run workflow
```

## Deployment Workflow

**File:** `.github/workflows/deploy.yml`

### Environments

| Environment | Replicas | CPU | Memory | URL |
|-------------|----------|-----|--------|-----|
| Development | 1 | 500m | 1Gi | dev.ai-analyzer.example.com |
| Staging | 2 | 1000m | 2Gi | staging.ai-analyzer.example.com |
| Production | 3 | 2000m | 4Gi | ai-analyzer.example.com |

### Deployment Process

1. **Validate Deployment**
   - Check version exists
   - Validate environment requirements

2. **Deploy Backend**
   - Set environment variables
   - Deploy to Kubernetes/Docker
   - Wait for deployment stabilization
   - Run smoke tests

3. **Deploy Frontend**
   - Set environment variables
   - Deploy to Kubernetes/Docker
   - Wait for deployment stabilization
   - Run smoke tests

4. **Run Database Migrations**
   - Execute Alembic migrations
   - Verify schema

5. **Post-Deployment Tests**
   - Integration tests
   - Performance tests

6. **Rollback on Failure**
   - Automatic rollback if deployment fails

### Manual Deployment

```bash
# Deploy to staging
gh workflow run deploy.yml \
  -f environment=staging \
  -f version=v1.2.3

# Deploy to production (requires approval)
gh workflow run deploy.yml \
  -f environment=production \
  -f version=v1.2.3
```

### Environment Protection Rules

**Production Environment:**
- Required reviewers: 2
- Deployment branches: main only
- Wait timer: 5 minutes
- Prevent self-review: enabled

## Release Workflow

**File:** `.github/workflows/release.yml`

### Release Process

1. **Validate Release**
   - Extract version from tag
   - Validate version format (v1.0.0)
   - Generate changelog

2. **Run Full Test Suite**
   - Backend tests
   - Frontend tests
   - E2E tests

3. **Build Release Artifacts**
   - Backend package
   - Frontend build
   - Documentation
   - Docker Compose files
   - Create archives (tar.gz, zip)

4. **Build and Push Release Images**
   - Tag with version
   - Tag with major.minor
   - Tag with major
   - Tag as latest

5. **Create GitHub Release**
   - Create release with changelog
   - Upload artifacts
   - Mark as latest release

6. **Update Documentation**
   - Update CHANGELOG.md
   - Update version in README.md

### Creating a Release

```bash
# Create and push tag
git tag -a v1.2.3 -m "Release v1.2.3"
git push origin v1.2.3

# Or trigger manually
gh workflow run release.yml -f version=v1.2.3
```

### Version Format

- **Major version** (v1.0.0): Breaking changes
- **Minor version** (v1.1.0): New features, backward compatible
- **Patch version** (v1.1.1): Bug fixes

## Maintenance Workflow

**File:** `.github/workflows/maintenance.yml`

### Scheduled Tasks

#### 1. Dependency Updates (Daily)
- Check outdated Python packages
- Check outdated Node packages
- Generate update reports

#### 2. Security Audit (Daily)
- Trivy security scan
- Python Safety check
- Node npm audit

#### 3. Cleanup Artifacts (Daily)
- Delete artifacts older than 30 days
- Free up storage space

#### 4. Cleanup Caches (Daily)
- Delete caches older than 7 days
- Optimize cache usage

#### 5. Code Metrics (Daily)
- Count lines of code
- Track commit activity
- List top contributors

#### 6. Health Check (Daily)
- Count TODO/FIXME comments
- Check for large files
- Check documentation coverage

### Manual Trigger

```bash
# Run maintenance tasks
gh workflow run maintenance.yml
```

## Environment Setup

### GitHub Environments

Create the following environments in GitHub:
- `development`
- `staging`
- `production`

### Environment Variables

#### Development
```yaml
DATABASE_URL: postgresql://user:pass@localhost:5432/ai_analyzer_dev
REDIS_URL: redis://localhost:6379/0
API_URL: https://api-dev.ai-analyzer.example.com
```

#### Staging
```yaml
DATABASE_URL: postgresql://user:pass@staging-db:5432/ai_analyzer_staging
REDIS_URL: redis://staging-redis:6379/0
API_URL: https://api-staging.ai-analyzer.example.com
```

#### Production
```yaml
DATABASE_URL: postgresql://user:pass@prod-db:5432/ai_analyzer_prod
REDIS_URL: redis://prod-redis:6379/0
API_URL: https://api.ai-analyzer.example.com
```

## Secrets Configuration

### Required Secrets

Add these secrets in GitHub Settings → Secrets and variables → Actions:

#### Repository Secrets
- `CODECOV_TOKEN` - Codecov upload token
- `GITHUB_TOKEN` - Automatically provided by GitHub

#### Environment Secrets

**Development:**
- `development_DATABASE_URL`
- `development_REDIS_URL`

**Staging:**
- `staging_DATABASE_URL`
- `staging_REDIS_URL`

**Production:**
- `production_DATABASE_URL`
- `production_REDIS_URL`

### Adding Secrets

```bash
# Via GitHub CLI
gh secret set CODECOV_TOKEN

# Or via GitHub UI
# Settings → Secrets and variables → Actions → New repository secret
```

## Best Practices

### 1. Branch Protection

Configure branch protection for `main` and `develop`:
- Require pull request reviews (2 reviewers)
- Require status checks to pass
- Require branches to be up to date
- Require conversation resolution
- Restrict who can push

### 2. Commit Messages

Follow conventional commits:
```
feat: add new feature
fix: fix bug
docs: update documentation
test: add tests
refactor: refactor code
chore: update dependencies
```

### 3. Pull Requests

- Keep PRs small and focused
- Write descriptive PR descriptions
- Link related issues
- Request reviews from relevant team members
- Ensure all checks pass before merging

### 4. Testing

- Write tests for new features
- Maintain >80% code coverage
- Run tests locally before pushing
- Fix failing tests immediately

### 5. Security

- Never commit secrets or credentials
- Use environment variables for sensitive data
- Review security scan results
- Update dependencies regularly

### 6. Performance

- Use caching to speed up workflows
- Run jobs in parallel when possible
- Optimize Docker builds with multi-stage builds
- Clean up old artifacts and caches

## Troubleshooting

### Common Issues

#### 1. Tests Failing

```bash
# Check test logs
gh run view <run-id>

# Download test artifacts
gh run download <run-id>

# Run tests locally
cd backend && pytest -v
cd frontend && npm test
```

#### 2. Build Failures

```bash
# Check build logs
gh run view <run-id> --log

# Build locally
docker build -t test-backend backend/
docker build -t test-frontend frontend/
```

#### 3. Deployment Failures

```bash
# Check deployment logs
gh run view <run-id> --log

# Verify environment secrets
gh secret list

# Check environment status
kubectl get pods -n ai-analyzer-prod
```

#### 4. Coverage Below Threshold

```bash
# Generate coverage report
cd backend && pytest --cov=src --cov-report=html
cd frontend && npm run test:coverage

# Open coverage report
open backend/htmlcov/index.html
open frontend/coverage/index.html
```

### Getting Help

- Check workflow logs in GitHub Actions
- Review this documentation
- Check GitHub Actions documentation
- Ask in team chat or create an issue

## Monitoring and Alerts

### Workflow Status Badges

Add to README.md:

```markdown
![CI](https://github.com/username/ai-code-analyzer/workflows/CI/badge.svg)
![E2E Tests](https://github.com/username/ai-code-analyzer/workflows/E2E%20Tests/badge.svg)
![Code Quality](https://github.com/username/ai-code-analyzer/workflows/Code%20Quality/badge.svg)
```

### Notifications

Configure notifications in GitHub Settings:
- Email notifications for workflow failures
- Slack/Discord webhooks for deployment notifications
- PR comments for test results

## Resources

- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [Docker Documentation](https://docs.docker.com/)
- [Kubernetes Documentation](https://kubernetes.io/docs/)
- [Codecov Documentation](https://docs.codecov.com/)
- [Trivy Documentation](https://aquasecurity.github.io/trivy/)

## Changelog

- **2024-01-15**: Initial CI/CD pipeline setup
- **2024-01-15**: Added E2E tests workflow
- **2024-01-15**: Added code quality checks
- **2024-01-15**: Added deployment workflows
- **2024-01-15**: Added release automation
- **2024-01-15**: Added maintenance tasks
