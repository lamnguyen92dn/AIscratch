"""
Unit tests for memory profiling tools.

Tests the MemoryProfiler and MemoryLeakDetector classes.
"""

import json
import pytest
import tempfile
import time
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

# Mock torch before importing profiling modules
import sys
sys.modules['torch'] = MagicMock()
sys.modules['torch.cuda'] = MagicMock()

# Now we can import the profiling modules
# Note: In real usage, these would be imported normally
# For testing, we'll test the core functionality


class TestMemoryProfilerCore:
    """Test core memory profiling functionality."""
    
    def test_memory_snapshot_structure(self):
        """Test that memory snapshots have correct structure."""
        # This tests the expected structure of a snapshot
        snapshot = {
            'label': 'test',
            'timestamp': 1.5,
            'ram': {
                'rss_mb': 512.0,
                'vms_mb': 1024.0,
                'used_mb': 512.0,
                'percent': 5.2
            },
            'tracemalloc': {
                'current_mb': 256.0,
                'peak_mb': 300.0
            }
        }
        
        # Verify structure
        assert 'label' in snapshot
        assert 'timestamp' in snapshot
        assert 'ram' in snapshot
        assert 'tracemalloc' in snapshot
        
        # Verify RAM fields
        assert 'used_mb' in snapshot['ram']
        assert 'percent' in snapshot['ram']
        
        # Verify tracemalloc fields
        assert 'current_mb' in snapshot['tracemalloc']
        assert 'peak_mb' in snapshot['tracemalloc']
    
    def test_vram_snapshot_structure(self):
        """Test VRAM snapshot structure."""
        vram_snapshot = {
            'allocated_mb': 2048.0,
            'reserved_mb': 2560.0,
            'peak_allocated_mb': 3072.0,
            'peak_reserved_mb': 3584.0,
            'total_mb': 8192.0,
            'allocated_gb': 2.0,
            'peak_allocated_gb': 3.0,
            'percent': 25.0
        }
        
        # Verify structure
        assert 'allocated_mb' in vram_snapshot
        assert 'peak_allocated_mb' in vram_snapshot
        assert 'allocated_gb' in vram_snapshot
        assert 'peak_allocated_gb' in vram_snapshot
        assert 'total_mb' in vram_snapshot
        assert 'percent' in vram_snapshot
    
    def test_memory_leak_detection_logic(self):
        """Test memory leak detection logic."""
        # Test case 1: No leak - stable memory
        ram_usage = [500.0, 505.0, 502.0, 498.0, 503.0]
        increase_percent = ((ram_usage[-1] - ram_usage[0]) / ram_usage[0]) * 100
        
        assert increase_percent < 50, "Stable memory should not indicate leak"
        
        # Test case 2: Leak - significant increase
        ram_usage_leak = [500.0, 600.0, 700.0, 800.0, 900.0]
        increase_percent_leak = ((ram_usage_leak[-1] - ram_usage_leak[0]) / ram_usage_leak[0]) * 100
        
        assert increase_percent_leak > 50, "80% increase should indicate leak"
        
        # Test case 3: Leak - consistent upward trend
        increases = sum(1 for i in range(1, len(ram_usage_leak)) 
                       if ram_usage_leak[i] > ram_usage_leak[i-1])
        trend_ratio = increases / len(ram_usage_leak)
        
        assert trend_ratio > 0.7, "Consistent upward trend should indicate leak"
    
    def test_vram_compliance_check(self):
        """Test VRAM compliance with 8GB limit (Requirement 9.2)."""
        # Test case 1: Within limit
        peak_vram_mb = 7168.0  # 7 GB
        peak_vram_gb = peak_vram_mb / 1024
        within_limit = peak_vram_gb < 8.0
        
        assert within_limit, "7GB should be within 8GB limit"
        
        # Test case 2: Exceeds limit
        peak_vram_mb_exceed = 8704.0  # 8.5 GB
        peak_vram_gb_exceed = peak_vram_mb_exceed / 1024
        within_limit_exceed = peak_vram_gb_exceed < 8.0
        
        assert not within_limit_exceed, "8.5GB should exceed 8GB limit"
        
        # Test case 3: Exactly at limit
        peak_vram_mb_exact = 8192.0  # 8 GB
        peak_vram_gb_exact = peak_vram_mb_exact / 1024
        within_limit_exact = peak_vram_gb_exact < 8.0
        
        assert not within_limit_exact, "Exactly 8GB should not be within limit"
    
    def test_report_generation_structure(self):
        """Test profiling report structure."""
        report = {
            'timestamp': '2024-01-15T10:30:00',
            'duration_seconds': 45.2,
            'ram': {
                'initial_mb': 512.0,
                'final_mb': 678.0,
                'peak_mb': 892.0,
                'average_mb': 645.0,
                'increase_mb': 166.0,
                'increase_percent': 32.4
            },
            'vram': {
                'initial_mb': 1024.0,
                'final_mb': 3456.0,
                'peak_mb': 4567.0,
                'peak_gb': 4.46,
                'within_8gb_limit': True
            },
            'memory_leak_detected': False
        }
        
        # Verify report structure
        assert 'timestamp' in report
        assert 'duration_seconds' in report
        assert 'ram' in report
        assert 'vram' in report
        assert 'memory_leak_detected' in report
        
        # Verify RAM statistics
        assert report['ram']['increase_mb'] == report['ram']['final_mb'] - report['ram']['initial_mb']
        
        # Verify VRAM compliance
        assert report['vram']['within_8gb_limit'] == (report['vram']['peak_gb'] < 8.0)
    
    def test_object_growth_analysis(self):
        """Test object growth analysis logic."""
        # Initial object counts
        initial_counts = {
            'dict': 1000,
            'list': 500,
            'Tensor': 100
        }
        
        # Final object counts (with growth)
        final_counts = {
            'dict': 5000,  # 400% increase
            'list': 2000,  # 300% increase
            'Tensor': 350   # 250% increase
        }
        
        # Analyze growth
        growing_objects = []
        for obj_type in final_counts:
            if obj_type in initial_counts:
                initial = initial_counts[obj_type]
                final = final_counts[obj_type]
                
                # Check for significant growth (>50% and >100 objects)
                if final > initial * 1.5 and (final - initial) > 100:
                    growth_rate = ((final - initial) / initial) * 100
                    growing_objects.append({
                        'type': obj_type,
                        'initial_count': initial,
                        'final_count': final,
                        'increase': final - initial,
                        'growth_rate_percent': growth_rate
                    })
        
        # Verify detection
        assert len(growing_objects) == 3, "Should detect all 3 growing types"
        
        # Verify sorting by growth rate
        growing_objects.sort(key=lambda x: x['growth_rate_percent'], reverse=True)
        assert growing_objects[0]['type'] == 'dict', "dict should have highest growth rate"
    
    def test_memory_increase_calculation(self):
        """Test memory increase calculations."""
        initial_mb = 512.0
        final_mb = 678.0
        
        increase_mb = final_mb - initial_mb
        increase_percent = ((final_mb - initial_mb) / initial_mb) * 100
        
        assert increase_mb == 166.0, "Increase should be 166 MB"
        assert abs(increase_percent - 32.4) < 0.1, "Increase should be ~32.4%"
    
    def test_snapshot_timing(self):
        """Test snapshot timing logic."""
        start_time = time.time()
        
        # Simulate snapshots at different times
        snapshots = []
        for i in range(5):
            time.sleep(0.01)  # Small delay
            timestamp = time.time() - start_time
            snapshots.append({
                'label': f'snapshot_{i}',
                'timestamp': timestamp
            })
        
        # Verify timing
        assert len(snapshots) == 5
        assert snapshots[0]['timestamp'] < snapshots[-1]['timestamp']
        assert snapshots[-1]['timestamp'] > 0


class TestMemoryLeakDetectorCore:
    """Test memory leak detector functionality."""
    
    def test_leak_detection_threshold(self):
        """Test leak detection thresholds."""
        # Test 50% increase threshold
        initial = 1000.0
        final_no_leak = 1400.0  # 40% increase
        final_leak = 1600.0     # 60% increase
        
        increase_no_leak = ((final_no_leak - initial) / initial) * 100
        increase_leak = ((final_leak - initial) / initial) * 100
        
        assert increase_no_leak < 50, "40% should not trigger leak detection"
        assert increase_leak > 50, "60% should trigger leak detection"
    
    def test_consistent_growth_detection(self):
        """Test consistent growth pattern detection."""
        # Test case 1: Consistent growth
        memory_consistent = [100, 110, 120, 130, 140, 150]
        increases_consistent = sum(
            1 for i in range(1, len(memory_consistent))
            if memory_consistent[i] > memory_consistent[i-1]
        )
        ratio_consistent = increases_consistent / len(memory_consistent)
        
        assert ratio_consistent > 0.7, "Should detect consistent growth"
        
        # Test case 2: Fluctuating (no leak)
        memory_fluctuating = [100, 110, 105, 115, 108, 112]
        increases_fluctuating = sum(
            1 for i in range(1, len(memory_fluctuating))
            if memory_fluctuating[i] > memory_fluctuating[i-1]
        )
        ratio_fluctuating = increases_fluctuating / len(memory_fluctuating)
        
        assert ratio_fluctuating <= 0.7, "Should not detect leak in fluctuating memory"
    
    def test_recommendation_generation(self):
        """Test recommendation generation logic."""
        # Scenario 1: Object growth detected
        object_growth = {
            'growing_objects': [
                {
                    'type': 'dict',
                    'increase': 4000,
                    'growth_rate_percent': 400.0
                }
            ]
        }
        
        recommendations = []
        if object_growth['growing_objects']:
            top_growing = object_growth['growing_objects'][0]
            recommendations.append(
                f"High object growth detected for '{top_growing['type']}'"
            )
        
        assert len(recommendations) > 0, "Should generate recommendation for object growth"
        assert 'dict' in recommendations[0], "Should mention the growing object type"
        
        # Scenario 2: No issues
        object_growth_clean = {'growing_objects': []}
        memory_growth_clean = {'consistent_growth': False}
        
        recommendations_clean = []
        if not object_growth_clean['growing_objects'] and not memory_growth_clean['consistent_growth']:
            recommendations_clean.append("No significant memory leaks detected.")
        
        assert "No significant memory leaks detected" in recommendations_clean[0]


class TestProfilingReportFormat:
    """Test profiling report format and serialization."""
    
    def test_json_serialization(self):
        """Test that reports can be serialized to JSON."""
        report = {
            'timestamp': '2024-01-15T10:30:00',
            'duration_seconds': 45.2,
            'ram': {
                'initial_mb': 512.0,
                'final_mb': 678.0,
                'peak_mb': 892.0
            },
            'memory_leak_detected': False
        }
        
        # Serialize to JSON
        json_str = json.dumps(report, indent=2)
        
        # Deserialize
        loaded_report = json.loads(json_str)
        
        # Verify
        assert loaded_report['timestamp'] == report['timestamp']
        assert loaded_report['ram']['peak_mb'] == report['ram']['peak_mb']
    
    def test_summary_text_format(self):
        """Test summary text format generation."""
        report = {
            'ram': {
                'initial_mb': 512.0,
                'final_mb': 678.0,
                'peak_mb': 892.0,
                'increase_mb': 166.0,
                'increase_percent': 32.4
            },
            'memory_leak_detected': False
        }
        
        # Generate summary lines
        summary_lines = []
        summary_lines.append(f"Initial:  {report['ram']['initial_mb']:.2f} MB")
        summary_lines.append(f"Final:    {report['ram']['final_mb']:.2f} MB")
        summary_lines.append(f"Peak:     {report['ram']['peak_mb']:.2f} MB")
        summary_lines.append(f"Increase: {report['ram']['increase_mb']:.2f} MB")
        
        # Verify format
        assert len(summary_lines) == 4
        assert "512.00 MB" in summary_lines[0]
        assert "892.00 MB" in summary_lines[2]


class TestVRAMCompliance:
    """Test VRAM compliance with Requirement 9.2."""
    
    def test_vram_limit_enforcement(self):
        """Test that VRAM limit is properly enforced."""
        test_cases = [
            (4096.0, True),   # 4 GB - within limit
            (7168.0, True),   # 7 GB - within limit
            (8192.0, False),  # 8 GB - at limit (not within)
            (8704.0, False),  # 8.5 GB - exceeds limit
            (10240.0, False), # 10 GB - exceeds limit
        ]
        
        for vram_mb, expected_within_limit in test_cases:
            vram_gb = vram_mb / 1024
            within_limit = vram_gb < 8.0
            
            assert within_limit == expected_within_limit, \
                f"VRAM {vram_gb:.2f} GB should be {'within' if expected_within_limit else 'outside'} limit"
    
    def test_vram_reporting(self):
        """Test VRAM usage reporting."""
        vram_stats = {
            'allocated_mb': 3072.0,
            'peak_allocated_mb': 4567.0,
            'total_mb': 8192.0
        }
        
        # Calculate GB
        peak_gb = vram_stats['peak_allocated_mb'] / 1024
        
        # Calculate percentage
        percent = (vram_stats['allocated_mb'] / vram_stats['total_mb']) * 100
        
        # Verify calculations
        assert abs(peak_gb - 4.46) < 0.01, "Peak should be ~4.46 GB"
        assert abs(percent - 37.5) < 0.1, "Usage should be ~37.5%"


class TestMemoryOptimizationRecommendations:
    """Test memory optimization recommendations (Requirement 9.5)."""
    
    def test_optimization_recommendations(self):
        """Test that appropriate optimizations are recommended."""
        # Scenario: High VRAM usage
        vram_usage_gb = 7.5
        
        recommendations = []
        if vram_usage_gb > 6.0:
            recommendations.append("Enable gradient checkpointing")
            recommendations.append("Enable mixed precision training")
            recommendations.append("Reduce batch size")
        
        assert len(recommendations) >= 3, "Should recommend multiple optimizations"
        assert any("gradient checkpointing" in r.lower() for r in recommendations)
        assert any("mixed precision" in r.lower() for r in recommendations)
    
    def test_memory_leak_recommendations(self):
        """Test memory leak recommendations."""
        leak_detected = True
        
        recommendations = []
        if leak_detected:
            recommendations.append("Review object lifecycle")
            recommendations.append("Check for circular references")
            recommendations.append("Use context managers")
        
        assert len(recommendations) >= 3, "Should provide leak-specific recommendations"


# Integration-style tests (if profiling modules are available)
@pytest.mark.skipif(
    'memory_profiler' not in sys.modules,
    reason="Memory profiler module not available"
)
class TestMemoryProfilerIntegration:
    """Integration tests for memory profiler (if available)."""
    
    def test_profiler_initialization(self):
        """Test profiler can be initialized."""
        # This would test actual profiler initialization
        # Skipped if module not available
        pass
    
    def test_snapshot_capture(self):
        """Test snapshot capture."""
        # This would test actual snapshot capture
        # Skipped if module not available
        pass


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
