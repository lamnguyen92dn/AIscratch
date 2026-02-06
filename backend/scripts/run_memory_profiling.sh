#!/bin/bash

# Automated Memory Profiling Test Suite
# This script runs comprehensive memory profiling and leak detection tests

set -e  # Exit on error

echo "=========================================="
echo "AI Code Analyzer - Memory Profiling Suite"
echo "=========================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Create output directory
OUTPUT_DIR="profiling_results"
mkdir -p "$OUTPUT_DIR"

# Track test results
TESTS_PASSED=0
TESTS_FAILED=0
WARNINGS=0

# Function to check test result
check_result() {
    local test_name=$1
    local result_file=$2
    local check_pattern=$3
    local fail_pattern=$4
    
    echo -n "  Checking $test_name... "
    
    if [ ! -f "$result_file" ]; then
        echo -e "${RED}FAILED${NC} (file not found)"
        TESTS_FAILED=$((TESTS_FAILED + 1))
        return 1
    fi
    
    if [ -n "$fail_pattern" ] && grep -q "$fail_pattern" "$result_file"; then
        echo -e "${RED}FAILED${NC}"
        TESTS_FAILED=$((TESTS_FAILED + 1))
        grep "$fail_pattern" "$result_file" | head -3
        return 1
    fi
    
    if grep -q "$check_pattern" "$result_file"; then
        echo -e "${GREEN}PASSED${NC}"
        TESTS_PASSED=$((TESTS_PASSED + 1))
        return 0
    else
        echo -e "${YELLOW}WARNING${NC}"
        WARNINGS=$((WARNINGS + 1))
        return 0
    fi
}

# Test 1: Profile Model Inference
echo "Test 1: Profiling Model Inference"
echo "-----------------------------------"
python scripts/memory_profiler.py --mode inference --output-dir "$OUTPUT_DIR" 2>&1 | tee "$OUTPUT_DIR/test1.log"

LATEST_SUMMARY=$(ls -t "$OUTPUT_DIR"/memory_profile_*_summary.txt 2>/dev/null | head -1)
if [ -n "$LATEST_SUMMARY" ]; then
    check_result "VRAM compliance" "$LATEST_SUMMARY" "Within 8GB limit: YES" "Within 8GB limit: NO"
    check_result "Memory leak" "$LATEST_SUMMARY" "No memory leak detected" "MEMORY LEAK DETECTED"
else
    echo -e "  ${RED}FAILED${NC} - No summary file generated"
    TESTS_FAILED=$((TESTS_FAILED + 1))
fi
echo ""

# Test 2: Detect Inference Memory Leaks
echo "Test 2: Detecting Inference Memory Leaks"
echo "-----------------------------------------"
python scripts/memory_leak_detector.py --mode inference --iterations 50 --output-dir "$OUTPUT_DIR" 2>&1 | tee "$OUTPUT_DIR/test2.log"

LATEST_LEAK_REPORT=$(ls -t "$OUTPUT_DIR"/memory_leak_report_*_summary.txt 2>/dev/null | head -1)
if [ -n "$LATEST_LEAK_REPORT" ]; then
    check_result "No leaks detected" "$LATEST_LEAK_REPORT" "No significant memory leaks detected" "MEMORY LEAK DETECTED"
else
    echo -e "  ${RED}FAILED${NC} - No leak report generated"
    TESTS_FAILED=$((TESTS_FAILED + 1))
fi
echo ""

# Test 3: Profile Analysis (if sample project exists)
if [ -d "examples/sample_project" ] || [ -d "../examples/sample_project" ]; then
    echo "Test 3: Profiling Project Analysis"
    echo "-----------------------------------"
    
    PROJECT_PATH="examples/sample_project"
    if [ ! -d "$PROJECT_PATH" ]; then
        PROJECT_PATH="../examples/sample_project"
    fi
    
    python scripts/memory_profiler.py --mode analysis --project-path "$PROJECT_PATH" --output-dir "$OUTPUT_DIR" 2>&1 | tee "$OUTPUT_DIR/test3.log"
    
    LATEST_SUMMARY=$(ls -t "$OUTPUT_DIR"/memory_profile_*_summary.txt 2>/dev/null | head -1)
    if [ -n "$LATEST_SUMMARY" ]; then
        check_result "Analysis completed" "$LATEST_SUMMARY" "MEMORY PROFILING SUMMARY" ""
    else
        echo -e "  ${RED}FAILED${NC} - No summary file generated"
        TESTS_FAILED=$((TESTS_FAILED + 1))
    fi
    echo ""
    
    # Test 4: Detect Analysis Memory Leaks
    echo "Test 4: Detecting Analysis Memory Leaks"
    echo "----------------------------------------"
    python scripts/memory_leak_detector.py --mode analysis --iterations 50 --output-dir "$OUTPUT_DIR" 2>&1 | tee "$OUTPUT_DIR/test4.log"
    
    LATEST_LEAK_REPORT=$(ls -t "$OUTPUT_DIR"/memory_leak_report_*_summary.txt 2>/dev/null | head -1)
    if [ -n "$LATEST_LEAK_REPORT" ]; then
        check_result "No leaks detected" "$LATEST_LEAK_REPORT" "No significant memory leaks detected" "MEMORY LEAK DETECTED"
    else
        echo -e "  ${RED}FAILED${NC} - No leak report generated"
        TESTS_FAILED=$((TESTS_FAILED + 1))
    fi
    echo ""
else
    echo "Test 3 & 4: Skipped (no sample project found)"
    echo ""
fi

# Test 5: Profile Training (short run)
echo "Test 5: Profiling Model Training"
echo "---------------------------------"
python scripts/memory_profiler.py --mode training --epochs 3 --output-dir "$OUTPUT_DIR" 2>&1 | tee "$OUTPUT_DIR/test5.log"

LATEST_SUMMARY=$(ls -t "$OUTPUT_DIR"/memory_profile_*_summary.txt 2>/dev/null | head -1)
if [ -n "$LATEST_SUMMARY" ]; then
    check_result "Training profiled" "$LATEST_SUMMARY" "MEMORY PROFILING SUMMARY" ""
    if grep -q "VRAM" "$LATEST_SUMMARY"; then
        check_result "VRAM compliance" "$LATEST_SUMMARY" "Within 8GB limit: YES" "Within 8GB limit: NO"
    fi
else
    echo -e "  ${RED}FAILED${NC} - No summary file generated"
    TESTS_FAILED=$((TESTS_FAILED + 1))
fi
echo ""

# Summary
echo "=========================================="
echo "Test Summary"
echo "=========================================="
echo -e "Tests Passed:  ${GREEN}$TESTS_PASSED${NC}"
echo -e "Tests Failed:  ${RED}$TESTS_FAILED${NC}"
echo -e "Warnings:      ${YELLOW}$WARNINGS${NC}"
echo ""

# Check for critical issues
echo "Critical Checks:"
echo "----------------"

# Check VRAM compliance across all reports
VRAM_VIOLATIONS=$(grep -l "Within 8GB limit: NO" "$OUTPUT_DIR"/memory_profile_*_summary.txt 2>/dev/null | wc -l)
if [ "$VRAM_VIOLATIONS" -gt 0 ]; then
    echo -e "${RED}✗${NC} VRAM exceeded 8GB limit in $VRAM_VIOLATIONS test(s)"
    echo "  This violates Requirement 9.2"
else
    echo -e "${GREEN}✓${NC} All tests within 8GB VRAM limit (Requirement 9.2)"
fi

# Check for memory leaks
LEAK_DETECTIONS=$(grep -l "MEMORY LEAK DETECTED" "$OUTPUT_DIR"/memory_leak_report_*_summary.txt 2>/dev/null | wc -l)
if [ "$LEAK_DETECTIONS" -gt 0 ]; then
    echo -e "${YELLOW}⚠${NC}  Memory leaks detected in $LEAK_DETECTIONS test(s)"
    echo "  Review leak reports for details"
else
    echo -e "${GREEN}✓${NC} No memory leaks detected"
fi

echo ""
echo "Results saved to: $OUTPUT_DIR/"
echo ""

# Generate summary report
SUMMARY_FILE="$OUTPUT_DIR/profiling_test_summary.txt"
cat > "$SUMMARY_FILE" << EOF
Memory Profiling Test Summary
Generated: $(date)

Test Results:
- Tests Passed: $TESTS_PASSED
- Tests Failed: $TESTS_FAILED
- Warnings: $WARNINGS

Critical Checks:
- VRAM Violations: $VRAM_VIOLATIONS
- Memory Leaks: $LEAK_DETECTIONS

Requirement Compliance:
- Requirement 9.2 (VRAM < 8GB): $([ "$VRAM_VIOLATIONS" -eq 0 ] && echo "PASS" || echo "FAIL")
- Requirement 9.5 (Memory Optimization): $([ "$LEAK_DETECTIONS" -eq 0 ] && echo "PASS" || echo "WARNING")

Detailed reports available in: $OUTPUT_DIR/
EOF

echo "Summary report: $SUMMARY_FILE"

# Exit with appropriate code
if [ "$TESTS_FAILED" -gt 0 ] || [ "$VRAM_VIOLATIONS" -gt 0 ]; then
    exit 1
else
    exit 0
fi
