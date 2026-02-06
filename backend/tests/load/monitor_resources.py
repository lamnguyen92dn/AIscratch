"""
Resource monitoring script for load testing.

Monitors CPU, memory, GPU (VRAM), and other system resources during load tests.
Validates Requirement 9.2: VRAM usage < 8GB
"""

import time
import psutil
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


class ResourceMonitor:
    """Monitor system resources during load testing."""
    
    def __init__(self, output_file: str = "resource_metrics.json"):
        """
        Initialize resource monitor.
        
        Args:
            output_file: Path to output JSON file
        """
        self.output_file = output_file
        self.metrics: List[Dict] = []
        self.start_time = None
        self.gpu_available = self._check_gpu_availability()
        
        if self.gpu_available:
            print("✓ GPU detected - will monitor VRAM usage")
        else:
            print("✗ No GPU detected - VRAM monitoring disabled")
    
    def _check_gpu_availability(self) -> bool:
        """Check if GPU monitoring is available."""
        try:
            import pynvml
            pynvml.nvmlInit()
            return True
        except (ImportError, Exception):
            return False
    
    def _get_gpu_metrics(self) -> Optional[Dict]:
        """
        Get GPU metrics using nvidia-ml-py.
        
        Returns:
            Dictionary with GPU metrics or None if unavailable
        """
        if not self.gpu_available:
            return None
        
        try:
            import pynvml
            
            handle = pynvml.nvmlDeviceGetHandleByIndex(0)
            
            # Get memory info
            mem_info = pynvml.nvmlDeviceGetMemoryInfo(handle)
            
            # Get utilization
            utilization = pynvml.nvmlDeviceGetUtilizationRates(handle)
            
            # Get temperature
            temperature = pynvml.nvmlDeviceGetTemperature(
                handle, 
                pynvml.NVML_TEMPERATURE_GPU
            )
            
            return {
                'vram_used_gb': mem_info.used / (1024 ** 3),
                'vram_total_gb': mem_info.total / (1024 ** 3),
                'vram_percent': (mem_info.used / mem_info.total) * 100,
                'gpu_utilization_percent': utilization.gpu,
                'memory_utilization_percent': utilization.memory,
                'temperature_celsius': temperature
            }
        except Exception as e:
            print(f"Warning: Failed to get GPU metrics: {e}")
            return None
    
    def _get_cpu_metrics(self) -> Dict:
        """Get CPU metrics."""
        return {
            'cpu_percent': psutil.cpu_percent(interval=0.1),
            'cpu_count': psutil.cpu_count(),
            'cpu_freq_mhz': psutil.cpu_freq().current if psutil.cpu_freq() else None
        }
    
    def _get_memory_metrics(self) -> Dict:
        """Get memory metrics."""
        mem = psutil.virtual_memory()
        return {
            'memory_used_gb': mem.used / (1024 ** 3),
            'memory_total_gb': mem.total / (1024 ** 3),
            'memory_percent': mem.percent,
            'memory_available_gb': mem.available / (1024 ** 3)
        }
    
    def _get_disk_metrics(self) -> Dict:
        """Get disk I/O metrics."""
        disk_io = psutil.disk_io_counters()
        return {
            'disk_read_mb': disk_io.read_bytes / (1024 ** 2),
            'disk_write_mb': disk_io.write_bytes / (1024 ** 2),
            'disk_read_count': disk_io.read_count,
            'disk_write_count': disk_io.write_count
        }
    
    def _get_network_metrics(self) -> Dict:
        """Get network I/O metrics."""
        net_io = psutil.net_io_counters()
        return {
            'network_sent_mb': net_io.bytes_sent / (1024 ** 2),
            'network_recv_mb': net_io.bytes_recv / (1024 ** 2),
            'network_packets_sent': net_io.packets_sent,
            'network_packets_recv': net_io.packets_recv
        }
    
    def collect_metrics(self) -> Dict:
        """
        Collect all system metrics.
        
        Returns:
            Dictionary with all metrics
        """
        timestamp = datetime.now().isoformat()
        elapsed = time.time() - self.start_time if self.start_time else 0
        
        metrics = {
            'timestamp': timestamp,
            'elapsed_seconds': elapsed,
            **self._get_cpu_metrics(),
            **self._get_memory_metrics(),
            **self._get_disk_metrics(),
            **self._get_network_metrics()
        }
        
        # Add GPU metrics if available
        gpu_metrics = self._get_gpu_metrics()
        if gpu_metrics:
            metrics.update(gpu_metrics)
        
        return metrics
    
    def start(self, interval: float = 1.0, duration: Optional[float] = None):
        """
        Start monitoring resources.
        
        Args:
            interval: Sampling interval in seconds
            duration: Total duration in seconds (None for infinite)
        """
        self.start_time = time.time()
        self.metrics = []
        
        print(f"Starting resource monitoring...")
        print(f"  Interval: {interval}s")
        print(f"  Duration: {duration}s" if duration else "  Duration: Infinite (Ctrl+C to stop)")
        print(f"  Output: {self.output_file}")
        print()
        
        try:
            while True:
                # Collect metrics
                metrics = self.collect_metrics()
                self.metrics.append(metrics)
                
                # Print current status
                self._print_status(metrics)
                
                # Check duration
                if duration and metrics['elapsed_seconds'] >= duration:
                    break
                
                # Wait for next interval
                time.sleep(interval)
                
        except KeyboardInterrupt:
            print("\n\nMonitoring stopped by user")
        
        finally:
            self._save_metrics()
            self._print_summary()
    
    def _print_status(self, metrics: Dict):
        """Print current status to console."""
        status_parts = [
            f"[{metrics['elapsed_seconds']:.0f}s]",
            f"CPU: {metrics['cpu_percent']:.1f}%",
            f"RAM: {metrics['memory_percent']:.1f}%",
        ]
        
        if 'vram_used_gb' in metrics:
            vram_gb = metrics['vram_used_gb']
            status_parts.append(f"VRAM: {vram_gb:.2f}GB")
            
            # Highlight if exceeding requirement
            if vram_gb > 8.0:
                status_parts.append("⚠️  EXCEEDS 8GB LIMIT")
        
        print("\r" + " | ".join(status_parts), end="", flush=True)
    
    def _save_metrics(self):
        """Save metrics to JSON file."""
        output_path = Path(self.output_file)
        
        with open(output_path, 'w') as f:
            json.dump({
                'start_time': datetime.fromtimestamp(self.start_time).isoformat(),
                'duration_seconds': time.time() - self.start_time,
                'sample_count': len(self.metrics),
                'metrics': self.metrics
            }, f, indent=2)
        
        print(f"\n\nMetrics saved to: {output_path}")
    
    def _print_summary(self):
        """Print summary statistics."""
        if not self.metrics:
            return
        
        print("\n" + "=" * 60)
        print("Resource Monitoring Summary")
        print("=" * 60)
        
        # CPU summary
        cpu_values = [m['cpu_percent'] for m in self.metrics]
        print(f"\nCPU Usage:")
        print(f"  Average: {sum(cpu_values) / len(cpu_values):.1f}%")
        print(f"  Max: {max(cpu_values):.1f}%")
        print(f"  Min: {min(cpu_values):.1f}%")
        
        # Memory summary
        mem_values = [m['memory_percent'] for m in self.metrics]
        mem_gb_values = [m['memory_used_gb'] for m in self.metrics]
        print(f"\nMemory Usage:")
        print(f"  Average: {sum(mem_values) / len(mem_values):.1f}%")
        print(f"  Max: {max(mem_values):.1f}% ({max(mem_gb_values):.2f}GB)")
        print(f"  Min: {min(mem_values):.1f}% ({min(mem_gb_values):.2f}GB)")
        
        # GPU summary (if available)
        if 'vram_used_gb' in self.metrics[0]:
            vram_values = [m['vram_used_gb'] for m in self.metrics]
            vram_percent_values = [m['vram_percent'] for m in self.metrics]
            
            print(f"\nVRAM Usage:")
            print(f"  Average: {sum(vram_values) / len(vram_values):.2f}GB")
            print(f"  Max: {max(vram_values):.2f}GB")
            print(f"  Min: {min(vram_values):.2f}GB")
            
            # Validate Requirement 9.2
            max_vram = max(vram_values)
            if max_vram > 8.0:
                print(f"\n  ❌ FAIL: Max VRAM {max_vram:.2f}GB exceeds 8GB requirement")
            else:
                print(f"\n  ✅ PASS: Max VRAM {max_vram:.2f}GB within 8GB requirement")
            
            # GPU utilization
            if 'gpu_utilization_percent' in self.metrics[0]:
                gpu_util_values = [m['gpu_utilization_percent'] for m in self.metrics]
                print(f"\nGPU Utilization:")
                print(f"  Average: {sum(gpu_util_values) / len(gpu_util_values):.1f}%")
                print(f"  Max: {max(gpu_util_values):.1f}%")
        
        # Disk I/O
        disk_read_start = self.metrics[0]['disk_read_mb']
        disk_read_end = self.metrics[-1]['disk_read_mb']
        disk_write_start = self.metrics[0]['disk_write_mb']
        disk_write_end = self.metrics[-1]['disk_write_mb']
        
        print(f"\nDisk I/O:")
        print(f"  Total Read: {disk_read_end - disk_read_start:.2f}MB")
        print(f"  Total Write: {disk_write_end - disk_write_start:.2f}MB")
        
        # Network I/O
        net_sent_start = self.metrics[0]['network_sent_mb']
        net_sent_end = self.metrics[-1]['network_sent_mb']
        net_recv_start = self.metrics[0]['network_recv_mb']
        net_recv_end = self.metrics[-1]['network_recv_mb']
        
        print(f"\nNetwork I/O:")
        print(f"  Total Sent: {net_sent_end - net_sent_start:.2f}MB")
        print(f"  Total Received: {net_recv_end - net_recv_start:.2f}MB")
        
        print("\n" + "=" * 60)


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Monitor system resources during load testing"
    )
    parser.add_argument(
        '--interval',
        type=float,
        default=1.0,
        help='Sampling interval in seconds (default: 1.0)'
    )
    parser.add_argument(
        '--duration',
        type=float,
        default=None,
        help='Total duration in seconds (default: infinite)'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='resource_metrics.json',
        help='Output JSON file (default: resource_metrics.json)'
    )
    
    args = parser.parse_args()
    
    # Check dependencies
    try:
        import psutil
    except ImportError:
        print("Error: psutil not installed")
        print("Install with: pip install psutil")
        sys.exit(1)
    
    # Create monitor
    monitor = ResourceMonitor(output_file=args.output)
    
    # Start monitoring
    monitor.start(interval=args.interval, duration=args.duration)


if __name__ == "__main__":
    main()
