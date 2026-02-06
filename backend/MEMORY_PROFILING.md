# Memory Profiling Guide

This guide explains how to profile memory usage, detect memory leaks, and optimize memory consumption in the AI Code Analyzer system.

## Table of Contents

1. [Overview](#overview)
2. [Tools](#tools)
3. [Running Memory Profiling](#running-memory-profiling)
4. [Memory Leak Detection](#memory-leak-detection)
5. [Interpreting Results](#interpreting-results)
6. [Optimization Recommendations](#optimization-recommendations)
7. [VRAM Monitoring](#vram-monitoring)
8. [Troubleshooting](#troubleshooting)

## Overview

The AI Code Analyzer includes comprehensive memory profiling tools to:

- **Monitor memory usage** during analysis, training, and inference
- **Detect memory leaks** through object growth tracking and reference cycle detection
- **Track VRAM usage** to ensure compliance with the <8GB requirement (Requirement 9.2)
- **Identify memory hotspots** for optimization
- **Generate detailed reports** with actionable recommendations

### Key Requirements

- **Requirement 9.2**: System must use <8GB VRAM when GPU is available
- **Requirement 9.5**: Optimize memory usage with gradient checkpointing and mixed precision

## Tools

### 1. Memory Profiler (`memory_profiler.py`)

Comprehensive memory profiling tool that tracks:
- RAM usage over time
- VRAM usage (GPU memory)
- Memory allocation patterns
- Peak memory consumption
- Memory leak indicators

### 2. Memory Leak Detector (`memory_leak_detector.py`)

Advanced leak detection tool that:
- Tracks object count growth
- Detects reference cycles
- Compares memory snapshots
- Analyzes garbage collection
- Provides specific recommendations

### 3. Built-in Monitoring

The system includes built-in memory monitoring in:
- `src/ai/network.py`: MemoryMonitor class
- Training pipeline: Real-time memory tracking
- API endpoints: Memory usage reporting

## Running Memory Profiling

### Prerequisites

Install required dependencies:

```bash
pip install psutil memory_profiler tracemalloc
```

### Profile Analysis Workflow

Profile memory usage during project analysis:

```bash
python scripts/memory_profiler.py \
    --mode analysis \
    --project-path /path/to/project \
    --output-dir profiling_results
```

**What it profiles:**
- Project loading
- Code parsing
- AST generation
- Error detection
- Report generation

**Output:**
- `memory_profile_TIMESTAMP.json`: Detailed profiling data
- `memory_profile_TIMESTAMP_summary.txt`: Human-readable summary

### Profile Model Inference

Profile memory usage during model inference:

```bash
python scripts/memory_profiler.py \
    --mode inference \
    --output-dir profiling_results
```

**What it profiles:**
- Model initialization
- Forward pass execution
- Memory allocation patterns
- VRAM usage

### Profile Model Training

Profile memory usage during model training:

```bash
python scripts/memory_profiler.py \
    --mode training \
    --epochs 5 \
    --output-dir profiling_results
```

**What it profiles:**
- Training initialization
- Forward and backward passes
- Gradient computation
- Optimizer steps
- Memory usage per epoch

## Memory Leak Detection

### Run Leak Detection

#### Test Analysis Workflow

```bash
python scripts/memory_leak_detector.py \
    --mode analysis \
    --iterations 100 \
    --output-dir profiling_results
```

Runs 100 iterations of the analysis workflow and checks for:
- Growing object counts
- Consistent memory increase
- Reference cycles

#### Test Model Inference

```bash
python scripts/memory_leak_detector.py \
    --mode inference \
    --iterations 100 \
    --output-dir profiling_results
```

Runs 100 inference passes and checks for memory leaks.

### Leak Detection Criteria

A memory leak is detected if:

1. **Object Growth**: Object count increases by >50% and >100 objects
2. **Memory Growth**: Memory usage increases consistently (>70% of snapshots)
3. **Reference Cycles**: Uncollectable objects found by garbage collector

### Output Files

- `memory_leak_report_TIMESTAMP.json`: Detailed leak analysis
- `memory_leak_report_TIMESTAMP_summary.txt`: Human-readable summary

## Interpreting Results

### Memory Profile Report

```json
{
  "timestamp": "2024-01-15T10:30:00",
  "duration_seconds": 45.2,
  "ram": {
    "initial_mb": 512.5,
    "final_mb": 678.3,
    "peak_mb": 892.1,
    "average_mb": 645.7,
    "increase_mb": 165.8,
    "increase_percent": 32.4
  },
  "vram": {
    "initial_mb": 1024.0,
    "final_mb": 3456.2,
    "peak_mb": 4567.8,
    "peak_gb": 4.46,
    "within_8gb_limit": true
  },
  "memory_leak_detected": false
}
```

### Key Metrics

#### RAM Usage

- **Initial/Final**: Memory at start and end
- **Peak**: Maximum memory used
- **Average**: Mean memory usage
- **Increase**: Total memory growth
- **Increase %**: Percentage growth

#### VRAM Usage (GPU)

- **Allocated**: Currently allocated GPU memory
- **Reserved**: Memory reserved by PyTorch
- **Peak**: Maximum VRAM used
- **Within 8GB limit**: ✓ if peak < 8GB (Requirement 9.2)

#### Memory Leak Indicators

- **Object Growth**: Types with significant count increases
- **Consistent Growth**: Monotonic memory increase
- **Reference Cycles**: Uncollectable objects

### Leak Detection Report

```
MEMORY LEAK DETECTION REPORT
================================================================================

⚠️  MEMORY LEAK DETECTED

OBJECT GROWTH ANALYSIS:
----------------------------------------
Found 3 growing object types

Top growing objects:
  - dict: 1000 → 5000 (+4000, 400.0%)
  - list: 500 → 2000 (+1500, 300.0%)
  - Tensor: 100 → 350 (+250, 250.0%)

MEMORY GROWTH ANALYSIS:
----------------------------------------
Initial:  512.50 MB
Final:    892.30 MB
Peak:     1024.50 MB
Increase: 379.80 MB (74.1%)
Consistent growth: YES

RECOMMENDATIONS:
----------------------------------------
1. High object growth detected for 'dict' (4000 objects, 400.0% increase).
   Check for object caching or accumulation.
2. Consistent memory growth detected (379.80 MB increase).
   Review memory allocation patterns and ensure proper cleanup.
3. Consider using context managers and explicit cleanup.
```

## Optimization Recommendations

### General Recommendations

1. **Use Context Managers**
   ```python
   with torch.no_grad():
       # Inference code
       pass
   ```

2. **Clear GPU Cache**
   ```python
   if torch.cuda.is_available():
       torch.cuda.empty_cache()
   ```

3. **Delete Unused Objects**
   ```python
   del large_object
   gc.collect()
   ```

4. **Use Gradient Checkpointing**
   ```python
   model_config = ModelConfig(
       use_gradient_checkpointing=True
   )
   ```

5. **Enable Mixed Precision**
   ```python
   model_config = ModelConfig(
       use_mixed_precision=True
   )
   ```

### Specific Optimizations

#### For High Object Growth

If you see high growth in specific object types:

- **dict/list**: Check for caching, use weak references
- **Tensor**: Ensure tensors are moved to CPU or deleted
- **function/method**: Check for lambda accumulation

#### For Consistent Memory Growth

If memory grows consistently:

1. Review object lifecycle
2. Check for circular references
3. Ensure proper cleanup in finally blocks
4. Use weak references for caches

#### For VRAM Issues

If VRAM exceeds 8GB:

1. **Reduce batch size**
   ```python
   training_config = TrainingConfig(
       batch_size=16  # Reduce from 32
   )
   ```

2. **Enable gradient checkpointing**
   ```python
   model_config = ModelConfig(
       use_gradient_checkpointing=True
   )
   ```

3. **Use mixed precision**
   ```python
   model_config = ModelConfig(
       use_mixed_precision=True
   )
   ```

4. **Reduce model size**
   ```python
   model_config = ModelConfig(
       hidden_dim=256,  # Reduce from 512
       num_transformer_layers=4  # Reduce from 6
   )
   ```

## VRAM Monitoring

### Real-time VRAM Monitoring

The system includes built-in VRAM monitoring:

```python
from src.ai.network import MemoryMonitor

monitor = MemoryMonitor()
monitor.start()

# Your code here

stats = monitor.get_stats()
print(f"Peak VRAM: {stats['peak_allocated_gb']:.2f} GB")
print(f"Within limit: {stats['within_8gb_limit']}")

monitor.stop()
```

### VRAM Compliance Check

Ensure VRAM usage stays below 8GB (Requirement 9.2):

```bash
# Run profiling
python scripts/memory_profiler.py --mode inference

# Check report
cat profiling_results/memory_profile_*_summary.txt | grep "Within 8GB limit"
```

Expected output:
```
Within 8GB limit: YES ✓
```

### VRAM Optimization Techniques

1. **Gradient Checkpointing**: Trades computation for memory
   - Saves ~40% VRAM
   - Increases training time by ~20%

2. **Mixed Precision (FP16)**: Uses 16-bit floats
   - Saves ~50% VRAM
   - Minimal accuracy impact

3. **Model Sharding**: Splits model across devices
   - For very large models
   - Requires multiple GPUs

4. **Batch Size Reduction**: Smaller batches
   - Linear VRAM reduction
   - May affect convergence

## Troubleshooting

### Issue: High Memory Usage

**Symptoms:**
- RAM usage > 4GB for small projects
- System becomes slow

**Solutions:**
1. Check for memory leaks using leak detector
2. Reduce batch size
3. Clear caches regularly
4. Use streaming for large files

### Issue: VRAM Exceeds 8GB

**Symptoms:**
- CUDA out of memory errors
- `within_8gb_limit: false` in reports

**Solutions:**
1. Enable gradient checkpointing
2. Enable mixed precision
3. Reduce batch size
4. Reduce model size
5. Use CPU fallback mode

### Issue: Memory Leak Detected

**Symptoms:**
- Memory grows over time
- System crashes after long runs

**Solutions:**
1. Review leak detection report
2. Check for circular references
3. Ensure proper cleanup
4. Use weak references for caches
5. Add explicit `del` statements

### Issue: Slow Garbage Collection

**Symptoms:**
- Periodic freezes
- High CPU usage

**Solutions:**
1. Reduce object creation
2. Use object pooling
3. Disable automatic GC during critical sections
4. Manually trigger GC at appropriate times

## Best Practices

### Development

1. **Profile Early**: Run profiling during development
2. **Set Baselines**: Establish memory usage baselines
3. **Monitor Trends**: Track memory usage over time
4. **Test Limits**: Test with large projects

### Production

1. **Enable Monitoring**: Use built-in memory monitoring
2. **Set Alerts**: Alert on high memory usage
3. **Regular Profiling**: Profile periodically
4. **Log Memory Stats**: Include in application logs

### Code Review

1. **Check Cleanup**: Ensure proper resource cleanup
2. **Review Caching**: Check cache size limits
3. **Verify Context Managers**: Use for resource management
4. **Test Memory**: Include memory tests in CI/CD

## Example Workflow

### Complete Profiling Workflow

```bash
# 1. Profile analysis
python scripts/memory_profiler.py \
    --mode analysis \
    --project-path examples/sample_project

# 2. Check for leaks
python scripts/memory_leak_detector.py \
    --mode analysis \
    --iterations 100

# 3. Profile inference
python scripts/memory_profiler.py \
    --mode inference

# 4. Check VRAM compliance
cat profiling_results/memory_profile_*_summary.txt | grep "VRAM"

# 5. Review recommendations
cat profiling_results/memory_leak_report_*_summary.txt
```

### Continuous Monitoring

```python
# In your application
from src.ai.network import MemoryMonitor

monitor = MemoryMonitor()
monitor.start()

try:
    # Your analysis code
    result = analyze_project(project_path)
finally:
    stats = monitor.get_stats()
    
    # Log stats
    logger.info(f"Peak RAM: {stats['peak_ram_mb']:.2f} MB")
    logger.info(f"Peak VRAM: {stats['peak_allocated_gb']:.2f} GB")
    
    # Check compliance
    if not stats['within_8gb_limit']:
        logger.warning("VRAM exceeded 8GB limit!")
    
    monitor.stop()
```

## References

- **Requirement 9.2**: VRAM usage < 8GB
- **Requirement 9.5**: Memory optimization techniques
- Python tracemalloc: https://docs.python.org/3/library/tracemalloc.html
- PyTorch memory management: https://pytorch.org/docs/stable/notes/cuda.html
- psutil documentation: https://psutil.readthedocs.io/

## Support

For issues or questions:
1. Check troubleshooting section
2. Review profiling reports
3. Consult optimization recommendations
4. Check system logs for errors
