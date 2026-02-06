"""
Demo script showing how to use the Graph Neural Network layers.

This demonstrates:
1. Creating a simple AST-like graph
2. Processing it with GNN layers
3. Extracting graph-level features
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import torch
from src.ai.network import (
    GraphConvLayer,
    GraphAttentionLayer,
    GraphPoolingLayer,
    GNNEncoder,
    ModelConfig,
    normalize_adjacency_matrix
)


def create_sample_ast_graph():
    """
    Create a sample AST graph for demonstration.
    
    Example AST structure:
        FunctionDef (root)
        ├── Name (function name)
        ├── Arguments
        │   ├── Arg (param1)
        │   └── Arg (param2)
        └── Body
            ├── Assign
            └── Return
    
    Returns:
        Tuple of (node_features, adjacency_matrix)
    """
    # 7 nodes in the AST
    num_nodes = 7
    embedding_dim = 128
    
    # Random node features (in practice, these would be learned embeddings
    # based on node type, token, etc.)
    node_features = torch.randn(num_nodes, embedding_dim)
    
    # Adjacency matrix representing parent-child relationships
    # Node 0 (FunctionDef) connects to nodes 1, 2, 3
    # Node 2 (Arguments) connects to nodes 4, 5
    # Node 3 (Body) connects to nodes 6, 7
    adjacency_matrix = torch.zeros(num_nodes, num_nodes)
    
    # Add edges (bidirectional for undirected graph)
    edges = [
        (0, 1), (1, 0),  # FunctionDef <-> Name
        (0, 2), (2, 0),  # FunctionDef <-> Arguments
        (0, 3), (3, 0),  # FunctionDef <-> Body
        (2, 4), (4, 2),  # Arguments <-> Arg1
        (2, 5), (5, 2),  # Arguments <-> Arg2
        (3, 6), (6, 3),  # Body <-> Assign
    ]
    
    for i, j in edges:
        adjacency_matrix[i, j] = 1.0
    
    return node_features, adjacency_matrix


def demo_graph_conv_layer():
    """Demonstrate GraphConvLayer usage."""
    print("=" * 60)
    print("Demo 1: GraphConvLayer")
    print("=" * 60)
    
    # Create layer
    layer = GraphConvLayer(in_features=128, out_features=256)
    
    # Create sample graph
    node_features, adjacency_matrix = create_sample_ast_graph()
    
    print(f"Input shape: {node_features.shape}")
    print(f"Adjacency matrix shape: {adjacency_matrix.shape}")
    
    # Forward pass
    output = layer(node_features, adjacency_matrix)
    
    print(f"Output shape: {output.shape}")
    print(f"Output sample (first node, first 5 dims): {output[0, :5]}")
    print()


def demo_graph_attention_layer():
    """Demonstrate GraphAttentionLayer usage."""
    print("=" * 60)
    print("Demo 2: GraphAttentionLayer")
    print("=" * 60)
    
    # Create attention layer
    layer = GraphAttentionLayer(
        in_features=128,
        out_features=256,
        num_heads=4
    )
    
    # Create sample graph
    node_features, adjacency_matrix = create_sample_ast_graph()
    
    print(f"Input shape: {node_features.shape}")
    print(f"Number of attention heads: 4")
    
    # Forward pass
    output = layer(node_features, adjacency_matrix)
    
    print(f"Output shape: {output.shape}")
    print(f"Output sample (first node, first 5 dims): {output[0, :5]}")
    print()


def demo_graph_pooling():
    """Demonstrate different pooling strategies."""
    print("=" * 60)
    print("Demo 3: Graph Pooling")
    print("=" * 60)
    
    # Create sample graph
    node_features, _ = create_sample_ast_graph()
    
    print(f"Node features shape: {node_features.shape}")
    print()
    
    # Try different pooling strategies
    pooling_types = ['mean', 'max', 'sum', 'attention']
    
    for pooling_type in pooling_types:
        layer = GraphPoolingLayer(hidden_dim=128, pooling_type=pooling_type)
        output = layer(node_features)
        
        print(f"{pooling_type.capitalize()} pooling:")
        print(f"  Output shape: {output.shape}")
        print(f"  Output sample (first 5 dims): {output[0, :5]}")
        print()


def demo_gnn_encoder():
    """Demonstrate full GNN encoder."""
    print("=" * 60)
    print("Demo 4: Full GNN Encoder")
    print("=" * 60)
    
    # Create configuration
    config = ModelConfig(
        embedding_dim=128,
        hidden_dim=256,
        num_gnn_layers=4,
        dropout=0.1
    )
    
    # Create encoder
    encoder = GNNEncoder(config)
    
    # Count parameters
    num_params = sum(p.numel() for p in encoder.parameters())
    print(f"Number of parameters: {num_params:,}")
    
    # Create sample graph
    node_features, adjacency_matrix = create_sample_ast_graph()
    
    print(f"Input node features: {node_features.shape}")
    print(f"Adjacency matrix: {adjacency_matrix.shape}")
    
    # Normalize adjacency matrix
    adjacency_matrix = normalize_adjacency_matrix(adjacency_matrix)
    print(f"Normalized adjacency matrix (sample):")
    print(adjacency_matrix[:3, :3])
    print()
    
    # Forward pass
    encoder.eval()  # Set to evaluation mode
    with torch.no_grad():
        node_output, graph_output = encoder(node_features, adjacency_matrix)
    
    print(f"Node-level output shape: {node_output.shape}")
    print(f"Graph-level output shape: {graph_output.shape}")
    print(f"Graph representation (first 5 dims): {graph_output[0, :5]}")
    print()


def demo_batch_processing():
    """Demonstrate processing multiple graphs in a batch."""
    print("=" * 60)
    print("Demo 5: Batch Processing")
    print("=" * 60)
    
    # Create two graphs
    graph1_features, graph1_adj = create_sample_ast_graph()
    graph2_features, graph2_adj = create_sample_ast_graph()
    
    # Combine into batch
    # In practice, you'd use proper batching utilities
    num_nodes_1 = graph1_features.size(0)
    num_nodes_2 = graph2_features.size(0)
    total_nodes = num_nodes_1 + num_nodes_2
    
    # Concatenate node features
    batch_features = torch.cat([graph1_features, graph2_features], dim=0)
    
    # Create block diagonal adjacency matrix
    batch_adj = torch.zeros(total_nodes, total_nodes)
    batch_adj[:num_nodes_1, :num_nodes_1] = graph1_adj
    batch_adj[num_nodes_1:, num_nodes_1:] = graph2_adj
    
    # Create batch indices
    batch_indices = torch.cat([
        torch.zeros(num_nodes_1, dtype=torch.long),
        torch.ones(num_nodes_2, dtype=torch.long)
    ])
    
    print(f"Batch features shape: {batch_features.shape}")
    print(f"Batch adjacency shape: {batch_adj.shape}")
    print(f"Batch indices: {batch_indices}")
    print()
    
    # Process with encoder
    config = ModelConfig(embedding_dim=128, hidden_dim=256, num_gnn_layers=2)
    encoder = GNNEncoder(config)
    encoder.eval()
    
    with torch.no_grad():
        node_output, graph_output = encoder(
            batch_features,
            normalize_adjacency_matrix(batch_adj),
            batch_indices
        )
    
    print(f"Batch node output shape: {node_output.shape}")
    print(f"Batch graph output shape: {graph_output.shape}")
    print(f"Graph 1 representation (first 5 dims): {graph_output[0, :5]}")
    print(f"Graph 2 representation (first 5 dims): {graph_output[1, :5]}")
    print()


def demo_memory_efficiency():
    """Demonstrate memory efficiency with larger graphs."""
    print("=" * 60)
    print("Demo 6: Memory Efficiency")
    print("=" * 60)
    
    # Create larger graph
    num_nodes = 100
    embedding_dim = 256
    
    node_features = torch.randn(num_nodes, embedding_dim)
    # Sparse adjacency (each node connected to ~5 neighbors)
    adjacency_matrix = torch.zeros(num_nodes, num_nodes)
    for i in range(num_nodes):
        # Connect to next 5 nodes (circular)
        for j in range(5):
            neighbor = (i + j + 1) % num_nodes
            adjacency_matrix[i, neighbor] = 1.0
            adjacency_matrix[neighbor, i] = 1.0
    
    print(f"Large graph: {num_nodes} nodes")
    print(f"Node features: {node_features.shape}")
    print(f"Adjacency sparsity: {adjacency_matrix.sum() / (num_nodes * num_nodes):.2%}")
    
    # Process with encoder
    config = ModelConfig(
        embedding_dim=256,
        hidden_dim=512,
        num_gnn_layers=4
    )
    encoder = GNNEncoder(config)
    encoder.eval()
    
    # Measure memory
    import time
    start_time = time.time()
    
    with torch.no_grad():
        node_output, graph_output = encoder(
            node_features,
            normalize_adjacency_matrix(adjacency_matrix)
        )
    
    elapsed_time = time.time() - start_time
    
    print(f"Processing time: {elapsed_time:.3f} seconds")
    print(f"Output shapes: nodes={node_output.shape}, graph={graph_output.shape}")
    print()


def main():
    """Run all demos."""
    print("\n")
    print("*" * 60)
    print("Graph Neural Network Layers Demo")
    print("*" * 60)
    print()
    
    # Set random seed for reproducibility
    torch.manual_seed(42)
    
    # Run demos
    demo_graph_conv_layer()
    demo_graph_attention_layer()
    demo_graph_pooling()
    demo_gnn_encoder()
    demo_batch_processing()
    demo_memory_efficiency()
    
    print("*" * 60)
    print("All demos completed successfully!")
    print("*" * 60)
    print()


if __name__ == '__main__':
    main()
