"""
Memory Leak Detection Script for AI Code Analyzer.

This script uses advanced techniques to detect memory leaks:
- Object growth tracking
- Reference cycle detection
- Memory snapshot comparison
- Garbage collection analysis

Usage:
    python scripts/memory_leak_detector.py --iterations 100 --mode [analysis|inference]
"""

import argparse
import gc
import logging
import sys
import tracemalloc
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Set
import json
from datetime import datetime

import psutil
import torch

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.project_loader import ProjectLoader
from src.core.code_parser import CodeParser
from src.detectors.hybrid_detector import HybridErrorDetector
from src.ai.network import CodeAnalyzerNetwork, ModelConfig

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MemoryLeakDetector:
    """Advanced memory leak detector."""
    
    def __init__(self):
        """Initialize memory leak detector."""
        self.process = psutil.Process()
        self.object_counts: List[Dict[str, int]] = []
        self.memory_snapshots: List[int] = []
        self.tracemalloc_snapshots: List = []
        
    def start_tracking(self):
        """Start tracking memory."""
        logger.info("Starting memory leak detection...")
        
        # Start tracemalloc
        tracemalloc.start()
        
        # Force garbage collection
        gc.collect()
        
        # Take initial snapshot
        self._take_snapshot()
    
    def _take_snapshot(self):
        """Take a memory snapshot."""
        # Force garbage collection before snapshot
        gc.collect()
        
        # Track object counts
        object_counts = defaultdict(int)
        for obj in gc.get_objects():
            obj_type = type(obj).__name__
            object_counts[obj_type] += 1
        
        self.object_counts.append(dict(object_counts))
        
        # Track memory usage
        mem_info = self.process.memory_info()
        self.memory_snapshots.append(mem_info.rss)
        
        # Track tracemalloc snapshot
        snapshot = tracemalloc.take_snapshot()
        self.tracemalloc_snapshots.append(snapshot)
    
    def checkpoint(self):
        """Take a checkpoint snapshot."""
        self._take_snapshot()
    
    def analyze_leaks(self) -> Dict:
        """
        Analyze collected data for memory leaks.
        
        Returns:
            Dictionary with leak analysis results
        """
        logger.info("Analyzing memory leaks...")
        
        if len(self.object_counts) < 2:
            logger.warning("Not enough snapshots for analysis")
            return {}
        
        # Analyze object growth
        object_growth = self._analyze_object_growth()
        
        # Analyze memory growth
        memory_growth = self._analyze_memory_growth()
        
        # Analyze tracemalloc differences
        tracemalloc_diff = self._analyze_tracemalloc()
        
        # Detect reference cycles
        reference_cycles = self._detect_reference_cycles()
        
        # Determine if leak exists
        leak_detected = (
            len(object_growth['growing_objects']) > 0 or
            memory_growth['consistent_growth'] or
            len(reference_cycles) > 0
        )
        
        report = {
            'leak_detected': leak_detected,
            'object_growth': object_growth,
            'memory_growth': memory_growth,
            'tracemalloc_diff': tracemalloc_diff,
            'reference_cycles': reference_cycles,
            'recommendations': self._generate_recommendations(
                object_growth, memory_growth, reference_cycles
            )
        }
        
        return report
    
    def _analyze_object_growth(self) -> Dict:
        """Analyze object count growth."""
        if len(self.object_counts) < 2:
            return {'growing_objects': []}
        
        # Compare first and last snapshots
        first = self.object_counts[0]
        last = self.object_counts[-1]
        
        growing_objects = []
        
        for obj_type in last:
            if obj_type not in first:
                continue
            
            initial_count = first[obj_type]
            final_count = last[obj_type]
            
            # Check for significant growth (>50% increase and >100 objects)
            if final_count > initial_count * 1.5 and (final_count - initial_count) > 100:
                growth_rate = ((final_count - initial_count) / initial_count) * 100
                growing_objects.append({
                    'type': obj_type,
                    'initial_count': initial_count,
                    'final_count': final_count,
                    'increase': final_count - initial_count,
                    'growth_rate_percent': growth_rate
                })
        
        # Sort by growth rate
        growing_objects.sort(key=lambda x: x['growth_rate_percent'], reverse=True)
        
        return {
            'growing_objects': growing_objects[:10],  # Top 10
            'total_growing_types': len(growing_objects)
        }
    
    def _analyze_memory_growth(self) -> Dict:
        """Analyze memory usage growth."""
        if len(self.memory_snapshots) < 2:
            return {'consistent_growth': False}
        
        initial_memory = self.memory_snapshots[0]
        final_memory = self.memory_snapshots[-1]
        peak_memory = max(self.memory_snapshots)
        
        # Calculate growth
        memory_increase = final_memory - initial_memory
        memory_increase_mb = memory_increase / 1024**2
        growth_rate = (memory_increase / initial_memory) * 100 if initial_memory > 0 else 0
        
        # Check for consistent growth (monotonic increase)
        increases = sum(
            1 for i in range(1, len(self.memory_snapshots))
            if self.memory_snapshots[i] > self.memory_snapshots[i-1]
        )
        consistent_growth = increases > len(self.memory_snapshots) * 0.7
        
        return {
            'initial_mb': initial_memory / 1024**2,
            'final_mb': final_memory / 1024**2,
            'peak_mb': peak_memory / 1024**2,
            'increase_mb': memory_increase_mb,
            'growth_rate_percent': growth_rate,
            'consistent_growth': consistent_growth,
            'snapshots': len(self.memory_snapshots)
        }
    
    def _analyze_tracemalloc(self) -> Dict:
        """Analyze tracemalloc snapshots."""
        if len(self.tracemalloc_snapshots) < 2:
            return {'top_allocations': []}
        
        # Compare first and last snapshots
        first = self.tracemalloc_snapshots[0]
        last = self.tracemalloc_snapshots[-1]
        
        # Get top differences
        top_stats = last.compare_to(first, 'lineno')
        
        top_allocations = []
        for stat in top_stats[:10]:
            top_allocations.append({
                'file': stat.traceback.format()[0] if stat.traceback else 'unknown',
                'size_diff_mb': stat.size_diff / 1024**2,
                'count_diff': stat.count_diff
            })
        
        return {
            'top_allocations': top_allocations
        }
    
    def _detect_reference_cycles(self) -> List[Dict]:
        """Detect reference cycles that might prevent garbage collection."""
        gc.collect()
        
        # Get objects that couldn't be collected
        garbage = gc.garbage
        
        cycles = []
        for obj in garbage[:10]:  # Limit to 10
            cycles.append({
                'type': type(obj).__name__,
                'repr': repr(obj)[:100]  # Truncate
            })
        
        return cycles
    
    def _generate_recommendations(
        self,
        object_growth: Dict,
        memory_growth: Dict,
        reference_cycles: List
    ) -> List[str]:
        """Generate recommendations based on analysis."""
        recommendations = []
        
        # Check object growth
        if object_growth['growing_objects']:
            top_growing = object_growth['growing_objects'][0]
            recommendations.append(
                f"High object growth detected for '{top_growing['type']}' "
                f"({top_growing['increase']} objects, {top_growing['growth_rate_percent']:.1f}% increase). "
                f"Check for object caching or accumulation."
            )
        
        # Check memory growth
        if memory_growth['consistent_growth']:
            recommendations.append(
                f"Consistent memory growth detected ({memory_growth['increase_mb']:.2f} MB increase). "
                f"Review memory allocation patterns and ensure proper cleanup."
            )
        
        # Check reference cycles
        if reference_cycles:
            recommendations.append(
                f"Reference cycles detected ({len(reference_cycles)} objects). "
                f"Review object relationships and consider using weak references."
            )
        
        # General recommendations
        if not recommendations:
            recommendations.append("No significant memory leaks detected.")
        else:
            recommendations.append("Consider using context managers and explicit cleanup.")
            recommendations.append("Review object lifecycle and ensure proper disposal.")
        
        return recommendations
    
    def save_report(self, report: Dict, output_dir: str = "profiling_results"):
        """Save leak detection report."""
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save JSON report
        json_file = output_path / f"memory_leak_report_{timestamp}.json"
        with open(json_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        logger.info(f"Report saved to: {json_file}")
        
        # Save human-readable summary
        summary_file = output_path / f"memory_leak_report_{timestamp}_summary.txt"
        self._save_summary(report, summary_file)
    
    def _save_summary(self, report: Dict, filename: Path):
        """Save human-readable summary."""
        with open(filename, 'w') as f:
            f.write("=" * 80 + "\n")
            f.write("MEMORY LEAK DETECTION REPORT\n")
            f.write("=" * 80 + "\n\n")
            
            # Overall result
            if report['leak_detected']:
                f.write("⚠️  MEMORY LEAK DETECTED\n\n")
            else:
                f.write("✓ No significant memory leaks detected\n\n")
            
            # Object growth
            f.write("OBJECT GROWTH ANALYSIS:\n")
            f.write("-" * 40 + "\n")
            object_growth = report['object_growth']
            if object_growth['growing_objects']:
                f.write(f"Found {object_growth['total_growing_types']} growing object types\n\n")
                f.write("Top growing objects:\n")
                for obj in object_growth['growing_objects'][:5]:
                    f.write(f"  - {obj['type']}: {obj['initial_count']} → {obj['final_count']} ")
                    f.write(f"(+{obj['increase']}, {obj['growth_rate_percent']:.1f}%)\n")
            else:
                f.write("No significant object growth detected\n")
            f.write("\n")
            
            # Memory growth
            f.write("MEMORY GROWTH ANALYSIS:\n")
            f.write("-" * 40 + "\n")
            memory_growth = report['memory_growth']
            f.write(f"Initial:  {memory_growth['initial_mb']:.2f} MB\n")
            f.write(f"Final:    {memory_growth['final_mb']:.2f} MB\n")
            f.write(f"Peak:     {memory_growth['peak_mb']:.2f} MB\n")
            f.write(f"Increase: {memory_growth['increase_mb']:.2f} MB ")
            f.write(f"({memory_growth['growth_rate_percent']:.1f}%)\n")
            f.write(f"Consistent growth: {'YES' if memory_growth['consistent_growth'] else 'NO'}\n\n")
            
            # Reference cycles
            f.write("REFERENCE CYCLES:\n")
            f.write("-" * 40 + "\n")
            cycles = report['reference_cycles']
            if cycles:
                f.write(f"Found {len(cycles)} reference cycles\n")
                for cycle in cycles:
                    f.write(f"  - {cycle['type']}: {cycle['repr']}\n")
            else:
                f.write("No reference cycles detected\n")
            f.write("\n")
            
            # Recommendations
            f.write("RECOMMENDATIONS:\n")
            f.write("-" * 40 + "\n")
            for i, rec in enumerate(report['recommendations'], 1):
                f.write(f"{i}. {rec}\n")
        
        logger.info(f"Summary saved to: {filename}")


def test_analysis_leak(detector: MemoryLeakDetector, iterations: int = 100):
    """
    Test for memory leaks in analysis workflow.
    
    Args:
        detector: MemoryLeakDetector instance
        iterations: Number of iterations to run
    """
    logger.info(f"Testing analysis workflow for leaks ({iterations} iterations)...")
    
    detector.start_tracking()
    
    # Create test project
    test_code = """
def example_function():
    x = 10
    y = 20
    return x + y

class ExampleClass:
    def __init__(self):
        self.value = 42
"""
    
    for i in range(iterations):
        try:
            # Simulate analysis
            loader = ProjectLoader()
            parser = CodeParser()
            detector_obj = HybridErrorDetector()
            
            # Parse code
            ast = parser.parse_code(test_code, 'python')
            
            # Detect errors
            errors = detector_obj.detect_errors('test.py', test_code, 'python')
            
            # Take checkpoint every 10 iterations
            if (i + 1) % 10 == 0:
                detector.checkpoint()
                logger.info(f"Completed {i + 1}/{iterations} iterations")
        
        except Exception as e:
            logger.warning(f"Error in iteration {i}: {e}")
    
    # Final checkpoint
    detector.checkpoint()
    
    # Analyze leaks
    report = detector.analyze_leaks()
    detector.save_report(report)
    
    return report


def test_inference_leak(detector: MemoryLeakDetector, iterations: int = 100):
    """
    Test for memory leaks in model inference.
    
    Args:
        detector: MemoryLeakDetector instance
        iterations: Number of iterations to run
    """
    logger.info(f"Testing model inference for leaks ({iterations} iterations)...")
    
    detector.start_tracking()
    
    # Create model
    config = ModelConfig(
        embedding_dim=256,
        hidden_dim=512,
        num_gnn_layers=4,
        num_transformer_layers=6
    )
    
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    model = CodeAnalyzerNetwork(config).to(device)
    model.eval()
    
    for i in range(iterations):
        try:
            with torch.no_grad():
                # Create dummy input
                batch_size = 4
                num_nodes = 50
                
                node_features = torch.randn(batch_size, num_nodes, config.embedding_dim).to(device)
                adjacency_matrix = torch.randint(0, 2, (batch_size, num_nodes, num_nodes)).float().to(device)
                sequence = torch.randn(batch_size, num_nodes, config.embedding_dim).to(device)
                
                # Forward pass
                outputs = model(node_features, adjacency_matrix, sequence)
                
                # Clear cache
                if device.type == 'cuda':
                    torch.cuda.empty_cache()
            
            # Take checkpoint every 10 iterations
            if (i + 1) % 10 == 0:
                detector.checkpoint()
                logger.info(f"Completed {i + 1}/{iterations} iterations")
        
        except Exception as e:
            logger.warning(f"Error in iteration {i}: {e}")
    
    # Final checkpoint
    detector.checkpoint()
    
    # Analyze leaks
    report = detector.analyze_leaks()
    detector.save_report(report)
    
    return report


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Memory leak detection for AI Code Analyzer")
    parser.add_argument(
        '--mode',
        choices=['analysis', 'inference'],
        required=True,
        help='Testing mode'
    )
    parser.add_argument(
        '--iterations',
        type=int,
        default=100,
        help='Number of iterations to run'
    )
    parser.add_argument(
        '--output-dir',
        type=str,
        default='profiling_results',
        help='Output directory for reports'
    )
    
    args = parser.parse_args()
    
    # Create detector
    detector = MemoryLeakDetector()
    
    # Run leak detection
    if args.mode == 'analysis':
        report = test_analysis_leak(detector, iterations=args.iterations)
    elif args.mode == 'inference':
        report = test_inference_leak(detector, iterations=args.iterations)
    
    # Print summary
    if report['leak_detected']:
        logger.warning("⚠️  Memory leak detected!")
        logger.warning("See report for details and recommendations")
    else:
        logger.info("✓ No significant memory leaks detected")
    
    logger.info("Leak detection complete!")


if __name__ == '__main__':
    main()
