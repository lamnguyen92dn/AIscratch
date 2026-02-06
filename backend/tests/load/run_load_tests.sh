#!/bin/bash

# Load Testing Runner Script
# Runs various load test scenarios for AI Code Analyzer

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
HOST="${LOAD_TEST_HOST:-http://localhost:8000}"
RESULTS_DIR="results"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

# Create results directory
mkdir -p "$RESULTS_DIR"

# Function to print colored output
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if backend is running
check_backend() {
    print_info "Checking if backend is running at $HOST..."
    
    if curl -s -f "$HOST/docs" > /dev/null 2>&1; then
        print_success "Backend is running"
        return 0
    else
        print_error "Backend is not running at $HOST"
        print_info "Start the backend with: cd backend && uvicorn main:app --reload"
        return 1
    fi
}

# Function to check if test data exists
check_test_data() {
    print_info "Checking test data..."
    
    if [ ! -d "test_data" ] || [ -z "$(ls -A test_data/*.zip 2>/dev/null)" ]; then
        print_warning "Test data not found. Generating..."
        python generate_test_data.py
        
        if [ $? -eq 0 ]; then
            print_success "Test data generated"
        else
            print_error "Failed to generate test data"
            return 1
        fi
    else
        print_success "Test data exists"
    fi
    
    return 0
}

# Function to run a specific load test
run_test() {
    local test_name=$1
    local locustfile=$2
    local users=$3
    local spawn_rate=$4
    local run_time=$5
    
    print_info "Running $test_name..."
    print_info "  Users: $users"
    print_info "  Spawn rate: $spawn_rate/s"
    print_info "  Duration: $run_time"
    
    local output_prefix="$RESULTS_DIR/${test_name}_${TIMESTAMP}"
    
    locust \
        -f "$locustfile" \
        --host="$HOST" \
        --users "$users" \
        --spawn-rate "$spawn_rate" \
        --run-time "$run_time" \
        --headless \
        --html="${output_prefix}.html" \
        --csv="${output_prefix}" \
        --loglevel INFO
    
    if [ $? -eq 0 ]; then
        print_success "$test_name completed"
        print_info "Results saved to: ${output_prefix}.html"
    else
        print_error "$test_name failed"
        return 1
    fi
}

# Function to run concurrent analysis test
run_concurrent_test() {
    print_info "=========================================="
    print_info "Test: Concurrent Analysis Requests"
    print_info "=========================================="
    
    run_test \
        "concurrent" \
        "locustfile_concurrent.py" \
        50 \
        5 \
        "10m"
}

# Function to run large projects test
run_large_projects_test() {
    print_info "=========================================="
    print_info "Test: Large Project Handling"
    print_info "=========================================="
    
    run_test \
        "large_projects" \
        "locustfile_large_projects.py" \
        10 \
        2 \
        "10m"
}

# Function to run sustained load test
run_sustained_test() {
    print_info "=========================================="
    print_info "Test: Sustained Load"
    print_info "=========================================="
    
    print_warning "This test runs for 30 minutes"
    
    run_test \
        "sustained" \
        "locustfile_sustained.py" \
        20 \
        2 \
        "30m"
}

# Function to run spike test
run_spike_test() {
    print_info "=========================================="
    print_info "Test: Spike Testing"
    print_info "=========================================="
    
    print_info "Using custom load shape (see locustfile_spike.py)"
    
    local output_prefix="$RESULTS_DIR/spike_${TIMESTAMP}"
    
    locust \
        -f "locustfile_spike.py" \
        --host="$HOST" \
        --headless \
        --html="${output_prefix}.html" \
        --csv="${output_prefix}" \
        --loglevel INFO
    
    if [ $? -eq 0 ]; then
        print_success "Spike test completed"
        print_info "Results saved to: ${output_prefix}.html"
    else
        print_error "Spike test failed"
        return 1
    fi
}

# Function to generate summary report
generate_summary() {
    print_info "=========================================="
    print_info "Generating Summary Report"
    print_info "=========================================="
    
    local summary_file="$RESULTS_DIR/summary_${TIMESTAMP}.txt"
    
    {
        echo "Load Testing Summary"
        echo "===================="
        echo ""
        echo "Timestamp: $(date)"
        echo "Host: $HOST"
        echo ""
        echo "Test Results:"
        echo "-------------"
        
        for html_file in "$RESULTS_DIR"/*_${TIMESTAMP}.html; do
            if [ -f "$html_file" ]; then
                echo "- $(basename "$html_file")"
            fi
        done
        
        echo ""
        echo "CSV Results:"
        echo "------------"
        
        for csv_file in "$RESULTS_DIR"/*_${TIMESTAMP}_stats.csv; do
            if [ -f "$csv_file" ]; then
                echo "- $(basename "$csv_file")"
            fi
        done
        
    } > "$summary_file"
    
    print_success "Summary saved to: $summary_file"
    cat "$summary_file"
}

# Function to show usage
show_usage() {
    cat << EOF
Usage: $0 [OPTION]

Run load tests for AI Code Analyzer

Options:
    concurrent      Run concurrent analysis requests test
    large_projects  Run large project handling test
    sustained       Run sustained load test (30 minutes)
    spike           Run spike testing
    all             Run all tests sequentially
    help            Show this help message

Environment Variables:
    LOAD_TEST_HOST  Backend host URL (default: http://localhost:8000)

Examples:
    $0 concurrent
    $0 all
    LOAD_TEST_HOST=http://staging.example.com:8000 $0 concurrent

EOF
}

# Main script
main() {
    local test_type="${1:-help}"
    
    # Show usage if no arguments or help requested
    if [ "$test_type" = "help" ] || [ "$test_type" = "-h" ] || [ "$test_type" = "--help" ]; then
        show_usage
        exit 0
    fi
    
    print_info "=========================================="
    print_info "AI Code Analyzer - Load Testing"
    print_info "=========================================="
    print_info "Host: $HOST"
    print_info "Results directory: $RESULTS_DIR"
    print_info "=========================================="
    
    # Pre-flight checks
    if ! check_backend; then
        exit 1
    fi
    
    if ! check_test_data; then
        exit 1
    fi
    
    # Run requested tests
    case "$test_type" in
        concurrent)
            run_concurrent_test
            ;;
        large_projects)
            run_large_projects_test
            ;;
        sustained)
            run_sustained_test
            ;;
        spike)
            run_spike_test
            ;;
        all)
            print_info "Running all load tests..."
            run_concurrent_test
            echo ""
            run_large_projects_test
            echo ""
            run_spike_test
            echo ""
            print_warning "Skipping sustained test (30 minutes). Run separately if needed."
            ;;
        *)
            print_error "Unknown test type: $test_type"
            show_usage
            exit 1
            ;;
    esac
    
    # Generate summary
    echo ""
    generate_summary
    
    print_success "=========================================="
    print_success "Load Testing Complete!"
    print_success "=========================================="
}

# Run main function
main "$@"
