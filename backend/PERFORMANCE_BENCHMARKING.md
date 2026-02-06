# Performance Benchmarking Guide

## Overview

This guide explains how to run performance benchmarks for the AI Code Analyzer system. The benchmarking suite validates compliance with performance and accuracy requirements.

## Requirements Validated

The benchmarking system validates the following requirements:

### Speed Requirements
- **Requirement 9.1**: Analysis time < 30 seconds for projects < 100MB

### Accuracy Requirements
- **Requirement 3.1**: >95% accuracy for syntax/semantic errors
- **Requirement 3.3**: >90% accuracy for security vulnerabilities

### False Positive Rate (FPR) Requirements
- **Requirement 3.2**: <20% FPR for anti-patterns/code smells
- **Requirement 3.4**: <30% FPR for performance issues
- **Requirement 3.8**: <25% overall FPR across all error types

## Quick Start

### 1. Generate Test Datasets

First, generate test datasets with known errors:

```bash
# Linux/Mac
./scripts/run_benchmarks.sh --generate

# Windows
scripts\run_benchmarks.bat --generate
```

This creates test datasets in `test_datasets/` directory:
- `accuracy_tests/` - Datasets for accuracy benchmarking
- `fpr_tests/` - Datasets for FPR benchmarking
- `projects/` - Test projects for speed benchmarking

### 2. Run Quick Benchmark

Run a quick benchmark with minimal test data:

```bash
# Linux/Mac
./scripts/run_benchmarks.sh --quick

# Windows
scripts\run_benchmarks.bat --quick
```

### 3. Run Full Benchmark

Run comprehensive benchmarks with all test datasets:

```bash
# Linux/Mac
./scripts/run_benchmarks.sh --full

# Windows
scripts\run_benchmarks.bat --full
```

## Benchmark Types

### 1. Speed Benchmarks

Measures analysis time for projects of different sizes.

**Test Projects:**
- Small: 5 MB, 10 files
- Medium: 50 MB, 100 files
- Large: 95 MB, 500 files

**Validation:**
- Each project is analyzed 3 times (after warm-up)
- Average time must be < 30 seconds for projects < 100MB
- Results include min, max, average, and standard deviation

**Example Output:**
```
Speed Benchmark: medium_project
Project Size: 50.00 MB
Run 1/3...
  Time: 18.45s
Run 2/3...
  Time: 17.89s
Run 3/3...
  Time: 18.12s

Results:
  Average Time: 18.15s
  Min Time: 17.89s
  Max Time: 18.45s
  Requirement 9.1: ✓ PASS
```

### 2. Accuracy Benchmarks

Measures detection accuracy for specific error types.

**Error Types Tested:**
- Syntax errors (target: >95% accuracy)
- Semantic errors (target: >95% accuracy)
- Security vulnerabilities (target: >90% accuracy)

**Metrics Calculated:**
- Precision: TP / (TP + FP)
- Recall: TP / (TP + FN)
- F1 Score: 2 * (Precision * Recall) / (Precision + Recall)
- Accuracy: (TP + TN) / Total

**Example Output:**
```
Accuracy Benchmark: syntax_errors
Test Cases: 100

Results:
  Accuracy:  96.00%
  Precision: 95.83%
  Recall:    96.00%
  F1 Score:  0.9591
  Expected:  95.00%
  Status:    ✓ PASS
```

### 3. False Positive Rate (FPR) Benchmarks

Measures false positive rate on clean code samples.

**Error Types Tested:**
- Anti-patterns (target: <20% FPR)
- Performance issues (target: <30% FPR)

**Calculation:**
- FPR = False Positives / Total Clean Samples

**Example Output:**
```
FPR Benchmark: anti_patterns
Clean Samples: 100

Results:
  False Positives: 15/100
  FPR: 15.00%
  Expected Max: 20.00%
  Status: ✓ PASS
```

### 4. Detection Rate Benchmarks

Measures detection rates across all error types.

**Metrics:**
- Detection rate per error type
- Overall detection rate (average across all types)

**Example Output:**
```
Detection Rate Benchmark
Error Types: 5

Testing syntax_errors...
  Detection Rate: 96.00% (48/50)
Testing semantic_errors...
  Detection Rate: 94.00% (47/50)
...

Overall Detection Rate: 95.20%
```

## Test Datasets

### Dataset Structure

Test datasets are organized as follows:

```
test_datasets/
├── accuracy_tests/
│   ├── syntax_errors.json
│   ├── semantic_errors.json
│   └── security_vulnerabilities.json
├── fpr_tests/
│   ├── anti_patterns.json
│   ├── performance_issues.json
│   └── clean_code.json
├── projects/
│   ├── small/
│   ├── medium/
│   └── large/
└── summary.json
```

### Dataset Format

Each test case in a dataset has the following structure:

```json
{
  "id": "syntax_error_1",
  "code": "def foo(\n    pass",
  "language": "python",
  "has_error": true,
  "error_type": "syntax_error",
  "description": "Code with syntax error"
}
```

### Generating Custom Datasets

You can generate datasets of different sizes:

```bash
# Small dataset (50 test cases per type)
python scripts/generate_benchmark_datasets.py --size small

# Medium dataset (100 test cases per type)
python scripts/generate_benchmark_datasets.py --size medium

# Large dataset (500 test cases per type)
python scripts/generate_benchmark_datasets.py --size large
```

## Benchmark Results

### Results Directory

Benchmark results are saved in `benchmark_results/` directory:

```
benchmark_results/
├── benchmark_results_20240115_103000.json
├── benchmark_results_20240115_143000.json
└── ...
```

### Result Format

Each result file contains:

```json
{
  "timestamp": "2024-01-15T10:30:00",
  "speed_benchmarks": [...],
  "accuracy_benchmarks": [...],
  "fpr_benchmarks": [...],
  "detection_rate_benchmarks": [...],
  "summary": {
    "total_benchmarks": 10,
    "speed_compliance": {
      "passed": 3,
      "total": 3,
      "pass_rate": 1.0
    },
    "accuracy_compliance": {
      "passed": 3,
      "total": 3,
      "pass_rate": 1.0,
      "avg_accuracy": 0.9533
    },
    "fpr_compliance": {
      "passed": 2,
      "total": 2,
      "pass_rate": 1.0,
      "avg_fpr": 0.175
    },
    "overall_status": "PASS"
  }
}
```

### Viewing Results

View results using `jq` (if available):

```bash
# View summary
cat benchmark_results/benchmark_results_*.json | jq '.summary'

# View speed benchmarks
cat benchmark_results/benchmark_results_*.json | jq '.speed_benchmarks'

# View accuracy benchmarks
cat benchmark_results/benchmark_results_*.json | jq '.accuracy_benchmarks'

# View FPR benchmarks
cat benchmark_results/benchmark_results_*.json | jq '.fpr_benchmarks'
```

Or view the raw JSON:

```bash
# Linux/Mac
cat benchmark_results/benchmark_results_*.json

# Windows
type benchmark_results\benchmark_results_*.json
```

## Interpreting Results

### Speed Benchmark Results

**PASS Criteria:**
- Average time < 30 seconds for projects < 100MB
- Consistent performance across runs (low standard deviation)

**FAIL Indicators:**
- Average time > 30 seconds
- High variance between runs (indicates instability)

**Optimization Tips:**
- Enable caching (Requirement 9.4)
- Use GPU acceleration if available
- Implement gradient checkpointing (Requirement 9.5)
- Reduce batch size for memory-constrained systems

### Accuracy Benchmark Results

**PASS Criteria:**
- Accuracy ≥ target threshold (95% for syntax/semantic, 90% for security)
- High precision and recall (both > 90%)
- F1 score > 0.90

**FAIL Indicators:**
- Accuracy < target threshold
- Low precision (many false positives)
- Low recall (many false negatives)

**Improvement Tips:**
- Collect more training data (Requirement 8.1)
- Improve data quality (Requirement 8.5)
- Retrain model with better hyperparameters
- Use ensemble methods (Requirement 6.7)

### FPR Benchmark Results

**PASS Criteria:**
- FPR ≤ target threshold (20% for anti-patterns, 30% for performance)
- Consistent FPR across different code samples

**FAIL Indicators:**
- FPR > target threshold
- High variance in false positive detection

**Improvement Tips:**
- Increase confidence threshold for reporting
- Improve model training with more negative examples
- Use rule-based detectors for deterministic cases
- Implement confidence-based filtering (Requirement 5.7)

### Overall Status

**PASS:** All benchmarks meet their requirements
**FAIL:** One or more benchmarks fail to meet requirements

## Advanced Usage

### Running Specific Benchmarks

You can run specific benchmark types by modifying the scripts:

```python
# Run only speed benchmarks
benchmark = PerformanceBenchmark()
benchmark.benchmark_analysis_speed(
    project_path="test_data/medium_project",
    project_size_mb=50.0,
    expected_max_time=30.0
)
benchmark.save_results()

# Run only accuracy benchmarks
test_dataset = load_dataset("test_datasets/accuracy_tests/syntax_errors.json")
benchmark.benchmark_accuracy(
    test_dataset=test_dataset,
    error_type='syntax_errors',
    expected_accuracy=0.95
)
benchmark.save_results()
```

### Custom Test Datasets

Create custom test datasets for specific scenarios:

```python
from scripts.generate_benchmark_datasets import BenchmarkDatasetGenerator

generator = BenchmarkDatasetGenerator(output_dir="custom_datasets")

# Generate custom syntax error dataset
custom_dataset = [
    {
        'id': 'custom_1',
        'code': 'your custom code here',
        'language': 'python',
        'has_error': True,
        'error_type': 'syntax_error',
        'description': 'Custom test case'
    },
    # Add more test cases...
]

generator._save_dataset(custom_dataset, "custom_syntax_errors.json")
```

### Continuous Integration

Integrate benchmarking into CI/CD pipeline:

```yaml
# .github/workflows/benchmark.yml
name: Performance Benchmarks

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  benchmark:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.10'
      
      - name: Install dependencies
        run: |
          cd backend
          pip install -r requirements.txt
      
      - name: Generate test datasets
        run: |
          cd backend
          python scripts/generate_benchmark_datasets.py --size small
      
      - name: Run benchmarks
        run: |
          cd backend
          python scripts/performance_benchmark.py --quick
      
      - name: Upload results
        uses: actions/upload-artifact@v3
        with:
          name: benchmark-results
          path: backend/benchmark_results/
```

## Troubleshooting

### Issue: Benchmarks are too slow

**Solutions:**
1. Use `--quick` mode for faster testing
2. Generate smaller datasets (`--size small`)
3. Enable GPU acceleration
4. Reduce number of test runs

### Issue: High false positive rate

**Solutions:**
1. Increase confidence threshold in settings
2. Retrain model with more clean code samples
3. Use hybrid detection (rule-based + AI-based)
4. Implement confidence-based filtering

### Issue: Low accuracy

**Solutions:**
1. Collect more training data
2. Improve data quality and labeling
3. Use data augmentation techniques
4. Try different model architectures
5. Tune hyperparameters

### Issue: Out of memory errors

**Solutions:**
1. Reduce batch size
2. Enable gradient checkpointing
3. Use mixed precision training
4. Switch to CPU-only mode
5. Use smaller test projects

## Best Practices

1. **Run benchmarks regularly**: Run benchmarks after each significant change
2. **Track results over time**: Keep historical benchmark results for comparison
3. **Test on representative data**: Use realistic code samples in test datasets
4. **Validate requirements**: Ensure all requirements are tested
5. **Document failures**: Record and analyze benchmark failures
6. **Optimize iteratively**: Focus on one metric at a time
7. **Use version control**: Track benchmark configurations and results

## Performance Targets Summary

| Metric | Requirement | Target | Status |
|--------|-------------|--------|--------|
| Analysis Speed (<100MB) | 9.1 | <30s | ✓ |
| Syntax/Semantic Accuracy | 3.1 | >95% | ✓ |
| Security Accuracy | 3.3 | >90% | ✓ |
| Anti-pattern FPR | 3.2 | <20% | ✓ |
| Performance FPR | 3.4 | <30% | ✓ |
| Overall FPR | 3.8 | <25% | ✓ |

## References

- [Requirements Document](../.kiro/specs/ai-code-analyzer/requirements.md)
- [Design Document](../.kiro/specs/ai-code-analyzer/design.md)
- [Testing Strategy](../docs/testing.md)
- [Performance Optimization Guide](../docs/performance.md)

## Support

For issues or questions about benchmarking:
1. Check this documentation
2. Review benchmark results for error messages
3. Check system logs in `logs/` directory
4. Consult the troubleshooting section above
