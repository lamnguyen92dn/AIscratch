"""
Custom Neural Network Architecture for Code Analysis.

This module implements a hybrid Graph Neural Network (GNN) + Transformer architecture
optimized for code analysis with memory constraints (<8GB VRAM).
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Optional, Tuple
from dataclasses import dataclass


@dataclass
class ModelConfig:
    """Configuration for the CodeAnalyzerNetwork model."""
    
    embedding_dim: int = 256
    hidden_dim: int = 512
    num_gnn_layers: int = 4
    num_transformer_layers: int = 6
    num_attention_heads: int = 8
    feedforward_dim: int = 1024
    dropout: float = 0.1
    num_error_types: int = 20  # Number of error types to classify
    num_severity_levels: int = 4  # Critical, High, Medium, Low
    use_gradient_checkpointing: bool = True
    use_mixed_precision: bool = True


class GraphConvLayer(nn.Module):
    """
    Graph Convolutional Layer for processing AST structures.
    
    This layer performs message passing on graph-structured data (AST nodes)
    to aggregate information from neighboring nodes.
    
    Args:
        in_features: Input feature dimension
        out_features: Output feature dimension
        dropout: Dropout probability
        activation: Activation function to use
    """
    
    def __init__(
        self,
        in_features: int,
        out_features: int,
        dropout: float = 0.1,
        activation: str = 'relu'
    ):
        super().__init__()
        
        self.in_features = in_features
        self.out_features = out_features
        
        # Linear transformation for node features
        self.linear = nn.Linear(in_features, out_features)
        
        # Linear transformation for aggregated neighbor features
        self.linear_neighbor = nn.Linear(in_features, out_features)
        
        # Layer normalization for stability (better for graph data than batch norm)
        self.layer_norm = nn.LayerNorm(out_features)
        
        # Dropout for regularization
        self.dropout = nn.Dropout(dropout)
        
        # Activation function
        if activation == 'relu':
            self.activation = nn.ReLU()
        elif activation == 'leaky_relu':
            self.activation = nn.LeakyReLU(0.2)
        elif activation == 'gelu':
            self.activation = nn.GELU()
        else:
            raise ValueError(f"Unsupported activation: {activation}")
    
    def forward(
        self,
        node_features: torch.Tensor,
        adjacency_matrix: torch.Tensor
    ) -> torch.Tensor:
        """
        Forward pass of the graph convolutional layer.
        
        Args:
            node_features: Node feature matrix [num_nodes, in_features]
            adjacency_matrix: Adjacency matrix [num_nodes, num_nodes]
                             Can be sparse or dense
        
        Returns:
            Updated node features [num_nodes, out_features]
        """
        # Transform node features
        self_features = self.linear(node_features)
        
        # Aggregate neighbor features
        # adjacency_matrix @ node_features gives sum of neighbor features
        neighbor_features = torch.matmul(adjacency_matrix, node_features)
        neighbor_features = self.linear_neighbor(neighbor_features)
        
        # Combine self and neighbor features
        output = self_features + neighbor_features
        
        # Apply layer normalization
        output = self.layer_norm(output)
        
        # Apply activation
        output = self.activation(output)
        
        # Apply dropout
        output = self.dropout(output)
        
        return output


class GraphAttentionLayer(nn.Module):
    """
    Graph Attention Layer for weighted message passing.
    
    This layer learns attention weights for each edge in the graph,
    allowing the model to focus on more important connections.
    
    Args:
        in_features: Input feature dimension
        out_features: Output feature dimension
        num_heads: Number of attention heads
        dropout: Dropout probability
    """
    
    def __init__(
        self,
        in_features: int,
        out_features: int,
        num_heads: int = 4,
        dropout: float = 0.1
    ):
        super().__init__()
        
        assert out_features % num_heads == 0, \
            "out_features must be divisible by num_heads"
        
        self.in_features = in_features
        self.out_features = out_features
        self.num_heads = num_heads
        self.head_dim = out_features // num_heads
        
        # Linear transformations for query, key, value
        self.query = nn.Linear(in_features, out_features)
        self.key = nn.Linear(in_features, out_features)
        self.value = nn.Linear(in_features, out_features)
        
        # Output projection
        self.out_proj = nn.Linear(out_features, out_features)
        
        # Dropout
        self.dropout = nn.Dropout(dropout)
        
        # Scaling factor for attention scores
        self.scale = self.head_dim ** -0.5
    
    def forward(
        self,
        node_features: torch.Tensor,
        adjacency_matrix: torch.Tensor,
        mask: Optional[torch.Tensor] = None
    ) -> torch.Tensor:
        """
        Forward pass with attention mechanism.
        
        Args:
            node_features: Node features [num_nodes, in_features]
            adjacency_matrix: Adjacency matrix [num_nodes, num_nodes]
            mask: Optional mask for valid edges [num_nodes, num_nodes]
        
        Returns:
            Updated node features [num_nodes, out_features]
        """
        num_nodes = node_features.size(0)
        
        # Compute query, key, value
        Q = self.query(node_features)  # [num_nodes, out_features]
        K = self.key(node_features)
        V = self.value(node_features)
        
        # Reshape for multi-head attention
        Q = Q.view(num_nodes, self.num_heads, self.head_dim)
        K = K.view(num_nodes, self.num_heads, self.head_dim)
        V = V.view(num_nodes, self.num_heads, self.head_dim)
        
        # Compute attention scores
        # [num_nodes, num_heads, head_dim] @ [num_nodes, num_heads, head_dim].T
        # -> [num_nodes, num_heads, num_nodes]
        attention_scores = torch.einsum('nhd,mhd->nhm', Q, K) * self.scale
        
        # Apply adjacency mask (only attend to connected nodes)
        if mask is None:
            mask = adjacency_matrix.unsqueeze(1)  # [num_nodes, 1, num_nodes]
        
        attention_scores = attention_scores.masked_fill(mask == 0, float('-inf'))
        
        # Softmax to get attention weights
        attention_weights = F.softmax(attention_scores, dim=-1)
        attention_weights = self.dropout(attention_weights)
        
        # Apply attention to values
        # [num_nodes, num_heads, num_nodes] @ [num_nodes, num_heads, head_dim]
        # -> [num_nodes, num_heads, head_dim]
        output = torch.einsum('nhm,mhd->nhd', attention_weights, V)
        
        # Reshape back
        output = output.reshape(num_nodes, self.out_features)
        
        # Output projection
        output = self.out_proj(output)
        output = self.dropout(output)
        
        return output


class GraphPoolingLayer(nn.Module):
    """
    Graph pooling layer to aggregate node features into graph-level features.
    
    Supports multiple pooling strategies:
    - mean: Average pooling
    - max: Max pooling
    - sum: Sum pooling
    - attention: Learnable attention-based pooling
    
    Args:
        hidden_dim: Dimension of node features
        pooling_type: Type of pooling ('mean', 'max', 'sum', 'attention')
    """
    
    def __init__(self, hidden_dim: int, pooling_type: str = 'attention'):
        super().__init__()
        
        self.hidden_dim = hidden_dim
        self.pooling_type = pooling_type
        
        if pooling_type == 'attention':
            # Learnable attention weights
            self.attention_weights = nn.Sequential(
                nn.Linear(hidden_dim, hidden_dim // 2),
                nn.Tanh(),
                nn.Linear(hidden_dim // 2, 1)
            )
    
    def forward(
        self,
        node_features: torch.Tensor,
        batch_indices: Optional[torch.Tensor] = None
    ) -> torch.Tensor:
        """
        Pool node features to graph-level representation.
        
        Args:
            node_features: Node features [num_nodes, hidden_dim]
            batch_indices: Batch assignment for each node [num_nodes]
                          If None, assumes single graph
        
        Returns:
            Graph-level features [batch_size, hidden_dim]
        """
        if batch_indices is None:
            # Single graph case
            batch_indices = torch.zeros(node_features.size(0), dtype=torch.long)
        
        batch_size = batch_indices.max().item() + 1
        pooled_features = []
        
        for i in range(batch_size):
            # Get nodes for this graph
            mask = batch_indices == i
            graph_nodes = node_features[mask]
            
            if self.pooling_type == 'mean':
                pooled = graph_nodes.mean(dim=0)
            elif self.pooling_type == 'max':
                pooled = graph_nodes.max(dim=0)[0]
            elif self.pooling_type == 'sum':
                pooled = graph_nodes.sum(dim=0)
            elif self.pooling_type == 'attention':
                # Compute attention weights
                attn_scores = self.attention_weights(graph_nodes)  # [num_nodes, 1]
                attn_weights = F.softmax(attn_scores, dim=0)
                pooled = (graph_nodes * attn_weights).sum(dim=0)
            else:
                raise ValueError(f"Unsupported pooling type: {self.pooling_type}")
            
            pooled_features.append(pooled)
        
        return torch.stack(pooled_features)


class GNNEncoder(nn.Module):
    """
    Graph Neural Network encoder for processing AST structures.
    
    Stacks multiple graph convolutional layers with residual connections
    for deep feature extraction from code ASTs.
    
    Args:
        config: Model configuration
    """
    
    def __init__(self, config: ModelConfig):
        super().__init__()
        
        self.config = config
        
        # Initial node embedding
        self.node_embedding = nn.Linear(config.embedding_dim, config.hidden_dim)
        
        # Stack of GNN layers
        self.gnn_layers = nn.ModuleList([
            GraphConvLayer(
                in_features=config.hidden_dim,
                out_features=config.hidden_dim,
                dropout=config.dropout
            )
            for _ in range(config.num_gnn_layers)
        ])
        
        # Optional: Add attention layers for better expressiveness
        self.use_attention = True
        if self.use_attention:
            self.attention_layers = nn.ModuleList([
                GraphAttentionLayer(
                    in_features=config.hidden_dim,
                    out_features=config.hidden_dim,
                    num_heads=4,
                    dropout=config.dropout
                )
                for _ in range(config.num_gnn_layers)
            ])
        
        # Layer normalization for each layer
        self.layer_norms = nn.ModuleList([
            nn.LayerNorm(config.hidden_dim)
            for _ in range(config.num_gnn_layers)
        ])
        
        # Graph pooling
        self.pooling = GraphPoolingLayer(
            hidden_dim=config.hidden_dim,
            pooling_type='attention'
        )
    
    def forward(
        self,
        node_features: torch.Tensor,
        adjacency_matrix: torch.Tensor,
        batch_indices: Optional[torch.Tensor] = None
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        """
        Encode AST graph into feature representations.
        
        Args:
            node_features: Initial node features [num_nodes, embedding_dim]
            adjacency_matrix: Graph structure [num_nodes, num_nodes]
            batch_indices: Batch assignment [num_nodes]
        
        Returns:
            Tuple of:
                - Node-level features [num_nodes, hidden_dim]
                - Graph-level features [batch_size, hidden_dim]
        """
        # Initial embedding
        x = self.node_embedding(node_features)
        
        # Apply GNN layers with residual connections
        for i, (gnn_layer, layer_norm) in enumerate(
            zip(self.gnn_layers, self.layer_norms)
        ):
            # Store residual
            residual = x
            
            # Apply GNN layer
            x = gnn_layer(x, adjacency_matrix)
            
            # Optional: Apply attention layer
            if self.use_attention:
                x = x + self.attention_layers[i](x, adjacency_matrix)
            
            # Add residual connection
            x = x + residual
            
            # Layer normalization
            x = layer_norm(x)
        
        # Pool to graph-level features
        graph_features = self.pooling(x, batch_indices)
        
        return x, graph_features


class PositionalEncoding(nn.Module):
    """
    Positional encoding for transformer to inject sequence position information.
    
    Uses sinusoidal functions of different frequencies:
    PE(pos, 2i) = sin(pos / 10000^(2i/d_model))
    PE(pos, 2i+1) = cos(pos / 10000^(2i/d_model))
    
    Args:
        d_model: Dimension of the model
        max_len: Maximum sequence length
        dropout: Dropout probability
    """
    
    def __init__(self, d_model: int, max_len: int = 5000, dropout: float = 0.1):
        super().__init__()
        
        self.dropout = nn.Dropout(dropout)
        
        # Create positional encoding matrix
        position = torch.arange(max_len).unsqueeze(1)  # [max_len, 1]
        div_term = torch.exp(
            torch.arange(0, d_model, 2) * (-torch.log(torch.tensor(10000.0)) / d_model)
        )
        
        pe = torch.zeros(max_len, d_model)
        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)
        
        # Register as buffer (not a parameter, but should be saved with model)
        self.register_buffer('pe', pe)
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Add positional encoding to input.
        
        Args:
            x: Input tensor [batch_size, seq_len, d_model]
        
        Returns:
            Input with positional encoding added
        """
        # Add positional encoding
        # Handle case where input might have different embedding dimension
        seq_len = x.size(1)
        if x.size(-1) != self.pe.size(-1):
            # If dimensions don't match, project input first
            # This shouldn't happen in normal usage, but handle gracefully
            raise ValueError(
                f"Input dimension {x.size(-1)} doesn't match "
                f"positional encoding dimension {self.pe.size(-1)}"
            )
        x = x + self.pe[:seq_len, :].unsqueeze(0)
        return self.dropout(x)


class TransformerEncoder(nn.Module):
    """
    Transformer encoder for processing code sequences.
    
    Implements multi-head self-attention and feed-forward networks
    for capturing sequential dependencies in code.
    
    Args:
        config: Model configuration
    """
    
    def __init__(self, config: ModelConfig):
        super().__init__()
        
        self.config = config
        
        # Positional encoding
        self.positional_encoding = PositionalEncoding(
            d_model=config.hidden_dim,
            dropout=config.dropout
        )
        
        # Stack of transformer encoder layers
        encoder_layer = nn.TransformerEncoderLayer(
            d_model=config.hidden_dim,
            nhead=config.num_attention_heads,
            dim_feedforward=config.feedforward_dim,
            dropout=config.dropout,
            activation='gelu',
            batch_first=True,  # Use batch_first format
            norm_first=True  # Pre-norm architecture for better training
        )
        
        self.transformer_layers = nn.TransformerEncoder(
            encoder_layer,
            num_layers=config.num_transformer_layers,
            enable_nested_tensor=False  # Disable for compatibility
        )
        
        # Layer normalization
        self.layer_norm = nn.LayerNorm(config.hidden_dim)
    
    def forward(
        self,
        sequence: torch.Tensor,
        mask: Optional[torch.Tensor] = None,
        padding_mask: Optional[torch.Tensor] = None
    ) -> torch.Tensor:
        """
        Encode code sequence with transformer.
        
        Args:
            sequence: Input sequence [batch_size, seq_len, hidden_dim]
            mask: Attention mask [seq_len, seq_len] (optional)
            padding_mask: Padding mask [batch_size, seq_len] (optional)
                         True for positions to mask
        
        Returns:
            Encoded sequence [batch_size, seq_len, hidden_dim]
        """
        # Add positional encoding
        x = self.positional_encoding(sequence)
        
        # Apply transformer layers
        # Note: PyTorch TransformerEncoder expects src_key_padding_mask
        # where True indicates positions to ignore
        x = self.transformer_layers(
            x,
            mask=mask,
            src_key_padding_mask=padding_mask
        )
        
        # Final layer normalization
        x = self.layer_norm(x)
        
        return x


class CodeAnalyzerNetwork(nn.Module):
    """
    Hybrid Graph Neural Network + Transformer architecture for code analysis.
    
    This model combines:
    1. GNN encoder for processing AST structure
    2. Transformer encoder for processing code sequences
    3. Feature fusion layer to combine both representations
    4. Classification heads for error detection and severity classification
    
    Optimized for <8GB VRAM with gradient checkpointing and mixed precision support.
    
    Args:
        config: Model configuration
    """
    
    def __init__(self, config: ModelConfig):
        super().__init__()
        
        self.config = config
        
        # GNN encoder for AST structure
        self.gnn_encoder = GNNEncoder(config)
        
        # Projection layer for code sequence (embedding_dim -> hidden_dim)
        self.sequence_projection = nn.Linear(config.embedding_dim, config.hidden_dim)
        
        # Transformer encoder for code sequences
        self.transformer_encoder = TransformerEncoder(config)
        
        # Feature fusion layer
        self.fusion_layer = nn.Sequential(
            nn.Linear(config.hidden_dim * 2, config.hidden_dim),
            nn.LayerNorm(config.hidden_dim),
            nn.GELU(),
            nn.Dropout(config.dropout)
        )
        
        # Classification heads
        self.error_classifier = nn.Sequential(
            nn.Linear(config.hidden_dim, config.hidden_dim // 2),
            nn.LayerNorm(config.hidden_dim // 2),
            nn.GELU(),
            nn.Dropout(config.dropout),
            nn.Linear(config.hidden_dim // 2, config.num_error_types)
        )
        
        self.severity_classifier = nn.Sequential(
            nn.Linear(config.hidden_dim, config.hidden_dim // 4),
            nn.LayerNorm(config.hidden_dim // 4),
            nn.GELU(),
            nn.Dropout(config.dropout),
            nn.Linear(config.hidden_dim // 4, config.num_severity_levels)
        )
        
        # Confidence estimation head
        self.confidence_estimator = nn.Sequential(
            nn.Linear(config.hidden_dim, config.hidden_dim // 4),
            nn.GELU(),
            nn.Linear(config.hidden_dim // 4, 1),
            nn.Sigmoid()  # Output confidence score [0, 1]
        )
        
        # Initialize weights
        self._init_weights()
    
    def _init_weights(self):
        """Initialize model weights using Xavier/Kaiming initialization."""
        for module in self.modules():
            if isinstance(module, nn.Linear):
                nn.init.xavier_uniform_(module.weight)
                if module.bias is not None:
                    nn.init.zeros_(module.bias)
            elif isinstance(module, nn.LayerNorm):
                nn.init.ones_(module.weight)
                nn.init.zeros_(module.bias)
    
    def forward(
        self,
        ast_node_features: torch.Tensor,
        ast_adjacency_matrix: torch.Tensor,
        code_sequence: torch.Tensor,
        ast_batch_indices: Optional[torch.Tensor] = None,
        sequence_padding_mask: Optional[torch.Tensor] = None
    ) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Forward pass of the code analyzer network.
        
        Args:
            ast_node_features: AST node features [num_nodes, embedding_dim]
            ast_adjacency_matrix: AST adjacency matrix [num_nodes, num_nodes]
            code_sequence: Code token sequence [batch_size, seq_len, embedding_dim]
            ast_batch_indices: Batch assignment for AST nodes [num_nodes]
            sequence_padding_mask: Padding mask for sequences [batch_size, seq_len]
        
        Returns:
            Tuple of:
                - error_logits: Error type predictions [batch_size, num_error_types]
                - severity_logits: Severity predictions [batch_size, num_severity_levels]
                - confidence_scores: Confidence scores [batch_size, 1]
        """
        # Process AST structure with GNN
        if self.config.use_gradient_checkpointing and self.training:
            # Use gradient checkpointing to save memory during training
            ast_node_features_out, ast_graph_features = torch.utils.checkpoint.checkpoint(
                self._process_ast,
                ast_node_features,
                ast_adjacency_matrix,
                ast_batch_indices,
                use_reentrant=False
            )
        else:
            ast_node_features_out, ast_graph_features = self._process_ast(
                ast_node_features,
                ast_adjacency_matrix,
                ast_batch_indices
            )
        
        # Process code sequence with Transformer
        if self.config.use_gradient_checkpointing and self.training:
            sequence_features = torch.utils.checkpoint.checkpoint(
                self._process_sequence,
                code_sequence,
                sequence_padding_mask,
                use_reentrant=False
            )
        else:
            sequence_features = self._process_sequence(
                code_sequence,
                sequence_padding_mask
            )
        
        # Pool sequence features (use mean pooling over sequence length)
        # Mask out padding positions
        if sequence_padding_mask is not None:
            # Invert mask (True -> 0, False -> 1) and expand
            mask = (~sequence_padding_mask).unsqueeze(-1).float()
            sequence_features = (sequence_features * mask).sum(dim=1) / mask.sum(dim=1)
        else:
            sequence_features = sequence_features.mean(dim=1)
        
        # Combine features from both encoders
        combined_features = self.combine_features(ast_graph_features, sequence_features)
        
        # Classification heads
        error_logits = self.error_classifier(combined_features)
        severity_logits = self.severity_classifier(combined_features)
        confidence_scores = self.confidence_estimator(combined_features)
        
        return error_logits, severity_logits, confidence_scores
    
    def _process_ast(
        self,
        node_features: torch.Tensor,
        adjacency_matrix: torch.Tensor,
        batch_indices: Optional[torch.Tensor]
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        """Process AST with GNN encoder."""
        return self.gnn_encoder(node_features, adjacency_matrix, batch_indices)
    
    def _process_sequence(
        self,
        sequence: torch.Tensor,
        padding_mask: Optional[torch.Tensor]
    ) -> torch.Tensor:
        """Process code sequence with Transformer encoder."""
        # Project sequence to hidden_dim if needed
        if sequence.size(-1) != self.config.hidden_dim:
            sequence = self.sequence_projection(sequence)
        return self.transformer_encoder(sequence, padding_mask=padding_mask)
    
    def combine_features(
        self,
        ast_features: torch.Tensor,
        sequence_features: torch.Tensor
    ) -> torch.Tensor:
        """
        Combine AST and sequence features.
        
        Args:
            ast_features: Graph-level AST features [batch_size, hidden_dim]
            sequence_features: Pooled sequence features [batch_size, hidden_dim]
        
        Returns:
            Combined features [batch_size, hidden_dim]
        """
        # Concatenate features
        combined = torch.cat([ast_features, sequence_features], dim=-1)
        
        # Apply fusion layer
        fused = self.fusion_layer(combined)
        
        return fused
    
    def get_num_parameters(self) -> int:
        """Get total number of trainable parameters."""
        return sum(p.numel() for p in self.parameters() if p.requires_grad)
    
    def estimate_memory_usage(self, batch_size: int = 1) -> dict:
        """
        Estimate memory usage for the model.
        
        Args:
            batch_size: Batch size for estimation
        
        Returns:
            Dictionary with memory estimates in MB
        """
        # Parameter memory
        param_memory = sum(
            p.numel() * p.element_size() for p in self.parameters()
        ) / (1024 ** 2)
        
        # Gradient memory (same as parameters during training)
        gradient_memory = param_memory
        
        # Activation memory (rough estimate)
        # This depends on input size, but we can estimate for typical inputs
        activation_memory = batch_size * self.config.hidden_dim * 4 / (1024 ** 2)
        
        # Optimizer state memory (AdamW has 2x parameter memory)
        optimizer_memory = param_memory * 2
        
        total_memory = param_memory + gradient_memory + activation_memory + optimizer_memory
        
        return {
            'parameters_mb': param_memory,
            'gradients_mb': gradient_memory,
            'activations_mb': activation_memory,
            'optimizer_mb': optimizer_memory,
            'total_mb': total_memory,
            'total_gb': total_memory / 1024
        }


def normalize_adjacency_matrix(adjacency_matrix: torch.Tensor) -> torch.Tensor:
    """
    Normalize adjacency matrix for graph convolution.
    
    Applies symmetric normalization: D^(-1/2) @ A @ D^(-1/2)
    where D is the degree matrix.
    
    Args:
        adjacency_matrix: Adjacency matrix [num_nodes, num_nodes]
    
    Returns:
        Normalized adjacency matrix
    """
    # Add self-loops
    num_nodes = adjacency_matrix.size(0)
    adjacency_matrix = adjacency_matrix + torch.eye(num_nodes, device=adjacency_matrix.device)
    
    # Compute degree matrix
    degree = adjacency_matrix.sum(dim=1)
    
    # Compute D^(-1/2)
    degree_inv_sqrt = torch.pow(degree, -0.5)
    degree_inv_sqrt[torch.isinf(degree_inv_sqrt)] = 0.0
    
    # Create diagonal matrix
    degree_matrix_inv_sqrt = torch.diag(degree_inv_sqrt)
    
    # Symmetric normalization
    normalized = degree_matrix_inv_sqrt @ adjacency_matrix @ degree_matrix_inv_sqrt
    
    return normalized



class MemoryOptimizer:
    """
    Memory optimization utilities for training and inference.
    
    Provides:
    - Gradient checkpointing configuration
    - Mixed precision training setup
    - Model sharding for large models
    - Dynamic batch sizing based on available memory
    """
    
    @staticmethod
    def enable_gradient_checkpointing(model: nn.Module) -> None:
        """
        Enable gradient checkpointing for memory-efficient training.
        
        Gradient checkpointing trades compute for memory by not storing
        all intermediate activations during forward pass.
        
        Args:
            model: Model to enable checkpointing for
        """
        if hasattr(model, 'config'):
            model.config.use_gradient_checkpointing = True
        
        # Enable for transformer layers if present
        if hasattr(model, 'transformer_encoder'):
            for layer in model.transformer_encoder.transformer_layers.layers:
                if hasattr(layer, 'checkpoint'):
                    layer.checkpoint = True
    
    @staticmethod
    def setup_mixed_precision(device: str = 'cuda') -> torch.cuda.amp.GradScaler:
        """
        Setup mixed precision training (FP16/FP32).
        
        Mixed precision uses FP16 for most operations to reduce memory
        and increase speed, while keeping FP32 for numerical stability.
        
        Args:
            device: Device to use ('cuda' or 'cpu')
        
        Returns:
            GradScaler for automatic mixed precision
        """
        if device == 'cuda' and torch.cuda.is_available():
            return torch.cuda.amp.GradScaler()
        else:
            # Return dummy scaler for CPU
            return None
    
    @staticmethod
    def estimate_batch_size(
        model: nn.Module,
        sample_input: dict,
        max_memory_gb: float = 8.0,
        safety_factor: float = 0.8
    ) -> int:
        """
        Estimate optimal batch size based on available memory.
        
        Args:
            model: Model to estimate for
            sample_input: Sample input dictionary
            max_memory_gb: Maximum memory to use in GB
            safety_factor: Safety factor (use 80% of available memory)
        
        Returns:
            Recommended batch size
        """
        # Try different batch sizes and measure memory
        device = next(model.parameters()).device
        model.eval()
        
        batch_sizes = [1, 2, 4, 8, 16, 32]
        max_memory_bytes = max_memory_gb * 1024 ** 3 * safety_factor
        
        optimal_batch_size = 1
        
        with torch.no_grad():
            for batch_size in batch_sizes:
                try:
                    # Create batched input
                    batched_input = {
                        k: v.repeat(batch_size, *([1] * (v.dim() - 1)))
                        if v.dim() > 0 else v
                        for k, v in sample_input.items()
                    }
                    
                    # Forward pass
                    _ = model(**batched_input)
                    
                    # Check memory usage
                    if device.type == 'cuda':
                        memory_used = torch.cuda.memory_allocated(device)
                        if memory_used < max_memory_bytes:
                            optimal_batch_size = batch_size
                        else:
                            break
                    else:
                        optimal_batch_size = batch_size
                        
                except RuntimeError as e:
                    if 'out of memory' in str(e):
                        break
                    raise
        
        return optimal_batch_size
    
    @staticmethod
    def shard_model(
        model: nn.Module,
        num_shards: int = 2
    ) -> nn.ModuleList:
        """
        Shard model across multiple devices or memory segments.
        
        This is a simplified version - for production, use libraries like
        DeepSpeed or FairScale for more sophisticated sharding.
        
        Args:
            model: Model to shard
            num_shards: Number of shards
        
        Returns:
            List of model shards
        """
        # Get all modules
        modules = list(model.children())
        
        # Divide modules into shards
        shard_size = len(modules) // num_shards
        shards = []
        
        for i in range(num_shards):
            start_idx = i * shard_size
            end_idx = start_idx + shard_size if i < num_shards - 1 else len(modules)
            shard_modules = modules[start_idx:end_idx]
            shards.append(nn.Sequential(*shard_modules))
        
        return nn.ModuleList(shards)
    
    @staticmethod
    def optimize_for_inference(model: nn.Module) -> nn.Module:
        """
        Optimize model for inference (reduce memory and increase speed).
        
        Args:
            model: Model to optimize
        
        Returns:
            Optimized model
        """
        # Set to eval mode
        model.eval()
        
        # Disable gradient computation
        for param in model.parameters():
            param.requires_grad = False
        
        # Fuse operations if possible (e.g., Conv + BatchNorm)
        if hasattr(torch, 'jit'):
            try:
                # Try to JIT compile for faster inference
                model = torch.jit.script(model)
            except Exception:
                # JIT compilation might fail for complex models
                pass
        
        return model
    
    @staticmethod
    def quantize_model(
        model: nn.Module,
        quantization_type: str = 'dynamic'
    ) -> nn.Module:
        """
        Quantize model to reduce memory and increase speed.
        
        Args:
            model: Model to quantize
            quantization_type: Type of quantization ('dynamic', 'static', 'qat')
        
        Returns:
            Quantized model
        """
        model.eval()
        
        if quantization_type == 'dynamic':
            # Dynamic quantization (easiest, works well for LSTMs/Transformers)
            quantized_model = torch.quantization.quantize_dynamic(
                model,
                {nn.Linear, nn.LSTM, nn.GRU},
                dtype=torch.qint8
            )
        elif quantization_type == 'static':
            # Static quantization (requires calibration data)
            # This is a placeholder - full implementation needs calibration
            model.qconfig = torch.quantization.get_default_qconfig('fbgemm')
            quantized_model = torch.quantization.prepare(model, inplace=False)
            # Would need to run calibration data through model here
            quantized_model = torch.quantization.convert(quantized_model, inplace=False)
        else:
            raise ValueError(f"Unsupported quantization type: {quantization_type}")
        
        return quantized_model


class MemoryMonitor:
    """
    Monitor memory usage during training and inference.
    
    Tracks:
    - Peak memory usage
    - Current memory usage
    - Memory allocation history
    """
    
    def __init__(self, device: str = 'cuda'):
        self.device = device
        self.peak_memory = 0
        self.memory_history = []
    
    def reset(self):
        """Reset memory tracking."""
        self.peak_memory = 0
        self.memory_history = []
        if self.device == 'cuda' and torch.cuda.is_available():
            torch.cuda.reset_peak_memory_stats()
    
    def get_current_memory_mb(self) -> float:
        """Get current memory usage in MB."""
        if self.device == 'cuda' and torch.cuda.is_available():
            return torch.cuda.memory_allocated() / (1024 ** 2)
        else:
            # For CPU, this is more complex - would need psutil
            return 0.0
    
    def get_peak_memory_mb(self) -> float:
        """Get peak memory usage in MB."""
        if self.device == 'cuda' and torch.cuda.is_available():
            return torch.cuda.max_memory_allocated() / (1024 ** 2)
        else:
            return self.peak_memory
    
    def get_peak_memory_gb(self) -> float:
        """Get peak memory usage in GB."""
        return self.get_peak_memory_mb() / 1024
    
    def record_memory(self):
        """Record current memory usage."""
        current = self.get_current_memory_mb()
        self.memory_history.append(current)
        self.peak_memory = max(self.peak_memory, current)
    
    def get_memory_summary(self) -> dict:
        """Get summary of memory usage."""
        return {
            'current_mb': self.get_current_memory_mb(),
            'peak_mb': self.get_peak_memory_mb(),
            'peak_gb': self.get_peak_memory_gb(),
            'history': self.memory_history
        }
    
    def __enter__(self):
        """Context manager entry."""
        self.reset()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.record_memory()


def create_model_with_memory_optimization(
    config: ModelConfig,
    enable_checkpointing: bool = True,
    enable_mixed_precision: bool = True,
    device: str = 'cuda'
) -> Tuple[CodeAnalyzerNetwork, Optional[torch.cuda.amp.GradScaler]]:
    """
    Create model with memory optimization enabled.
    
    Args:
        config: Model configuration
        enable_checkpointing: Enable gradient checkpointing
        enable_mixed_precision: Enable mixed precision training
        device: Device to use
    
    Returns:
        Tuple of (model, grad_scaler)
    """
    # Update config
    config.use_gradient_checkpointing = enable_checkpointing
    config.use_mixed_precision = enable_mixed_precision
    
    # Create model
    model = CodeAnalyzerNetwork(config)
    
    # Move to device
    model = model.to(device)
    
    # Setup mixed precision
    grad_scaler = None
    if enable_mixed_precision:
        grad_scaler = MemoryOptimizer.setup_mixed_precision(device)
    
    return model, grad_scaler
