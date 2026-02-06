"""
Unit tests for Graph Neural Network layers.

Tests the GraphConvLayer, GraphAttentionLayer, GraphPoolingLayer,
and GNNEncoder components.
"""

import pytest
import torch
import torch.nn as nn
from src.ai.network import (
    GraphConvLayer,
    GraphAttentionLayer,
    GraphPoolingLayer,
    GNNEncoder,
    ModelConfig,
    normalize_adjacency_matrix
)


class TestGraphConvLayer:
    """Test GraphConvLayer functionality."""
    
    def test_initialization(self):
        """Test layer initialization with different parameters."""
        layer = GraphConvLayer(in_features=128, out_features=256)
        
        assert layer.in_features == 128
        assert layer.out_features == 256
        assert isinstance(layer.linear, nn.Linear)
        assert isinstance(layer.linear_neighbor, nn.Linear)
        assert isinstance(layer.layer_norm, nn.LayerNorm)
    
    def test_forward_pass_shape(self):
        """Test that forward pass produces correct output shape."""
        layer = GraphConvLayer(in_features=128, out_features=256)
        
        # Create dummy input
        num_nodes = 10
        node_features = torch.randn(num_nodes, 128)
        adjacency_matrix = torch.randint(0, 2, (num_nodes, num_nodes)).float()
        
        # Forward pass
        output = layer(node_features, adjacency_matrix)
        
        # Check output shape
        assert output.shape == (num_nodes, 256)
    
    def test_forward_pass_single_node(self):
        """Test forward pass with single node (edge case for batch norm)."""
        layer = GraphConvLayer(in_features=64, out_features=128)
        
        # Single node
        node_features = torch.randn(1, 64)
        adjacency_matrix = torch.ones(1, 1)
        
        # Should not crash
        output = layer(node_features, adjacency_matrix)
        assert output.shape == (1, 128)
    
    def test_different_activations(self):
        """Test layer with different activation functions."""
        activations = ['relu', 'leaky_relu', 'gelu']
        
        for activation in activations:
            layer = GraphConvLayer(
                in_features=64,
                out_features=64,
                activation=activation
            )
            
            node_features = torch.randn(5, 64)
            adjacency_matrix = torch.eye(5)
            
            output = layer(node_features, adjacency_matrix)
            assert output.shape == (5, 64)
    
    def test_invalid_activation(self):
        """Test that invalid activation raises error."""
        with pytest.raises(ValueError, match="Unsupported activation"):
            GraphConvLayer(
                in_features=64,
                out_features=64,
                activation='invalid'
            )
    
    def test_message_passing(self):
        """Test that layer performs message passing correctly."""
        layer = GraphConvLayer(in_features=2, out_features=2, dropout=0.0)
        layer.eval()  # Disable dropout for deterministic test
        
        # Simple graph: node 0 connected to node 1
        node_features = torch.tensor([[1.0, 0.0], [0.0, 1.0]])
        adjacency_matrix = torch.tensor([[0.0, 1.0], [1.0, 0.0]])
        
        output = layer(node_features, adjacency_matrix)
        
        # Output should be influenced by neighbors
        assert output.shape == (2, 2)
        # Each node should have received information from its neighbor
        assert not torch.allclose(output[0], output[1])


class TestGraphAttentionLayer:
    """Test GraphAttentionLayer functionality."""
    
    def test_initialization(self):
        """Test attention layer initialization."""
        layer = GraphAttentionLayer(
            in_features=128,
            out_features=256,
            num_heads=4
        )
        
        assert layer.in_features == 128
        assert layer.out_features == 256
        assert layer.num_heads == 4
        assert layer.head_dim == 64
    
    def test_invalid_head_configuration(self):
        """Test that invalid head configuration raises error."""
        with pytest.raises(AssertionError):
            # out_features not divisible by num_heads
            GraphAttentionLayer(
                in_features=128,
                out_features=255,
                num_heads=4
            )
    
    def test_forward_pass_shape(self):
        """Test attention layer output shape."""
        layer = GraphAttentionLayer(
            in_features=128,
            out_features=256,
            num_heads=4
        )
        
        num_nodes = 10
        node_features = torch.randn(num_nodes, 128)
        adjacency_matrix = torch.randint(0, 2, (num_nodes, num_nodes)).float()
        
        output = layer(node_features, adjacency_matrix)
        
        assert output.shape == (num_nodes, 256)
    
    def test_attention_with_mask(self):
        """Test attention layer with custom mask."""
        layer = GraphAttentionLayer(
            in_features=64,
            out_features=64,
            num_heads=2
        )
        
        num_nodes = 5
        node_features = torch.randn(num_nodes, 64)
        adjacency_matrix = torch.eye(num_nodes)
        
        # Custom mask (only self-attention)
        mask = torch.eye(num_nodes).unsqueeze(1)
        
        output = layer(node_features, adjacency_matrix, mask=mask)
        assert output.shape == (num_nodes, 64)
    
    def test_attention_focuses_on_neighbors(self):
        """Test that attention mechanism works on graph structure."""
        layer = GraphAttentionLayer(
            in_features=8,
            out_features=8,
            num_heads=2,
            dropout=0.0
        )
        layer.eval()
        
        # Create a simple graph
        num_nodes = 3
        node_features = torch.randn(num_nodes, 8)
        
        # Fully connected graph
        adjacency_matrix = torch.ones(num_nodes, num_nodes)
        
        output = layer(node_features, adjacency_matrix)
        
        # Output should be different from input (attention applied)
        assert output.shape == (num_nodes, 8)
        assert not torch.allclose(output, node_features, atol=1e-5)


class TestGraphPoolingLayer:
    """Test GraphPoolingLayer functionality."""
    
    @pytest.mark.parametrize("pooling_type", ['mean', 'max', 'sum', 'attention'])
    def test_pooling_types(self, pooling_type):
        """Test different pooling strategies."""
        layer = GraphPoolingLayer(hidden_dim=64, pooling_type=pooling_type)
        
        num_nodes = 10
        node_features = torch.randn(num_nodes, 64)
        
        output = layer(node_features)
        
        # Should pool to single graph representation
        assert output.shape == (1, 64)
    
    def test_invalid_pooling_type(self):
        """Test that invalid pooling type raises error."""
        layer = GraphPoolingLayer(hidden_dim=64, pooling_type='invalid')
        
        node_features = torch.randn(5, 64)
        
        with pytest.raises(ValueError, match="Unsupported pooling type"):
            layer(node_features)
    
    def test_batch_pooling(self):
        """Test pooling with multiple graphs in batch."""
        layer = GraphPoolingLayer(hidden_dim=64, pooling_type='mean')
        
        # Two graphs: first has 5 nodes, second has 3 nodes
        num_nodes = 8
        node_features = torch.randn(num_nodes, 64)
        batch_indices = torch.tensor([0, 0, 0, 0, 0, 1, 1, 1])
        
        output = layer(node_features, batch_indices)
        
        # Should have 2 graph representations
        assert output.shape == (2, 64)
    
    def test_mean_pooling_correctness(self):
        """Test that mean pooling computes correct average."""
        layer = GraphPoolingLayer(hidden_dim=4, pooling_type='mean')
        
        # Simple features for easy verification
        node_features = torch.tensor([
            [1.0, 2.0, 3.0, 4.0],
            [5.0, 6.0, 7.0, 8.0],
            [9.0, 10.0, 11.0, 12.0]
        ])
        
        output = layer(node_features)
        
        # Should be mean of all nodes
        expected = node_features.mean(dim=0)
        assert torch.allclose(output[0], expected)
    
    def test_max_pooling_correctness(self):
        """Test that max pooling selects maximum values."""
        layer = GraphPoolingLayer(hidden_dim=4, pooling_type='max')
        
        node_features = torch.tensor([
            [1.0, 5.0, 2.0, 8.0],
            [3.0, 2.0, 9.0, 1.0],
            [7.0, 1.0, 3.0, 4.0]
        ])
        
        output = layer(node_features)
        
        # Should be max of each dimension
        expected = node_features.max(dim=0)[0]
        assert torch.allclose(output[0], expected)
    
    def test_attention_pooling_learns_weights(self):
        """Test that attention pooling uses learnable weights."""
        layer = GraphPoolingLayer(hidden_dim=64, pooling_type='attention')
        
        # Check that attention weights exist
        assert hasattr(layer, 'attention_weights')
        assert isinstance(layer.attention_weights, nn.Sequential)
        
        node_features = torch.randn(5, 64)
        output = layer(node_features)
        
        assert output.shape == (1, 64)


class TestGNNEncoder:
    """Test GNNEncoder functionality."""
    
    def test_initialization(self):
        """Test encoder initialization."""
        config = ModelConfig(
            embedding_dim=128,
            hidden_dim=256,
            num_gnn_layers=4
        )
        
        encoder = GNNEncoder(config)
        
        assert len(encoder.gnn_layers) == 4
        assert len(encoder.layer_norms) == 4
        assert isinstance(encoder.pooling, GraphPoolingLayer)
    
    def test_forward_pass_shape(self):
        """Test encoder output shapes."""
        config = ModelConfig(
            embedding_dim=128,
            hidden_dim=256,
            num_gnn_layers=2
        )
        
        encoder = GNNEncoder(config)
        
        num_nodes = 10
        node_features = torch.randn(num_nodes, 128)
        adjacency_matrix = torch.randint(0, 2, (num_nodes, num_nodes)).float()
        
        node_output, graph_output = encoder(node_features, adjacency_matrix)
        
        # Check shapes
        assert node_output.shape == (num_nodes, 256)
        assert graph_output.shape == (1, 256)
    
    def test_batch_processing(self):
        """Test encoder with batched graphs."""
        config = ModelConfig(
            embedding_dim=64,
            hidden_dim=128,
            num_gnn_layers=2
        )
        
        encoder = GNNEncoder(config)
        
        # Two graphs
        num_nodes = 8
        node_features = torch.randn(num_nodes, 64)
        adjacency_matrix = torch.eye(num_nodes)
        batch_indices = torch.tensor([0, 0, 0, 0, 1, 1, 1, 1])
        
        node_output, graph_output = encoder(
            node_features,
            adjacency_matrix,
            batch_indices
        )
        
        assert node_output.shape == (num_nodes, 128)
        assert graph_output.shape == (2, 128)
    
    def test_residual_connections(self):
        """Test that residual connections are working."""
        config = ModelConfig(
            embedding_dim=64,
            hidden_dim=64,  # Same dim for easier testing
            num_gnn_layers=2,
            dropout=0.0
        )
        
        encoder = GNNEncoder(config)
        encoder.eval()
        
        num_nodes = 5
        node_features = torch.randn(num_nodes, 64)
        adjacency_matrix = torch.eye(num_nodes)
        
        # Get initial embedding
        initial = encoder.node_embedding(node_features)
        
        # Full forward pass
        node_output, _ = encoder(node_features, adjacency_matrix)
        
        # Output should be different due to residual connections
        # but not completely different (residuals preserve some info)
        assert not torch.allclose(node_output, initial)
    
    def test_gradient_flow(self):
        """Test that gradients flow through the encoder."""
        config = ModelConfig(
            embedding_dim=32,
            hidden_dim=64,
            num_gnn_layers=2
        )
        
        encoder = GNNEncoder(config)
        
        num_nodes = 5
        node_features = torch.randn(num_nodes, 32, requires_grad=True)
        adjacency_matrix = torch.eye(num_nodes)
        
        node_output, graph_output = encoder(node_features, adjacency_matrix)
        
        # Compute loss and backward
        loss = graph_output.sum()
        loss.backward()
        
        # Check that gradients exist
        assert node_features.grad is not None
        assert not torch.allclose(node_features.grad, torch.zeros_like(node_features.grad))


class TestNormalizeAdjacencyMatrix:
    """Test adjacency matrix normalization."""
    
    def test_normalization_shape(self):
        """Test that normalization preserves shape."""
        adjacency = torch.randint(0, 2, (5, 5)).float()
        normalized = normalize_adjacency_matrix(adjacency)
        
        assert normalized.shape == adjacency.shape
    
    def test_adds_self_loops(self):
        """Test that normalization adds self-loops."""
        # Matrix without self-loops
        adjacency = torch.tensor([
            [0.0, 1.0, 0.0],
            [1.0, 0.0, 1.0],
            [0.0, 1.0, 0.0]
        ])
        
        normalized = normalize_adjacency_matrix(adjacency)
        
        # Diagonal should be non-zero (self-loops added)
        assert torch.all(torch.diag(normalized) > 0)
    
    def test_symmetric_normalization(self):
        """Test that normalized matrix is symmetric."""
        adjacency = torch.randint(0, 2, (4, 4)).float()
        # Make it symmetric
        adjacency = (adjacency + adjacency.T) / 2
        
        normalized = normalize_adjacency_matrix(adjacency)
        
        # Should remain symmetric
        assert torch.allclose(normalized, normalized.T, atol=1e-6)
    
    def test_handles_isolated_nodes(self):
        """Test normalization with isolated nodes (degree 0)."""
        # Node 2 is isolated
        adjacency = torch.tensor([
            [0.0, 1.0, 0.0],
            [1.0, 0.0, 0.0],
            [0.0, 0.0, 0.0]
        ])
        
        # Should not crash or produce NaN/Inf
        normalized = normalize_adjacency_matrix(adjacency)
        
        assert not torch.isnan(normalized).any()
        assert not torch.isinf(normalized).any()


class TestMemoryEfficiency:
    """Test memory efficiency of GNN layers."""
    
    def test_small_memory_footprint(self):
        """Test that model fits in reasonable memory."""
        config = ModelConfig(
            embedding_dim=256,
            hidden_dim=512,
            num_gnn_layers=4
        )
        
        encoder = GNNEncoder(config)
        
        # Count parameters
        num_params = sum(p.numel() for p in encoder.parameters())
        
        # Should be reasonable (< 10M parameters for GNN part)
        assert num_params < 10_000_000
    
    def test_forward_pass_memory(self):
        """Test that forward pass doesn't explode memory."""
        config = ModelConfig(
            embedding_dim=128,
            hidden_dim=256,
            num_gnn_layers=4
        )
        
        encoder = GNNEncoder(config)
        
        # Moderate-sized graph
        num_nodes = 100
        node_features = torch.randn(num_nodes, 128)
        adjacency_matrix = torch.randint(0, 2, (num_nodes, num_nodes)).float()
        
        # Should complete without memory error
        node_output, graph_output = encoder(node_features, adjacency_matrix)
        
        assert node_output.shape == (num_nodes, 256)
        assert graph_output.shape == (1, 256)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
