# Performance Benchmarking - Quick Start Guide

## 5-Minute Quick Start

### Step 1: Generate Test Datasets (1 minute)

```bash
cd backend

# Linux/Mac
./scripts/run_benchmarks.sh --generate

# Windows
scripts\run_benchmarks.bat --generate
```

This creates test datasets in `test_datasets/` directory.

### Step 2: Run Quick Benchmark (2-3 minutes)

```bash
# Linux/Mac
./scripts/run_benchmarks.sh --quick

# Windows
scripts\run_benchmarks.bat --quick
```

### Step 3: View Results (1 minute)

```bash
# View latest results
cat benchmark_results/benchmark_results_*.json | jq '.summary'

# Or view raw JSON
cat benchmark_results/benchmark_results_*.json
```

## What Gets Tested

### Speed Benchmarks ⚡
- **Requirement 9.1**: Analysis < 30s for <100MB projects
- Tests small, medium, and large projects
- Measures average, min, max times

### Accuracy Benchmarks 🎯
- **Requirement 3.1**: >95% accuracy for syntax/semantic errors
- **Requirement 3.3**: >90% accuracy for security vulnerabilities
- Calculates precision, recall, F1-score

### False Positive Rate (FPR) Benchmarks 📊
- **Requirement 3.2**: <20% FPR for anti-patterns
- **Requirement 3.4**: <30% FPR for performance issues
- **Requirement 3.8**: <25% overall FPR
- Tests on clean code samples

## Understanding Results

### ✓ PASS Example
```
Speed Benchmark: medium_project
Project Size: 50.00 MB
Average Time: 18.15s
Requirement 9.1: ✓ PASS
```

### ✗ FAIL Example
```
FPR Benchmark: anti_patterns
FPR: 25.00%
Expected Max: 20.00%
Status: ✗ FAIL
```

## Common Commands

```bash
# Quick benchmark (recommended for development)
./scripts/run_benchmarks.sh --quick

# Full benchmark (comprehensive testing)
./scripts/run_benchmarks.sh --full

# Generate datasets only
python scripts/generate_benchmark_datasets.py --size medium

# Run specific benchmark type
python scripts/performance_benchmark.py --quick
```

## Interpreting Summary

```json
{
  "summary": {
    "overall_status": "PASS",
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
    }
  }
}
```

- **overall_status**: PASS = all requirements met, FAIL = one or more failed
- **pass_rate**: 1.0 = 100% passed, 0.5 = 50% passed
- **avg_accuracy**: Average accuracy across all tests (target: >0.95)
- **avg_fpr**: Average FPR across all tests (target: <0.25)

## Troubleshooting

### Issue: "Python not found"
**Solution**: Install Python 3.10+ and add to PATH

### Issue: "Module not found"
**Solution**: Install dependencies
```bash
pip install -r requirements.txt
```

### Issue: Benchmarks too slow
**Solution**: Use quick mode
```bash
./scripts/run_benchmarks.sh --quick
```

### Issue: Out of memory
**Solution**: Generate smaller datasets
```bash
python scripts/generate_benchmark_datasets.py --size small
```

## Next Steps

1. ✅ Run quick benchmark to verify setup
2. 📊 Review results in `benchmark_results/`
3. 📖 Read full documentation: [PERFORMANCE_BENCHMARKING.md](PERFORMANCE_BENCHMARKING.md)
4. 🔧 Optimize based on results
5. 🔄 Run full benchmark before releases

## Requirements Summary

| Requirement | Target | Quick Test |
|-------------|--------|------------|
| 9.1 Speed | <30s for <100MB | ✓ |
| 3.1 Syntax Accuracy | >95% | ✓ |
| 3.3 Security Accuracy | >90% | ✓ |
| 3.2 Anti-pattern FPR | <20% | ✓ |
| 3.4 Performance FPR | <30% | ✓ |
| 3.8 Overall FPR | <25% | ✓ |

## Support

- 📖 Full Documentation: [PERFORMANCE_BENCHMARKING.md](PERFORMANCE_BENCHMARKING.md)
- 🐛 Issues: Check logs in `logs/` directory
- 💡 Tips: See troubleshooting section above
