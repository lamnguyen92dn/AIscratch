#!/bin/bash

# AI Code Analyzer - Model Deployment Script
# This script handles ML model deployment and version management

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
MODELS_DIR="${MODELS_DIR:-$BACKEND_DIR/models}"
CHECKPOINTS_DIR="${CHECKPOINTS_DIR:-$BACKEND_DIR/checkpoints}"

# Default values
ENVIRONMENT="${ENVIRONMENT:-production}"
MODEL_VERSION=""
MODEL_PATH=""
DRY_RUN="${DRY_RUN:-false}"
VALIDATE_MODEL="${VALIDATE_MODEL:-true}"
BACKUP_CURRENT="${BACKUP_CURRENT:-true}"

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
    
    # Check if backend directory exists
    if [ ! -d "$BACKEND_DIR" ]; then
        log_error "Backend directory not found: $BACKEND_DIR"
        exit 1
    fi
    
    # Check if Python is available
    if ! command -v python3 &> /dev/null; then
        log_error "Python 3 is not installed"
        exit 1
    fi
    
    # Create models directory if it doesn't exist
    mkdir -p "$MODELS_DIR"
    mkdir -p "$CHECKPOINTS_DIR"
    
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
    
    log_info "Environment: $ENVIRONMENT"
}

validate_model_file() {
    local model_file="$1"
    
    log_info "Validating model file: $model_file"
    
    # Check if file exists
    if [ ! -f "$model_file" ]; then
        log_error "Model file not found: $model_file"
        return 1
    fi
    
    # Check file size (should be reasonable, e.g., < 2GB)
    local file_size=$(stat -f%z "$model_file" 2>/dev/null || stat -c%s "$model_file" 2>/dev/null)
    local max_size=$((2 * 1024 * 1024 * 1024))  # 2GB
    
    if [ "$file_size" -gt "$max_size" ]; then
        log_error "Model file is too large: $(($file_size / 1024 / 1024))MB (max: 2048MB)"
        return 1
    fi
    
    log_info "Model file size: $(($file_size / 1024 / 1024))MB"
    
    # Validate model structure using Python
    if [ "$VALIDATE_MODEL" = "true" ]; then
        cd "$BACKEND_DIR"
        
        python3 << EOF
import sys
import torch

try:
    # Load model checkpoint
    checkpoint = torch.load('$model_file', map_location='cpu')
    
    # Check required keys
    required_keys = ['model_state_dict', 'model_config']
    missing_keys = [k for k in required_keys if k not in checkpoint]
    
    if missing_keys:
        print(f'Missing required keys: {", ".join(missing_keys)}')
        sys.exit(1)
    
    # Check model config
    config = checkpoint['model_config']
    if 'architecture' not in config:
        print('Model config missing architecture field')
        sys.exit(1)
    
    print(f'Model architecture: {config["architecture"]}')
    print(f'Model parameters: {sum(p.numel() for p in checkpoint["model_state_dict"].values())}')
    
    sys.exit(0)
except Exception as e:
    print(f'Model validation failed: {e}')
    sys.exit(1)
EOF
        
        if [ $? -ne 0 ]; then
            log_error "Model validation failed"
            return 1
        fi
    fi
    
    log_info "Model validation passed"
    return 0
}

get_current_model_version() {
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
            select(ModelVersion.version)
            .where(ModelVersion.is_active == True)
            .order_by(ModelVersion.created_at.desc())
            .limit(1)
        )
        row = result.fetchone()
        if row:
            print(row[0])
        else:
            print('none')
    sys.exit(0)
except Exception as e:
    print(f'none')
    sys.exit(1)
EOF
}

backup_current_model() {
    if [ "$BACKUP_CURRENT" != "true" ]; then
        return
    fi
    
    log_info "Backing up current model..."
    
    local current_version=$(get_current_model_version)
    
    if [ "$current_version" = "none" ]; then
        log_warn "No current model to backup"
        return
    fi
    
    log_info "Current model version: $current_version"
    
    # Create backup directory
    local backup_dir="$MODELS_DIR/backups"
    mkdir -p "$backup_dir"
    
    # Find current model file
    local current_model=$(find "$MODELS_DIR" -name "model_${current_version}*.pt" -type f | head -n 1)
    
    if [ -z "$current_model" ]; then
        log_warn "Current model file not found"
        return
    fi
    
    # Create backup with timestamp
    local timestamp=$(date +%Y%m%d_%H%M%S)
    local backup_file="$backup_dir/model_${current_version}_backup_${timestamp}.pt"
    
    cp "$current_model" "$backup_file"
    
    log_info "Backup created: $backup_file"
}

deploy_model() {
    local model_file="$1"
    local version="$2"
    
    log_info "Deploying model version: $version"
    
    if [ "$DRY_RUN" = "true" ]; then
        log_warn "DRY RUN MODE - No changes will be made"
        log_debug "Would copy: $model_file -> $MODELS_DIR/model_${version}.pt"
        return
    fi
    
    # Copy model to models directory
    local target_file="$MODELS_DIR/model_${version}.pt"
    cp "$model_file" "$target_file"
    
    log_info "Model copied to: $target_file"
    
    # Register model in database
    cd "$BACKEND_DIR"
    
    python3 << EOF
import sys
import os
import uuid
from datetime import datetime
import torch
from sqlalchemy import create_engine, select, update
from src.storage.database import ModelVersion

try:
    # Load model to extract metadata
    checkpoint = torch.load('$target_file', map_location='cpu')
    config = checkpoint.get('model_config', {})
    metrics = checkpoint.get('metrics', {})
    
    # Create database connection
    engine = create_engine(os.getenv('DATABASE_URL'))
    
    with engine.begin() as conn:
        # Deactivate current active model
        conn.execute(
            update(ModelVersion)
            .where(ModelVersion.is_active == True)
            .values(is_active=False)
        )
        
        # Check if version already exists
        result = conn.execute(
            select(ModelVersion).where(ModelVersion.version == '$version')
        )
        existing = result.fetchone()
        
        if existing:
            # Update existing model
            conn.execute(
                update(ModelVersion)
                .where(ModelVersion.version == '$version')
                .values(
                    is_active=True,
                    is_production=('$ENVIRONMENT' == 'production'),
                    model_path='$target_file',
                    updated_at=datetime.utcnow()
                )
            )
            print(f'Updated existing model version: $version')
        else:
            # Insert new model version
            from src.storage.database import ModelVersion as ModelVersionTable
            
            # Calculate model size
            import os
            model_size_mb = os.path.getsize('$target_file') / (1024 * 1024)
            
            # Count parameters
            params_count = sum(p.numel() for p in checkpoint['model_state_dict'].values())
            
            new_model = {
                'id': str(uuid.uuid4()),
                'version': '$version',
                'name': config.get('name', f'Model {version}'),
                'description': config.get('description', 'Deployed model'),
                'architecture': config.get('architecture', 'GNN+Transformer'),
                'parameters_count': params_count,
                'model_size_mb': model_size_mb,
                'accuracy': metrics.get('accuracy'),
                'precision': metrics.get('precision'),
                'recall': metrics.get('recall'),
                'f1_score': metrics.get('f1_score'),
                'false_positive_rate': metrics.get('false_positive_rate'),
                'vram_usage_gb': metrics.get('vram_usage_gb'),
                'inference_time_ms': metrics.get('inference_time_ms'),
                'is_active': True,
                'is_production': ('$ENVIRONMENT' == 'production'),
                'model_path': '$target_file',
                'created_at': datetime.utcnow()
            }
            
            conn.execute(ModelVersionTable.__table__.insert().values(**new_model))
            print(f'Registered new model version: $version')
    
    sys.exit(0)
except Exception as e:
    print(f'Model registration failed: {e}')
    import traceback
    traceback.print_exc()
    sys.exit(1)
EOF
    
    if [ $? -eq 0 ]; then
        log_info "Model registered in database"
    else
        log_error "Model registration failed"
        exit 1
    fi
}

verify_deployment() {
    log_info "Verifying model deployment..."
    
    cd "$BACKEND_DIR"
    
    python3 << EOF
import sys
import os
import torch
from sqlalchemy import create_engine, select
from src.storage.database import ModelVersion

try:
    # Check database registration
    engine = create_engine(os.getenv('DATABASE_URL'))
    with engine.connect() as conn:
        result = conn.execute(
            select(ModelVersion)
            .where(ModelVersion.version == '$MODEL_VERSION')
            .where(ModelVersion.is_active == True)
        )
        model = result.fetchone()
        
        if not model:
            print('Model not found in database or not active')
            sys.exit(1)
        
        print(f'Model version: {model.version}')
        print(f'Model path: {model.model_path}')
        print(f'Is active: {model.is_active}')
        print(f'Is production: {model.is_production}')
        
        # Verify model file exists and is loadable
        if not os.path.exists(model.model_path):
            print(f'Model file not found: {model.model_path}')
            sys.exit(1)
        
        # Try loading model
        checkpoint = torch.load(model.model_path, map_location='cpu')
        print(f'Model loaded successfully')
        print(f'Architecture: {checkpoint.get("model_config", {}).get("architecture", "unknown")}')
    
    sys.exit(0)
except Exception as e:
    print(f'Verification failed: {e}')
    sys.exit(1)
EOF
    
    if [ $? -eq 0 ]; then
        log_info "Deployment verification passed"
    else
        log_error "Deployment verification failed"
        exit 1
    fi
}

rollback_model() {
    local target_version="$1"
    
    log_info "Rolling back to model version: $target_version"
    
    cd "$BACKEND_DIR"
    
    python3 << EOF
import sys
import os
from sqlalchemy import create_engine, select, update
from src.storage.database import ModelVersion

try:
    engine = create_engine(os.getenv('DATABASE_URL'))
    
    with engine.begin() as conn:
        # Check if target version exists
        result = conn.execute(
            select(ModelVersion).where(ModelVersion.version == '$target_version')
        )
        target_model = result.fetchone()
        
        if not target_model:
            print(f'Model version not found: $target_version')
            sys.exit(1)
        
        # Deactivate current model
        conn.execute(
            update(ModelVersion)
            .where(ModelVersion.is_active == True)
            .values(is_active=False)
        )
        
        # Activate target model
        conn.execute(
            update(ModelVersion)
            .where(ModelVersion.version == '$target_version')
            .values(is_active=True)
        )
        
        print(f'Rolled back to model version: $target_version')
    
    sys.exit(0)
except Exception as e:
    print(f'Rollback failed: {e}')
    sys.exit(1)
EOF
    
    if [ $? -eq 0 ]; then
        log_info "Rollback completed successfully"
    else
        log_error "Rollback failed"
        exit 1
    fi
}

list_models() {
    log_info "Listing deployed models..."
    
    cd "$BACKEND_DIR"
    
    python3 << EOF
import os
from sqlalchemy import create_engine, select
from src.storage.database import ModelVersion

try:
    engine = create_engine(os.getenv('DATABASE_URL'))
    with engine.connect() as conn:
        result = conn.execute(
            select(ModelVersion)
            .order_by(ModelVersion.created_at.desc())
        )
        models = result.fetchall()
        
        if not models:
            print('No models found')
            return
        
        print(f'\n{"Version":<15} {"Active":<8} {"Prod":<6} {"Accuracy":<10} {"FPR":<10} {"Created":<20}')
        print('-' * 80)
        
        for model in models:
            active = '✓' if model.is_active else ' '
            prod = '✓' if model.is_production else ' '
            accuracy = f'{model.accuracy:.2%}' if model.accuracy else 'N/A'
            fpr = f'{model.false_positive_rate:.2%}' if model.false_positive_rate else 'N/A'
            created = model.created_at.strftime('%Y-%m-%d %H:%M:%S')
            
            print(f'{model.version:<15} {active:<8} {prod:<6} {accuracy:<10} {fpr:<10} {created:<20}')
EOF
}

show_usage() {
    cat << EOF
Usage: $0 [COMMAND] [OPTIONS]

Deploy and manage ML models for AI Code Analyzer

COMMANDS:
    deploy              Deploy a new model version
    rollback            Rollback to a previous model version
    list                List all deployed models
    validate            Validate a model file without deploying

OPTIONS:
    -v, --version VER   Model version (required for deploy)
    -f, --file PATH     Path to model file (required for deploy)
    -e, --environment   Environment (development, staging, production)
    -d, --dry-run       Show actions without executing
    --no-validate       Skip model validation
    --no-backup         Skip backup of current model
    -h, --help          Show this help message

EXAMPLES:
    # Deploy new model
    $0 deploy --version 1.2.0 --file /path/to/model.pt

    # Deploy to production
    $0 deploy --version 1.2.0 --file model.pt --environment production

    # Rollback to previous version
    $0 rollback --version 1.1.0

    # List all models
    $0 list

    # Validate model without deploying
    $0 validate --file model.pt

    # Dry run deployment
    $0 deploy --version 1.2.0 --file model.pt --dry-run

ENVIRONMENT VARIABLES:
    DATABASE_URL        Database connection URL (required)
    ENVIRONMENT         Deployment environment (default: production)
    MODELS_DIR          Models directory (default: backend/models)
    CHECKPOINTS_DIR     Checkpoints directory (default: backend/checkpoints)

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
    while [[ $# -gt 0 ]]; do
        case $1 in
            -v|--version)
                MODEL_VERSION="$2"
                shift 2
                ;;
            -f|--file)
                MODEL_PATH="$2"
                shift 2
                ;;
            -e|--environment)
                ENVIRONMENT="$2"
                shift 2
                ;;
            -d|--dry-run)
                DRY_RUN=true
                shift
                ;;
            --no-validate)
                VALIDATE_MODEL=false
                shift
                ;;
            --no-backup)
                BACKUP_CURRENT=false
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
    echo "  AI Code Analyzer - Model Deployment"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    
    check_prerequisites
    load_environment
    
    case "$COMMAND" in
        deploy)
            if [ -z "$MODEL_VERSION" ] || [ -z "$MODEL_PATH" ]; then
                log_error "Version and file path are required for deployment"
                show_usage
                exit 1
            fi
            
            validate_model_file "$MODEL_PATH"
            backup_current_model
            deploy_model "$MODEL_PATH" "$MODEL_VERSION"
            verify_deployment
            
            echo ""
            log_info "Model deployment completed successfully!"
            log_info "Model version $MODEL_VERSION is now active"
            ;;
            
        rollback)
            if [ -z "$MODEL_VERSION" ]; then
                log_error "Version is required for rollback"
                show_usage
                exit 1
            fi
            
            rollback_model "$MODEL_VERSION"
            verify_deployment
            
            echo ""
            log_info "Model rollback completed successfully!"
            ;;
            
        list)
            list_models
            ;;
            
        validate)
            if [ -z "$MODEL_PATH" ]; then
                log_error "File path is required for validation"
                show_usage
                exit 1
            fi
            
            validate_model_file "$MODEL_PATH"
            log_info "Model validation completed successfully!"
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
