"""
Memory Profiling Script for AI Code Analyzer.

This script provides comprehensive memory profiling including:
- Memory usage during analysis
- Memory leak detection
- VRAM usage monitoring
- Memory allocation patterns
- Peak memory tracking

Usage:
    python scripts/memory_profiler.py --mode [analysis|training|inference] --project-path <path>
"""

import argparse
import gc
import logging
import os
import sys
import time
import tracemalloc
from pathlib import Path
from typing import Dict, List, Optional, Tuple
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
from src.ai.training import AdvancedTrainingPipeline, TrainingConfig

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MemoryProfiler:
    """Comprehensive memory profiler for the AI Code Analyzer."""
    
    def __init__(self, output_dir: str = "profiling_results"):
        """
        Initialize memory profiler.
        
        Args:
            output_dir: Directory to save profiling results
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        self.process = psutil.Process()
        self.snapshots: List[Dict] = []
        self.start_time = None
        
        # GPU availability
        self.has_gpu = torch.cuda.is_available()
        if self.has_gpu:
            logger.info(f"GPU detected: {torch.cuda.get_device_name(0)}")
            logger.info(f"Total VRAM: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.2f} GB")
        else:
            logger.info("No GPU detected, CPU-only profiling")
    
    def start_profiling(self):
        """Start memory profiling."""
        logger.info("Starting memory profiling...")
        
        # Start tracemalloc for Python memory tracking
        tracemalloc.start()
        
        # Record start time
        self.start_time = time.time()
        
        # Clear GPU cache if available
        if self.has_gpu:
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats()
        
        # Force garbage collection
        gc.collect()
        
        # Take initial snapshot
        self._take_snapshot("start")
    
    def _take_snapshot(self, label: str):
        """
        Take a memory snapshot.
        
        Args:
            label: Label for this snapshot
        """
        snapshot = {
            'label': label,
            'timestamp': time.time() - self.start_time if self.start_time else 0,
            'ram': self._get_ram_usage(),
            'tracemalloc': self._get_tracemalloc_stats(),
        }
        
        if self.has_gpu:
            snapshot['vram'] = self._get_vram_usage()
        
        self.snapshots.append(snapshot)
        
        # Log snapshot
        ram_mb = snapshot['ram']['used_mb']
        logger.info(f"[{label}] RAM: {ram_mb:.2f} MB")
        
        if self.has_gpu:
            vram_mb = snapshot['vram']['allocated_mb']
            vram_peak_mb = snapshot['vram']['peak_allocated_mb']
            logger.info(f"[{label}] VRAM: {vram_mb:.2f} MB (Peak: {vram_peak_mb:.2f} MB)")
    
    def _get_ram_usage(self) -> Dict:
        """Get current RAM usage."""
        mem_info = self.process.memory_info()
        
        return {
            'rss_mb': mem_info.rss / 1024**2,  # Resident Set Size
            'vms_mb': mem_info.vms / 1024**2,  # Virtual Memory Size
            'used_mb': mem_info.rss / 1024**2,
            'percent': self.process.memory_percent()
        }
    
    def _get_vram_usage(self) -> Dict:
        """Get current VRAM usage (GPU memory)."""
        if not self.has_gpu:
            return {}
        
        allocated = torch.cuda.memory_allocated() / 1024**2
        reserved = torch.cuda.memory_reserved() / 1024**2
        peak_allocated = torch.cuda.max_memory_allocated() / 1024**2
        peak_reserved = torch.cuda.max_memory_reserved() / 1024**2
        
        total_memory = torch.cuda.get_device_properties(0).total_memory / 1024**2
        
        return {
            'allocated_mb': allocated,
            'reserved_mb': reserved,
            'peak_allocated_mb': peak_allocated,
            'peak_reserved_mb': peak_reserved,
            'total_mb': total_memory,
            'allocated_gb': allocated / 1024,
            'peak_allocated_gb': peak_allocated / 1024,
            'percent': (allocated / total_memory) * 100
        }
    
    def _get_tracemalloc_stats(self) -> Dict:
        """Get tracemalloc statistics."""
        current, peak = tracemalloc.get_traced_memory()
        
        return {
            'current_mb': current / 1024**2,
            'peak_mb': peak / 1024**2
        }
    
    def checkpoint(self, label: str):
        """
        Take a checkpoint snapshot.
        
        Args:
            label: Label for this checkpoint
        """
        self._take_snapshot(label)
    
    def stop_profiling(self) -> Dict:
        """
        Stop profiling and generate report.
        
        Returns:
            Profiling report dictionary
        """
        logger.info("Stopping memory profiling...")
        
        # Take final snapshot
        self._take_snapshot("end")
        
        # Stop tracemalloc
        tracemalloc.stop()
        
        # Generate report
        report = self._generate_report()
        
        # Save report
        self._save_report(report)
        
        return report
    
    def _generate_report(self) -> Dict:
        """Generate profiling report."""
        if not self.snapshots:
            return {}
        
        # Calculate statistics
        ram_usage = [s['ram']['used_mb'] for s in self.snapshots]
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'duration_seconds': self.snapshots[-1]['timestamp'],
            'ram': {
                'initial_mb': ram_usage[0],
                'final_mb': ram_usage[-1],
                'peak_mb': max(ram_usage),
                'average_mb': sum(ram_usage) / len(ram_usage),
                'increase_mb': ram_usage[-1] - ram_usage[0],
                'increase_percent': ((ram_usage[-1] - ram_usage[0]) / ram_usage[0]) * 100 if ram_usage[0] > 0 else 0
            },
            'snapshots': self.snapshots
        }
        
        # Add VRAM statistics if GPU available
        if self.has_gpu and 'vram' in self.snapshots[0]:
            vram_allocated = [s['vram']['allocated_mb'] for s in self.snapshots]
            vram_peak = [s['vram']['peak_allocated_mb'] for s in self.snapshots]
            
            report['vram'] = {
                'initial_mb': vram_allocated[0],
                'final_mb': vram_allocated[-1],
                'peak_mb': max(vram_peak),
                'average_mb': sum(vram_allocated) / len(vram_allocated),
                'increase_mb': vram_allocated[-1] - vram_allocated[0],
                'peak_gb': max(vram_peak) / 1024,
                'within_8gb_limit': max(vram_peak) / 1024 < 8.0
            }
        
        # Memory leak detection
        report['memory_leak_detected'] = self._detect_memory_leak()
        
        return report
    
    def _detect_memory_leak(self) -> bool:
        """
        Detect potential memory leaks.
        
        A memory leak is suspected if:
        1. Memory usage increases by more than 50% from start to end
        2. Memory usage shows consistent upward trend
        
        Returns:
            True if memory leak suspected
        """
        if len(self.snapshots) < 3:
            return False
        
        ram_usage = [s['ram']['used_mb'] for s in self.snapshots]
        
        # Check for significant increase
        increase_percent = ((ram_usage[-1] - ram_usage[0]) / ram_usage[0]) * 100
        if increase_percent > 50:
            logger.warning(f"Potential memory leak: {increase_percent:.1f}% increase")
            return True
        
        # Check for consistent upward trend
        increases = sum(1 for i in range(1, len(ram_usage)) if ram_usage[i] > ram_usage[i-1])
        if increases > len(ram_usage) * 0.7:  # More than 70% of snapshots show increase
            logger.warning("Potential memory leak: consistent upward trend")
            return True
        
        return False
    
    def _save_report(self, report: Dict):
        """Save profiling report to file."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = self.output_dir / f"memory_profile_{timestamp}.json"
        
        with open(filename, 'w') as f:
            json.dump(report, f, indent=2)
        
        logger.info(f"Profiling report saved to: {filename}")
        
        # Also save a human-readable summary
        summary_file = self.output_dir / f"memory_profile_{timestamp}_summary.txt"
        self._save_summary(report, summary_file)
    
    def _save_summary(self, report: Dict, filename: Path):
        """Save human-readable summary."""
        with open(filename, 'w') as f:
            f.write("=" * 80 + "\n")
            f.write("MEMORY PROFILING SUMMARY\n")
            f.write("=" * 80 + "\n\n")
            
            f.write(f"Timestamp: {report['timestamp']}\n")
            f.write(f"Duration: {report['duration_seconds']:.2f} seconds\n\n")
            
            # RAM statistics
            f.write("RAM USAGE:\n")
            f.write("-" * 40 + "\n")
            ram = report['ram']
            f.write(f"  Initial:  {ram['initial_mb']:.2f} MB\n")
            f.write(f"  Final:    {ram['final_mb']:.2f} MB\n")
            f.write(f"  Peak:     {ram['peak_mb']:.2f} MB\n")
            f.write(f"  Average:  {ram['average_mb']:.2f} MB\n")
            f.write(f"  Increase: {ram['increase_mb']:.2f} MB ({ram['increase_percent']:.1f}%)\n\n")
            
            # VRAM statistics
            if 'vram' in report:
                f.write("VRAM USAGE (GPU):\n")
                f.write("-" * 40 + "\n")
                vram = report['vram']
                f.write(f"  Initial:  {vram['initial_mb']:.2f} MB\n")
                f.write(f"  Final:    {vram['final_mb']:.2f} MB\n")
                f.write(f"  Peak:     {vram['peak_mb']:.2f} MB ({vram['peak_gb']:.2f} GB)\n")
                f.write(f"  Average:  {vram['average_mb']:.2f} MB\n")
                f.write(f"  Increase: {vram['increase_mb']:.2f} MB\n")
                f.write(f"  Within 8GB limit: {'YES ✓' if vram['within_8gb_limit'] else 'NO ✗'}\n\n")
            
            # Memory leak detection
            f.write("MEMORY LEAK DETECTION:\n")
            f.write("-" * 40 + "\n")
            if report['memory_leak_detected']:
                f.write("  ⚠️  POTENTIAL MEMORY LEAK DETECTED\n")
            else:
                f.write("  ✓ No memory leak detected\n")
            f.write("\n")
            
            # Snapshots
            f.write("SNAPSHOTS:\n")
            f.write("-" * 40 + "\n")
            for snapshot in report['snapshots']:
                label = snapshot['label']
                timestamp = snapshot['timestamp']
                ram_mb = snapshot['ram']['used_mb']
                
                line = f"  [{timestamp:6.2f}s] {label:20s} RAM: {ram_mb:8.2f} MB"
                
                if 'vram' in snapshot:
                    vram_mb = snapshot['vram']['allocated_mb']
                    line += f"  VRAM: {vram_mb:8.2f} MB"
                
                f.write(line + "\n")
        
        logger.info(f"Summary saved to: {filename}")


def profile_analysis(project_path: str, profiler: MemoryProfiler):
    """
    Profile memory usage during project analysis.
    
    Args:
        project_path: Path to project to analyze
        profiler: MemoryProfiler instance
    """
    logger.info(f"Profiling analysis of project: {project_path}")
    
    profiler.start_profiling()
    
    try:
        # Load project
        profiler.checkpoint("before_load")
        loader = ProjectLoader()
        project = loader.load_folder_project(project_path)
        profiler.checkpoint("after_load")
        
        logger.info(f"Loaded project with {len(project.files)} files")
        
        # Parse code
        profiler.checkpoint("before_parse")
        parser = CodeParser()
        parsed_files = []
        for i, file in enumerate(project.files[:10]):  # Limit to 10 files for profiling
            try:
                ast = parser.parse_file(file.path, file.language)
                parsed_files.append(ast)
                
                if (i + 1) % 5 == 0:
                    profiler.checkpoint(f"parsed_{i+1}_files")
            except Exception as e:
                logger.warning(f"Failed to parse {file.path}: {e}")
        
        profiler.checkpoint("after_parse")
        
        # Initialize detector
        profiler.checkpoint("before_detector_init")
        detector = HybridErrorDetector()
        profiler.checkpoint("after_detector_init")
        
        # Detect errors
        profiler.checkpoint("before_detection")
        all_errors = []
        for i, file in enumerate(project.files[:10]):
            try:
                errors = detector.detect_errors(file.path, file.content, file.language)
                all_errors.extend(errors)
                
                if (i + 1) % 5 == 0:
                    profiler.checkpoint(f"detected_{i+1}_files")
            except Exception as e:
                logger.warning(f"Failed to detect errors in {file.path}: {e}")
        
        profiler.checkpoint("after_detection")
        
        logger.info(f"Detected {len(all_errors)} errors")
        
    except Exception as e:
        logger.error(f"Error during profiling: {e}")
        logger.error(traceback.format_exc())
    
    report = profiler.stop_profiling()
    return report


def profile_model_inference(profiler: MemoryProfiler):
    """
    Profile memory usage during model inference.
    
    Args:
        profiler: MemoryProfiler instance
    """
    logger.info("Profiling model inference")
    
    profiler.start_profiling()
    
    try:
        # Create model
        profiler.checkpoint("before_model_init")
        config = ModelConfig(
            embedding_dim=256,
            hidden_dim=512,
            num_gnn_layers=4,
            num_transformer_layers=6,
            use_gradient_checkpointing=True,
            use_mixed_precision=True
        )
        
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        model = CodeAnalyzerNetwork(config).to(device)
        profiler.checkpoint("after_model_init")
        
        # Create dummy input
        batch_size = 8
        num_nodes = 100
        
        profiler.checkpoint("before_inference")
        
        # Run multiple inference passes
        model.eval()
        with torch.no_grad():
            for i in range(10):
                # Create dummy data
                node_features = torch.randn(batch_size, num_nodes, config.embedding_dim).to(device)
                adjacency_matrix = torch.randint(0, 2, (batch_size, num_nodes, num_nodes)).float().to(device)
                sequence = torch.randn(batch_size, num_nodes, config.embedding_dim).to(device)
                
                # Forward pass
                outputs = model(node_features, adjacency_matrix, sequence)
                
                if (i + 1) % 5 == 0:
                    profiler.checkpoint(f"inference_pass_{i+1}")
        
        profiler.checkpoint("after_inference")
        
    except Exception as e:
        logger.error(f"Error during profiling: {e}")
        logger.error(traceback.format_exc())
    
    report = profiler.stop_profiling()
    return report


def profile_model_training(profiler: MemoryProfiler, num_epochs: int = 5):
    """
    Profile memory usage during model training.
    
    Args:
        profiler: MemoryProfiler instance
        num_epochs: Number of training epochs to profile
    """
    logger.info(f"Profiling model training for {num_epochs} epochs")
    
    profiler.start_profiling()
    
    try:
        # Create model config
        model_config = ModelConfig(
            embedding_dim=256,
            hidden_dim=512,
            num_gnn_layers=4,
            num_transformer_layers=6,
            use_gradient_checkpointing=True,
            use_mixed_precision=True
        )
        
        # Create training config
        training_config = TrainingConfig(
            model_config=model_config,
            epochs=num_epochs,
            batch_size=16,
            learning_rate=1e-4
        )
        
        profiler.checkpoint("before_training_init")
        
        # Note: This is a simplified version - in real usage, you'd need actual datasets
        logger.info("Note: Training profiling requires actual datasets")
        logger.info("This is a simulation with dummy data")
        
        # Create model
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        model = CodeAnalyzerNetwork(model_config).to(device)
        optimizer = torch.optim.AdamW(model.parameters(), lr=training_config.learning_rate)
        
        profiler.checkpoint("after_training_init")
        
        # Simulate training
        model.train()
        for epoch in range(num_epochs):
            profiler.checkpoint(f"epoch_{epoch+1}_start")
            
            # Simulate batches
            for batch in range(10):
                # Create dummy data
                batch_size = training_config.batch_size
                num_nodes = 100
                
                node_features = torch.randn(batch_size, num_nodes, model_config.embedding_dim).to(device)
                adjacency_matrix = torch.randint(0, 2, (batch_size, num_nodes, num_nodes)).float().to(device)
                sequence = torch.randn(batch_size, num_nodes, model_config.embedding_dim).to(device)
                
                # Forward pass
                outputs = model(node_features, adjacency_matrix, sequence)
                
                # Dummy loss
                loss = outputs['error_logits'].mean()
                
                # Backward pass
                loss.backward()
                optimizer.step()
                optimizer.zero_grad()
                
                if (batch + 1) % 5 == 0:
                    profiler.checkpoint(f"epoch_{epoch+1}_batch_{batch+1}")
            
            profiler.checkpoint(f"epoch_{epoch+1}_end")
        
    except Exception as e:
        logger.error(f"Error during profiling: {e}")
        logger.error(traceback.format_exc())
    
    report = profiler.stop_profiling()
    return report


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Memory profiling for AI Code Analyzer")
    parser.add_argument(
        '--mode',
        choices=['analysis', 'inference', 'training'],
        required=True,
        help='Profiling mode'
    )
    parser.add_argument(
        '--project-path',
        type=str,
        help='Path to project for analysis profiling'
    )
    parser.add_argument(
        '--output-dir',
        type=str,
        default='profiling_results',
        help='Output directory for profiling results'
    )
    parser.add_argument(
        '--epochs',
        type=int,
        default=5,
        help='Number of epochs for training profiling'
    )
    
    args = parser.parse_args()
    
    # Create profiler
    profiler = MemoryProfiler(output_dir=args.output_dir)
    
    # Run profiling based on mode
    if args.mode == 'analysis':
        if not args.project_path:
            parser.error("--project-path is required for analysis mode")
        profile_analysis(args.project_path, profiler)
    
    elif args.mode == 'inference':
        profile_model_inference(profiler)
    
    elif args.mode == 'training':
        profile_model_training(profiler, num_epochs=args.epochs)
    
    logger.info("Profiling complete!")


if __name__ == '__main__':
    main()
