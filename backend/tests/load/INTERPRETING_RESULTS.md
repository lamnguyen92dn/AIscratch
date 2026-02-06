# Interpreting Load Test Results

This guide helps you understand and interpret load test results for the AI Code Analyzer.

## Table of Contents

1. [Key Metrics](#key-metrics)
2. [Performance Targets](#performance-targets)
3. [Locust Web UI](#locust-web-ui)
4. [HTML Reports](#html-reports)
5. [CSV Data Analysis](#csv-data-analysis)
6. [Resource Monitoring](#resource-monitoring)
7. [Common Issues](#common-issues)
8. [Optimization Strategies](#optimization-strategies)

## Key Metrics

### Response Time Metrics

- **Median (50th percentile)**: Half of requests are faster than this
- **95th percentile**: 95% of requests are faster than this (key SLA metric)
- **99th percentile**: 99% of requests are faster than this (worst-case user experience)
- **Average**: Mean response time (can be skewed by outliers)
- **Max**: Slowest request (useful for identifying issues)

### Throughput Metrics

- **RPS (Requests Per Second)**: Number of requests handled per second
- **Total Requests**: Total number of requests during test
- **Failures**: Number of failed requests
- **Failure Rate**: Percentage of failed requests

### Load Metrics

- **Users**: Number of concurrent simulated users
- **Spawn Rate**: How quickly users are added
- **Duration**: Total test duration

## Performance Targets

Based on Requirements 9.1 and 9.2:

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

## Locust Web UI

### Statistics Tab

**What to Look For:**

1. **Request Distribution**
   - Are all endpoints being tested?
   - Is the distribution realistic?

2. **Response Times**
   - Check 95th percentile for each endpoint
   - Look for outliers (max response time)
   - Compare median vs average (high difference = outliers)

3. **Failure Rate**
   - Should be < 1% for passing test
   - Check which endpoints are failing
   - Review failure messages

**Red Flags:**

- ❌ Failure rate > 5%
- ❌ 95th percentile > 2x target
- ❌ Response times increasing over time
- ❌ Max response time > 10x median

### Charts Tab

**What to Look For:**

1. **Total Requests per Second**
   - Should be stable during sustained load
   - Should increase smoothly during ramp-up
   - Should not drop suddenly (indicates issues)

2. **Response Times (ms)**
   - Should remain relatively flat
   - Gradual increase is acceptable
   - Sudden spikes indicate problems

3. **Number of Users**
   - Verify load pattern matches expectations
   - Check if all users spawned successfully

**Red Flags:**

- ❌ RPS drops during test
- ❌ Response times increase linearly with users
- ❌ Sudden spikes in response time
- ❌ Users not spawning as expected

### Failures Tab

**What to Look For:**

1. **Failure Types**
   - Connection errors (backend down/overloaded)
   - Timeout errors (requests too slow)
   - HTTP errors (4xx, 5xx)

2. **Failure Patterns**
   - Random failures (transient issues)
   - Consistent failures (configuration problem)
   - Failures under high load (capacity issue)

**Common Failure Messages:**

- `Connection refused`: Backend not running or overloaded
- `Timeout`: Request exceeded timeout limit
- `500 Internal Server Error`: Backend application error
- `503 Service Unavailable`: Backend temporarily unavailable
- `429 Too Many Requests`: Rate limiting active

## HTML Reports

The HTML report (generated with `--html` flag) contains:

### Summary Section

- **Test duration and configuration**
- **Total requests and failures**
- **Response time statistics**
- **Requests per second**

**How to Interpret:**

```
Total Requests: 10,000
Failures: 50 (0.5%)
Average Response Time: 250ms
95th Percentile: 500ms
RPS: 16.67
```

✅ **Good**: Low failure rate, response times within targets, stable RPS

```
Total Requests: 10,000
Failures: 800 (8%)
Average Response Time: 5,000ms
95th Percentile: 15,000ms
RPS: 5.2
```

❌ **Bad**: High failure rate, slow response times, low throughput

### Response Time Distribution

Shows histogram of response times.

**What to Look For:**

- **Normal distribution**: Most requests clustered around median (good)
- **Bimodal distribution**: Two peaks (may indicate caching or different code paths)
- **Long tail**: Many slow requests (performance issue)

### Request Statistics Table

Detailed breakdown by endpoint.

**How to Interpret:**

Compare each endpoint against its target:

```
POST /api/v1/analysis/start
  Requests: 1,000
  Failures: 5 (0.5%)
  Median: 450ms
  95th: 800ms
  Max: 2,100ms
```

✅ **Good**: Within 1s target, low failures

```
GET /api/v1/analysis/{id}/status
  Requests: 50,000
  Failures: 2,500 (5%)
  Median: 1,200ms
  95th: 3,500ms
  Max: 15,000ms
```

❌ **Bad**: Exceeds 500ms target, high failure rate

## CSV Data Analysis

CSV files contain raw data for deeper analysis.

### Files Generated

- `*_stats.csv`: Aggregate statistics per endpoint
- `*_stats_history.csv`: Time-series data
- `*_failures.csv`: Failed request details

### Analyzing Time-Series Data

Use Python/Excel to analyze trends:

```python
import pandas as pd
import matplotlib.pyplot as plt

# Load data
df = pd.read_csv('results_concurrent_20240115_stats_history.csv')

# Plot response time over time
plt.figure(figsize=(12, 6))
plt.plot(df['Timestamp'], df['Total Average Response Time'])
plt.xlabel('Time')
plt.ylabel('Response Time (ms)')
plt.title('Response Time Over Time')
plt.show()
```

**What to Look For:**

- **Flat line**: Stable performance (good)
- **Gradual increase**: Performance degradation (investigate)
- **Sudden spikes**: Specific events (check logs)
- **Increasing trend**: Memory leak or resource exhaustion

### Analyzing Failure Data

```python
# Load failure data
failures = pd.read_csv('results_concurrent_20240115_failures.csv')

# Count failures by type
failure_counts = failures['Error'].value_counts()
print(failure_counts)

# Failures over time
failures['Timestamp'] = pd.to_datetime(failures['Timestamp'])
failures_by_time = failures.groupby(
    failures['Timestamp'].dt.floor('1min')
).size()
```

## Resource Monitoring

Use `monitor_resources.py` to track system resources.

### CPU Usage

**Interpretation:**

- **< 60% average**: Good headroom
- **60-80% average**: Acceptable, monitor closely
- **> 80% average**: CPU bottleneck, consider optimization
- **100% sustained**: Critical, system overloaded

**What to Check:**

- Is CPU usage correlated with load?
- Are there CPU spikes during specific operations?
- Is one core maxed out (single-threaded bottleneck)?

### Memory Usage

**Interpretation:**

- **Stable over time**: Good, no memory leaks
- **Gradual increase**: Possible memory leak
- **Sudden spikes**: Large allocations (check code)
- **Approaching limit**: Risk of OOM errors

**What to Check:**

- Does memory return to baseline after load?
- Are there memory spikes during analysis?
- Is swap being used (indicates RAM shortage)?

### VRAM Usage (Requirement 9.2)

**Critical Metric**: Must be < 8GB

**Interpretation:**

```
Average VRAM: 5.2GB
Max VRAM: 6.8GB
```

✅ **PASS**: Within 8GB requirement

```
Average VRAM: 7.5GB
Max VRAM: 9.2GB
```

❌ **FAIL**: Exceeds 8GB requirement

**What to Check:**

- Does VRAM increase with concurrent analyses?
- Is VRAM released after analysis completes?
- Are there VRAM spikes during model inference?

### Disk I/O

**Interpretation:**

- **High read**: Loading models/data from disk
- **High write**: Saving results/logs
- **Sustained high I/O**: Possible bottleneck

**What to Check:**

- Is disk I/O correlated with slow requests?
- Are temporary files being cleaned up?
- Is database on same disk (consider separation)?

### Network I/O

**Interpretation:**

- **Proportional to load**: Expected
- **Disproportionately high**: Large payloads or inefficient serialization
- **Network errors**: Connection issues

## Common Issues

### Issue: High Failure Rate

**Symptoms:**

- Failure rate > 5%
- Connection errors
- Timeout errors

**Possible Causes:**

1. Backend not running or crashed
2. Database connection pool exhausted
3. File descriptor limit reached
4. Network issues
5. Rate limiting active

**How to Diagnose:**

```bash
# Check backend logs
tail -f backend/logs/app.log

# Check backend process
ps aux | grep uvicorn

# Check connections
netstat -an | grep 8000

# Check file descriptors
lsof -p <backend_pid> | wc -l
```

**Solutions:**

- Increase connection pool size
- Increase file descriptor limit (`ulimit -n 65536`)
- Add more backend instances (horizontal scaling)
- Optimize database queries

### Issue: Slow Response Times

**Symptoms:**

- 95th percentile > target
- Response times increase with load
- Timeout errors

**Possible Causes:**

1. CPU bottleneck
2. Database slow queries
3. Memory pressure (swapping)
4. Inefficient code
5. Blocking I/O operations

**How to Diagnose:**

```bash
# Profile CPU usage
py-spy top --pid <backend_pid>

# Check database queries
# (PostgreSQL)
SELECT * FROM pg_stat_statements ORDER BY total_time DESC LIMIT 10;

# Check for swapping
vmstat 1

# Check I/O wait
iostat -x 1
```

**Solutions:**

- Optimize slow database queries (add indexes)
- Add caching (Redis)
- Increase memory
- Profile and optimize hot code paths
- Use async I/O

### Issue: VRAM Exceeds 8GB

**Symptoms:**

- VRAM usage > 8GB
- CUDA out of memory errors
- Slow inference

**Possible Causes:**

1. Model too large
2. Batch size too large
3. Memory not released between analyses
4. Multiple models loaded simultaneously

**How to Diagnose:**

```bash
# Monitor VRAM
nvidia-smi -l 1

# Check VRAM by process
nvidia-smi --query-compute-apps=pid,used_memory --format=csv
```

**Solutions:**

- Reduce model size (quantization, pruning)
- Reduce batch size
- Implement model sharding
- Clear GPU cache between analyses
- Use gradient checkpointing

### Issue: Memory Leak

**Symptoms:**

- Memory usage increases over time
- Does not return to baseline
- Eventually crashes with OOM

**How to Diagnose:**

```python
# Use memory profiler
from memory_profiler import profile

@profile
def analyze_project(project):
    # Your code here
    pass
```

```bash
# Track memory over time
python monitor_resources.py --duration 1800
```

**Solutions:**

- Explicitly close file handles
- Clear caches periodically
- Use context managers (`with` statements)
- Profile with `memory_profiler` or `tracemalloc`

## Optimization Strategies

### 1. Horizontal Scaling

Add more backend instances behind a load balancer.

**Benefits:**

- Increased throughput
- Better fault tolerance
- No code changes required

**Considerations:**

- Shared database/cache
- Session management
- Deployment complexity

### 2. Caching

Cache frequently accessed data.

**What to Cache:**

- Analysis results
- Model predictions
- Static data (model metadata)
- Database query results

**Implementation:**

- Redis for distributed cache
- In-memory cache for single instance
- Set appropriate TTL

### 3. Database Optimization

Optimize database performance.

**Strategies:**

- Add indexes on frequently queried columns
- Use connection pooling
- Optimize slow queries
- Consider read replicas
- Use database caching

### 4. Async Processing

Use async/await for I/O operations.

**Benefits:**

- Better concurrency
- Lower resource usage
- Higher throughput

**Implementation:**

```python
# FastAPI already supports async
@app.post("/api/v1/analysis/start")
async def start_analysis(project_id: str):
    # Use async database calls
    project = await db.get_project(project_id)
    
    # Use async file I/O
    async with aiofiles.open(file_path) as f:
        content = await f.read()
    
    return result
```

### 5. Model Optimization

Optimize AI model for inference.

**Strategies:**

- Quantization (FP32 → INT8)
- Pruning (remove unnecessary weights)
- Model distillation (smaller model)
- Batch inference
- ONNX runtime

### 6. Resource Limits

Set appropriate resource limits.

**Configuration:**

```python
# Limit concurrent analyses
MAX_CONCURRENT_ANALYSES = 10

# Limit request size
MAX_UPLOAD_SIZE = 100 * 1024 * 1024  # 100MB

# Set timeouts
REQUEST_TIMEOUT = 30  # seconds
```

## Conclusion

Load testing is an iterative process:

1. **Baseline**: Establish current performance
2. **Test**: Run load tests
3. **Analyze**: Interpret results
4. **Optimize**: Make improvements
5. **Repeat**: Verify improvements

Key success criteria:

- ✅ Error rate < 1%
- ✅ 95th percentile within targets
- ✅ VRAM usage < 8GB
- ✅ System stable under sustained load
- ✅ Graceful degradation under spike load

Regular load testing helps ensure the system meets performance requirements and provides a good user experience.
