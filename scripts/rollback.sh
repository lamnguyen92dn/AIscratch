#!/bin/bash

# AI Code Analyzer - Rollback Script
# This script handles emergency rollbacks of deployments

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
ROLLBACK_DATABASE="${ROLLBACK_DATABASE:-false}"
ROLLBACK_MODEL="${ROLLBACK_MODEL:-false}"
ROLLBACK_CONFIG="${ROLLBACK_CONFIG:-false}"
TARGET_MODEL_VERSION=""
DRY_RUN="${DRY_RUN:-false}"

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

print_banner() {
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  ⚠️  AI Code Analyzer - Rollback Script"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    echo "  Environment: $ENVIRONMENT"
    echo "  Dry Run: $DRY_RUN"
    echo ""
    echo "  WARNING: This will rollback recent deployments!"
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
}

confirm_rollback() {
    if [ "$DRY_RUN" = "true" ]; then
        return
    fi
    
    echo ""
    log_warn "You are about to rollback the deployment!"
    log_warn "This action may cause service disruption."
    echo ""
    read -p "Are you sure you want to continue? (yes/no): " confirm
    
    if [ "$confirm" != "yes" ]; then
        log_info "Rollback cancelled"
        exit 0
    fi
}

rollback_database() {
    if [ "$ROLLBACK_DATABASE" != "true" ]; then
        return
    fi
    
    log_info "Rolling back database migrations..."
    
    cd "$BACKEND_DIR"
    
    if [ "$DRY_RUN" = "true" ]; then
        log_warn "DRY RUN MODE - Would rollback database by 1 revision"
        alembic history --verbose | head -n 10
        return
    fi
    
    # Show current revision
    log_info "Current database revision:"
    alembic current
    
    # Rollback one revision
    log_info "Rolling back one revision..."
    alembic downgrade -1
    
    # Show new revision
    log_info "New database revision:"
    alembic current
    
    log_info "Database rollback completed"
}

rollback_model() {
    if [ "$ROLLBACK_MODEL" != "true" ]; then
        return
    fi
    
    log_info "Rolling back ML model..."
    
    if [ -z "$TARGET_MODEL_VERSION" ]; then
        # Find previous model version
        cd "$BACKEND_DIR"
        
        TARGET_MODEL_VERSION=$(python3 << EOF
import sys
import os
from sqlalchemy import create_engine, select
from src.storage.database import ModelVersion

try:
    engine = create_engine(os.getenv('DATABASE_URL'))
    with engine.connect() as conn:
        # Get previous model (second most recent)
        result = conn.execute(
            select(ModelVersion.version)
            .order_by(ModelVersion.created_at.desc())
            .limit(2)
        )
        versions = [row[0] for row in result.fetchall()]
        
        if len(versions) >= 2:
            print(versions[1])
        else:
            print('none')
    sys.exit(0)
except Exception as e:
    print('none')
    sys.exit(1)
EOF
)
        
        if [ "$TARGET_MODEL_VERSION" = "none" ]; then
            log_error "No previous model version found"
            return 1
        fi
        
        log_info "Found previous model version: $TARGET_MODEL_VERSION"
    fi
    
    if [ "$DRY_RUN" = "true" ]; then
        log_warn "DRY RUN MODE - Would rollback to model version: $TARGET_MODEL_VERSION"
        return
    fi
    
    # Use deploy-model.sh to rollback
    "$SCRIPT_DIR/deploy-model.sh" rollback --version "$TARGET_MODEL_VERSION"
    
    log_info "Model rollback completed"
}

rollback_config() {
    if [ "$ROLLBACK_CONFIG" != "true" ]; then
        return
    fi
    
    log_info "Rolling back configuration..."
    
    local backup_dir="$PROJECT_ROOT/config/backups"
    
    if [ ! -d "$backup_dir" ]; then
        log_error "Backup directory not found: $backup_dir"
        return 1
    fi
    
    # Find latest backups
    local latest_backend=$(ls -t "$backup_dir"/backend_env_* 2>/dev/null | head -n 1)
    local latest_frontend=$(ls -t "$backup_dir"/frontend_env_* 2>/dev/null | head -n 1)
    
    if [ -z "$latest_backend" ] && [ -z "$latest_frontend" ]; then
        log_error "No configuration backups found"
        return 1
    fi
    
    if [ "$DRY_RUN" = "true" ]; then
        log_warn "DRY RUN MODE - Would restore:"
        [ -n "$latest_backend" ] && echo "  Backend: $latest_backend"
        [ -n "$latest_frontend" ] && echo "  Frontend: $latest_frontend"
        return
    fi
    
    # Restore backend config
    if [ -n "$latest_backend" ]; then
        cp "$latest_backend" "$BACKEND_DIR/.env"
        log_info "Backend configuration restored from: $latest_backend"
    fi
    
    # Restore frontend config
    if [ -n "$latest_frontend" ]; then
        cp "$latest_frontend" "$PROJECT_ROOT/frontend/.env"
        log_info "Frontend configuration restored from: $latest_frontend"
    fi
    
    log_info "Configuration rollback completed"
}

verify_rollback() {
    log_info "Verifying rollback..."
    
    local errors=0
    
    # Verify database
    if [ "$ROLLBACK_DATABASE" = "true" ]; then
        cd "$BACKEND_DIR"
        
        if ! alembic current > /dev/null 2>&1; then
            log_error "Database verification failed"
            errors=$((errors + 1))
        else
            log_info "Database verification passed"
        fi
    fi
    
    # Verify model
    if [ "$ROLLBACK_MODEL" = "true" ]; then
        cd "$BACKEND_DIR"
        
        python3 << EOF
import sys
import os
from sqlalchemy import create_engine, select
from src.storage.database import ModelVersion

try:
    engine = create_engine(os.getenv('DATABASE_URL'))
    with engine.connect() as conn:
        result = conn.execute(
            select(ModelVersion)
            .where(ModelVersion.is_active == True)
            .limit(1)
        )
        model = result.fetchone()
        
        if model:
            print(f'Active model: {model.version}')
            sys.exit(0)
        else:
            print('No active model found')
            sys.exit(1)
except Exception as e:
    print(f'Model verification failed: {e}')
    sys.exit(1)
EOF
        
        if [ $? -ne 0 ]; then
            log_error "Model verification failed"
            errors=$((errors + 1))
        else
            log_info "Model verification passed"
        fi
    fi
    
    # Verify configuration
    if [ "$ROLLBACK_CONFIG" = "true" ]; then
        if [ ! -f "$BACKEND_DIR/.env" ]; then
            log_error "Backend configuration not found"
            errors=$((errors + 1))
        else
            log_info "Configuration verification passed"
        fi
    fi
    
    if [ $errors -eq 0 ]; then
        log_info "Rollback verification passed"
        return 0
    else
        log_error "Rollback verification failed with $errors errors"
        return 1
    fi
}

create_rollback_report() {
    log_info "Creating rollback report..."
    
    local report_file="$PROJECT_ROOT/rollback_report_$(date +%Y%m%d_%H%M%S).txt"
    
    cat > "$report_file" << EOF
AI Code Analyzer - Rollback Report
===================================

Rollback Date: $(date)
Environment: $ENVIRONMENT
Dry Run: $DRY_RUN

Components Rolled Back:
-----------------------
Database: $([ "$ROLLBACK_DATABASE" = "true" ] && echo "Yes" || echo "No")
Model: $([ "$ROLLBACK_MODEL" = "true" ] && echo "Yes (to $TARGET_MODEL_VERSION)" || echo "No")
Configuration: $([ "$ROLLBACK_CONFIG" = "true" ] && echo "Yes" || echo "No")

Verification:
-------------
Status: $(verify_rollback > /dev/null 2>&1 && echo "PASSED" || echo "FAILED")

Rollback Status: SUCCESS
EOF
    
    log_info "Rollback report created: $report_file"
}

show_usage() {
    cat << EOF
Usage: $0 [OPTIONS]

Rollback recent deployments for AI Code Analyzer

OPTIONS:
    -e, --environment ENV       Environment (development, staging, production)
    -d, --dry-run              Show actions without executing
    
    --rollback-database        Rollback database migrations
    --rollback-model           Rollback ML model
    --rollback-config          Rollback configuration
    --rollback-all             Rollback everything
    
    --model-version VERSION    Target model version for rollback
    
    -h, --help                 Show this help message

EXAMPLES:
    # Rollback everything
    $0 --rollback-all

    # Rollback only database
    $0 --rollback-database

    # Rollback to specific model version
    $0 --rollback-model --model-version 1.1.0

    # Dry run rollback
    $0 --rollback-all --dry-run

ENVIRONMENT VARIABLES:
    ENVIRONMENT         Deployment environment (default: production)
    DRY_RUN            Dry run mode (default: false)

EOF
}

# Main execution
main() {
    # Parse command line arguments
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
            --rollback-database)
                ROLLBACK_DATABASE=true
                shift
                ;;
            --rollback-model)
                ROLLBACK_MODEL=true
                shift
                ;;
            --rollback-config)
                ROLLBACK_CONFIG=true
                shift
                ;;
            --rollback-all)
                ROLLBACK_DATABASE=true
                ROLLBACK_MODEL=true
                ROLLBACK_CONFIG=true
                shift
                ;;
            --model-version)
                TARGET_MODEL_VERSION="$2"
                shift 2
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
    
    # Check if any rollback option is specified
    if [ "$ROLLBACK_DATABASE" != "true" ] && [ "$ROLLBACK_MODEL" != "true" ] && [ "$ROLLBACK_CONFIG" != "true" ]; then
        log_error "No rollback option specified"
        show_usage
        exit 1
    fi
    
    # Print banner
    print_banner
    
    # Confirm rollback
    confirm_rollback
    
    # Perform rollback
    rollback_config
    rollback_model
    rollback_database
    
    # Verify rollback
    verify_rollback
    
    # Create report
    if [ "$DRY_RUN" != "true" ]; then
        create_rollback_report
    fi
    
    # Print success message
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    log_info "✅ Rollback completed successfully!"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    echo "Next steps:"
    echo "  1. Verify services are running correctly"
    echo "  2. Check logs for any issues"
    echo "  3. Run smoke tests"
    echo "  4. Investigate the root cause of the issue"
    echo ""
}

# Run main function
main "$@"
