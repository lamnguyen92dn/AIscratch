"""
Property-based tests for memory constraints.

**Feature: ai-code-analyzer, Property 17: Memory Constraint Compliance**
**Validates: Requirements 7.3, 7.5, 9.2**

This module tests that the AI model respects memory constraints during
training and inference, ensuring VRAM usage stays below 8GB.
"""

import pytest
import torch
import torch.nn as nn
from hypothesis import given, strategies as st, settings, assume
from hypothesis.strategies import composite

from src.ai.network import (
    ModelConfig,
    CodeAnalyzerNetwork,
    MemoryOptimizer,
    MemoryMonitor,
    create_model_with_memory_optimization
)


# ============================================================================
# Strategy Helpers
# ============================================================================

@composite
def model_config_strategy(draw):
    """Generate valid ModelConfig instances with reasonable parameters."""
    embedding_dim = draw(st.sampled_from([128, 256, 512]))
    hidden_dim = draw(st.sampled_from([256, 512, 1024]))
    num_gnn_layers = draw(st.integers(min_value=2, max_value=6))
    num_transformer_layers = draw(st.integers(min_value=2, max_value=8))
    num_attention_heads = draw(st.sampled_from([4, 8, 16]))
    
    # Ensure hidden_dim is divisible by num_attention_heads
    while hidden_dim % num_attention_heads != 0:
        num_attention_heads = draw(st.sampled_from([4, 8, 16]))
    
    feedforward_dim = hidden_dim * 2
    dropout = draw(st.floats(min_value=0.0, max_value=0.3))
    num_error_types = draw(st.integers(min_value=10, max_value=30))
    num_severity_levels = 4  # Fixed: Critical, High, Medium, Low
    use_gradient_checkpointing = draw(st.booleans())
    use_mixed_precision = draw(st.booleans())
    
    return ModelConfig(
        embedding_dim=embedding_dim,
        hidden_dim=hidden_dim,
        num_gnn_layers=num_gnn_layers,
        num_transformer_layers=num_transformer_layers,
        num_attention_heads=num_attention_heads,
        feedforward_dim=feedforward_dim,
        dropout=dropout,
        num_error_types=num_error_types,
        num_severity_levels=num_severity_levels,
        use_gradient_checkpointing=use_gradient_checkpointing,
        use_mixed_precision=use_mixed_precision
    )


@composite
def batch_size_strategy(draw):
    """Generate reasonable batch sizes."""
    return draw(st.integers(min_value=1, max_value=16))


@composite
def graph_size_strategy(draw):
    """Generate reasonable graph sizes (number of nodes)."""
    return draw(st.integers(min_value=10, max_value=200))


@composite
def sequence_length_strategy(draw):
    """Generate reasonable sequence lengths."""
    return draw(st.integers(min_value=10, max_value=512))


# ============================================================================
# Property Tests - Memory Constraint Compliance
# ============================================================================

@settings(max_examples=100, deadline=None)
@given(model_config_strategy())
def test_model_parameter_memory_within_limits(config: ModelConfig):
    """
    Property 17: Memory Constraint Compliance - Parameter Memory
    
    Test that model parameter memory alone stays well below 8GB limit.
    This ensures the model architecture itself is memory-efficient.
    
    **Validates: Requirements 7.3, 7.5, 9.2**
    """
    # Create model
    model = CodeAnalyzerNetwork(config)
    
    # Calculate parameter memory
    param_memory_bytes = sum(
        p.numel() * p.element_size() for p in model.parameters()
    )
    param_memory_gb = param_memory_bytes / (1024 ** 3)
    
    # Parameter memory should be well below 8GB (use 2GB as safe limit)
    # This leaves room for gradients, activations, and optimizer state
    assert param_memory_gb < 2.0, (
        f"Model parameter memory {param_memory_gb:.2f}GB exceeds 2GB limit. "
        f"Config: embedding_dim={config.embedding_dim}, hidden_dim={config.hidden_dim}, "
        f"num_gnn_layers={config.num_gnn_layers}, num_transformer_layers={config.num_transformer_layers}"
    )
    
    # Verify model can estimate its own memory
    memory_estimate = model.estimate_memory_usage(batch_size=1)
    assert memory_estimate['parameters_mb'] > 0
    assert memory_estimate['total_gb'] < 8.0


@settings(max_examples=50, deadline=None)
@given(
    model_config_strategy(),
    batch_size_strategy(),
    graph_size_strategy(),
    sequence_length_strategy()
)
def test_inference_memory_within_limits(
    config: ModelConfig,
    batch_size: int,
    num_nodes: int,
    seq_len: int
):
    """
    Property 17: Memory Constraint Compliance - Inference Memory
    
    Test that inference memory usage stays below 8GB for various input sizes.
    
    **Validates: Requirements 7.3, 7.5, 9.2**
    """
    # Skip if CUDA not available (can't measure VRAM on CPU)
    if not torch.cuda.is_available():
        pytest.skip("CUDA not available for memory testing")
    
    # Skip very large configurations that would obviously exceed limits
    total_params = (
        config.embedding_dim * config.hidden_dim +
        config.hidden_dim * config.hidden_dim * config.num_gnn_layers +
        config.hidden_dim * config.feedforward_dim * config.num_transformer_layers
    )
    assume(total_params < 100_000_000)  # Skip if > 100M parameters
    
    device = torch.device('cuda')
    
    # Create model with memory optimization
    model, _ = create_model_with_memory_optimization(
        config,
        enable_checkpointing=False,  # Checkpointing is for training
        enable_mixed_precision=False,  # Test FP32 first
        device='cuda'
    )
    model.eval()
    
    # Create sample inputs
    ast_node_features = torch.randn(
        num_nodes, config.embedding_dim, device=device
    )
    ast_adjacency_matrix = torch.rand(
        num_nodes, num_nodes, device=device
    ) > 0.8  # Sparse adjacency
    ast_adjacency_matrix = ast_adjacency_matrix.float()
    
    code_sequence = torch.randn(
        batch_size, seq_len, config.embedding_dim, device=device
    )
    
    # Monitor memory during inference
    with MemoryMonitor(device='cuda') as monitor:
        with torch.no_grad():
            try:
                _ = model(
                    ast_node_features=ast_node_features,
                    ast_adjacency_matrix=ast_adjacency_matrix,
                    code_sequence=code_sequence
                )
            except RuntimeError as e:
                if 'out of memory' in str(e):
                    pytest.fail(
                        f"Out of memory during inference. "
                        f"Config: {config.embedding_dim}x{config.hidden_dim}, "
                        f"batch_size={batch_size}, num_nodes={num_nodes}, seq_len={seq_len}"
                    )
                raise
        
        peak_memory_gb = monitor.get_peak_memory_gb()
    
    # Peak memory should be below 8GB
    assert peak_memory_gb < 8.0, (
        f"Peak inference memory {peak_memory_gb:.2f}GB exceeds 8GB limit. "
        f"Config: embedding_dim={config.embedding_dim}, hidden_dim={config.hidden_dim}, "
        f"batch_size={batch_size}, num_nodes={num_nodes}, seq_len={seq_len}"
    )
    
    # Clean up
    del model
    torch.cuda.empty_cache()


@settings(max_examples=30, deadline=None)
@given(model_config_strategy())
def test_gradient_checkpointing_reduces_memory(config: ModelConfig):
    """
    Property 17: Memory Constraint Compliance - Gradient Checkpointing
    
    Test that gradient checkpointing reduces memory usage during training.
    
    **Validates: Requirements 7.3, 7.5, 9.2**
    """
    # Skip if CUDA not available
    if not torch.cuda.is_available():
        pytest.skip("CUDA not available for memory testing")
    
    # Skip very large configurations
    total_params = (
        config.embedding_dim * config.hidden_dim +
        config.hidden_dim * config.hidden_dim * config.num_gnn_layers
    )
    assume(total_params < 50_000_000)
    
    device = torch.device('cuda')
    
    # Create small sample inputs
    batch_size = 2
    num_nodes = 50
    seq_len = 100
    
    ast_node_features = torch.randn(num_nodes, config.embedding_dim, device=device)
    ast_adjacency_matrix = (torch.rand(num_nodes, num_nodes, device=device) > 0.8).float()
    code_sequence = torch.randn(batch_size, seq_len, config.embedding_dim, device=device)
    
    # Test without gradient checkpointing
    config_no_checkpoint = ModelConfig(**config.__dict__)
    config_no_checkpoint.use_gradient_checkpointing = False
    
    model_no_checkpoint = CodeAnalyzerNetwork(config_no_checkpoint).to(device)
    model_no_checkpoint.train()
    
    torch.cuda.reset_peak_memory_stats()
    try:
        outputs = model_no_checkpoint(
            ast_node_features=ast_node_features,
            ast_adjacency_matrix=ast_adjacency_matrix,
            code_sequence=code_sequence
        )
        loss = outputs[0].sum() + outputs[1].sum() + outputs[2].sum()
        loss.backward()
        memory_no_checkpoint = torch.cuda.max_memory_allocated() / (1024 ** 3)
    except RuntimeError as e:
        if 'out of memory' in str(e):
            memory_no_checkpoint = float('inf')
        else:
            raise
    
    del model_no_checkpoint
    torch.cuda.empty_cache()
    
    # Test with gradient checkpointing
    config_with_checkpoint = ModelConfig(**config.__dict__)
    config_with_checkpoint.use_gradient_checkpointing = True
    
    model_with_checkpoint = CodeAnalyzerNetwork(config_with_checkpoint).to(device)
    model_with_checkpoint.train()
    
    torch.cuda.reset_peak_memory_stats()
    try:
        outputs = model_with_checkpoint(
            ast_node_features=ast_node_features,
            ast_adjacency_matrix=ast_adjacency_matrix,
            code_sequence=code_sequence
        )
        loss = outputs[0].sum() + outputs[1].sum() + outputs[2].sum()
        loss.backward()
        memory_with_checkpoint = torch.cuda.max_memory_allocated() / (1024 ** 3)
    except RuntimeError as e:
        if 'out of memory' in str(e):
            pytest.fail("Gradient checkpointing should prevent OOM")
        raise
    
    # Gradient checkpointing should use less or equal memory
    # (In practice it should use less, but we allow equal for edge cases)
    assert memory_with_checkpoint <= memory_no_checkpoint, (
        f"Gradient checkpointing used more memory: "
        f"{memory_with_checkpoint:.2f}GB vs {memory_no_checkpoint:.2f}GB"
    )
    
    # Both should be below 8GB
    assert memory_with_checkpoint < 8.0, (
        f"Memory with checkpointing {memory_with_checkpoint:.2f}GB exceeds 8GB"
    )
    
    del model_with_checkpoint
    torch.cuda.empty_cache()


@settings(max_examples=50, deadline=None)
@given(model_config_strategy())
def test_mixed_precision_reduces_memory(config: ModelConfig):
    """
    Property 17: Memory Constraint Compliance - Mixed Precision
    
    Test that mixed precision (FP16) reduces memory usage compared to FP32.
    
    **Validates: Requirements 7.3, 7.5, 9.2**
    """
    # Skip if CUDA not available or doesn't support FP16
    if not torch.cuda.is_available():
        pytest.skip("CUDA not available for memory testing")
    
    if not torch.cuda.is_bf16_supported() and not torch.cuda.get_device_capability()[0] >= 7:
        pytest.skip("GPU doesn't support FP16")
    
    # Skip very large configurations
    total_params = config.embedding_dim * config.hidden_dim
    assume(total_params < 50_000_000)
    
    device = torch.device('cuda')
    
    # Create small sample inputs
    batch_size = 2
    num_nodes = 50
    seq_len = 100
    
    # Test FP32
    model_fp32 = CodeAnalyzerNetwork(config).to(device)
    model_fp32.eval()
    
    ast_node_features = torch.randn(num_nodes, config.embedding_dim, device=device)
    ast_adjacency_matrix = (torch.rand(num_nodes, num_nodes, device=device) > 0.8).float()
    code_sequence = torch.randn(batch_size, seq_len, config.embedding_dim, device=device)
    
    torch.cuda.reset_peak_memory_stats()
    with torch.no_grad():
        _ = model_fp32(
            ast_node_features=ast_node_features,
            ast_adjacency_matrix=ast_adjacency_matrix,
            code_sequence=code_sequence
        )
    memory_fp32 = torch.cuda.max_memory_allocated() / (1024 ** 3)
    
    del model_fp32
    torch.cuda.empty_cache()
    
    # Test FP16 with autocast
    model_fp16 = CodeAnalyzerNetwork(config).to(device)
    model_fp16.eval()
    
    torch.cuda.reset_peak_memory_stats()
    with torch.no_grad():
        with torch.cuda.amp.autocast():
            _ = model_fp16(
                ast_node_features=ast_node_features,
                ast_adjacency_matrix=ast_adjacency_matrix,
                code_sequence=code_sequence
            )
    memory_fp16 = torch.cuda.max_memory_allocated() / (1024 ** 3)
    
    # FP16 should use less memory (approximately half for activations)
    # We allow some overhead, so check it's at most 90% of FP32
    assert memory_fp16 <= memory_fp32 * 0.9, (
        f"FP16 memory {memory_fp16:.2f}GB not significantly less than "
        f"FP32 memory {memory_fp32:.2f}GB"
    )
    
    # Both should be below 8GB
    assert memory_fp16 < 8.0, f"FP16 memory {memory_fp16:.2f}GB exceeds 8GB"
    assert memory_fp32 < 8.0, f"FP32 memory {memory_fp32:.2f}GB exceeds 8GB"
    
    del model_fp16
    torch.cuda.empty_cache()


def test_memory_monitor_tracks_usage():
    """
    Test that MemoryMonitor correctly tracks memory usage.
    
    **Validates: Requirements 9.2**
    """
    if not torch.cuda.is_available():
        pytest.skip("CUDA not available for memory testing")
    
    device = torch.device('cuda')
    
    with MemoryMonitor(device='cuda') as monitor:
        # Allocate some memory
        tensor1 = torch.randn(1000, 1000, device=device)
        monitor.record_memory()
        
        tensor2 = torch.randn(2000, 2000, device=device)
        monitor.record_memory()
        
        del tensor1
        torch.cuda.empty_cache()
        monitor.record_memory()
    
    summary = monitor.get_memory_summary()
    
    # Check that memory was tracked
    assert summary['peak_mb'] > 0
    assert summary['peak_gb'] > 0
    assert len(summary['history']) == 3
    
    # Peak should be greater than or equal to current
    assert summary['peak_mb'] >= summary['current_mb']


def test_memory_optimizer_estimate_batch_size():
    """
    Test that MemoryOptimizer can estimate optimal batch size.
    
    **Validates: Requirements 9.2**
    """
    if not torch.cuda.is_available():
        pytest.skip("CUDA not available for memory testing")
    
    config = ModelConfig(
        embedding_dim=128,
        hidden_dim=256,
        num_gnn_layers=2,
        num_transformer_layers=2
    )
    
    model = CodeAnalyzerNetwork(config).to('cuda')
    
    # Create sample input
    sample_input = {
        'ast_node_features': torch.randn(50, config.embedding_dim, device='cuda'),
        'ast_adjacency_matrix': torch.rand(50, 50, device='cuda'),
        'code_sequence': torch.randn(1, 100, config.embedding_dim, device='cuda')
    }
    
    # Estimate batch size
    batch_size = MemoryOptimizer.estimate_batch_size(
        model=model,
        sample_input=sample_input,
        max_memory_gb=8.0
    )
    
    # Should return a reasonable batch size
    assert batch_size >= 1
    assert batch_size <= 32
    
    del model
    torch.cuda.empty_cache()


def test_model_memory_estimation_accuracy():
    """
    Test that model's memory estimation is reasonably accurate.
    
    **Validates: Requirements 7.3, 9.2**
    """
    config = ModelConfig(
        embedding_dim=128,
        hidden_dim=256,
        num_gnn_layers=2,
        num_transformer_layers=2
    )
    
    model = CodeAnalyzerNetwork(config)
    
    # Get memory estimate
    estimate = model.estimate_memory_usage(batch_size=1)
    
    # Check all fields are present and positive
    assert estimate['parameters_mb'] > 0
    assert estimate['gradients_mb'] > 0
    assert estimate['activations_mb'] > 0
    assert estimate['optimizer_mb'] > 0
    assert estimate['total_mb'] > 0
    assert estimate['total_gb'] > 0
    
    # Total should be sum of components
    expected_total = (
        estimate['parameters_mb'] +
        estimate['gradients_mb'] +
        estimate['activations_mb'] +
        estimate['optimizer_mb']
    )
    assert abs(estimate['total_mb'] - expected_total) < 1.0  # Allow small rounding error
    
    # Total should be below 8GB
    assert estimate['total_gb'] < 8.0


def test_cpu_fallback_mode():
    """
    Test that model can run on CPU when GPU is not available.
    
    **Validates: Requirements 7.6**
    """
    config = ModelConfig(
        embedding_dim=128,
        hidden_dim=256,
        num_gnn_layers=2,
        num_transformer_layers=2
    )
    
    # Create model on CPU
    model, grad_scaler = create_model_with_memory_optimization(
        config,
        enable_checkpointing=False,
        enable_mixed_precision=False,
        device='cpu'
    )
    
    # Grad scaler should be None for CPU
    assert grad_scaler is None
    
    # Create sample inputs on CPU
    batch_size = 2
    num_nodes = 20
    seq_len = 50
    
    ast_node_features = torch.randn(num_nodes, config.embedding_dim)
    ast_adjacency_matrix = (torch.rand(num_nodes, num_nodes) > 0.8).float()
    code_sequence = torch.randn(batch_size, seq_len, config.embedding_dim)
    
    # Create batch indices for AST (assign all nodes to batch 0 and batch 1)
    # Split nodes between two batches
    ast_batch_indices = torch.cat([
        torch.zeros(num_nodes // 2, dtype=torch.long),
        torch.ones(num_nodes - num_nodes // 2, dtype=torch.long)
    ])
    
    # Should run without errors
    model.eval()
    with torch.no_grad():
        outputs = model(
            ast_node_features=ast_node_features,
            ast_adjacency_matrix=ast_adjacency_matrix,
            code_sequence=code_sequence,
            ast_batch_indices=ast_batch_indices
        )
    
    # Check outputs
    error_logits, severity_logits, confidence_scores = outputs
    assert error_logits.shape == (batch_size, config.num_error_types)
    assert severity_logits.shape == (batch_size, config.num_severity_levels)
    assert confidence_scores.shape == (batch_size, 1)
