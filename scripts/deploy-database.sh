#!/bin/bash

# AI Code Analyzer - Database Deployment Script
# This script handles database migrations and setup for deployment

set -e

# Color codes for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
BACKEND_DIR="$PROJECT_ROOT/backend"

# Default values
ENVIRONMENT="${ENVIRONMENT:-production}"
DRY_RUN="${DRY_RUN:-false}"
BACKUP_BEFORE_MIGRATE="${BACKUP_BEFORE_MIGRATE:-true}"

# Functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_prerequisites() {
    log_info "Checking prerequisites..."
    
    # Check if backend directory exists
    if [ ! -d "$BACKEND_DIR" ]; then
        log_error "Backend directory not found: $BACKEND_DIR"
        exit 1
    fi
    
    # Check if alembic is installed
    if ! command -v alembic &> /dev/null; then
        log_error "Alembic is not installed. Install with: pip install alembic"
        exit 1
    fi
    
    # Check if psql is available (for backup)
    if [ "$BACKUP_BEFORE_MIGRATE" = "true" ] && ! command -v pg_dump &> /dev/null; then
        log_warn "pg_dump not found. Skipping backup."
        BACKUP_BEFORE_MIGRATE="false"
    fi
    
    log_info "Prerequisites check passed"
}

load_environment() {
    log_info "Loading environment configuration..."
    
    # Load .env file if it exists
    if [ -f "$BACKEND_DIR/.env" ]; then
        export $(grep -v '^#' "$BACKEND_DIR/.env" | xargs)
        log_info "Loaded environment from .env file"
    else
        log_warn ".env file not found. Using environment variables."
    fi
    
    # Validate required environment variables
    if [ -z "$DATABASE_URL" ]; then
        log_error "DATABASE_URL is not set"
        exit 1
    fi
    
    log_info "Environment: $ENVIRONMENT"
    log_info "Database URL: ${DATABASE_URL%%@*}@***"
}

backup_database() {
    if [ "$BACKUP_BEFORE_MIGRATE" != "true" ]; then
        return
    fi
    
    log_info "Creating database backup..."
    
    # Extract database connection details from DATABASE_URL
    # Format: postgresql://user:password@host:port/dbname
    DB_USER=$(echo "$DATABASE_URL" | sed -n 's/.*:\/\/\([^:]*\):.*/\1/p')
    DB_HOST=$(echo "$DATABASE_URL" | sed -n 's/.*@\([^:]*\):.*/\1/p')
    DB_PORT=$(echo "$DATABASE_URL" | sed -n 's/.*:\([0-9]*\)\/.*/\1/p')
    DB_NAME=$(echo "$DATABASE_URL" | sed -n 's/.*\/\([^?]*\).*/\1/p')
    
    # Create backup directory
    BACKUP_DIR="$PROJECT_ROOT/backups"
    mkdir -p "$BACKUP_DIR"
    
    # Generate backup filename with timestamp
    TIMESTAMP=$(date +%Y%m%d_%H%M%S)
    BACKUP_FILE="$BACKUP_DIR/db_backup_${ENVIRONMENT}_${TIMESTAMP}.dump"
    
    # Create backup
    PGPASSWORD="$DB_PASSWORD" pg_dump \
        -h "$DB_HOST" \
        -p "$DB_PORT" \
        -U "$DB_USER" \
        -d "$DB_NAME" \
        -F c \
        -f "$BACKUP_FILE"
    
    if [ $? -eq 0 ]; then
        log_info "Backup created: $BACKUP_FILE"
    else
        log_error "Backup failed"
        exit 1
    fi
}

check_database_connection() {
    log_info "Checking database connection..."
    
    cd "$BACKEND_DIR"
    
    # Try to connect to database using Python
    python3 << EOF
import sys
import os
from sqlalchemy import create_engine, text

try:
    engine = create_engine(os.getenv('DATABASE_URL'))
    with engine.connect() as conn:
        result = conn.execute(text('SELECT 1'))
        print('Database connection successful')
    sys.exit(0)
except Exception as e:
    print(f'Database connection failed: {e}')
    sys.exit(1)
EOF
    
    if [ $? -ne 0 ]; then
        log_error "Cannot connect to database"
        exit 1
    fi
    
    log_info "Database connection successful"
}

show_migration_status() {
    log_info "Checking migration status..."
    
    cd "$BACKEND_DIR"
    
    # Show current revision
    log_info "Current database revision:"
    alembic current
    
    # Show pending migrations
    log_info "Pending migrations:"
    alembic heads
}

run_migrations() {
    log_info "Running database migrations..."
    
    cd "$BACKEND_DIR"
    
    if [ "$DRY_RUN" = "true" ]; then
        log_warn "DRY RUN MODE - No changes will be made"
        alembic upgrade head --sql
        return
    fi
    
    # Run migrations
    alembic upgrade head
    
    if [ $? -eq 0 ]; then
        log_info "Migrations completed successfully"
    else
        log_error "Migration failed"
        exit 1
    fi
}

verify_schema() {
    log_info "Verifying database schema..."
    
    cd "$BACKEND_DIR"
    
    # Check if all expected tables exist
    python3 << EOF
import sys
import os
from sqlalchemy import create_engine, inspect

try:
    engine = create_engine(os.getenv('DATABASE_URL'))
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    
    expected_tables = [
        'projects',
        'analysis_results',
        'model_versions',
        'feedback',
        'audit_logs',
        'training_jobs',
        'alembic_version'
    ]
    
    missing_tables = [t for t in expected_tables if t not in tables]
    
    if missing_tables:
        print(f'Missing tables: {", ".join(missing_tables)}')
        sys.exit(1)
    
    print(f'All expected tables exist: {", ".join(tables)}')
    sys.exit(0)
except Exception as e:
    print(f'Schema verification failed: {e}')
    sys.exit(1)
EOF
    
    if [ $? -eq 0 ]; then
        log_info "Schema verification passed"
    else
        log_error "Schema verification failed"
        exit 1
    fi
}

create_indexes() {
    log_info "Creating/updating indexes..."
    
    cd "$BACKEND_DIR"
    
    # Indexes are created by migrations, but we can verify them here
    python3 << EOF
import os
from sqlalchemy import create_engine, inspect

engine = create_engine(os.getenv('DATABASE_URL'))
inspector = inspect(engine)

for table_name in inspector.get_table_names():
    indexes = inspector.get_indexes(table_name)
    if indexes:
        print(f'{table_name}: {len(indexes)} indexes')
EOF
    
    log_info "Index verification complete"
}

show_usage() {
    cat << EOF
Usage: $0 [OPTIONS]

Deploy database migrations for AI Code Analyzer

OPTIONS:
    -e, --environment ENV    Environment (development, staging, production)
    -d, --dry-run           Show SQL without executing
    -b, --backup            Create backup before migration (default: true)
    --no-backup             Skip backup before migration
    -s, --status            Show migration status only
    -h, --help              Show this help message

EXAMPLES:
    # Deploy to production with backup
    $0 --environment production

    # Dry run to see SQL
    $0 --dry-run

    # Check migration status
    $0 --status

    # Deploy without backup
    $0 --no-backup

ENVIRONMENT VARIABLES:
    DATABASE_URL            Database connection URL (required)
    ENVIRONMENT             Deployment environment (default: production)
    DRY_RUN                 Dry run mode (default: false)
    BACKUP_BEFORE_MIGRATE   Create backup before migration (default: true)

EOF
}

# Main execution
main() {
    # Parse command line arguments
    STATUS_ONLY=false
    
    while [[ $# -gt 0 ]]; do
        case $1 in
            -e|--environment)
                ENVIRONMENT="$2"
                shift 2
                ;;
            -d|--dry-run)
                DRY_RUN=true
                shift
                ;;
            -b|--backup)
                BACKUP_BEFORE_MIGRATE=true
                shift
                ;;
            --no-backup)
                BACKUP_BEFORE_MIGRATE=false
                shift
                ;;
            -s|--status)
                STATUS_ONLY=true
                shift
                ;;
            -h|--help)
                show_usage
                exit 0
                ;;
            *)
                log_error "Unknown option: $1"
                show_usage
                exit 1
                ;;
        esac
    done
    
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  AI Code Analyzer - Database Deployment"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    
    # Run deployment steps
    check_prerequisites
    load_environment
    check_database_connection
    
    if [ "$STATUS_ONLY" = "true" ]; then
        show_migration_status
        exit 0
    fi
    
    show_migration_status
    
    if [ "$BACKUP_BEFORE_MIGRATE" = "true" ]; then
        backup_database
    fi
    
    run_migrations
    verify_schema
    create_indexes
    
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    log_info "Database deployment completed successfully!"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
}

# Run main function
main "$@"
