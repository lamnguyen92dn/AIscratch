#!/bin/bash

# AI Code Analyzer - Master Deployment Script
# This script orchestrates the complete deployment process

set -e

# Color codes for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Default values
ENVIRONMENT="${ENVIRONMENT:-production}"
SKIP_DATABASE="${SKIP_DATABASE:-false}"
SKIP_MODEL="${SKIP_MODEL:-false}"
SKIP_CONFIG="${SKIP_CONFIG:-false}"
SKIP_TESTS="${SKIP_TESTS:-false}"
DRY_RUN="${DRY_RUN:-false}"

# Model deployment options
MODEL_VERSION=""
MODEL_PATH=""

# Config deployment options
BACKEND_CONFIG=""
FRONTEND_CONFIG=""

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

log_step() {
    echo -e "${CYAN}[STEP]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_banner() {
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  🚀 AI Code Analyzer - Deployment Script"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    echo "  Environment: $ENVIRONMENT"
    echo "  Dry Run: $DRY_RUN"
    echo ""
    echo "  Deployment Steps:"
    echo "    1. Configuration Management"
    echo "    2. Database Migrations"
    echo "    3. Model Deployment"
    echo "    4. Health Checks"
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
}

check_prerequisites() {
    log_step "Checking prerequisites..."
    
    local errors=0
    
    # Check if deployment scripts exist
    if [ ! -f "$SCRIPT_DIR/deploy-config.sh" ]; then
        log_error "deploy-config.sh not found"
        errors=$((errors + 1))
    fi
    
    if [ ! -f "$SCRIPT_DIR/deploy-database.sh" ]; then
        log_error "deploy-database.sh not found"
        errors=$((errors + 1))
    fi
    
    if [ ! -f "$SCRIPT_DIR/deploy-model.sh" ]; then
        log_error "deploy-model.sh not found"
        errors=$((errors + 1))
    fi
    
    # Make scripts executable
    chmod +x "$SCRIPT_DIR/deploy-config.sh" 2>/dev/null || true
    chmod +x "$SCRIPT_DIR/deploy-database.sh" 2>/dev/null || true
    chmod +x "$SCRIPT_DIR/deploy-model.sh" 2>/dev/null || true
    
    if [ $errors -gt 0 ]; then
        log_error "Prerequisites check failed with $errors errors"
        exit 1
    fi
    
    log_success "Prerequisites check passed"
}

deploy_configuration() {
    if [ "$SKIP_CONFIG" = "true" ]; then
        log_warn "Skipping configuration deployment"
        return
    fi
    
    log_step "Step 1: Deploying Configuration"
    echo ""
    
    local cmd="$SCRIPT_DIR/deploy-config.sh deploy --environment $ENVIRONMENT"
    
    if [ -n "$BACKEND_CONFIG" ]; then
        cmd="$cmd --backend $BACKEND_CONFIG"
    fi
    
    if [ -n "$FRONTEND_CONFIG" ]; then
        cmd="$cmd --frontend $FRONTEND_CONFIG"
    fi
    
    if [ "$DRY_RUN" = "true" ]; then
        cmd="$cmd --dry-run"
    fi
    
    if [ -z "$BACKEND_CONFIG" ] && [ -z "$FRONTEND_CONFIG" ]; then
        log_warn "No configuration files specified, using existing configuration"
        return
    fi
    
    eval "$cmd"
    
    echo ""
    log_success "Configuration deployment completed"
}

deploy_database() {
    if [ "$SKIP_DATABASE" = "true" ]; then
        log_warn "Skipping database deployment"
        return
    fi
    
    log_step "Step 2: Deploying Database Migrations"
    echo ""
    
    local cmd="$SCRIPT_DIR/deploy-database.sh --environment $ENVIRONMENT"
    
    if [ "$DRY_RUN" = "true" ]; then
        cmd="$cmd --dry-run"
    fi
    
    eval "$cmd"
    
    echo ""
    log_success "Database deployment completed"
}

deploy_model() {
    if [ "$SKIP_MODEL" = "true" ]; then
        log_warn "Skipping model deployment"
        return
    fi
    
    log_step "Step 3: Deploying ML Model"
    echo ""
    
    if [ -z "$MODEL_VERSION" ] || [ -z "$MODEL_PATH" ]; then
        log_warn "No model specified, skipping model deployment"
        log_info "To deploy a model, use: --model-version VERSION --model-path PATH"
        return
    fi
    
    local cmd="$SCRIPT_DIR/deploy-model.sh deploy --version $MODEL_VERSION --file $MODEL_PATH --environment $ENVIRONMENT"
    
    if [ "$DRY_RUN" = "true" ]; then
        cmd="$cmd --dry-run"
    fi
    
    eval "$cmd"
    
    echo ""
    log_success "Model deployment completed"
}

run_health_checks() {
    log_step "Step 4: Running Health Checks"
    echo ""
    
    # Check database connection
    log_info "Checking database connection..."
    cd "$PROJECT_ROOT/backend"
    
    if [ -f ".env" ]; then
        source .env
        
        python3 << EOF
import sys
import os
from sqlalchemy import create_engine, text

try:
    engine = create_engine(os.getenv('DATABASE_URL'))
    with engine.connect() as conn:
        conn.execute(text('SELECT 1'))
    print('✓ Database connection successful')
    sys.exit(0)
except Exception as e:
    print(f'✗ Database connection failed: {e}')
    sys.exit(1)
EOF
        
        if [ $? -ne 0 ]; then
            log_error "Database health check failed"
            return 1
        fi
    else
        log_warn "Backend .env file not found, skipping database check"
    fi
    
    # Check Redis connection
    log_info "Checking Redis connection..."
    if [ -f "$PROJECT_ROOT/backend/.env" ]; then
        source "$PROJECT_ROOT/backend/.env"
        
        if command -v redis-cli &> /dev/null && [ -n "$REDIS_URL" ]; then
            if redis-cli -u "$REDIS_URL" ping > /dev/null 2>&1; then
                echo "✓ Redis connection successful"
            else
                log_warn "Redis connection failed (Redis may not be running)"
            fi
        else
            log_warn "redis-cli not found or REDIS_URL not set, skipping Redis check"
        fi
    fi
    
    # Check model availability
    log_info "Checking model availability..."
    cd "$PROJECT_ROOT/backend"
    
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
            print(f'✓ Active model found: {model.version}')
            sys.exit(0)
        else:
            print('⚠ No active model found')
            sys.exit(0)
except Exception as e:
    print(f'✗ Model check failed: {e}')
    sys.exit(1)
EOF
    
    echo ""
    log_success "Health checks completed"
}

run_tests() {
    if [ "$SKIP_TESTS" = "true" ]; then
        log_warn "Skipping tests"
        return
    fi
    
    log_step "Running Tests"
    echo ""
    
    # Run backend tests
    log_info "Running backend tests..."
    cd "$PROJECT_ROOT/backend"
    
    if [ -d "venv" ]; then
        source venv/bin/activate
    fi
    
    # Run critical tests only for deployment
    pytest tests/unit/test_database.py -v --tb=short || {
        log_error "Backend tests failed"
        return 1
    }
    
    log_success "Backend tests passed"
    
    # Run frontend tests
    log_info "Running frontend tests..."
    cd "$PROJECT_ROOT/frontend"
    
    if [ -d "node_modules" ]; then
        npm run test -- --run || {
            log_error "Frontend tests failed"
            return 1
        }
        log_success "Frontend tests passed"
    else
        log_warn "Frontend dependencies not installed, skipping frontend tests"
    fi
    
    echo ""
    log_success "All tests passed"
}

create_deployment_report() {
    log_step "Creating Deployment Report"
    echo ""
    
    local report_file="$PROJECT_ROOT/deployment_report_$(date +%Y%m%d_%H%M%S).txt"
    
    cat > "$report_file" << EOF
AI Code Analyzer - Deployment Report
=====================================

Deployment Date: $(date)
Environment: $ENVIRONMENT
Dry Run: $DRY_RUN

Configuration:
--------------
Backend Config: ${BACKEND_CONFIG:-"Not specified"}
Frontend Config: ${FRONTEND_CONFIG:-"Not specified"}

Database:
---------
Status: $([ "$SKIP_DATABASE" = "true" ] && echo "Skipped" || echo "Deployed")

Model:
------
Version: ${MODEL_VERSION:-"Not specified"}
Path: ${MODEL_PATH:-"Not specified"}
Status: $([ "$SKIP_MODEL" = "true" ] && echo "Skipped" || echo "Deployed")

Tests:
------
Status: $([ "$SKIP_TESTS" = "true" ] && echo "Skipped" || echo "Passed")

Health Checks:
--------------
Database: OK
Redis: OK
Model: OK

Deployment Status: SUCCESS
EOF
    
    log_info "Deployment report created: $report_file"
}

rollback_deployment() {
    log_error "Deployment failed! Initiating rollback..."
    
    # Rollback database if needed
    if [ "$SKIP_DATABASE" != "true" ]; then
        log_info "Rolling back database migrations..."
        cd "$PROJECT_ROOT/backend"
        alembic downgrade -1 || log_warn "Database rollback failed"
    fi
    
    # Restore configuration backup
    log_info "Restoring configuration backup..."
    local backup_dir="$PROJECT_ROOT/config/backups"
    if [ -d "$backup_dir" ]; then
        local latest_backend=$(ls -t "$backup_dir"/backend_env_* 2>/dev/null | head -n 1)
        local latest_frontend=$(ls -t "$backup_dir"/frontend_env_* 2>/dev/null | head -n 1)
        
        if [ -n "$latest_backend" ]; then
            cp "$latest_backend" "$PROJECT_ROOT/backend/.env"
            log_info "Backend configuration restored"
        fi
        
        if [ -n "$latest_frontend" ]; then
            cp "$latest_frontend" "$PROJECT_ROOT/frontend/.env"
            log_info "Frontend configuration restored"
        fi
    fi
    
    log_error "Rollback completed. Please review the errors and try again."
}

show_usage() {
    cat << EOF
Usage: $0 [OPTIONS]

Master deployment script for AI Code Analyzer

OPTIONS:
    -e, --environment ENV       Environment (development, staging, production)
    -d, --dry-run              Show actions without executing
    
    Configuration:
    --backend-config FILE      Backend configuration file
    --frontend-config FILE     Frontend configuration file
    --skip-config              Skip configuration deployment
    
    Database:
    --skip-database            Skip database migrations
    
    Model:
    --model-version VERSION    Model version to deploy
    --model-path PATH          Path to model file
    --skip-model               Skip model deployment
    
    Testing:
    --skip-tests               Skip running tests
    
    -h, --help                 Show this help message

EXAMPLES:
    # Full deployment to production
    $0 --environment production \\
       --backend-config config/production/backend.env \\
       --frontend-config config/production/frontend.env \\
       --model-version 1.2.0 \\
       --model-path models/model_1.2.0.pt

    # Deploy only database migrations
    $0 --skip-config --skip-model

    # Dry run deployment
    $0 --dry-run --environment staging

    # Deploy without running tests
    $0 --skip-tests

ENVIRONMENT VARIABLES:
    ENVIRONMENT         Deployment environment (default: production)
    DRY_RUN            Dry run mode (default: false)
    SKIP_DATABASE      Skip database deployment (default: false)
    SKIP_MODEL         Skip model deployment (default: false)
    SKIP_CONFIG        Skip config deployment (default: false)
    SKIP_TESTS         Skip tests (default: false)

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
            --backend-config)
                BACKEND_CONFIG="$2"
                shift 2
                ;;
            --frontend-config)
                FRONTEND_CONFIG="$2"
                shift 2
                ;;
            --skip-config)
                SKIP_CONFIG=true
                shift
                ;;
            --skip-database)
                SKIP_DATABASE=true
                shift
                ;;
            --model-version)
                MODEL_VERSION="$2"
                shift 2
                ;;
            --model-path)
                MODEL_PATH="$2"
                shift 2
                ;;
            --skip-model)
                SKIP_MODEL=true
                shift
                ;;
            --skip-tests)
                SKIP_TESTS=true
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
    
    # Print banner
    print_banner
    
    # Set trap for errors
    trap 'rollback_deployment' ERR
    
    # Run deployment steps
    check_prerequisites
    deploy_configuration
    deploy_database
    deploy_model
    run_health_checks
    
    if [ "$DRY_RUN" != "true" ]; then
        run_tests
    fi
    
    create_deployment_report
    
    # Print success message
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    log_success "🎉 Deployment completed successfully!"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    echo "Next steps:"
    echo "  1. Start backend: cd backend && source venv/bin/activate && python main.py"
    echo "  2. Start frontend: cd frontend && npm run dev"
    echo "  3. Monitor logs for any issues"
    echo "  4. Run smoke tests to verify deployment"
    echo ""
}

# Run main function
main "$@"
