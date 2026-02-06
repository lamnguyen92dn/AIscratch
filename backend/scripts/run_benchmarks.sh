#!/bin/bash
# Run Performance Benchmarks for AI Code Analyzer
#
# Usage:
#   ./scripts/run_benchmarks.sh              # Quick benchmark
#   ./scripts/run_benchmarks.sh --full       # Full benchmark
#   ./scripts/run_benchmarks.sh --generate   # Generate datasets first

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$(dirname "$SCRIPT_DIR")"

echo -e "${BLUE}================================${NC}"
echo -e "${BLUE}AI Code Analyzer - Performance Benchmarking${NC}"
echo -e "${BLUE}================================${NC}"
echo ""

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Error: Python 3 is not installed${NC}"
    exit 1
fi

# Check if virtual environment exists
if [ ! -d "$BACKEND_DIR/venv" ]; then
    echo -e "${YELLOW}Warning: Virtual environment not found${NC}"
    echo -e "${YELLOW}Creating virtual environment...${NC}"
    python3 -m venv "$BACKEND_DIR/venv"
fi

# Activate virtual environment
echo -e "${GREEN}Activating virtual environment...${NC}"
source "$BACKEND_DIR/venv/bin/activate"

# Install dependencies if needed
if ! python -c "import pytest" &> /dev/null; then
    echo -e "${YELLOW}Installing dependencies...${NC}"
    pip install -r "$BACKEND_DIR/requirements.txt" > /dev/null
fi

# Parse arguments
MODE="quick"
GENERATE_DATASETS=false

for arg in "$@"; do
    case $arg in
        --full)
            MODE="full"
            shift
            ;;
        --quick)
            MODE="quick"
            shift
            ;;
        --generate)
            GENERATE_DATASETS=true
            shift
            ;;
        *)
            # Unknown option
            ;;
    esac
done

# Generate datasets if requested
if [ "$GENERATE_DATASETS" = true ]; then
    echo -e "${BLUE}Step 1: Generating Test Datasets${NC}"
    echo -e "${BLUE}================================${NC}"
    python "$SCRIPT_DIR/generate_benchmark_datasets.py" --size medium
    echo ""
fi

# Run benchmarks
echo -e "${BLUE}Step 2: Running Performance Benchmarks${NC}"
echo -e "${BLUE}================================${NC}"

if [ "$MODE" = "full" ]; then
    echo -e "${GREEN}Running FULL benchmark...${NC}"
    python "$SCRIPT_DIR/performance_benchmark.py" --full
else
    echo -e "${GREEN}Running QUICK benchmark...${NC}"
    python "$SCRIPT_DIR/performance_benchmark.py" --quick
fi

echo ""
echo -e "${BLUE}================================${NC}"
echo -e "${GREEN}Benchmarking Complete!${NC}"
echo -e "${BLUE}================================${NC}"
echo ""
echo -e "Results saved in: ${YELLOW}benchmark_results/${NC}"
echo ""

# Check if results directory exists and show latest result
if [ -d "$BACKEND_DIR/benchmark_results" ]; then
    LATEST_RESULT=$(ls -t "$BACKEND_DIR/benchmark_results"/*.json 2>/dev/null | head -1)
    if [ -n "$LATEST_RESULT" ]; then
        echo -e "${GREEN}Latest result:${NC} $LATEST_RESULT"
        echo ""
        
        # Show summary if jq is available
        if command -v jq &> /dev/null; then
            echo -e "${BLUE}Summary:${NC}"
            jq '.summary' "$LATEST_RESULT" 2>/dev/null || echo "Could not parse summary"
        fi
    fi
fi

echo ""
echo -e "${YELLOW}To view detailed results:${NC}"
echo -e "  cat benchmark_results/benchmark_results_*.json | jq"
echo ""
