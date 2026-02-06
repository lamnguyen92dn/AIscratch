# Database Setup Guide

This guide explains how to set up and manage the PostgreSQL database for the AI Code Analyzer.

## Prerequisites

- PostgreSQL 14+ installed and running
- Python 3.10+ with required dependencies installed

## Database Schema

The application uses the following tables:

### 1. Projects Table
Stores project metadata for uploaded code projects.

**Columns:**
- `id` (UUID): Primary key
- `name`: Project name
- `description`: Optional project description
- `size_mb`: Project size in megabytes
- `files_count`: Number of files in the project
- `languages`: JSON array of programming languages
- `status`: Project status (uploaded, analyzing, completed, failed)
- `created_at`, `updated_at`: Timestamps
- `deleted_at`: Soft delete timestamp
- `auto_delete`: Whether to auto-delete after analysis
- `extra_metadata`: Additional JSON metadata

### 2. Analysis Results Table
Stores analysis results for each project analysis run.

**Columns:**
- `id` (UUID): Primary key
- `project_id` (FK): Reference to projects table
- `model_version_id` (FK): Reference to model_versions table
- `status`: Analysis status (queued, running, completed, failed, cancelled)
- `started_at`, `completed_at`: Timestamps
- `duration_seconds`: Analysis duration
- `confidence_threshold`: Minimum confidence threshold used
- `total_files_analyzed`, `total_lines_analyzed`, `total_errors_found`: Summary counts
- `critical_count`, `high_count`, `medium_count`, `low_count`: Error counts by severity
- `false_positive_estimate`, `accuracy_estimate`: Performance metrics
- `errors`: JSON array of detected errors
- `quality_metrics`: JSON object with quality metrics
- `file_analysis`: JSON object with per-file analysis
- `error_message`, `error_traceback`: Error information if analysis failed

### 3. Model Versions Table
Tracks ML model versions and their performance metrics.

**Columns:**
- `id` (UUID): Primary key
- `version`: Unique version string (e.g., "1.0.0")
- `name`, `description`: Model metadata
- `architecture`: Model architecture description
- `parameters_count`, `model_size_mb`: Model size information
- `training_dataset_size`, `training_duration_hours`: Training information
- `training_config`: JSON training configuration
- `accuracy`, `precision`, `recall`, `f1_score`, `false_positive_rate`: Overall metrics
- `syntax_error_accuracy`, `semantic_error_accuracy`, etc.: Per-error-type metrics
- `is_active`, `is_production`: Status flags
- `model_path`, `checkpoint_path`: File paths
- `created_at`, `created_by`: Creation metadata

### 4. Feedback Table
Stores user feedback for continuous learning.

**Columns:**
- `id` (UUID): Primary key
- `analysis_id` (FK): Reference to analysis_results table
- `error_id`: ID of the specific error
- `error_type`: Type of error
- `rating`: User rating (1-5 scale)
- `is_true_positive`, `is_false_positive`: Feedback flags
- `comment`, `suggested_fix`: Optional text feedback
- `user_id`, `user_email`: User information
- `created_at`: Timestamp

### 5. Audit Logs Table
Tracks all data access operations for security and compliance.

**Columns:**
- `id` (UUID): Primary key
- `operation`: Operation name (e.g., "project_upload")
- `resource_type`, `resource_id`: Resource information
- `user_id`, `user_email`, `ip_address`: User information
- `method`, `endpoint`: HTTP request information
- `request_data`, `response_data`: JSON request/response data
- `status_code`: HTTP status code
- `duration_ms`: Request duration
- `timestamp`: Operation timestamp
- `extra_metadata`: Additional JSON metadata

## Environment Configuration

Create a `.env` file in the `backend` directory with the following variables:

```bash
# Database Configuration
DB_HOST=localhost
DB_PORT=5432
DB_NAME=ai_code_analyzer
DB_USER=analyzer
DB_PASSWORD=analyzer_password
DATABASE_URL=postgresql://analyzer:analyzer_password@localhost:5432/ai_code_analyzer
```

## Setup Instructions

### 1. Create Database

First, create the PostgreSQL database and user:

```bash
# Connect to PostgreSQL as superuser
psql -U postgres

# Create database and user
CREATE DATABASE ai_code_analyzer;
CREATE USER analyzer WITH PASSWORD 'analyzer_password';
GRANT ALL PRIVILEGES ON DATABASE ai_code_analyzer TO analyzer;

# Exit psql
\q
```

### 2. Initialize Database Schema

You have two options for initializing the database:

#### Option A: Using Alembic Migrations (Recommended)

```bash
cd backend

# Run migrations
alembic upgrade head
```

#### Option B: Using Python Script

```bash
cd backend

# Initialize database
python src/storage/init_db.py init
```

### 3. Verify Database Setup

Check that the database is properly configured:

```bash
cd backend

# Check database connection and tables
python src/storage/init_db.py check
```

## Database Management Commands

### Check Database Status

```bash
python src/storage/init_db.py check
```

### Drop All Tables (WARNING: Destructive)

```bash
python src/storage/init_db.py drop
```

### Create New Migration

When you modify the database models, create a new migration:

```bash
# Auto-generate migration from model changes
alembic revision --autogenerate -m "Description of changes"

# Review the generated migration file in alembic/versions/
# Then apply the migration
alembic upgrade head
```

### Rollback Migration

```bash
# Rollback one migration
alembic downgrade -1

# Rollback to specific revision
alembic downgrade <revision_id>

# Rollback all migrations
alembic downgrade base
```

### View Migration History

```bash
# Show current revision
alembic current

# Show migration history
alembic history

# Show pending migrations
alembic heads
```

## Database Connection in Application

The application uses SQLAlchemy with async support (asyncpg driver).

### Getting a Database Session

```python
from src.storage.database import get_db

# In FastAPI endpoint
@router.get("/projects")
async def list_projects(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Project))
    projects = result.scalars().all()
    return projects
```

### Direct Database Access

```python
from src.storage.database import db_manager

# Initialize database manager
db_manager.initialize()

# Use async context manager
async with db_manager.get_session() as session:
    # Your database operations
    result = await session.execute(select(Project))
    projects = result.scalars().all()
```

## Indexes

The following indexes are created for performance:

**Projects:**
- `idx_project_status` on `status`
- `idx_project_created_at` on `created_at`
- `idx_project_deleted_at` on `deleted_at`

**Analysis Results:**
- `idx_analysis_project_id` on `project_id`
- `idx_analysis_status` on `status`
- `idx_analysis_created_at` on `created_at`
- `idx_analysis_model_version` on `model_version_id`

**Model Versions:**
- `idx_model_version` on `version`
- `idx_model_is_active` on `is_active`
- `idx_model_is_production` on `is_production`
- `idx_model_created_at` on `created_at`

**Feedback:**
- `idx_feedback_analysis_id` on `analysis_id`
- `idx_feedback_error_type` on `error_type`
- `idx_feedback_rating` on `rating`
- `idx_feedback_created_at` on `created_at`

**Audit Logs:**
- `idx_audit_operation` on `operation`
- `idx_audit_resource_type` on `resource_type`
- `idx_audit_resource_id` on `resource_id`
- `idx_audit_user_id` on `user_id`
- `idx_audit_timestamp` on `timestamp`

## Backup and Restore

### Backup Database

```bash
# Backup entire database
pg_dump -U analyzer -d ai_code_analyzer -F c -f backup.dump

# Backup specific tables
pg_dump -U analyzer -d ai_code_analyzer -t projects -t analysis_results -F c -f backup.dump
```

### Restore Database

```bash
# Restore from backup
pg_restore -U analyzer -d ai_code_analyzer -c backup.dump
```

## Troubleshooting

### Connection Issues

If you can't connect to the database:

1. Check PostgreSQL is running:
   ```bash
   pg_isready -h localhost -p 5432
   ```

2. Verify credentials in `.env` file

3. Check PostgreSQL logs:
   ```bash
   tail -f /usr/local/var/log/postgresql.log  # macOS
   tail -f /var/log/postgresql/postgresql.log  # Linux
   ```

### Migration Issues

If migrations fail:

1. Check current database state:
   ```bash
   alembic current
   ```

2. View migration history:
   ```bash
   alembic history
   ```

3. Manually fix database state if needed, then stamp the revision:
   ```bash
   alembic stamp head
   ```

### Performance Issues

If queries are slow:

1. Check if indexes are being used:
   ```sql
   EXPLAIN ANALYZE SELECT * FROM projects WHERE status = 'completed';
   ```

2. Add additional indexes if needed

3. Monitor database performance:
   ```sql
   SELECT * FROM pg_stat_activity;
   ```

## Testing

Run database tests:

```bash
cd backend

# Run all database tests
pytest tests/unit/test_database.py -v

# Run specific test
pytest tests/unit/test_database.py::TestProjectModel::test_create_project -v
```

## Security Considerations

1. **Never commit credentials**: Keep `.env` file out of version control
2. **Use strong passwords**: Change default passwords in production
3. **Enable SSL**: Use SSL connections in production
4. **Regular backups**: Schedule automated backups
5. **Audit logs**: Monitor audit_logs table for suspicious activity
6. **Soft deletes**: Use `deleted_at` for soft deletes to maintain audit trail

## Production Deployment

For production deployment:

1. Use environment variables for all configuration
2. Enable SSL/TLS for database connections
3. Set up connection pooling
4. Configure automated backups
5. Set up monitoring and alerting
6. Use read replicas for scaling reads
7. Implement proper access controls and roles

## Additional Resources

- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [Alembic Documentation](https://alembic.sqlalchemy.org/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [FastAPI Database Guide](https://fastapi.tiangolo.com/tutorial/sql-databases/)
