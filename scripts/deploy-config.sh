#!/bin/bash

# AI Code Analyzer - Configuration Management Script
# This script handles configuration deployment and validation

set -e

# Color codes for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
BACKEND_DIR="$PROJECT_ROOT/backend"
FRONTEND_DIR="$PROJECT_ROOT/frontend"
CONFIG_DIR="${CONFIG_DIR:-$PROJECT_ROOT/config}"

# Default values
ENVIRONMENT="${ENVIRONMENT:-production}"
DRY_RUN="${DRY_RUN:-false}"
VALIDATE_ONLY="${VALIDATE_ONLY:-false}"
BACKUP_CONFIG="${BACKUP_CONFIG:-true}"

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

log_debug() {
    echo -e "${BLUE}[DEBUG]${NC} $1"
}

check_prerequisites() {
    log_info "Checking prerequisites..."
    
    # Check if directories exist
    if [ ! -d "$BACKEND_DIR" ]; then
        log_error "Backend directory not found: $BACKEND_DIR"
        exit 1
    fi
    
    if [ ! -d "$FRONTEND_DIR" ]; then
        log_error "Frontend directory not found: $FRONTEND_DIR"
        exit 1
    fi
    
    # Create config directory if it doesn't exist
    mkdir -p "$CONFIG_DIR"
    
    log_info "Prerequisites check passed"
}

validate_backend_config() {
    log_info "Validating backend configuration..."
    
    local config_file="$1"
    local errors=0
    
    # Required environment variables
    local required_vars=(
        "DATABASE_URL"
        "REDIS_URL"
        "SECRET_KEY"
    )
    
    # Load config file
    if [ -f "$config_file" ]; then
        source "$config_file"
    else
        log_error "Config file not found: $config_file"
        return 1
    fi
    
    # Check required variables
    for var in "${required_vars[@]}"; do
        if [ -z "${!var}" ]; then
            log_error "Missing required variable: $var"
            errors=$((errors + 1))
        else
            log_debug "$var is set"
        fi
    done
    
    # Validate DATABASE_URL format
    if [ -n "$DATABASE_URL" ]; then
        if [[ ! "$DATABASE_URL" =~ ^postgresql:// ]]; then
            log_error "DATABASE_URL must start with postgresql://"
            errors=$((errors + 1))
        fi
    fi
    
    # Validate REDIS_URL format
    if [ -n "$REDIS_URL" ]; then
        if [[ ! "$REDIS_URL" =~ ^redis:// ]]; then
            log_error "REDIS_URL must start with redis://"
            errors=$((errors + 1))
        fi
    fi
    
    # Validate numeric values
    if [ -n "$MAX_UPLOAD_SIZE_MB" ]; then
        if ! [[ "$MAX_UPLOAD_SIZE_MB" =~ ^[0-9]+$ ]]; then
            log_error "MAX_UPLOAD_SIZE_MB must be a number"
            errors=$((errors + 1))
        fi
    fi
    
    if [ $errors -eq 0 ]; then
        log_info "Backend configuration validation passed"
        return 0
    else
        log_error "Backend configuration validation failed with $errors errors"
        return 1
    fi
}

validate_frontend_config() {
    log_info "Validating frontend configuration..."
    
    local config_file="$1"
    local errors=0
    
    # Required environment variables
    local required_vars=(
        "VITE_API_BASE_URL"
    )
    
    # Load config file
    if [ -f "$config_file" ]; then
        source "$config_file"
    else
        log_error "Config file not found: $config_file"
        return 1
    fi
    
    # Check required variables
    for var in "${required_vars[@]}"; do
        if [ -z "${!var}" ]; then
            log_error "Missing required variable: $var"
            errors=$((errors + 1))
        else
            log_debug "$var is set"
        fi
    done
    
    # Validate API URL format
    if [ -n "$VITE_API_BASE_URL" ]; then
        if [[ ! "$VITE_API_BASE_URL" =~ ^https?:// ]]; then
            log_error "VITE_API_BASE_URL must start with http:// or https://"
            errors=$((errors + 1))
        fi
    fi
    
    if [ $errors -eq 0 ]; then
        log_info "Frontend configuration validation passed"
        return 0
    else
        log_error "Frontend configuration validation failed with $errors errors"
        return 1
    fi
}

backup_current_config() {
    if [ "$BACKUP_CONFIG" != "true" ]; then
        return
    fi
    
    log_info "Backing up current configuration..."
    
    local backup_dir="$CONFIG_DIR/backups"
    mkdir -p "$backup_dir"
    
    local timestamp=$(date +%Y%m%d_%H%M%S)
    
    # Backup backend config
    if [ -f "$BACKEND_DIR/.env" ]; then
        cp "$BACKEND_DIR/.env" "$backup_dir/backend_env_${timestamp}"
        log_info "Backed up backend config"
    fi
    
    # Backup frontend config
    if [ -f "$FRONTEND_DIR/.env" ]; then
        cp "$FRONTEND_DIR/.env" "$backup_dir/frontend_env_${timestamp}"
        log_info "Backed up frontend config"
    fi
    
    log_info "Configuration backup completed"
}

deploy_backend_config() {
    local config_file="$1"
    
    log_info "Deploying backend configuration..."
    
    if [ "$DRY_RUN" = "true" ]; then
        log_warn "DRY RUN MODE - No changes will be made"
        log_debug "Would copy: $config_file -> $BACKEND_DIR/.env"
        return
    fi
    
    # Copy config file
    cp "$config_file" "$BACKEND_DIR/.env"
    
    # Set proper permissions
    chmod 600 "$BACKEND_DIR/.env"
    
    log_info "Backend configuration deployed"
}

deploy_frontend_config() {
    local config_file="$1"
    
    log_info "Deploying frontend configuration..."
    
    if [ "$DRY_RUN" = "true" ]; then
        log_warn "DRY RUN MODE - No changes will be made"
        log_debug "Would copy: $config_file -> $FRONTEND_DIR/.env"
        return
    fi
    
    # Copy config file
    cp "$config_file" "$FRONTEND_DIR/.env"
    
    # Set proper permissions
    chmod 600 "$FRONTEND_DIR/.env"
    
    log_info "Frontend configuration deployed"
}

generate_secret_key() {
    python3 -c "import secrets; print(secrets.token_urlsafe(32))"
}

create_config_template() {
    local environment="$1"
    local output_dir="$2"
    
    log_info "Creating configuration template for $environment..."
    
    mkdir -p "$output_dir"
    
    # Backend config template
    cat > "$output_dir/backend.env" << 'EOF'
# AI Code Analyzer - Backend Configuration
# Environment: ${ENVIRONMENT}

# Database Configuration
DATABASE_URL=postgresql://analyzer:analyzer_password@localhost:5432/ai_code_analyzer
DB_HOST=localhost
DB_PORT=5432
DB_NAME=ai_code_analyzer
DB_USER=analyzer
DB_PASSWORD=analyzer_password

# Redis Configuration
REDIS_URL=redis://localhost:6379/0
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0

# Security
SECRET_KEY=CHANGE_THIS_TO_A_RANDOM_SECRET_KEY
ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ORIGINS=http://localhost:3000,http://localhost:5173

# Application Settings
ENVIRONMENT=${ENVIRONMENT}
DEBUG=false
LOG_LEVEL=INFO

# Upload Settings
MAX_UPLOAD_SIZE_MB=1024
ALLOWED_FILE_EXTENSIONS=.zip,.tar,.tar.gz

# Analysis Settings
DEFAULT_CONFIDENCE_THRESHOLD=0.5
MAX_ANALYSIS_TIME_SECONDS=300
ENABLE_GPU=true
MAX_VRAM_GB=8

# Model Settings
MODEL_PATH=models/model_latest.pt
CHECKPOINT_DIR=checkpoints

# Privacy Settings
AUTO_DELETE_PROJECTS=true
DATA_RETENTION_DAYS=7
ENABLE_AUDIT_LOGGING=true
ENCRYPT_DATA_AT_REST=true

# Performance Settings
ENABLE_CACHING=true
CACHE_TTL_SECONDS=3600
MAX_CONCURRENT_ANALYSES=5

# Training Settings
TRAINING_DATA_DIR=data/training
DATASET_MIN_SAMPLES=1000
ENABLE_SYNTHETIC_DATA=true

EOF
    
    # Frontend config template
    cat > "$output_dir/frontend.env" << 'EOF'
# AI Code Analyzer - Frontend Configuration
# Environment: ${ENVIRONMENT}

# API Configuration
VITE_API_BASE_URL=http://localhost:8000
VITE_WS_BASE_URL=ws://localhost:8000

# Application Settings
VITE_APP_NAME=AI Code Analyzer
VITE_APP_VERSION=1.0.0
VITE_ENVIRONMENT=${ENVIRONMENT}

# Feature Flags
VITE_ENABLE_ANALYTICS=false
VITE_ENABLE_ERROR_REPORTING=false

# UI Settings
VITE_DEFAULT_THEME=light
VITE_ITEMS_PER_PAGE=20

EOF
    
    # Replace environment placeholder
    sed -i.bak "s/\${ENVIRONMENT}/$environment/g" "$output_dir/backend.env"
    sed -i.bak "s/\${ENVIRONMENT}/$environment/g" "$output_dir/frontend.env"
    rm "$output_dir/backend.env.bak" "$output_dir/frontend.env.bak" 2>/dev/null || true
    
    # Generate secret key for production
    if [ "$environment" = "production" ]; then
        local secret_key=$(generate_secret_key)
        sed -i.bak "s/CHANGE_THIS_TO_A_RANDOM_SECRET_KEY/$secret_key/g" "$output_dir/backend.env"
        rm "$output_dir/backend.env.bak" 2>/dev/null || true
    fi
    
    log_info "Configuration templates created in: $output_dir"
    log_warn "Please review and update the configuration files before deployment"
}

verify_deployment() {
    log_info "Verifying configuration deployment..."
    
    local errors=0
    
    # Check backend config
    if [ ! -f "$BACKEND_DIR/.env" ]; then
        log_error "Backend .env file not found"
        errors=$((errors + 1))
    else
        log_info "Backend .env file exists"
    fi
    
    # Check frontend config
    if [ ! -f "$FRONTEND_DIR/.env" ]; then
        log_error "Frontend .env file not found"
        errors=$((errors + 1))
    else
        log_info "Frontend .env file exists"
    fi
    
    # Test database connection
    if [ -f "$BACKEND_DIR/.env" ]; then
        cd "$BACKEND_DIR"
        source .env
        
        python3 << EOF
import sys
import os
from sqlalchemy import create_engine, text

try:
    engine = create_engine(os.getenv('DATABASE_URL'))
    with engine.connect() as conn:
        conn.execute(text('SELECT 1'))
    print('Database connection successful')
    sys.exit(0)
except Exception as e:
    print(f'Database connection failed: {e}')
    sys.exit(1)
EOF
        
        if [ $? -ne 0 ]; then
            log_error "Database connection test failed"
            errors=$((errors + 1))
        else
            log_info "Database connection test passed"
        fi
    fi
    
    # Test Redis connection
    if [ -f "$BACKEND_DIR/.env" ]; then
        source "$BACKEND_DIR/.env"
        
        if command -v redis-cli &> /dev/null; then
            redis-cli -u "$REDIS_URL" ping > /dev/null 2>&1
            if [ $? -eq 0 ]; then
                log_info "Redis connection test passed"
            else
                log_warn "Redis connection test failed (Redis may not be running)"
            fi
        fi
    fi
    
    if [ $errors -eq 0 ]; then
        log_info "Configuration verification passed"
        return 0
    else
        log_error "Configuration verification failed with $errors errors"
        return 1
    fi
}

show_config_diff() {
    local current_file="$1"
    local new_file="$2"
    
    if [ ! -f "$current_file" ]; then
        log_warn "Current config file not found: $current_file"
        return
    fi
    
    if [ ! -f "$new_file" ]; then
        log_error "New config file not found: $new_file"
        return
    fi
    
    log_info "Configuration differences:"
    echo ""
    
    # Show diff (hiding sensitive values)
    diff -u \
        <(grep -v "PASSWORD\|SECRET\|KEY" "$current_file" | sort) \
        <(grep -v "PASSWORD\|SECRET\|KEY" "$new_file" | sort) \
        || true
    
    echo ""
}

show_usage() {
    cat << EOF
Usage: $0 [COMMAND] [OPTIONS]

Manage configuration for AI Code Analyzer

COMMANDS:
    deploy              Deploy configuration files
    validate            Validate configuration files
    template            Generate configuration templates
    diff                Show configuration differences
    backup              Backup current configuration

OPTIONS:
    -e, --environment   Environment (development, staging, production)
    -b, --backend FILE  Backend configuration file
    -f, --frontend FILE Frontend configuration file
    -o, --output DIR    Output directory for templates
    -d, --dry-run       Show actions without executing
    --no-backup         Skip backup of current config
    -h, --help          Show this help message

EXAMPLES:
    # Generate configuration templates
    $0 template --environment production --output config/production

    # Validate configuration
    $0 validate --backend config/production/backend.env

    # Deploy configuration
    $0 deploy --backend config/production/backend.env --frontend config/production/frontend.env

    # Show configuration differences
    $0 diff --backend config/production/backend.env

    # Backup current configuration
    $0 backup

ENVIRONMENT VARIABLES:
    ENVIRONMENT         Deployment environment (default: production)
    CONFIG_DIR          Configuration directory (default: config)

EOF
}

# Main execution
main() {
    # Parse command
    COMMAND="${1:-}"
    shift || true
    
    if [ -z "$COMMAND" ]; then
        show_usage
        exit 1
    fi
    
    # Parse options
    BACKEND_CONFIG=""
    FRONTEND_CONFIG=""
    OUTPUT_DIR=""
    
    while [[ $# -gt 0 ]]; do
        case $1 in
            -e|--environment)
                ENVIRONMENT="$2"
                shift 2
                ;;
            -b|--backend)
                BACKEND_CONFIG="$2"
                shift 2
                ;;
            -f|--frontend)
                FRONTEND_CONFIG="$2"
                shift 2
                ;;
            -o|--output)
                OUTPUT_DIR="$2"
                shift 2
                ;;
            -d|--dry-run)
                DRY_RUN=true
                shift
                ;;
            --no-backup)
                BACKUP_CONFIG=false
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
    echo "  AI Code Analyzer - Configuration Management"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    
    check_prerequisites
    
    case "$COMMAND" in
        deploy)
            if [ -z "$BACKEND_CONFIG" ] && [ -z "$FRONTEND_CONFIG" ]; then
                log_error "At least one configuration file is required"
                show_usage
                exit 1
            fi
            
            backup_current_config
            
            if [ -n "$BACKEND_CONFIG" ]; then
                validate_backend_config "$BACKEND_CONFIG"
                deploy_backend_config "$BACKEND_CONFIG"
            fi
            
            if [ -n "$FRONTEND_CONFIG" ]; then
                validate_frontend_config "$FRONTEND_CONFIG"
                deploy_frontend_config "$FRONTEND_CONFIG"
            fi
            
            verify_deployment
            
            echo ""
            log_info "Configuration deployment completed successfully!"
            ;;
            
        validate)
            local errors=0
            
            if [ -n "$BACKEND_CONFIG" ]; then
                validate_backend_config "$BACKEND_CONFIG" || errors=$((errors + 1))
            fi
            
            if [ -n "$FRONTEND_CONFIG" ]; then
                validate_frontend_config "$FRONTEND_CONFIG" || errors=$((errors + 1))
            fi
            
            if [ -z "$BACKEND_CONFIG" ] && [ -z "$FRONTEND_CONFIG" ]; then
                log_error "At least one configuration file is required"
                show_usage
                exit 1
            fi
            
            if [ $errors -eq 0 ]; then
                log_info "All configuration validation passed!"
            else
                log_error "Configuration validation failed"
                exit 1
            fi
            ;;
            
        template)
            if [ -z "$OUTPUT_DIR" ]; then
                OUTPUT_DIR="$CONFIG_DIR/$ENVIRONMENT"
            fi
            
            create_config_template "$ENVIRONMENT" "$OUTPUT_DIR"
            ;;
            
        diff)
            if [ -n "$BACKEND_CONFIG" ]; then
                show_config_diff "$BACKEND_DIR/.env" "$BACKEND_CONFIG"
            fi
            
            if [ -n "$FRONTEND_CONFIG" ]; then
                show_config_diff "$FRONTEND_DIR/.env" "$FRONTEND_CONFIG"
            fi
            ;;
            
        backup)
            backup_current_config
            log_info "Configuration backup completed!"
            ;;
            
        *)
            log_error "Unknown command: $COMMAND"
            show_usage
            exit 1
            ;;
    esac
    
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
}

# Run main function
main "$@"
