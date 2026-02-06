"""Device management for AI Code Analyzer.

Provides GPU detection and CPU fallback mode for model inference.
"""

import torch
import logging
from typing import Optional, Dict, Any
from enum import Enum
from dataclasses import dataclass

logger = logging.getLogger(__name__)


class DeviceType(Enum):
    """Device types for model execution."""
    
    GPU = "cuda"
    CPU = "cpu"
    MPS = "mps"  # Apple Silicon


@dataclass
class DeviceInfo:
    """Information about available devices."""
    
    device_type: DeviceType
    device_name: str
    device_index: int = 0
    total_memory_gb: Optional[float] = None
    available_memory_gb: Optional[float] = None
    compute_capability: Optional[tuple] = None


class DeviceManager:
    """Manage device selection and CPU fallback."""
    
    def __init__(
        self,
        prefer_gpu: bool = True,
        max_vram_gb: float = 8.0,
        force_cpu: bool = False,
    ):
        """Initialize device manager.
        
        Args:
            prefer_gpu: Whether to prefer GPU over CPU.
            max_vram_gb: Maximum VRAM to use (GB).
            force_cpu: Force CPU mode even if GPU is available.
        """
        self.prefer_gpu = prefer_gpu
        self.max_vram_gb = max_vram_gb
        self.force_cpu = force_cpu
        self._current_device: Optional[torch.device] = None
        self._device_info: Optional[DeviceInfo] = None
        
        # Initialize device
        self._initialize_device()
    
    def _initialize_device(self):
        """Initialize and select the best available device."""
        if self.force_cpu:
            self._set_cpu_device()
            logger.info("Forced CPU mode enabled")
            return
        
        # Check for GPU availability
        if self.prefer_gpu and torch.cuda.is_available():
            try:
                self._set_gpu_device()
                logger.info(f"GPU device selected: {self._device_info.device_name}")
            except Exception as e:
                logger.warning(f"Failed to initialize GPU: {e}, falling back to CPU")
                self._set_cpu_device()
        elif self.prefer_gpu and torch.backends.mps.is_available():
            # Apple Silicon support
            try:
                self._set_mps_device()
                logger.info("Apple Silicon (MPS) device selected")
            except Exception as e:
                logger.warning(f"Failed to initialize MPS: {e}, falling back to CPU")
                self._set_cpu_device()
        else:
            self._set_cpu_device()
            if self.prefer_gpu:
                logger.info("No GPU available, using CPU")
            else:
                logger.info("CPU mode selected")
    
    def _set_gpu_device(self):
        """Set GPU as the current device."""
        device_index = 0  # Use first GPU
        
        # Get GPU properties
        props = torch.cuda.get_device_properties(device_index)
        total_memory_gb = props.total_memory / (1024 ** 3)
        
        # Check if GPU has enough memory
        if total_memory_gb < self.max_vram_gb * 0.5:
            logger.warning(
                f"GPU has only {total_memory_gb:.2f} GB VRAM, "
                f"which may be insufficient. Recommended: {self.max_vram_gb} GB"
            )
        
        # Get available memory
        torch.cuda.synchronize()
        available_memory = props.total_memory - torch.cuda.memory_allocated(device_index)
        available_memory_gb = available_memory / (1024 ** 3)
        
        # Set device
        self._current_device = torch.device(f"cuda:{device_index}")
        self._device_info = DeviceInfo(
            device_type=DeviceType.GPU,
            device_name=props.name,
            device_index=device_index,
            total_memory_gb=total_memory_gb,
            available_memory_gb=available_memory_gb,
            compute_capability=(props.major, props.minor),
        )
        
        # Set memory allocation strategy
        torch.cuda.set_per_process_memory_fraction(
            min(1.0, self.max_vram_gb / total_memory_gb),
            device_index,
        )
    
    def _set_mps_device(self):
        """Set Apple Silicon (MPS) as the current device."""
        self._current_device = torch.device("mps")
        self._device_info = DeviceInfo(
            device_type=DeviceType.MPS,
            device_name="Apple Silicon (MPS)",
        )
    
    def _set_cpu_device(self):
        """Set CPU as the current device."""
        self._current_device = torch.device("cpu")
        self._device_info = DeviceInfo(
            device_type=DeviceType.CPU,
            device_name="CPU",
        )
    
    def get_device(self) -> torch.device:
        """Get current device.
        
        Returns:
            PyTorch device object.
        """
        return self._current_device
    
    def get_device_info(self) -> DeviceInfo:
        """Get current device information.
        
        Returns:
            DeviceInfo object.
        """
        return self._device_info
    
    def is_gpu_available(self) -> bool:
        """Check if GPU is available and being used.
        
        Returns:
            True if GPU is available and being used.
        """
        return (
            self._device_info is not None
            and self._device_info.device_type == DeviceType.GPU
        )
    
    def is_cpu_mode(self) -> bool:
        """Check if running in CPU mode.
        
        Returns:
            True if running in CPU mode.
        """
        return (
            self._device_info is not None
            and self._device_info.device_type == DeviceType.CPU
        )
    
    def fallback_to_cpu(self, reason: str = "Unknown"):
        """Fallback to CPU mode.
        
        Args:
            reason: Reason for fallback.
        """
        if self.is_cpu_mode():
            logger.info("Already in CPU mode")
            return
        
        logger.warning(f"Falling back to CPU mode. Reason: {reason}")
        
        # Clear GPU memory
        if self.is_gpu_available():
            torch.cuda.empty_cache()
            torch.cuda.synchronize()
        
        # Switch to CPU
        self._set_cpu_device()
    
    def move_to_device(self, tensor_or_model):
        """Move tensor or model to current device.
        
        Args:
            tensor_or_model: PyTorch tensor or model.
            
        Returns:
            Tensor or model on current device.
        """
        try:
            return tensor_or_model.to(self._current_device)
        except RuntimeError as e:
            if "out of memory" in str(e).lower():
                logger.error(f"Out of memory error: {e}")
                self.fallback_to_cpu("Out of memory")
                return tensor_or_model.to(self._current_device)
            raise
    
    def get_memory_stats(self) -> Dict[str, Any]:
        """Get memory statistics for current device.
        
        Returns:
            Dictionary with memory statistics.
        """
        if self.is_gpu_available():
            device_index = self._device_info.device_index
            torch.cuda.synchronize()
            
            allocated = torch.cuda.memory_allocated(device_index)
            reserved = torch.cuda.memory_reserved(device_index)
            total = torch.cuda.get_device_properties(device_index).total_memory
            
            return {
                "device_type": "GPU",
                "device_name": self._device_info.device_name,
                "allocated_gb": allocated / (1024 ** 3),
                "reserved_gb": reserved / (1024 ** 3),
                "total_gb": total / (1024 ** 3),
                "allocated_percent": (allocated / total) * 100,
            }
        else:
            return {
                "device_type": self._device_info.device_type.value,
                "device_name": self._device_info.device_name,
                "allocated_gb": None,
                "reserved_gb": None,
                "total_gb": None,
                "allocated_percent": None,
            }
    
    def clear_cache(self):
        """Clear device cache."""
        if self.is_gpu_available():
            torch.cuda.empty_cache()
            torch.cuda.synchronize()
            logger.debug("GPU cache cleared")
    
    def reset_peak_memory_stats(self):
        """Reset peak memory statistics."""
        if self.is_gpu_available():
            torch.cuda.reset_peak_memory_stats()
    
    def get_device_summary(self) -> Dict[str, Any]:
        """Get comprehensive device summary.
        
        Returns:
            Dictionary with device information.
        """
        info = self._device_info
        
        summary = {
            "device_type": info.device_type.value,
            "device_name": info.device_name,
            "is_gpu": self.is_gpu_available(),
            "is_cpu": self.is_cpu_mode(),
        }
        
        if info.device_type == DeviceType.GPU:
            summary.update({
                "device_index": info.device_index,
                "total_memory_gb": info.total_memory_gb,
                "available_memory_gb": info.available_memory_gb,
                "compute_capability": info.compute_capability,
                "max_vram_limit_gb": self.max_vram_gb,
            })
        
        return summary


class ModelDeviceManager:
    """Manage model loading and device placement with fallback."""
    
    def __init__(self, device_manager: Optional[DeviceManager] = None):
        """Initialize model device manager.
        
        Args:
            device_manager: Device manager instance.
        """
        self.device_manager = device_manager or DeviceManager()
    
    def load_model_with_fallback(
        self,
        model_loader: callable,
        *args,
        **kwargs,
    ):
        """Load model with automatic CPU fallback on failure.
        
        Args:
            model_loader: Function to load the model.
            *args: Arguments for model loader.
            **kwargs: Keyword arguments for model loader.
            
        Returns:
            Loaded model on appropriate device.
        """
        try:
            # Try loading on current device
            model = model_loader(*args, **kwargs)
            model = self.device_manager.move_to_device(model)
            
            logger.info(
                f"Model loaded successfully on {self.device_manager.get_device_info().device_name}"
            )
            
            return model
            
        except RuntimeError as e:
            if "out of memory" in str(e).lower():
                logger.warning(f"Failed to load model on GPU due to OOM: {e}")
                
                # Clear cache and try again
                self.device_manager.clear_cache()
                
                try:
                    model = model_loader(*args, **kwargs)
                    model = self.device_manager.move_to_device(model)
                    return model
                except RuntimeError:
                    # Fallback to CPU
                    logger.warning("Falling back to CPU for model loading")
                    self.device_manager.fallback_to_cpu("Model loading OOM")
                    
                    model = model_loader(*args, **kwargs)
                    model = self.device_manager.move_to_device(model)
                    
                    logger.info("Model loaded successfully on CPU")
                    return model
            else:
                raise
    
    def inference_with_fallback(
        self,
        model,
        input_data,
        inference_fn: Optional[callable] = None,
    ):
        """Run inference with automatic CPU fallback on failure.
        
        Args:
            model: PyTorch model.
            input_data: Input data (tensor or dict of tensors).
            inference_fn: Optional custom inference function.
            
        Returns:
            Inference results.
        """
        try:
            # Move input to device
            if isinstance(input_data, dict):
                input_data = {
                    k: self.device_manager.move_to_device(v)
                    if isinstance(v, torch.Tensor)
                    else v
                    for k, v in input_data.items()
                }
            elif isinstance(input_data, torch.Tensor):
                input_data = self.device_manager.move_to_device(input_data)
            
            # Run inference
            if inference_fn is not None:
                result = inference_fn(model, input_data)
            else:
                with torch.no_grad():
                    result = model(input_data)
            
            return result
            
        except RuntimeError as e:
            if "out of memory" in str(e).lower():
                logger.warning(f"Inference OOM on GPU: {e}")
                
                # Clear cache and try again
                self.device_manager.clear_cache()
                
                try:
                    if inference_fn is not None:
                        result = inference_fn(model, input_data)
                    else:
                        with torch.no_grad():
                            result = model(input_data)
                    return result
                except RuntimeError:
                    # Fallback to CPU
                    logger.warning("Falling back to CPU for inference")
                    self.device_manager.fallback_to_cpu("Inference OOM")
                    
                    # Move model and data to CPU
                    model = self.device_manager.move_to_device(model)
                    if isinstance(input_data, dict):
                        input_data = {
                            k: self.device_manager.move_to_device(v)
                            if isinstance(v, torch.Tensor)
                            else v
                            for k, v in input_data.items()
                        }
                    elif isinstance(input_data, torch.Tensor):
                        input_data = self.device_manager.move_to_device(input_data)
                    
                    # Run inference on CPU
                    if inference_fn is not None:
                        result = inference_fn(model, input_data)
                    else:
                        with torch.no_grad():
                            result = model(input_data)
                    
                    logger.info("Inference completed successfully on CPU")
                    return result
            else:
                raise


# Global device manager instance
device_manager: Optional[DeviceManager] = None


def get_device_manager() -> DeviceManager:
    """Get global device manager instance.
    
    Returns:
        DeviceManager instance.
    """
    global device_manager
    
    if device_manager is None:
        device_manager = DeviceManager()
    
    return device_manager


def get_model_device_manager() -> ModelDeviceManager:
    """Get model device manager instance.
    
    Returns:
        ModelDeviceManager instance.
    """
    return ModelDeviceManager(get_device_manager())
