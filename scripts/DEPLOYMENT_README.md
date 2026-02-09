# Deployment Scripts Documentation

This directory contains deployment scripts for the AI Code Analyzer application. These scripts handle database migrations, model deployment, configuration management, and rollback procedures.

## Overview

The deployment process consists of three main components:

1. **Configuration Management** - Deploy and validate environment configurations
2. **Database Migrations** - Apply database schema changes using Alembic
3. **Model Deployment** - Deploy and manage ML model versions

## Scripts

### 1. deploy.sh - Master Deployment Script

The main orchestration script that coordinates the entire deployment process.

**Usage:**
```bash
./scripts/deploy.sh [OPTIONS]
```

**Options:**
- `-e, --environment ENV` - Target environment (development, staging, production)
- `-d, --dry-run` - Preview changes without executing
- `--backend-config FILE` - Backend configuration file
- `--frontend-config FILE` - Frontend configuration file
- `--model-version VERSION` - Model version to deploy
- `--model-path PATH` - Path to model file
- `--skip-config` - Skip configuration deployment
- `--skip-database` - Skip database migrations
- `--skip-model` - Skip model deployment
- `--skip-tests` - Skip running tests

**Examples:**
```bash
# Full production deployment
./scripts/deploy.sh \
  --environment production \
  --backend-config config/production/backend.env \
  --frontend-config config/production/frontend.env \
  --model-version 1.2.0 \
  --model-path models/model_1.2.0.pt

# Deploy only database migrations
./scripts/deploy.sh --skip-config --skip-model

# Dry run to preview changes
./scripts/deploy.sh --dry-run --environment staging
```

### 2. deploy-config.sh - Configuration Management

Manages environment configuration files for backend and frontend.

**Commands:**
- `deploy` - Deploy configuration files
- `validate` - Validate configuration files
- `template` - Generate configuration templates
- `diff` - Show configuration differences
- `backup` - Backup current configuration

**Usage:**
```bash
# Generate configuration templates
./scripts/deploy-config.sh template \
  --environment production \
  --output config/production

# Validate configuration
./scripts/deploy-config.sh validate \
  --backend config/production/backend.env \
  --frontend config/production/frontend.env

# Deploy configuration
./scripts/deploy-config.sh deploy \
  --backend config/production/backend.env \
  --frontend config/production/frontend.env

# Show differences
./scripts/deploy-config.sh diff \
  --backend config/production/backend.env

# Backup current configuration
./scripts/deploy-config.sh backup
```

**Configuration Variables:**

Backend (.env):
- `DATABASE_URL` - PostgreSQL connection string
- `REDIS_URL` - Redis connection string
- `SECRET_KEY` - Application secret key
- `MAX_UPLOAD_SIZE_MB` - Maximum upload size
- `DEFAULT_CONFIDENCE_THRESHOLD` - Default confidence threshold
- `ENABLE_GPU` - Enable GPU acceleration
- `AUTO_DELETE_PROJECTS` - Auto-delete projects after analysis

Frontend (.env):
- `VITE_API_BASE_URL` - Backend API URL
- `VITE_WS_BASE_URL` - WebSocket URL
- `VITE_APP_NAME` - Application name
- `VITE_ENVIRONMENT` - Environment name

### 3. deploy-database.sh - Database Migrations

Handles database schema migrations using Alembic.

**Usage:**
```bash
./scripts/deploy-database.sh [OPTIONS]
```

**Options:**
- `-e, --environment ENV` - Target environment
- `-d, --dry-run` - Show SQL without executing
- `-b, --backup` - Create backup before migration (default: true)
- `--no-backup` - Skip backup
- `-s, --status` - Show migration status only

**Examples:**
```bash
# Deploy migrations with backup
./scripts/deploy-database.sh --environment production

# Show migration status
./scripts/deploy-database.sh --status

# Dry run to see SQL
./scripts/deploy-database.sh --dry-run

# Deploy without backup
./scripts/deploy-database.sh --no-backup
```

**Features:**
- Automatic database backup before migrations
- Migration status checking
- Schema verification
- Index creation and validation
- Connection testing

### 4. deploy-model.sh - Model Deployment

Manages ML model deployment and versioning.

**Commands:**
- `deploy` - Deploy a new model version
- `rollback` - Rollback to a previous model version
- `list` - List all deployed models
- `validate` - Validate a model file without deploying

**Usage:**
```bash
# Deploy new model
./scripts/deploy-model.sh deploy \
  --version 1.2.0 \
  --file /path/to/model.pt \
  --environment production

# Rollback to previous version
./scripts/deploy-model.sh rollback --version 1.1.0

# List all models
./scripts/deploy-model.sh list

# Validate model without deploying
./scripts/deploy-model.sh validate --file model.pt

# Dry run deployment
./scripts/deploy-model.sh deploy \
  --version 1.2.0 \
  --file model.pt \
  --dry-run
```

**Features:**
- Model file validation
- Automatic backup of current model
- Database registration
- Version management
- Performance metrics tracking

### 5. rollback.sh - Emergency Rollback

Handles emergency rollbacks of deployments.

**Usage:**
```bash
./scripts/rollback.sh [OPTIONS]
```

**Options:**
- `-e, --environment ENV` - Target environment
- `-d, --dry-run` - Preview rollback actions
- `--rollback-database` - Rollback database migrations
- `--rollback-model` - Rollback ML model
- `--rollback-config` - Rollback configuration
- `--rollback-all` - Rollback everything
- `--model-version VERSION` - Target model version

**Examples:**
```bash
# Rollback everything
./scripts/rollback.sh --rollback-all

# Rollback only database
./scripts/rollback.sh --rollback-database

# Rollback to specific model version
./scripts/rollback.sh --rollback-model --model-version 1.1.0

# Dry run rollback
./scripts/rollback.sh --rollback-all --dry-run
```

## Deployment Workflow

### Standard Deployment

1. **Prepare Configuration**
   ```bash
   # Generate configuration templates
   ./scripts/deploy-config.sh template \
     --environment production \
     --output config/production
   
   # Edit configuration files
   vim config/production/backend.env
   vim config/production/frontend.env
   
   # Validate configuration
   ./scripts/deploy-config.sh validate \
     --backend config/production/backend.env \
     --frontend config/production/frontend.env
   ```

2. **Test Deployment (Dry Run)**
   ```bash
   ./scripts/deploy.sh \
     --dry-run \
     --environment production \
     --backend-config config/production/backend.env \
     --frontend-config config/production/frontend.env \
     --model-version 1.2.0 \
     --model-path models/model_1.2.0.pt
   ```

3. **Execute Deployment**
   ```bash
   ./scripts/deploy.sh \
     --environment production \
     --backend-config config/production/backend.env \
     --frontend-config config/production/frontend.env \
     --model-version 1.2.0 \
     --model-path models/model_1.2.0.pt
   ```

4. **Verify Deployment**
   ```bash
   # Check deployment report
   cat deployment_report_*.txt
   
   # Verify services
   curl http://localhost:8000/health
   
   # Check logs
   tail -f backend/logs/app.log
   ```

### Emergency Rollback

If deployment fails or issues are detected:

```bash
# Rollback everything
./scripts/rollback.sh --rollback-all

# Or rollback specific components
./scripts/rollback.sh --rollback-database
./scripts/rollback.sh --rollback-model --model-version 1.1.0
./scripts/rollback.sh --rollback-config
```

## Environment Variables

### Required Variables

**Backend:**
- `DATABASE_URL` - PostgreSQL connection string
- `REDIS_URL` - Redis connection string
- `SECRET_KEY` - Application secret key

**Frontend:**
- `VITE_API_BASE_URL` - Backend API URL

### Optional Variables

**Backend:**
- `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` - Database connection details
- `REDIS_HOST`, `REDIS_PORT`, `REDIS_DB` - Redis connection details
- `MAX_UPLOAD_SIZE_MB` - Maximum upload size (default: 1024)
- `DEFAULT_CONFIDENCE_THRESHOLD` - Default confidence threshold (default: 0.5)
- `ENABLE_GPU` - Enable GPU acceleration (default: true)
- `MAX_VRAM_GB` - Maximum VRAM usage (default: 8)
- `AUTO_DELETE_PROJECTS` - Auto-delete projects (default: true)
- `DATA_RETENTION_DAYS` - Data retention period (default: 7)

**Frontend:**
- `VITE_WS_BASE_URL` - WebSocket URL
- `VITE_APP_NAME` - Application name
- `VITE_ENVIRONMENT` - Environment name

## Directory Structure

```
scripts/
├── deploy.sh                 # Master deployment script
├── deploy-config.sh          # Configuration management
├── deploy-database.sh        # Database migrations
├── deploy-model.sh           # Model deployment
├── rollback.sh              # Emergency rollback
├── DEPLOYMENT_README.md     # This file
└── ...

config/
├── development/
│   ├── backend.env
│   └── frontend.env
├── staging/
│   ├── backend.env
│   └── frontend.env
├── production/
│   ├── backend.env
│   └── frontend.env
└── backups/                 # Automatic backups

backups/
└── db_backup_*.dump         # Database backups

models/
├── model_1.0.0.pt
├── model_1.1.0.pt
├── model_1.2.0.pt
└── backups/                 # Model backups
```

## Best Practices

### Before Deployment

1. **Test in Staging**
   - Always test deployments in staging environment first
   - Run full test suite
   - Verify all features work correctly

2. **Backup Everything**
   - Database backup is automatic (can be disabled with `--no-backup`)
   - Configuration backup is automatic
   - Model backup is automatic
   - Keep backups for at least 30 days

3. **Use Dry Run**
   - Always run with `--dry-run` first
   - Review all changes before executing
   - Verify SQL statements for database migrations

4. **Validate Configuration**
   - Use `deploy-config.sh validate` before deployment
   - Check all required variables are set
   - Verify connection strings are correct

### During Deployment

1. **Monitor Progress**
   - Watch deployment logs
   - Check for errors or warnings
   - Verify each step completes successfully

2. **Run Health Checks**
   - Database connection test
   - Redis connection test
   - Model availability check
   - API endpoint tests

3. **Verify Deployment**
   - Check deployment report
   - Run smoke tests
   - Monitor application logs

### After Deployment

1. **Monitor Services**
   - Watch application logs
   - Monitor error rates
   - Check performance metrics

2. **Run Tests**
   - Execute smoke tests
   - Run integration tests
   - Verify critical user flows

3. **Document Changes**
   - Update deployment log
   - Document any issues encountered
   - Note any manual steps required

### Rollback Procedures

1. **When to Rollback**
   - Critical bugs in production
   - Performance degradation
   - Data integrity issues
   - Security vulnerabilities

2. **Rollback Steps**
   - Use `rollback.sh` script
   - Verify rollback with `--dry-run` first
   - Monitor services after rollback
   - Investigate root cause

3. **Post-Rollback**
   - Document the issue
   - Fix the problem
   - Test thoroughly
   - Redeploy when ready

## Troubleshooting

### Database Migration Fails

```bash
# Check current migration status
cd backend
alembic current

# View migration history
alembic history

# Manually fix database state if needed
# Then stamp the revision
alembic stamp head
```

### Model Deployment Fails

```bash
# Validate model file
./scripts/deploy-model.sh validate --file model.pt

# Check model file size and format
ls -lh model.pt
file model.pt

# Verify database connection
python3 -c "from src.storage.database import db_manager; db_manager.initialize()"
```

### Configuration Issues

```bash
# Validate configuration
./scripts/deploy-config.sh validate --backend backend.env

# Check for missing variables
grep -E "^[A-Z_]+=" backend.env

# Test database connection
psql $DATABASE_URL -c "SELECT 1"

# Test Redis connection
redis-cli -u $REDIS_URL ping
```

### Permission Issues

```bash
# Make scripts executable
chmod +x scripts/*.sh

# Fix file permissions
chmod 600 backend/.env
chmod 600 frontend/.env
```

## Security Considerations

1. **Protect Secrets**
   - Never commit `.env` files to version control
   - Use environment variables for sensitive data
   - Rotate secrets regularly
   - Use strong passwords and keys

2. **Access Control**
   - Limit who can run deployment scripts
   - Use separate credentials for each environment
   - Enable audit logging
   - Monitor deployment activities

3. **Backup Security**
   - Encrypt database backups
   - Store backups securely
   - Test backup restoration regularly
   - Implement backup retention policy

4. **Network Security**
   - Use SSL/TLS for database connections
   - Enable firewall rules
   - Restrict access to deployment servers
   - Use VPN for remote deployments

## Support

For issues or questions:
1. Check this documentation
2. Review deployment logs
3. Check application logs
4. Consult the main README.md
5. Contact the development team

## Version History

- **v1.0.0** - Initial deployment scripts
  - Configuration management
  - Database migrations
  - Model deployment
  - Rollback procedures
