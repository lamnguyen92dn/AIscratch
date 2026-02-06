# Load Testing Quick Start Guide

Get started with load testing in 5 minutes.

## Prerequisites

- Python 3.10+
- Backend running on `http://localhost:8000`
- 10GB free disk space (for test data)

## Step 1: Install Dependencies

```bash
cd backend/tests/load
pip install -r requirements.txt
```

## Step 2: Generate Test Data

```bash
python generate_test_data.py
```

This creates:
- `test_data/small_project.zip` (~8MB)
- `test_data/medium_project.zip` (~30MB)
- `test_data/large_project.zip` (~80MB)

## Step 3: Start Backend

In a separate terminal:

```bash
cd backend
uvicorn main:app --reload
```

Verify it's running:
```bash
curl http://localhost:8000/docs
```

## Step 4: Run Your First Load Test

### Option A: Interactive Mode (Recommended for First Time)

```bash
locust -f locustfile_concurrent.py --host=http://localhost:8000
```

Then:
1. Open browser to http://localhost:8089
2. Set number of users: `10`
3. Set spawn rate: `2`
4. Click "Start swarming"
5. Watch real-time metrics in the web UI

### Option B: Headless Mode (Automated)

```bash
./run_load_tests.sh concurrent
```

Or on Windows:
```bash
bash run_load_tests.sh concurrent
```

## Step 5: Monitor Resources (Optional)

In another terminal:

```bash
python monitor_resources.py --output concurrent_resources.json
```

Press Ctrl+C to stop monitoring.

## Step 6: View Results

Results are saved in the `results/` directory:

- `results/concurrent_TIMESTAMP.html` - Visual report
- `results/concurrent_TIMESTAMP_stats.csv` - Statistics
- `results/concurrent_TIMESTAMP_stats_history.csv` - Time series data

Open the HTML file in your browser to see detailed results.

## Quick Test Scenarios

### 1. Light Load (Development)

```bash
locust -f locustfile_concurrent.py \
  --host=http://localhost:8000 \
  --users 5 \
  --spawn-rate 1 \
  --run-time 2m \
  --headless
```

### 2. Medium Load (Staging)

```bash
locust -f locustfile_concurrent.py \
  --host=http://localhost:8000 \
  --users 25 \
  --spawn-rate 5 \
  --run-time 5m \
  --headless
```

### 3. Heavy Load (Production Simulation)

```bash
locust -f locustfile_concurrent.py \
  --host=http://localhost:8000 \
  --users 50 \
  --spawn-rate 5 \
  --run-time 10m \
  --headless
```

## Understanding Results

### Key Metrics to Check

1. **Failure Rate**: Should be < 1%
   - Found in: HTML report summary
   - ✅ Good: 0.5%
   - ❌ Bad: 5%+

2. **95th Percentile Response Time**: Should meet targets
   - Found in: Statistics table
   - ✅ Good: Analysis < 30s, Status < 500ms
   - ❌ Bad: Analysis > 60s, Status > 2s

3. **Requests Per Second (RPS)**: Higher is better
   - Found in: Charts tab
   - ✅ Good: Stable or increasing
   - ❌ Bad: Decreasing over time

### Quick Health Check

After running a test, check:

```bash
# Check for errors in backend logs
tail -n 100 backend/logs/app.log | grep ERROR

# Check if backend is still running
curl http://localhost:8000/docs

# Check system resources
top
# or
htop
```

## Common Issues

### Issue: "Connection refused"

**Solution**: Make sure backend is running
```bash
cd backend
uvicorn main:app --reload
```

### Issue: "Test data not found"

**Solution**: Generate test data
```bash
python generate_test_data.py
```

### Issue: "Module 'locust' not found"

**Solution**: Install dependencies
```bash
pip install -r requirements.txt
```

### Issue: High failure rate

**Solution**: Reduce load
```bash
# Try with fewer users
locust -f locustfile_concurrent.py \
  --host=http://localhost:8000 \
  --users 5 \
  --spawn-rate 1 \
  --run-time 2m \
  --headless
```

## Next Steps

1. **Run all test scenarios**:
   ```bash
   ./run_load_tests.sh all
   ```

2. **Run sustained load test** (30 minutes):
   ```bash
   ./run_load_tests.sh sustained
   ```

3. **Run spike test**:
   ```bash
   ./run_load_tests.sh spike
   ```

4. **Read detailed guides**:
   - [README.md](README.md) - Complete documentation
   - [INTERPRETING_RESULTS.md](INTERPRETING_RESULTS.md) - How to analyze results

## Performance Targets

Your system should meet these targets:

| Metric | Target |
|--------|--------|
| Analysis time (< 100MB) | < 30 seconds |
| VRAM usage | < 8GB |
| Error rate | < 1% |
| Status check response | < 500ms |
| Concurrent analyses | 50+ |

## Getting Help

If you encounter issues:

1. Check backend logs: `tail -f backend/logs/app.log`
2. Check system resources: `htop` or `top`
3. Review [INTERPRETING_RESULTS.md](INTERPRETING_RESULTS.md)
4. Check [Common Issues](#common-issues) section above

## Tips for Success

1. **Start small**: Begin with 5-10 users
2. **Monitor resources**: Watch CPU, memory, and VRAM
3. **Check logs**: Look for errors during tests
4. **Iterate**: Run tests, optimize, repeat
5. **Document**: Keep records of test results over time

Happy load testing! 🚀
