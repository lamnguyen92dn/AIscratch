# Load Testing for AI Code Analyzer

This directory contains load testing scripts and configurations for the AI Code Analyzer system.

## Overview

Load testing validates that the system meets performance requirements:
- **Requirement 9.1**: Analysis time < 30 seconds for projects < 100MB
- **Requirement 9.2**: VRAM usage < 8GB when GPU available

## Tool: Locust

We use [Locust](https://locust.io/) for load testing because:
- Python-based (integrates well with FastAPI backend)
- Easy to write test scenarios
- Real-time web UI for monitoring
- Distributed load generation support
- Detailed metrics and reporting

## Installation

```bash
cd backend
pip install locust
```

## Test Scenarios

### 1. Concurrent Analysis Requests
Tests multiple users analyzing projects simultaneously.

**File**: `locustfile_concurrent.py`

**Scenarios**:
- Light load: 10 concurrent users
- Medium load: 50 concurrent users
- Heavy load: 100 concurrent users

### 2. Large Project Handling
Tests analysis of large projects (approaching 100MB limit).

**File**: `locustfile_large_projects.py`

**Scenarios**:
- Small projects (< 10MB)
- Medium projects (10-50MB)
- Large projects (50-100MB)

### 3. Sustained Load
Tests system stability under continuous load.

**File**: `locustfile_sustained.py`

**Duration**: 30 minutes minimum

### 4. Spike Testing
Tests system behavior under sudden traffic spikes.

**File**: `locustfile_spike.py`

**Pattern**: Rapid ramp-up from 0 to 100 users in 1 minute

## Running Tests

### Basic Usage

```bash
# Start Locust web UI
cd backend/tests/load
locust -f locustfile_concurrent.py --host=http://localhost:8000

# Open browser to http://localhost:8089
# Configure number of users and spawn rate
# Click "Start swarming"
```

### Headless Mode (CI/CD)

```bash
# Run with specific parameters
locust -f locustfile_concurrent.py \
  --host=http://localhost:8000 \
  --users 50 \
  --spawn-rate 5 \
  --run-time 10m \
  --headless \
  --html=report_concurrent.html \
  --csv=results_concurrent
```

### All Test Scenarios

```bash
# Concurrent analysis
./run_load_tests.sh concurrent

# Large projects
./run_load_tests.sh large_projects

# Sustained load
./run_load_tests.sh sustained

# Spike testing
./run_load_tests.sh spike

# Run all tests
./run_load_tests.sh all
```

## Performance Benchmarks

Based on requirements 9.1 and 9.2:

### Response Time Targets
- **Project upload**: < 5 seconds for 100MB
- **Analysis start**: < 1 second
- **Analysis completion**: < 30 seconds for < 100MB projects
- **Report retrieval**: < 2 seconds
- **Status check**: < 500ms

### Resource Targets
- **VRAM usage**: < 8GB (when GPU available)
- **Memory usage**: < 16GB RAM
- **CPU usage**: < 80% average
- **Concurrent requests**: Support 50+ simultaneous analyses

### Success Criteria
- **95th percentile response time**: Within targets
- **Error rate**: < 1%
- **Throughput**: > 10 analyses/minute
- **System stability**: No crashes during sustained load

## Interpreting Results

### Locust Web UI Metrics

1. **Statistics Tab**:
   - **RPS (Requests Per Second)**: Higher is better
   - **Failures**: Should be < 1%
   - **Median/Average Response Time**: Should meet targets
   - **95th/99th Percentile**: Critical for user experience

2. **Charts Tab**:
   - **Total Requests per Second**: Should be stable
   - **Response Times**: Should not increase over time
   - **Number of Users**: Shows load pattern

3. **Failures Tab**:
   - Review any failed requests
   - Check error messages and status codes

### HTML Report

Generated with `--html` flag, contains:
- Summary statistics
- Response time distribution
- Request timeline
- Failure analysis

### CSV Results

Generated with `--csv` flag, includes:
- `*_stats.csv`: Request statistics
- `*_stats_history.csv`: Time-series data
- `*_failures.csv`: Failed requests

## Monitoring During Tests

### Backend Metrics

Monitor these during load tests:

```bash
# CPU and Memory
htop

# GPU usage (if available)
nvidia-smi -l 1

# Disk I/O
iostat -x 1

# Network
iftop
```

### Application Logs

```bash
# Follow application logs
tail -f backend/logs/app.log

# Watch for errors
tail -f backend/logs/app.log | grep ERROR
```

### Database Performance

```bash
# PostgreSQL connections
psql -c "SELECT count(*) FROM pg_stat_activity;"

# Redis memory usage
redis-cli INFO memory
```

## Test Data

Test projects are generated in `test_data/` directory:
- `small_project.zip` (< 10MB)
- `medium_project.zip` (10-50MB)
- `large_project.zip` (50-100MB)

Generate test data:
```bash
python generate_test_data.py
```

## Troubleshooting

### High Error Rate

1. Check backend logs for errors
2. Verify database connections
3. Check resource limits (file descriptors, connections)
4. Reduce load and gradually increase

### Slow Response Times

1. Check CPU/Memory/GPU usage
2. Review database query performance
3. Check for memory leaks
4. Profile application code

### Connection Errors

1. Increase system file descriptor limit
2. Adjust backend connection pool size
3. Check network configuration
4. Verify firewall rules

## CI/CD Integration

Load tests can be integrated into CI/CD pipeline:

```yaml
# .github/workflows/load-tests.yml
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
          cd backend
          pip install -r requirements.txt
          pip install locust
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

## Best Practices

1. **Start Small**: Begin with low load and gradually increase
2. **Monitor Resources**: Watch CPU, memory, GPU during tests
3. **Realistic Scenarios**: Use realistic user behavior patterns
4. **Baseline First**: Establish baseline performance before optimization
5. **Isolate Tests**: Run load tests on dedicated environment
6. **Document Results**: Keep records of test results over time
7. **Regular Testing**: Run load tests regularly to catch regressions

## References

- [Locust Documentation](https://docs.locust.io/)
- [FastAPI Performance](https://fastapi.tiangolo.com/deployment/concepts/)
- [Load Testing Best Practices](https://www.blazemeter.com/blog/performance-testing-vs-load-testing-vs-stress-testing)
