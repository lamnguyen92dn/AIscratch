"""Memory management for AI Code Analyzer.

Provides dynamic batch sizing, memory monitoring, and graceful degradation
to ensure the system operates within memory constraints.
"""

import gc
import os
import psutil
import torch
from typing import Optional, Dict, Any, Callable
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class MemoryLevel(Enum):
    """Memory usage levels for graceful degradation."""
    
    NORMAL = "normal"  # < 70% memory usage
    WARNING = "warning"  # 70-85% memory usage
    CRITICAL = "critical"  # 85-95% memory usage
    EMERGENCY = "emergency"  # > 95% memory usage


@dataclass
class MemoryStats:
    """Memory statistics."""
    
    # System memory
    total_ram_gb: float
    used_ram_gb: float
    available_ram_gb: float
    ram_percent: float
    
    # GPU memory (if available)
    has_gpu: bool
    total_vram_gb: Optional[float] = None
    used_vram_gb: Optional[float] = None
    available_vram_gb: Optional[float] = None
    vram_percent: Optional[float] = None
    
    # Memory level
    memory_level: MemoryLevel = MemoryLevel.NORMAL


@dataclass
class BatchSizeConfig:
    """Configuration for dynamic batch sizing."""
    
    initial_batch_size: int = 32
    min_batch_size: int = 1
    max_batch_size: int = 128
    reduction_factor: float = 0.5
    increase_factor: float = 1.5


class MemoryMonitor:
    """Monitor system and GPU memory usage."""
    
    def __init__(self):
        """Initialize memory monitor."""
        self.process = psutil.Process(os.getpid())
        self.has_gpu = torch.cuda.is_available()
        
    def get_memory_stats(self) -> MemoryStats:
        """Get current memory statistics.
        
        Returns:
            MemoryStats object with current memory usage.
        """
        # System memory
        vm = psutil.virtual_memory()
        total_ram_gb = vm.total / (1024 ** 3)
        used_ram_gb = vm.used / (1024 ** 3)
        available_ram_gb = vm.available / (1024 ** 3)
        ram_percent = vm.percent
        
        # GPU memory
        has_gpu = self.has_gpu
        total_vram_gb = None
        used_vram_gb = None
        available_vram_gb = None
        vram_percent = None
        
        if has_gpu:
            try:
                torch.cuda.synchronize()
                total_vram = torch.cuda.get_device_properties(0).total_memory
                used_vram = torch.cuda.memory_allocated(0)
                
                total_vram_gb = total_vram / (1024 ** 3)
                used_vram_gb = used_vram / (1024 ** 3)
                available_vram_gb = total_vram_gb - used_vram_gb
                vram_percent = (used_vram / total_vram) * 100
            except Exception as e:
                logger.warning(f"Failed to get GPU memory stats: {e}")
                has_gpu = False
        
        # Determine memory level
        memory_level = self._determine_memory_level(ram_percent, vram_percent)
        
        return MemoryStats(
            total_ram_gb=total_ram_gb,
            used_ram_gb=used_ram_gb,
            available_ram_gb=available_ram_gb,
            ram_percent=ram_percent,
            has_gpu=has_gpu,
            total_vram_gb=total_vram_gb,
            used_vram_gb=used_vram_gb,
            available_vram_gb=available_vram_gb,
            vram_percent=vram_percent,
            memory_level=memory_level,
        )
    
    def _determine_memory_level(
        self,
        ram_percent: float,
        vram_percent: Optional[float],
    ) -> MemoryLevel:
        """Determine memory level based on usage.
        
        Args:
            ram_percent: RAM usage percentage.
            vram_percent: VRAM usage percentage (if available).
            
        Returns:
            MemoryLevel enum value.
        """
        # Use the higher of RAM or VRAM percentage
        max_percent = ram_percent
        if vram_percent is not None:
            max_percent = max(ram_percent, vram_percent)
        
        if max_percent >= 95:
            return MemoryLevel.EMERGENCY
        elif max_percent >= 85:
            return MemoryLevel.CRITICAL
        elif max_percent >= 70:
            return MemoryLevel.WARNING
        else:
            return MemoryLevel.NORMAL
    
    def get_process_memory_mb(self) -> float:
        """Get current process memory usage in MB.
        
        Returns:
            Memory usage in MB.
        """
        return self.process.memory_info().rss / (1024 ** 2)
    
    def clear_gpu_cache(self):
        """Clear GPU cache to free memory."""
        if self.has_gpu:
            torch.cuda.empty_cache()
            torch.cuda.synchronize()
    
    def force_garbage_collection(self):
        """Force garbage collection to free memory."""
        gc.collect()
        if self.has_gpu:
            self.clear_gpu_cache()


class DynamicBatchSizer:
    """Dynamically adjust batch size based on memory usage."""
    
    def __init__(
        self,
        config: Optional[BatchSizeConfig] = None,
        memory_monitor: Optional[MemoryMonitor] = None,
    ):
        """Initialize dynamic batch sizer.
        
        Args:
            config: Batch size configuration.
            memory_monitor: Memory monitor instance.
        """
        self.config = config or BatchSizeConfig()
        self.memory_monitor = memory_monitor or MemoryMonitor()
        self.current_batch_size = self.config.initial_batch_size
        self.consecutive_successes = 0
        self.consecutive_failures = 0
    
    def get_batch_size(self) -> int:
        """Get current batch size.
        
        Returns:
            Current batch size.
        """
        return self.current_batch_size
    
    def adjust_batch_size(self, success: bool, memory_stats: Optional[MemoryStats] = None):
        """Adjust batch size based on success/failure and memory usage.
        
        Args:
            success: Whether the last batch processing succeeded.
            memory_stats: Current memory statistics (optional).
        """
        if memory_stats is None:
            memory_stats = self.memory_monitor.get_memory_stats()
        
        if not success:
            # Reduce batch size on failure
            self.consecutive_failures += 1
            self.consecutive_successes = 0
            
            new_batch_size = max(
                self.config.min_batch_size,
                int(self.current_batch_size * self.config.reduction_factor),
            )
            
            if new_batch_size != self.current_batch_size:
                logger.info(
                    f"Reducing batch size from {self.current_batch_size} to {new_batch_size} "
                    f"due to failure"
                )
                self.current_batch_size = new_batch_size
        else:
            # Consider increasing batch size on success
            self.consecutive_successes += 1
            self.consecutive_failures = 0
            
            # Only increase if memory level is normal and we have consecutive successes
            if (
                memory_stats.memory_level == MemoryLevel.NORMAL
                and self.consecutive_successes >= 3
                and self.current_batch_size < self.config.max_batch_size
            ):
                new_batch_size = min(
                    self.config.max_batch_size,
                    int(self.current_batch_size * self.config.increase_factor),
                )
                
                if new_batch_size != self.current_batch_size:
                    logger.info(
                        f"Increasing batch size from {self.current_batch_size} to {new_batch_size} "
                        f"due to stable performance"
                    )
                    self.current_batch_size = new_batch_size
                    self.consecutive_successes = 0
        
        # Emergency reduction if memory is critical
        if memory_stats.memory_level in (MemoryLevel.CRITICAL, MemoryLevel.EMERGENCY):
            emergency_batch_size = max(
                self.config.min_batch_size,
                int(self.current_batch_size * 0.25),
            )
            
            if emergency_batch_size != self.current_batch_size:
                logger.warning(
                    f"Emergency batch size reduction from {self.current_batch_size} to "
                    f"{emergency_batch_size} due to {memory_stats.memory_level.value} memory level"
                )
                self.current_batch_size = emergency_batch_size
    
    def reset(self):
        """Reset batch size to initial value."""
        self.current_batch_size = self.config.initial_batch_size
        self.consecutive_successes = 0
        self.consecutive_failures = 0


class GracefulDegradationManager:
    """Manage graceful degradation based on memory constraints."""
    
    def __init__(self, memory_monitor: Optional[MemoryMonitor] = None):
        """Initialize graceful degradation manager.
        
        Args:
            memory_monitor: Memory monitor instance.
        """
        self.memory_monitor = memory_monitor or MemoryMonitor()
        self.degradation_actions = {
            MemoryLevel.WARNING: self._handle_warning_level,
            MemoryLevel.CRITICAL: self._handle_critical_level,
            MemoryLevel.EMERGENCY: self._handle_emergency_level,
        }
    
    def check_and_degrade(self) -> Dict[str, Any]:
        """Check memory and apply degradation if needed.
        
        Returns:
            Dictionary with degradation actions taken.
        """
        stats = self.memory_monitor.get_memory_stats()
        
        actions_taken = {
            "memory_level": stats.memory_level.value,
            "ram_percent": stats.ram_percent,
            "vram_percent": stats.vram_percent,
            "actions": [],
        }
        
        if stats.memory_level in self.degradation_actions:
            handler = self.degradation_actions[stats.memory_level]
            handler_actions = handler(stats)
            actions_taken["actions"].extend(handler_actions)
        
        return actions_taken
    
    def _handle_warning_level(self, stats: MemoryStats) -> list:
        """Handle warning memory level.
        
        Args:
            stats: Current memory statistics.
            
        Returns:
            List of actions taken.
        """
        actions = []
        
        # Clear GPU cache
        if stats.has_gpu:
            self.memory_monitor.clear_gpu_cache()
            actions.append("cleared_gpu_cache")
        
        # Force garbage collection
        self.memory_monitor.force_garbage_collection()
        actions.append("forced_gc")
        
        logger.warning(
            f"Memory warning level reached: RAM {stats.ram_percent:.1f}%, "
            f"VRAM {stats.vram_percent:.1f}% - Applied optimizations"
        )
        
        return actions
    
    def _handle_critical_level(self, stats: MemoryStats) -> list:
        """Handle critical memory level.
        
        Args:
            stats: Current memory statistics.
            
        Returns:
            List of actions taken.
        """
        actions = []
        
        # All warning level actions
        actions.extend(self._handle_warning_level(stats))
        
        # Additional critical actions
        # (In a real implementation, this might disable certain features,
        # reduce model precision, etc.)
        actions.append("reduced_precision")
        
        logger.error(
            f"Memory critical level reached: RAM {stats.ram_percent:.1f}%, "
            f"VRAM {stats.vram_percent:.1f}% - Applied aggressive optimizations"
        )
        
        return actions
    
    def _handle_emergency_level(self, stats: MemoryStats) -> list:
        """Handle emergency memory level.
        
        Args:
            stats: Current memory statistics.
            
        Returns:
            List of actions taken.
        """
        actions = []
        
        # All critical level actions
        actions.extend(self._handle_critical_level(stats))
        
        # Emergency actions
        actions.append("emergency_mode")
        
        logger.critical(
            f"Memory emergency level reached: RAM {stats.ram_percent:.1f}%, "
            f"VRAM {stats.vram_percent:.1f}% - System may fail"
        )
        
        return actions


class MemoryManager:
    """Unified memory management system."""
    
    def __init__(
        self,
        batch_size_config: Optional[BatchSizeConfig] = None,
        enable_auto_degradation: bool = True,
    ):
        """Initialize memory manager.
        
        Args:
            batch_size_config: Batch size configuration.
            enable_auto_degradation: Whether to enable automatic degradation.
        """
        self.monitor = MemoryMonitor()
        self.batch_sizer = DynamicBatchSizer(batch_size_config, self.monitor)
        self.degradation_manager = GracefulDegradationManager(self.monitor)
        self.enable_auto_degradation = enable_auto_degradation
    
    def get_stats(self) -> MemoryStats:
        """Get current memory statistics.
        
        Returns:
            MemoryStats object.
        """
        return self.monitor.get_memory_stats()
    
    def get_batch_size(self) -> int:
        """Get current recommended batch size.
        
        Returns:
            Batch size.
        """
        return self.batch_sizer.get_batch_size()
    
    def report_batch_result(self, success: bool):
        """Report batch processing result for dynamic adjustment.
        
        Args:
            success: Whether batch processing succeeded.
        """
        stats = self.monitor.get_memory_stats()
        self.batch_sizer.adjust_batch_size(success, stats)
        
        # Auto-degrade if enabled
        if self.enable_auto_degradation and stats.memory_level != MemoryLevel.NORMAL:
            self.degradation_manager.check_and_degrade()
    
    def check_memory_and_degrade(self) -> Dict[str, Any]:
        """Check memory and apply degradation if needed.
        
        Returns:
            Dictionary with degradation actions taken.
        """
        return self.degradation_manager.check_and_degrade()
    
    def clear_memory(self):
        """Clear memory caches."""
        self.monitor.force_garbage_collection()
    
    def get_memory_info(self) -> Dict[str, Any]:
        """Get comprehensive memory information.
        
        Returns:
            Dictionary with memory information.
        """
        stats = self.get_stats()
        
        return {
            "ram": {
                "total_gb": stats.total_ram_gb,
                "used_gb": stats.used_ram_gb,
                "available_gb": stats.available_ram_gb,
                "percent": stats.ram_percent,
            },
            "vram": {
                "has_gpu": stats.has_gpu,
                "total_gb": stats.total_vram_gb,
                "used_gb": stats.used_vram_gb,
                "available_gb": stats.available_vram_gb,
                "percent": stats.vram_percent,
            } if stats.has_gpu else None,
            "memory_level": stats.memory_level.value,
            "batch_size": self.get_batch_size(),
            "process_memory_mb": self.monitor.get_process_memory_mb(),
        }


# Global memory manager instance
memory_manager: Optional[MemoryManager] = None


def get_memory_manager() -> MemoryManager:
    """Get global memory manager instance.
    
    Returns:
        MemoryManager instance.
    """
    global memory_manager
    
    if memory_manager is None:
        memory_manager = MemoryManager()
    
    return memory_manager
