# Memory Profiling Quick Start Guide

Quick reference for running memory profiling and leak detection.

## Prerequisites

```bash
# Install dependencies (if not already installed)
pip install psutil memory_profiler
```

## Quick Commands

### 1. Profile Project Analysis

```bash
# Profile a real project
python scripts/memory_profiler.py \
    --mode analysis \
    --project-path /path/to/your/project

# Example with sample project
python scripts/memory_profiler.py \
    --mode analysis \
    --project-path examples/sample_project
```

### 2. Profile Model Inference

```bash
python scripts/memory_profiler.py --mode inference
```

### 3. Profile Model Training

```bash
python scripts/memory_profiler.py --mode training --epochs 5
```

### 4. Detect Memory Leaks (Analysis)

```bash
python scripts/memory_leak_detector.py \
    --mode analysis \
    --iterations 100
```

### 5. Detect Memory Leaks (Inference)

```bash
python scripts/memory_leak_detector.py \
    --mode inference \
    --iterations 100
```

## Check Results

### View Summary

```bash
# Latest profiling summary
cat profiling_results/memory_profile_*_summary.txt | tail -50

# Latest leak detection summary
cat profiling_results/memory_leak_report_*_summary.txt | tail -50
```

### Check VRAM Compliance

```bash
# Check if VRAM is within 8GB limit (Requirement 9.2)
cat profiling_results/memory_profile_*_summary.txt | grep "Within 8GB limit"
```

Expected: `Within 8GB limit: YES ✓`

### Check for Memory Leaks

```bash
# Check leak detection result
cat profiling_results/memory_leak_report_*_summary.txt | head -10
```

Expected: `✓ No significant memory leaks detected`

## Common Options

### Custom Output Directory

```bash
python scripts/memory_profiler.py \
    --mode analysis \
    --project-path /path/to/project \
    --output-dir my_profiling_results
```

### More Iterations for Leak Detection

```bash
python scripts/memory_leak_detector.py \
    --mode analysis \
    --iterations 200
```

### Longer Training Profile

```bash
python scripts/memory_profiler.py \
    --mode training \
    --epochs 10
```

## Interpreting Results

### Good Results

```
RAM USAGE:
  Peak:     892.50 MB
  Increase: 45.20 MB (5.3%)

VRAM USAGE (GPU):
  Peak:     4567.80 MB (4.46 GB)
  Within 8GB limit: YES ✓

MEMORY LEAK DETECTION:
  ✓ No memory leak detected
```

### Warning Signs

```
RAM USAGE:
  Peak:     2048.50 MB
  Increase: 512.80 MB (33.4%)  ⚠️ High increase

VRAM USAGE (GPU):
  Peak:     8567.80 MB (8.37 GB)  ⚠️ Exceeds 8GB
  Within 8GB limit: NO ✗

MEMORY LEAK DETECTION:
  ⚠️  POTENTIAL MEMORY LEAK DETECTED
```

## Quick Fixes

### If VRAM Exceeds 8GB

1. Enable gradient checkpointing in model config
2. Enable mixed precision training
3. Reduce batch size
4. Reduce model size

### If Memory Leak Detected

1. Review leak detection report recommendations
2. Check for circular references
3. Ensure proper cleanup (use context managers)
4. Clear caches regularly

### If High Memory Usage

1. Reduce batch size
2. Process files in smaller chunks
3. Clear GPU cache: `torch.cuda.empty_cache()`
4. Force garbage collection: `gc.collect()`

## Automated Testing

### Run All Profiling Tests

```bash
# Create a test script
cat > run_all_profiling.sh << 'EOF'
#!/bin/bash

echo "Running memory profiling tests..."

# Profile inference
echo "1. Profiling inference..."
python scripts/memory_profiler.py --mode inference

# Detect inference leaks
echo "2. Detecting inference leaks..."
python scripts/memory_leak_detector.py --mode inference --iterations 50

# Profile analysis (if sample project exists)
if [ -d "examples/sample_project" ]; then
    echo "3. Profiling analysis..."
    python scripts/memory_profiler.py --mode analysis --project-path examples/sample_project
    
    echo "4. Detecting analysis leaks..."
    python scripts/memory_leak_detector.py --mode analysis --iterations 50
fi

echo "Profiling complete! Check profiling_results/ for reports."
EOF

chmod +x run_all_profiling.sh
./run_all_profiling.sh
```

## Integration with CI/CD

### GitHub Actions Example

```yaml
# .github/workflows/memory-profiling.yml
name: Memory Profiling

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

jobs:
  profile:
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
        pip install psutil memory_profiler
    
    - name: Run memory profiling
      run: |
        cd backend
        python scripts/memory_profiler.py --mode inference
    
    - name: Check VRAM compliance
      run: |
        cd backend
        if grep -q "Within 8GB limit: NO" profiling_results/memory_profile_*_summary.txt; then
          echo "ERROR: VRAM exceeds 8GB limit"
          exit 1
        fi
    
    - name: Detect memory leaks
      run: |
        cd backend
        python scripts/memory_leak_detector.py --mode inference --iterations 50
    
    - name: Check for leaks
      run: |
        cd backend
        if grep -q "MEMORY LEAK DETECTED" profiling_results/memory_leak_report_*_summary.txt; then
          echo "WARNING: Memory leak detected"
          cat profiling_results/memory_leak_report_*_summary.txt
        fi
    
    - name: Upload profiling results
      uses: actions/upload-artifact@v3
      with:
        name: profiling-results
        path: backend/profiling_results/
```

## Monitoring in Production

### Add to Application

```python
# In your main application
from src.ai.network import MemoryMonitor
import logging

logger = logging.getLogger(__name__)

def analyze_with_monitoring(project_path):
    monitor = MemoryMonitor()
    monitor.start()
    
    try:
        result = analyze_project(project_path)
        return result
    finally:
        stats = monitor.get_stats()
        
        # Log memory stats
        logger.info(f"Analysis complete - Peak RAM: {stats['peak_ram_mb']:.2f} MB")
        
        if monitor.has_gpu:
            logger.info(f"Peak VRAM: {stats['peak_allocated_gb']:.2f} GB")
            
            if not stats['within_8gb_limit']:
                logger.warning("⚠️  VRAM exceeded 8GB limit!")
        
        monitor.stop()
```

## Troubleshooting

### Script Not Found

```bash
# Make sure you're in the backend directory
cd backend
python scripts/memory_profiler.py --mode inference
```

### Import Errors

```bash
# Install missing dependencies
pip install psutil memory_profiler tracemalloc

# Or install all dev dependencies
pip install -r requirements-dev.txt
```

### No GPU Detected

If you see "No GPU detected, CPU-only profiling":
- This is normal if you don't have a GPU
- VRAM profiling will be skipped
- RAM profiling will still work

### Permission Errors

```bash
# Create output directory
mkdir -p profiling_results
chmod 755 profiling_results
```

## Next Steps

1. **Review full documentation**: See `MEMORY_PROFILING.md`
2. **Set up monitoring**: Add memory monitoring to your application
3. **Automate profiling**: Add to CI/CD pipeline
4. **Regular checks**: Profile periodically during development

## Support

For detailed information, see:
- `MEMORY_PROFILING.md` - Complete profiling guide
- `scripts/memory_profiler.py` - Profiler source code
- `scripts/memory_leak_detector.py` - Leak detector source code
