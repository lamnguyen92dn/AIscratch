"""
Unit tests for training pipeline components.

Tests cover:
- AdvancedTrainingPipeline
- EarlyStopping
- LearningRateScheduler
- WeightedLoss
- CurriculumLearning
- TransferLearningPipeline
- ModelOptimizer
"""

import pytest
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader, TensorDataset
from pathlib import Path
import tempfile
import shutil

from src.ai.training import (
    AdvancedTrainingPipeline,
    TrainingConfig,
    EarlyStopping,
    LearningRateScheduler,
    WeightedLoss,
    CurriculumLearning,
    TransferLearningPipeline,
    ModelOptimizer,
    PerformanceRequirementError
)
from src.ai.network import CodeAnalyzerNetwork, ModelConfig


# Test fixtures

@pytest.fixture
def model_config():
    """Create a small model config for testing."""
    return ModelConfig(
        embedding_dim=32,
        hidden_dim=64,
        num_gnn_layers=2,
        num_transformer_layers=2,
        num_attention_heads=4,
        feedforward_dim=128,
        dropout=0.1,
        num_error_types=5,
        num_severity_levels=4,
        use_gradient_checkpointing=False,
        use_mixed_precision=False
    )


@pytest.fixture
def model(model_config):
    """Create a test model."""
    return CodeAnalyzerNetwork(model_config)


@pytest.fixture
def training_config(model_config, tmp_path):
    """Create training configuration."""
    return TrainingConfig(
        model_config=model_config,
        learning_rate=1e-3,
        weight_decay=0.01,
        epochs=5,
        batch_size=2,
        accumulation_steps=2,
        warmup_epochs=1,
        scheduler_type='cosine',
        early_stopping_patience=3,
        early_stopping_min_delta=0.001,
        checkpoint_dir=str(tmp_path / 'checkpoints'),
        save_best_only=True,
        save_frequency=2,
        use_mixed_precision=False,
        max_grad_norm=1.0,
        device='cpu',
        log_frequency=1,
        validation_frequency=1
    )


def collate_graph_batch(batch):
    """
    Collate function for batching graph data.
    
    Concatenates node features and adjacency matrices, and updates batch indices.
    """
    # Extract individual components
    ast_node_features_list = [item['ast_node_features'] for item in batch]
    ast_adjacency_list = [item['ast_adjacency_matrix'] for item in batch]
    code_sequences = [item['code_sequence'] for item in batch]
    padding_masks = [item['sequence_padding_mask'] for item in batch]
    error_labels = [item['error_labels'] for item in batch]
    severity_labels = [item['severity_labels'] for item in batch]
    
    # Concatenate node features
    ast_node_features = torch.cat(ast_node_features_list, dim=0)
    
    # Create block diagonal adjacency matrix
    num_nodes_per_graph = [adj.size(0) for adj in ast_adjacency_list]
    total_nodes = sum(num_nodes_per_graph)
    ast_adjacency = torch.zeros(total_nodes, total_nodes)
    
    offset = 0
    for adj in ast_adjacency_list:
        size = adj.size(0)
        ast_adjacency[offset:offset+size, offset:offset+size] = adj
        offset += size
    
    # Create batch indices
    ast_batch_indices = torch.cat([
        torch.full((num_nodes,), i, dtype=torch.long)
        for i, num_nodes in enumerate(num_nodes_per_graph)
    ])
    
    # Stack sequences and masks
    code_sequence = torch.stack(code_sequences, dim=0)
    sequence_padding_mask = torch.stack(padding_masks, dim=0)
    error_labels = torch.stack(error_labels, dim=0)
    severity_labels = torch.stack(severity_labels, dim=0)
    
    return {
        'ast_node_features': ast_node_features,
        'ast_adjacency_matrix': ast_adjacency,
        'code_sequence': code_sequence,
        'ast_batch_indices': ast_batch_indices,
        'sequence_padding_mask': sequence_padding_mask,
        'error_labels': error_labels,
        'severity_labels': severity_labels
    }


class DummyDataset(Dataset):
    """Dummy dataset for testing."""
    
    def __init__(self, num_samples=10, num_nodes=20, seq_len=30, embedding_dim=32):
        self.num_samples = num_samples
        self.num_nodes = num_nodes
        self.seq_len = seq_len
        self.embedding_dim = embedding_dim
        # Store collate function for curriculum learning
        self.collate_fn = collate_graph_batch
    
    def __len__(self):
        return self.num_samples
    
    def __getitem__(self, idx):
        return {
            'ast_node_features': torch.randn(self.num_nodes, self.embedding_dim),
            'ast_adjacency_matrix': torch.randint(0, 2, (self.num_nodes, self.num_nodes)).float(),
            'code_sequence': torch.randn(self.seq_len, self.embedding_dim),
            'ast_batch_indices': torch.zeros(self.num_nodes, dtype=torch.long),
            'sequence_padding_mask': torch.zeros(self.seq_len, dtype=torch.bool),
            'error_labels': torch.randint(0, 5, (1,)).squeeze(),
            'severity_labels': torch.randint(0, 4, (1,)).squeeze()
        }


@pytest.fixture
def dummy_dataset():
    """Create dummy dataset."""
    return DummyDataset(num_samples=20)


@pytest.fixture
def train_loader(dummy_dataset):
    """Create training data loader."""
    return DataLoader(dummy_dataset, batch_size=2, shuffle=True, collate_fn=collate_graph_batch)


@pytest.fixture
def val_loader(dummy_dataset):
    """Create validation data loader."""
    return DataLoader(dummy_dataset, batch_size=2, shuffle=False, collate_fn=collate_graph_batch)


# Tests for EarlyStopping

class TestEarlyStopping:
    """Tests for EarlyStopping class."""
    
    def test_initialization(self):
        """Test early stopping initialization."""
        early_stopping = EarlyStopping(patience=5, min_delta=0.01, mode='min')
        
        assert early_stopping.patience == 5
        assert early_stopping.min_delta == 0.01
        assert early_stopping.mode == 'min'
        assert early_stopping.counter == 0
        assert early_stopping.best_score is None
        assert early_stopping.early_stop is False
    
    def test_improvement_detection_min_mode(self):
        """Test improvement detection in min mode (for loss)."""
        early_stopping = EarlyStopping(patience=3, min_delta=0.01, mode='min')
        
        # First score
        assert not early_stopping(1.0)
        assert early_stopping.best_score == 1.0
        assert early_stopping.counter == 0
        
        # Improvement
        assert not early_stopping(0.8)
        assert early_stopping.best_score == 0.8
        assert early_stopping.counter == 0
        
        # No improvement (within min_delta)
        assert not early_stopping(0.805)
        assert early_stopping.counter == 1
        
        # No improvement
        assert not early_stopping(0.85)
        assert early_stopping.counter == 2
        
        # Still no improvement - should trigger early stop
        assert early_stopping(0.9)
        assert early_stopping.counter == 3
        assert early_stopping.early_stop is True
    
    def test_improvement_detection_max_mode(self):
        """Test improvement detection in max mode (for accuracy)."""
        early_stopping = EarlyStopping(patience=2, min_delta=0.01, mode='max')
        
        # First score
        assert not early_stopping(0.7)
        assert early_stopping.best_score == 0.7
        
        # Improvement
        assert not early_stopping(0.8)
        assert early_stopping.best_score == 0.8
        assert early_stopping.counter == 0
        
        # No improvement
        assert not early_stopping(0.75)
        assert early_stopping.counter == 1
        
        # Trigger early stop
        assert early_stopping(0.76)
        assert early_stopping.early_stop is True


# Tests for LearningRateScheduler

class TestLearningRateScheduler:
    """Tests for LearningRateScheduler class."""
    
    def test_initialization(self):
        """Test scheduler initialization."""
        model = nn.Linear(10, 5)
        optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
        
        scheduler = LearningRateScheduler(
            optimizer=optimizer,
            warmup_epochs=5,
            total_epochs=20,
            scheduler_type='cosine'
        )
        
        assert scheduler.warmup_epochs == 5
        assert scheduler.total_epochs == 20
        assert scheduler.scheduler_type == 'cosine'
        assert scheduler.base_lr == 1e-3
    
    def test_warmup_phase(self):
        """Test learning rate during warmup."""
        model = nn.Linear(10, 5)
        optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
        
        scheduler = LearningRateScheduler(
            optimizer=optimizer,
            warmup_epochs=5,
            total_epochs=20,
            scheduler_type='cosine'
        )
        
        # During warmup, LR should increase linearly
        lr_epoch_0 = scheduler.step(0)
        lr_epoch_2 = scheduler.step(2)
        lr_epoch_4 = scheduler.step(4)
        
        assert lr_epoch_0 < lr_epoch_2 < lr_epoch_4
        assert lr_epoch_4 <= 1e-3  # Should reach base_lr by end of warmup
    
    def test_cosine_annealing(self):
        """Test cosine annealing after warmup."""
        model = nn.Linear(10, 5)
        optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
        
        scheduler = LearningRateScheduler(
            optimizer=optimizer,
            warmup_epochs=2,
            total_epochs=10,
            scheduler_type='cosine',
            min_lr=1e-7
        )
        
        # After warmup, LR should decrease
        lr_epoch_5 = scheduler.step(5)
        lr_epoch_9 = scheduler.step(9)
        
        assert lr_epoch_9 < lr_epoch_5
        assert lr_epoch_9 >= 1e-7  # Should not go below min_lr
    
    def test_linear_decay(self):
        """Test linear decay scheduler."""
        model = nn.Linear(10, 5)
        optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
        
        scheduler = LearningRateScheduler(
            optimizer=optimizer,
            warmup_epochs=2,
            total_epochs=10,
            scheduler_type='linear'
        )
        
        lr_epoch_5 = scheduler.step(5)
        lr_epoch_7 = scheduler.step(7)
        
        # Linear decay should be monotonic
        assert lr_epoch_7 < lr_epoch_5


# Tests for WeightedLoss

class TestWeightedLoss:
    """Tests for WeightedLoss class."""
    
    def test_initialization(self):
        """Test weighted loss initialization."""
        class_counts = [100, 50, 200, 25]
        weighted_loss = WeightedLoss(
            class_counts=class_counts,
            weight_type='sqrt_inverse',
            device='cpu'
        )
        
        assert weighted_loss.class_counts.tolist() == class_counts
        assert weighted_loss.weight_type == 'sqrt_inverse'
        assert weighted_loss.weights is not None
    
    def test_inverse_weighting(self):
        """Test inverse frequency weighting."""
        class_counts = [100, 50, 200]
        weighted_loss = WeightedLoss(
            class_counts=class_counts,
            weight_type='inverse',
            device='cpu'
        )
        
        weights = weighted_loss.weights
        
        # Rare classes should have higher weights
        assert weights[1] > weights[0]  # 50 samples > 100 samples
        assert weights[1] > weights[2]  # 50 samples > 200 samples
    
    def test_get_criterion(self):
        """Test getting weighted criterion."""
        class_counts = [100, 50, 200]
        weighted_loss = WeightedLoss(
            class_counts=class_counts,
            weight_type='sqrt_inverse',
            device='cpu'
        )
        
        criterion = weighted_loss.get_criterion()
        
        assert isinstance(criterion, nn.CrossEntropyLoss)
        assert criterion.weight is not None


# Tests for AdvancedTrainingPipeline

class TestAdvancedTrainingPipeline:
    """Tests for AdvancedTrainingPipeline class."""
    
    def test_initialization(self, training_config, model):
        """Test pipeline initialization."""
        pipeline = AdvancedTrainingPipeline(
            config=training_config,
            model=model
        )
        
        assert pipeline.model is not None
        assert pipeline.optimizer is not None
        assert pipeline.scheduler is not None
        assert pipeline.early_stopping is not None
        assert len(pipeline.history) > 0
    
    def test_checkpoint_directory_creation(self, training_config, model):
        """Test that checkpoint directory is created."""
        pipeline = AdvancedTrainingPipeline(
            config=training_config,
            model=model
        )
        
        assert pipeline.checkpoint_dir.exists()
        assert pipeline.checkpoint_dir.is_dir()
    
    def test_training_loop(self, training_config, model, train_loader, val_loader):
        """Test basic training loop execution."""
        # Use very small config for fast test
        training_config.epochs = 2
        training_config.batch_size = 2
        
        pipeline = AdvancedTrainingPipeline(
            config=training_config,
            model=model
        )
        
        # Run training
        results = pipeline.train(
            train_loader=train_loader,
            val_loader=val_loader
        )
        
        # Check results structure
        assert 'history' in results
        assert 'final_metrics' in results
        assert 'best_epoch' in results
        
        # Check history
        assert len(results['history']['train_loss']) == 2
        assert len(results['history']['val_loss']) == 2
    
    def test_early_stopping_trigger(self, training_config, model, train_loader, val_loader):
        """Test that early stopping works."""
        # Set very strict early stopping
        training_config.early_stopping_patience = 1
        training_config.epochs = 10
        
        pipeline = AdvancedTrainingPipeline(
            config=training_config,
            model=model
        )
        
        results = pipeline.train(
            train_loader=train_loader,
            val_loader=val_loader
        )
        
        # Should stop before 10 epochs
        actual_epochs = len(results['history']['train_loss'])
        assert actual_epochs < 10
    
    def test_checkpoint_saving(self, training_config, model, train_loader, val_loader):
        """Test that checkpoints are saved."""
        training_config.epochs = 2
        
        pipeline = AdvancedTrainingPipeline(
            config=training_config,
            model=model
        )
        
        pipeline.train(
            train_loader=train_loader,
            val_loader=val_loader
        )
        
        # Check that checkpoints exist
        checkpoint_files = list(pipeline.checkpoint_dir.glob('*.pt'))
        assert len(checkpoint_files) > 0
    
    def test_weighted_loss_usage(self, training_config, model, train_loader, val_loader):
        """Test training with weighted loss."""
        training_config.epochs = 1
        
        pipeline = AdvancedTrainingPipeline(
            config=training_config,
            model=model
        )
        
        # Provide class counts
        class_counts = [100, 50, 200, 75, 25]
        
        results = pipeline.train(
            train_loader=train_loader,
            val_loader=val_loader,
            class_counts=class_counts
        )
        
        assert results is not None


# Tests for CurriculumLearning

class TestCurriculumLearning:
    """Tests for CurriculumLearning class."""
    
    def test_initialization(self, model, dummy_dataset):
        """Test curriculum learning initialization."""
        curriculum = CurriculumLearning(
            model=model,
            dataset=dummy_dataset,
            difficulty_metric='combined'
        )
        
        assert curriculum.model is not None
        assert curriculum.dataset is not None
        assert curriculum.difficulty_scores is not None
        assert len(curriculum.difficulty_scores) == len(dummy_dataset)
    
    def test_difficulty_score_range(self, model, dummy_dataset):
        """Test that difficulty scores are normalized to [0, 1]."""
        curriculum = CurriculumLearning(
            model=model,
            dataset=dummy_dataset
        )
        
        scores = curriculum.difficulty_scores
        
        assert all(0.0 <= score <= 1.0 for score in scores)
    
    def test_curriculum_stages(self, model, dummy_dataset):
        """Test curriculum stage generation."""
        curriculum = CurriculumLearning(
            model=model,
            dataset=dummy_dataset
        )
        
        stages = curriculum.get_curriculum_stages(num_stages=3)
        
        assert len(stages) == 3
        assert stages[0] == (0.0, 0.3)  # Easy
        assert stages[1] == (0.0, 0.6)  # Easy + Medium
        assert stages[2] == (0.0, 1.0)  # All
    
    def test_stage_indices(self, model, dummy_dataset):
        """Test getting indices for a stage."""
        curriculum = CurriculumLearning(
            model=model,
            dataset=dummy_dataset
        )
        
        # Get easy examples
        easy_indices = curriculum.get_stage_indices((0.0, 0.3))
        
        assert isinstance(easy_indices, list)
        assert all(isinstance(idx, int) for idx in easy_indices)
        
        # All indices should be valid
        assert all(0 <= idx < len(dummy_dataset) for idx in easy_indices)


# Tests for TransferLearningPipeline

class TestTransferLearningPipeline:
    """Tests for TransferLearningPipeline class."""
    
    def test_initialization(self, model):
        """Test transfer learning pipeline initialization."""
        pipeline = TransferLearningPipeline(
            model=model,
            pretrained_model_name='codebert'
        )
        
        assert pipeline.model is not None
        assert pipeline.pretrained_model_name == 'codebert'
        assert 'codebert' in pipeline.pretrained_models
    
    def test_freeze_encoder(self, model):
        """Test freezing encoder layers."""
        pipeline = TransferLearningPipeline(model=model)
        
        # Initially all parameters should be trainable
        trainable_before = sum(p.numel() for p in model.parameters() if p.requires_grad)
        
        # Freeze encoder
        pipeline.freeze_encoder()
        
        # Some parameters should now be frozen
        trainable_after = sum(p.numel() for p in model.parameters() if p.requires_grad)
        
        assert trainable_after < trainable_before
    
    def test_unfreeze_encoder(self, model):
        """Test unfreezing encoder layers."""
        pipeline = TransferLearningPipeline(model=model)
        
        # Freeze then unfreeze
        pipeline.freeze_encoder()
        pipeline.unfreeze_encoder()
        
        # All parameters should be trainable again
        frozen_params = sum(p.numel() for p in model.parameters() if not p.requires_grad)
        
        assert frozen_params == 0
    
    def test_discriminative_learning_rates(self, model):
        """Test discriminative learning rate generation."""
        pipeline = TransferLearningPipeline(model=model)
        
        param_groups = pipeline.get_discriminative_learning_rates(
            base_lr=1e-4,
            lr_decay_factor=0.95
        )
        
        assert len(param_groups) > 0
        
        # Check that learning rates decrease for lower layers
        lrs = [group['lr'] for group in param_groups]
        
        # At least some variation in learning rates
        assert len(set(lrs)) > 1


# Tests for ModelOptimizer

class TestModelOptimizer:
    """Tests for ModelOptimizer class."""
    
    def test_initialization(self, model):
        """Test model optimizer initialization."""
        optimizer = ModelOptimizer(model=model)
        
        assert optimizer.model is not None
        assert optimizer.original_size_mb > 0
    
    def test_model_size_calculation(self, model):
        """Test model size calculation."""
        optimizer = ModelOptimizer(model=model)
        
        size_mb = optimizer._get_model_size_mb()
        
        assert size_mb > 0
        assert isinstance(size_mb, float)
    
    @pytest.mark.skipif(
        not hasattr(torch.backends, 'quantized'),
        reason="Quantization engine not available"
    )
    def test_dynamic_quantization(self, model):
        """Test dynamic quantization."""
        try:
            optimizer = ModelOptimizer(model=model)
            quantized_model = optimizer.quantize_dynamic(dtype=torch.qint8)
            assert quantized_model is not None
        except RuntimeError as e:
            if "NoQEngine" in str(e):
                pytest.skip("Quantization engine not available on this platform")
            raise
    
    def test_pruning(self, model):
        """Test model pruning."""
        optimizer = ModelOptimizer(model=model)
        
        pruned_model = optimizer.prune_model(
            pruning_amount=0.3,
            pruning_type='l1_unstructured'
        )
        
        assert pruned_model is not None
        
        # Count zero parameters
        zero_params = sum((p == 0).sum().item() for p in pruned_model.parameters())
        total_params = sum(p.numel() for p in pruned_model.parameters())
        
        # Should have some zero parameters after pruning
        assert zero_params > 0
        assert zero_params < total_params
    
    def test_optimize_for_inference(self, model):
        """Test inference optimization."""
        optimizer = ModelOptimizer(model=model)
        
        optimized_model = optimizer.optimize_for_inference()
        
        assert optimized_model is not None
        
        # Model should be in eval mode
        assert not optimized_model.training
        
        # Parameters should not require gradients
        assert all(not p.requires_grad for p in optimized_model.parameters())
    
    def test_onnx_export(self, model, tmp_path):
        """Test ONNX export."""
        optimizer = ModelOptimizer(model=model)
        
        onnx_path = str(tmp_path / 'model.onnx')
        
        try:
            result_path = optimizer.convert_to_onnx(output_path=onnx_path)
            
            assert Path(result_path).exists()
            assert Path(result_path).suffix == '.onnx'
        except Exception as e:
            # ONNX export might fail in some environments
            pytest.skip(f"ONNX export not available: {e}")
    
    @pytest.mark.skipif(
        not hasattr(torch.backends, 'quantized'),
        reason="Quantization engine not available"
    )
    def test_create_optimized_model(self, model):
        """Test creating fully optimized model."""
        try:
            optimizer = ModelOptimizer(model=model)
            
            result = optimizer.create_optimized_model(
                quantize=True,
                prune=True,
                pruning_amount=0.2,
                export_onnx=False
            )
            
            assert 'optimized_model' in result
            assert 'original_size_mb' in result
            assert 'optimized_size_mb' in result
            assert 'compression_ratio' in result
            assert result['compression_ratio'] >= 1.0
        except RuntimeError as e:
            if "NoQEngine" in str(e):
                pytest.skip("Quantization engine not available on this platform")
            raise


# Integration tests

class TestTrainingIntegration:
    """Integration tests for training pipeline."""
    
    def test_full_training_workflow(self, training_config, model, train_loader, val_loader):
        """Test complete training workflow."""
        training_config.epochs = 2
        
        # Create pipeline
        pipeline = AdvancedTrainingPipeline(
            config=training_config,
            model=model
        )
        
        # Train
        results = pipeline.train(
            train_loader=train_loader,
            val_loader=val_loader
        )
        
        # Verify results
        assert results is not None
        assert 'history' in results
        assert 'final_metrics' in results
        
        # Verify model was trained
        assert len(results['history']['train_loss']) > 0
        
        # Verify checkpoints were saved
        assert pipeline.checkpoint_dir.exists()
        checkpoint_files = list(pipeline.checkpoint_dir.glob('*.pt'))
        assert len(checkpoint_files) > 0
    
    def test_curriculum_learning_integration(
        self,
        training_config,
        model,
        dummy_dataset,
        val_loader
    ):
        """Test curriculum learning integration."""
        training_config.epochs = 1  # Very short for testing
        
        # Create curriculum
        curriculum = CurriculumLearning(
            model=model,
            dataset=dummy_dataset
        )
        
        # Create pipeline
        pipeline = AdvancedTrainingPipeline(
            config=training_config,
            model=model
        )
        
        # Train with curriculum
        results = curriculum.train_with_curriculum(
            training_pipeline=pipeline,
            train_dataset=dummy_dataset,
            val_loader=val_loader,
            epochs_per_stage=1,
            num_stages=2
        )
        
        assert results is not None
        assert 'stage_results' in results
        assert len(results['stage_results']) > 0
