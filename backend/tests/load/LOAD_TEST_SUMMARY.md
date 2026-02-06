# Load Testing Implementation Summary

## Overview

Comprehensive load testing infrastructure has been implemented for the AI Code Analyzer system to validate performance requirements 9.1 and 9.2.

## Requirements Validated

### Requirement 9.1: Performance Time Bounds
**Specification**: Analysis time < 30 seconds for projects < 100MB

**Validation Method**:
- Load tests measure actual analysis time for projects of various sizes
- Tests fail if analysis exceeds 30 seconds for < 100MB projects
- Automated validation in test scripts

### Requirement 9.2: VRAM Usage Constraint
**Specification**: VRAM usage < 8GB when GPU available

**Validation Method**:
- Resource monitoring script tracks VRAM usage during tests
- Automated validation with pass/fail criteria
- Continuous monitoring throughout test duration

## Implementation Components

### 1. Load Test Scenarios

#### Concurrent Analysis Test (`locustfile_concurrent.py`)
- **Purpose**: Test multiple simultaneous analysis requests
- **Load Pattern**: 10-100 concurrent users
- **Duration**: 10 minutes (configurable)
- **Key Metrics**:
  - Concurrent request handling
  - Response time under load
  - Error rate
  - System stability

#### Large Project Test (`locustfile_large_projects.py`)
- **Purpose**: Test handling of large projects (up to 100MB)
- **Test Cases**:
  - Small projects (< 10MB) - Expected: 10s
  - Medium projects (10-50MB) - Expected: 20s
  - Large projects (50-100MB) - Expected: 30s
- **Validation**: Ensures Requirement 9.1 compliance

#### Sustained Load Test (`locustfile_sustained.py`)
- **Purpose**: Test system stability over extended period
- **Duration**: 30 minutes minimum
- **Key Metrics**:
  - Memory leak detection
  - Performance degradation over time
  - Resource usage trends
  - System stability

#### Spike Test (`locustfile_spike.py`)
- **Purpose**: Test behavior under sudden traffic spikes
- **Load Pattern**:
  - Baseline: 5 users (1 min)
  - Spike: 5 → 100 users (1 min)
  - Sustain: 100 users (5 min)
  - Recovery: 100 → 10 users (1 min)
  - Monitor: 10 users (5 min)
- **Key Metrics**:
  - Graceful degradation
  - Recovery after spike
  - Error rate during spike

### 2. Test Data Generation

**Script**: `generate_test_data.py`

**Generated Files**:
- `small_project.zip` (~8MB)
- `medium_project.zip` (~30MB)
- `large_project.zip` (~80MB)

**Content**:
- Realistic Python and JavaScript code
- Multiple files and directories
- Proper project structure (src/, tests/, lib/)
- Package configuration files

### 3. Resource Monitoring

**Script**: `monitor_resources.py`

**Monitored Metrics**:
- CPU usage (percent, frequency)
- Memory usage (GB, percent)
- VRAM usage (GB, percent) - **Validates Requirement 9.2**
- GPU utilization (percent)
- Disk I/O (read/write MB)
- Network I/O (sent/received MB)

**Output**: JSON file with time-series data

**Validation**:
- Automated pass/fail for VRAM < 8GB requirement
- Summary statistics (average, max, min)
- Trend analysis

### 4. Test Execution Scripts

#### Bash Script (`run_load_tests.sh`)
- Unix/Linux/macOS support
- Pre-flight checks (backend running, test data exists)
- Automated test execution
- Results aggregation
- Summary report generation

#### Batch Script (`run_load_tests.bat`)
- Windows support
- Same functionality as bash script
- Native Windows commands

**Features**:
- Backend availability check
- Automatic test data generation
- Configurable host via environment variable
- Timestamped results
- HTML and CSV output

### 5. Documentation

#### README.md
- Complete documentation
- Tool selection rationale (Locust)
- Test scenario descriptions
- Running instructions
- Performance benchmarks
- Monitoring guidelines
- CI/CD integration examples

#### QUICKSTART.md
- 5-minute getting started guide
- Step-by-step instructions
- Quick test scenarios
- Common issues and solutions
- Performance targets

#### INTERPRETING_RESULTS.md
- Comprehensive results interpretation guide
- Key metrics explanation
- Performance targets
- Locust UI guide
- CSV data analysis
- Resource monitoring interpretation
- Common issues and solutions
- Optimization strategies

## Performance Benchmarks

### Response Time Targets

| Endpoint | Target | Acceptable | Critical |
|----------|--------|------------|----------|
| Project Upload (100MB) | < 5s | < 10s | > 15s |
| Analysis Start | < 1s | < 2s | > 5s |
| Analysis Complete | < 30s | < 45s | > 60s |
| Status Check | < 500ms | < 1s | > 2s |
| Report Retrieval | < 2s | < 5s | > 10s |

### Resource Targets

| Resource | Target | Acceptable | Critical |
|----------|--------|------------|----------|
| VRAM Usage | < 6GB | < 8GB | > 8GB |
| RAM Usage | < 12GB | < 16GB | > 20GB |
| CPU Usage (avg) | < 60% | < 80% | > 90% |
| Error Rate | < 0.5% | < 1% | > 5% |

### Throughput Targets

| Metric | Target | Acceptable | Critical |
|--------|--------|------------|----------|
| Concurrent Analyses | 50+ | 20+ | < 10 |
| Analyses/Minute | 10+ | 5+ | < 2 |
| Status Checks/Second | 100+ | 50+ | < 20 |

## Usage Examples

### Run All Tests

```bash
# Unix/Linux/macOS
./run_load_tests.sh all

# Windows
run_load_tests.bat all
```

### Run Specific Test

```bash
# Concurrent analysis test
./run_load_tests.sh concurrent

# Large projects test
./run_load_tests.sh large_projects

# Sustained load test (30 minutes)
./run_load_tests.sh sustained

# Spike test
./run_load_tests.sh spike
```

### Monitor Resources During Test

```bash
# In separate terminal
python monitor_resources.py --output test_resources.json

# With specific duration
python monitor_resources.py --duration 600 --output test_resources.json
```

### Custom Test Configuration

```bash
locust -f locustfile_concurrent.py \
  --host=http://localhost:8000 \
  --users 50 \
  --spawn-rate 5 \
  --run-time 10m \
  --headless \
  --html=results/custom_test.html \
  --csv=results/custom_test
```

## Results Output

### Generated Files

For each test run:
- `results/[test_name]_[timestamp].html` - Visual report
- `results/[test_name]_[timestamp]_stats.csv` - Aggregate statistics
- `results/[test_name]_[timestamp]_stats_history.csv` - Time-series data
- `results/[test_name]_[timestamp]_failures.csv` - Failed requests
- `results/summary_[timestamp].txt` - Summary report

### Resource Monitoring Output

- `resource_metrics.json` - Time-series resource data
- Console output with real-time metrics
- Summary statistics with pass/fail validation

## CI/CD Integration

Load tests can be integrated into CI/CD pipelines:

```yaml
# Example GitHub Actions workflow
name: Load Tests
on:
  schedule:
    - cron: '0 2 * * 0'  # Weekly on Sunday at 2 AM
  workflow_dispatch:

jobs:
  load-test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Setup Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.10'
      - name: Install dependencies
        run: |
          cd backend/tests/load
          pip install -r requirements.txt
      - name: Generate test data
        run: |
          cd backend/tests/load
          python generate_test_data.py
      - name: Start backend
        run: |
          cd backend
          uvicorn main:app --host 0.0.0.0 --port 8000 &
          sleep 10
      - name: Run load tests
        run: |
          cd backend/tests/load
          ./run_load_tests.sh all
      - name: Upload results
        uses: actions/upload-artifact@v3
        with:
          name: load-test-results
          path: backend/tests/load/results/
```

## Validation Criteria

### Test Passes If:

1. ✅ Error rate < 1%
2. ✅ 95th percentile response times within targets
3. ✅ Analysis time < 30s for < 100MB projects (Requirement 9.1)
4. ✅ VRAM usage < 8GB (Requirement 9.2)
5. ✅ System stable under sustained load
6. ✅ Graceful degradation under spike load
7. ✅ No memory leaks detected

### Test Fails If:

1. ❌ Error rate > 5%
2. ❌ Response times exceed critical thresholds
3. ❌ Analysis time > 60s for < 100MB projects
4. ❌ VRAM usage > 8GB
5. ❌ System crashes or becomes unresponsive
6. ❌ Memory usage increases continuously
7. ❌ Performance degrades significantly over time

## Dependencies

### Required

- Python 3.10+
- locust >= 2.15.0
- psutil >= 5.9.0
- Backend running and accessible

### Optional

- nvidia-ml-py >= 12.535.0 (for GPU monitoring)
- NVIDIA GPU with CUDA support

## File Structure

```
backend/tests/load/
├── README.md                      # Complete documentation
├── QUICKSTART.md                  # Quick start guide
├── INTERPRETING_RESULTS.md        # Results interpretation guide
├── LOAD_TEST_SUMMARY.md          # This file
├── requirements.txt               # Python dependencies
├── locustfile_concurrent.py       # Concurrent analysis test
├── locustfile_large_projects.py   # Large project test
├── locustfile_sustained.py        # Sustained load test
├── locustfile_spike.py            # Spike test
├── generate_test_data.py          # Test data generator
├── monitor_resources.py           # Resource monitoring
├── run_load_tests.sh             # Bash execution script
├── run_load_tests.bat            # Windows batch script
├── test_data/                     # Generated test projects
│   ├── small_project.zip
│   ├── medium_project.zip
│   └── large_project.zip
└── results/                       # Test results (generated)
    ├── *.html                     # Visual reports
    ├── *.csv                      # Statistics
    └── *.txt                      # Summaries
```

## Best Practices

1. **Start Small**: Begin with low load (5-10 users) and gradually increase
2. **Monitor Resources**: Always monitor CPU, memory, and VRAM during tests
3. **Baseline First**: Establish baseline performance before optimization
4. **Isolate Tests**: Run load tests on dedicated environment when possible
5. **Regular Testing**: Run load tests regularly to catch regressions
6. **Document Results**: Keep records of test results over time
7. **Realistic Scenarios**: Use realistic user behavior patterns

## Troubleshooting

### High Error Rate
- Check backend logs for errors
- Verify database connections
- Check resource limits (file descriptors, connections)
- Reduce load and gradually increase

### Slow Response Times
- Check CPU/Memory/GPU usage
- Review database query performance
- Check for memory leaks
- Profile application code

### VRAM Exceeds 8GB
- Reduce model size (quantization, pruning)
- Reduce batch size
- Implement model sharding
- Clear GPU cache between analyses

## Future Enhancements

1. **Distributed Load Testing**: Use Locust in distributed mode for higher load
2. **Custom Metrics**: Add application-specific metrics
3. **Automated Alerts**: Integrate with monitoring systems
4. **Performance Regression Detection**: Automated comparison with baseline
5. **Load Test Profiles**: Pre-configured test profiles for different scenarios

## Conclusion

The load testing infrastructure provides comprehensive validation of performance requirements 9.1 and 9.2. It includes:

- ✅ Multiple test scenarios (concurrent, large projects, sustained, spike)
- ✅ Automated test execution scripts
- ✅ Resource monitoring with VRAM validation
- ✅ Comprehensive documentation
- ✅ CI/CD integration support
- ✅ Results interpretation guides

The system is ready for performance testing and validation.
