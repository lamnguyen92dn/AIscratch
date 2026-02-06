# GitHub Actions Workflows

This directory contains all GitHub Actions workflows for the AI Code Analyzer project.

## Workflows Overview

### 🔄 CI Workflow (`ci.yml`)

**Triggers:** Push/PR to main/develop

Runs comprehensive continuous integration checks:
- Backend linting (Black, Pylint, mypy, Bandit)
- Backend tests (unit + integration)
- Frontend linting (ESLint, Prettier, TypeScript)
- Frontend tests (unit + integration)
- Security scanning (Trivy, Safety, npm audit)
- Docker image builds
- Test summary generation

**Key Features:**
- Parallel job execution
- Code coverage reporting (Codecov)
- Caching for faster builds
- Comprehensive test artifacts

### 🧪 E2E Tests Workflow (`e2e-tests.yml`)

**Triggers:** Push/PR to main/develop, Nightly at 2 AM UTC

End-to-end testing with Playwright:
- Multi-browser testing (Chromium, Firefox, WebKit)
- Mobile device testing (Mobile Chrome, Mobile Safari)
- Parallel test execution
- Video recording on failure
- Test report merging
- PR comments with results

**Key Features:**
- Matrix strategy for browser testing
- Automatic backend server setup
- Test result artifacts
- Merged HTML reports

### 📊 Code Quality Workflow (`code-quality.yml`)

**Triggers:** PR to main/develop

Comprehensive code quality checks:
- Coverage threshold enforcement (80%)
- Cyclomatic complexity analysis
- Maintainability index
- Dependency audit
- License compliance
- Code duplication detection

**Key Features:**
- PR comments with coverage reports
- Quality metrics in job summary
- Detailed artifact reports
- Automated quality gates

### 🐳 Build and Push Workflow (`build-and-push.yml`)

**Triggers:** Push to main, Tags (v*.*.*), Manual

Docker image building and publishing:
- Build backend and frontend images
- Push to GitHub Container Registry
- Multi-tag strategy (version, major.minor, major, latest)
- Image vulnerability scanning
- Build provenance attestation

**Key Features:**
- Docker layer caching
- Parallel image builds
- Automated tagging
- Security scanning with Trivy

### 🚀 Deploy Workflow (`deploy.yml`)

**Triggers:** Manual (workflow_dispatch)

Deployment to different environments:
- Environment validation
- Backend deployment
- Frontend deployment
- Database migrations
- Post-deployment tests
- Automatic rollback on failure

**Environments:**
- Development (1 replica, 500m CPU, 1Gi RAM)
- Staging (2 replicas, 1000m CPU, 2Gi RAM)
- Production (3 replicas, 2000m CPU, 4Gi RAM)

**Key Features:**
- Environment-specific configuration
- Smoke tests
- Health checks
- Rollback capability

### 📦 Release Workflow (`release.yml`)

**Triggers:** Tags (v*.*.*), Manual

Automated release process:
- Version validation
- Full test suite execution
- Release artifact building
- Docker image tagging
- GitHub release creation
- Documentation updates

**Key Features:**
- Changelog generation
- Multi-format archives (tar.gz, zip)
- Semantic versioning
- Automated documentation updates

### 🔧 Maintenance Workflow (`maintenance.yml`)

**Triggers:** Daily at 2 AM UTC, Manual

Scheduled maintenance tasks:
- Dependency update checks
- Security audits
- Artifact cleanup (30 days)
- Cache cleanup (7 days)
- Code metrics generation
- Repository health checks

**Key Features:**
- Automated cleanup
- Metrics tracking
- Security monitoring
- Health reporting

## Workflow Dependencies

```
Push/PR → CI → Build & Push → Deploy
   ↓
   └→ Code Quality
   └→ E2E Tests

Tag → Release → GitHub Release
              → Docker Images

Schedule → Maintenance → Cleanup
                      → Metrics
                      → Security
```

## Usage Examples

### Trigger Manual Deployment

```bash
gh workflow run deploy.yml \
  -f environment=staging \
  -f version=v1.2.3
```

### Create a Release

```bash
git tag -a v1.2.3 -m "Release v1.2.3"
git push origin v1.2.3
```

### Run Maintenance Tasks

```bash
gh workflow run maintenance.yml
```

### View Workflow Status

```bash
# List recent runs
gh run list

# View specific run
gh run view <run-id>

# Download artifacts
gh run download <run-id>
```

## Configuration

### Required Secrets

Add these in GitHub Settings → Secrets and variables → Actions:

**Repository Secrets:**
- `CODECOV_TOKEN` - Codecov upload token

**Environment Secrets:**
- `{environment}_DATABASE_URL` - Database connection string
- `{environment}_REDIS_URL` - Redis connection string

### Environment Setup

Create these environments in GitHub:
1. `development`
2. `staging`
3. `production`

Configure protection rules for production:
- Required reviewers: 2
- Deployment branches: main only
- Wait timer: 5 minutes

## Caching Strategy

### Python Dependencies
- Cache key: `${{ runner.os }}-pip-${{ hashFiles('backend/requirements-dev.txt') }}`
- Location: `~/.cache/pip`

### Node Dependencies
- Cache key: `${{ runner.os }}-node-${{ hashFiles('frontend/package-lock.json') }}`
- Location: `frontend/node_modules`

### Docker Layers
- Cache type: GitHub Actions cache
- Separate caches for backend and frontend

## Monitoring

### Status Badges

```markdown
![CI](https://github.com/username/ai-code-analyzer/workflows/CI/badge.svg)
![E2E Tests](https://github.com/username/ai-code-analyzer/workflows/E2E%20Tests/badge.svg)
![Code Quality](https://github.com/username/ai-code-analyzer/workflows/Code%20Quality/badge.svg)
```

### Notifications

- Email notifications for workflow failures
- PR comments for test results and coverage
- Job summaries with detailed reports

## Best Practices

1. **Keep workflows fast**
   - Use caching
   - Run jobs in parallel
   - Optimize Docker builds

2. **Fail fast**
   - Run quick checks first
   - Use `fail-fast: false` for matrix jobs
   - Set appropriate timeouts

3. **Security**
   - Never commit secrets
   - Use environment secrets
   - Scan dependencies regularly

4. **Maintainability**
   - Document workflow changes
   - Use reusable workflows
   - Keep workflows DRY

5. **Testing**
   - Test workflows locally with `act`
   - Use workflow_dispatch for manual testing
   - Monitor workflow performance

## Troubleshooting

### Common Issues

**Tests failing:**
- Check test logs in workflow run
- Run tests locally to reproduce
- Verify dependencies are up to date

**Build failures:**
- Check Docker build logs
- Verify Dockerfile syntax
- Test build locally

**Deployment failures:**
- Verify environment secrets
- Check deployment logs
- Verify target environment health

### Debug Mode

Enable debug logging:
```bash
# Set repository secret
gh secret set ACTIONS_STEP_DEBUG -b"true"
gh secret set ACTIONS_RUNNER_DEBUG -b"true"
```

## Resources

- [Full CI/CD Guide](../../docs/CI_CD_GUIDE.md)
- [Quick Start Guide](../../docs/CI_CD_QUICKSTART.md)
- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [Docker Documentation](https://docs.docker.com/)

## Contributing

When adding or modifying workflows:
1. Test locally with `act` if possible
2. Use workflow_dispatch for manual testing
3. Document changes in this README
4. Update CI/CD Guide if needed
5. Add appropriate comments in workflow files

## Changelog

- **2024-01-15**: Initial workflow setup
  - CI workflow with comprehensive testing
  - E2E tests with multi-browser support
  - Code quality checks
  - Build and push automation
  - Deployment workflows
  - Release automation
  - Maintenance tasks
