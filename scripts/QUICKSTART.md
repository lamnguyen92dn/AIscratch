# Deployment Quick Start Guide

Quick reference for common deployment tasks.

## Prerequisites

```bash
# Ensure you have the required tools
python3 --version  # 3.10+
node --version     # 18+
psql --version     # PostgreSQL client
redis-cli --version # Redis client (optional)
```

## First Time Setup

### 1. Generate Configuration Templates

```bash
# For production
./scripts/deploy-config.sh template \
  --environment production \
  --output config/production

# For staging
./scripts/deploy-config.sh template \
  --environment staging \
  --output config/staging
```

### 2. Edit Configuration Files

```bash
# Edit backend configuration
vim config/production/backend.env

# Required changes:
# - Update DATABASE_URL with your database credentials
# - Update REDIS_URL with your Redis URL
# - Change SECRET_KEY to a random value
# - Update ALLOWED_HOSTS and CORS_ORIGINS

# Edit frontend configuration
vim config/production/frontend.env

# Required changes:
# - Update VITE_API_BASE_URL with your backend URL
# - Update VITE_WS_BASE_URL with your WebSocket URL
```

### 3. Initialize Database

```bash
# Create database and user
psql -U postgres << EOF
CREATE DATABASE ai_code_analyzer;
CREATE USER analyzer WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE ai_code_analyzer TO analyzer;
EOF

# Run initial migration
./scripts/deploy-database.sh --environment production
```

## Common Tasks

### Deploy Everything

```bash
# Full deployment with all components
./scripts/deploy.sh \
  --environment production \
  --backend-config config/production/backend.env \
  --frontend-config config/production/frontend.env \
  --model-version 1.0.0 \
  --model-path models/model_1.0.0.pt
```

### Deploy Only Configuration

```bash
./scripts/deploy-config.sh deploy \
  --backend config/production/backend.env \
  --frontend config/production/frontend.env
```

### Deploy Only Database

```bash
./scripts/deploy-database.sh --environment production
```

### Deploy Only Model

```bash
./scripts/deploy-model.sh deploy \
  --version 1.0.0 \
  --file models/model_1.0.0.pt \
  --environment production
```

### Check Status

```bash
# Check database migration status
./scripts/deploy-database.sh --status

# List deployed models
./scripts/deploy-model.sh list

# Show configuration differences
./scripts/deploy-config.sh diff \
  --backend config/production/backend.env
```

### Dry Run (Preview Changes)

```bash
# Preview full deployment
./scripts/deploy.sh --dry-run \
  --environment production \
  --backend-config config/production/backend.env \
  --frontend-config config/production/frontend.env

# Preview database migration
./scripts/deploy-database.sh --dry-run

# Preview model deployment
./scripts/deploy-model.sh deploy \
  --version 1.0.0 \
  --file models/model_1.0.0.pt \
  --dry-run
```

## Emergency Procedures

### Rollback Everything

```bash
./scripts/rollback.sh --rollback-all
```

### Rollback Database Only

```bash
./scripts/rollback.sh --rollback-database
```

### Rollback Model Only

```bash
# Rollback to previous version (automatic)
./scripts/rollback.sh --rollback-model

# Rollback to specific version
./scripts/rollback.sh --rollback-model --model-version 1.0.0
```

### Rollback Configuration Only

```bash
./scripts/rollback.sh --rollback-config
```

## Validation

### Validate Configuration

```bash
./scripts/deploy-config.sh validate \
  --backend config/production/backend.env \
  --frontend config/production/frontend.env
```

### Validate Model

```bash
./scripts/deploy-model.sh validate --file models/model_1.0.0.pt
```

### Test Database Connection

```bash
# Using psql
psql $DATABASE_URL -c "SELECT 1"

# Using Python
cd backend
python3 -c "from src.storage.database import db_manager; db_manager.initialize(); print('OK')"
```

### Test Redis Connection

```bash
redis-cli -u $REDIS_URL ping
```

## Backup and Restore

### Manual Backup

```bash
# Backup database
pg_dump -U analyzer -d ai_code_analyzer -F c -f backup.dump

# Backup configuration
./scripts/deploy-config.sh backup

# Backup model (automatic during deployment)
```

### Restore from Backup

```bash
# Restore database
pg_restore -U analyzer -d ai_code_analyzer -c backup.dump

# Restore configuration (use rollback script)
./scripts/rollback.sh --rollback-config

# Restore model (use rollback script)
./scripts/rollback.sh --rollback-model --model-version 1.0.0
```

## Monitoring

### Check Deployment Status

```bash
# View deployment report
cat deployment_report_*.txt

# View rollback report
cat rollback_report_*.txt
```

### Check Application Logs

```bash
# Backend logs
tail -f backend/logs/app.log

# Database logs (macOS)
tail -f /usr/local/var/log/postgresql.log

# Database logs (Linux)
tail -f /var/log/postgresql/postgresql.log
```

### Health Checks

```bash
# API health check
curl http://localhost:8000/health

# Database health check
psql $DATABASE_URL -c "SELECT 1"

# Redis health check
redis-cli -u $REDIS_URL ping
```

## Troubleshooting

### Script Permission Denied

```bash
chmod +x scripts/*.sh
```

### Database Connection Failed

```bash
# Check PostgreSQL is running
pg_isready -h localhost -p 5432

# Check credentials in .env file
cat backend/.env | grep DATABASE_URL

# Test connection
psql $DATABASE_URL -c "SELECT 1"
```

### Migration Failed

```bash
# Check current revision
cd backend
alembic current

# View migration history
alembic history

# Manually stamp revision if needed
alembic stamp head
```

### Model Validation Failed

```bash
# Check model file exists
ls -lh models/model_*.pt

# Validate model structure
python3 -c "import torch; checkpoint = torch.load('models/model_1.0.0.pt', map_location='cpu'); print(checkpoint.keys())"
```

## Environment-Specific Commands

### Development

```bash
# Deploy to development
./scripts/deploy.sh \
  --environment development \
  --backend-config config/development/backend.env \
  --frontend-config config/development/frontend.env \
  --skip-tests
```

### Staging

```bash
# Deploy to staging
./scripts/deploy.sh \
  --environment staging \
  --backend-config config/staging/backend.env \
  --frontend-config config/staging/frontend.env
```

### Production

```bash
# Deploy to production (with all checks)
./scripts/deploy.sh \
  --environment production \
  --backend-config config/production/backend.env \
  --frontend-config config/production/frontend.env \
  --model-version 1.0.0 \
  --model-path models/model_1.0.0.pt
```

## Tips

1. **Always use dry-run first**
   ```bash
   ./scripts/deploy.sh --dry-run [options]
   ```

2. **Backup before major changes**
   ```bash
   ./scripts/deploy-config.sh backup
   ./scripts/deploy-database.sh --backup
   ```

3. **Test in staging first**
   ```bash
   ./scripts/deploy.sh --environment staging [options]
   ```

4. **Monitor logs during deployment**
   ```bash
   tail -f backend/logs/app.log
   ```

5. **Keep deployment reports**
   ```bash
   ls -lt deployment_report_*.txt | head -5
   ```

## Quick Reference

| Task | Command |
|------|---------|
| Full deployment | `./scripts/deploy.sh --environment production --backend-config config/production/backend.env --frontend-config config/production/frontend.env` |
| Deploy config | `./scripts/deploy-config.sh deploy --backend config/production/backend.env` |
| Deploy database | `./scripts/deploy-database.sh --environment production` |
| Deploy model | `./scripts/deploy-model.sh deploy --version 1.0.0 --file models/model_1.0.0.pt` |
| Rollback all | `./scripts/rollback.sh --rollback-all` |
| Check status | `./scripts/deploy-database.sh --status` |
| List models | `./scripts/deploy-model.sh list` |
| Dry run | `./scripts/deploy.sh --dry-run [options]` |
| Validate config | `./scripts/deploy-config.sh validate --backend config/production/backend.env` |
| Generate templates | `./scripts/deploy-config.sh template --environment production --output config/production` |

## Getting Help

```bash
# Show help for any script
./scripts/deploy.sh --help
./scripts/deploy-config.sh --help
./scripts/deploy-database.sh --help
./scripts/deploy-model.sh --help
./scripts/rollback.sh --help
```

## Next Steps

After successful deployment:

1. Start the backend server:
   ```bash
   cd backend
   source venv/bin/activate
   python main.py
   ```

2. Start the frontend server:
   ```bash
   cd frontend
   npm run dev
   ```

3. Access the application:
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

4. Run smoke tests to verify everything works

5. Monitor logs for any issues
