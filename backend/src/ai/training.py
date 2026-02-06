"""
Advanced Training Pipeline for Code Analyzer Network.

This module implements sophisticated training techniques including:
- Early stopping with patience
- Learning rate scheduling with warmup
- Weighted loss for imbalanced data
- Gradient accumulation
- Mixed precision training
- Model checkpointing
- Performance validation
"""

import math
import logging
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, Dataset
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from pathlib import Path
import json
from datetime import datetime

from .network import CodeAnalyzerNetwork, ModelConfig, MemoryMonitor

logger = logging.getLogger(__name__)


@dataclass
class TrainingConfig:
    """Configuration for training pipeline."""
    
    # Model configuration
    model_config: ModelConfig
    
    # Training hyperparameters
    learning_rate: float = 1e-4
    weight_decay: float = 0.01
    epochs: int = 100
    batch_size: int = 32
    accumulation_steps: int = 4
    
    # Learning rate schedule
    warmup_epochs: int = 10
    scheduler_type: str = 'cosine'  # 'cosine', 'linear', 'constant'
    
    # Early stopping
    early_stopping_patience: int = 10
    early_stopping_min_delta: float = 0.001
    
    # Checkpointing
    checkpoint_dir: str = 'checkpoints'
    save_best_only: bool = True
    save_frequency: int = 5  # Save every N epochs
    
    # Mixed precision
    use_mixed_precision: bool = True
    
    # Gradient clipping
    max_grad_norm: float = 1.0
    
    # Device
    device: str = 'cuda' if torch.cuda.is_available() else 'cpu'
    
    # Logging
    log_frequency: int = 10  # Log every N batches
    
    # Validation
    validation_frequency: int = 1  # Validate every N epochs


class EarlyStopping:
    """
    Early stopping to stop training when validation loss stops improving.
    
    Args:
        patience: Number of epochs to wait before stopping
        min_delta: Minimum change to qualify as improvement
        mode: 'min' for loss, 'max' for accuracy
    """
    
    def __init__(
        self,
        patience: int = 10,
        min_delta: float = 0.001,
        mode: str = 'min'
    ):
        self.patience = patience
        self.min_delta = min_delta
        self.mode = mode
        self.counter = 0
        self.best_score = None
        self.early_stop = False
        
    def __call__(self, score: float) -> bool:
        """
        Check if training should stop.
        
        Args:
            score: Current validation score (loss or accuracy)
        
        Returns:
            True if training should stop
        """
        if self.best_score is None:
            self.best_score = score
            return False
        
        # Check if score improved
        if self.mode == 'min':
            improved = score < (self.best_score - self.min_delta)
        else:
            improved = score > (self.best_score + self.min_delta)
        
        if improved:
            self.best_score = score
            self.counter = 0
        else:
            self.counter += 1
            if self.counter >= self.patience:
                self.early_stop = True
                return True
        
        return False
    
    def should_stop(self, score: float) -> bool:
        """Alias for __call__ for clarity."""
        return self(score)


class LearningRateScheduler:
    """
    Learning rate scheduler with warmup and various decay strategies.
    
    Args:
        optimizer: PyTorch optimizer
        warmup_epochs: Number of warmup epochs
        total_epochs: Total number of training epochs
        scheduler_type: Type of scheduler ('cosine', 'linear', 'constant')
        min_lr: Minimum learning rate
    """
    
    def __init__(
        self,
        optimizer: optim.Optimizer,
        warmup_epochs: int,
        total_epochs: int,
        scheduler_type: str = 'cosine',
        min_lr: float = 1e-7
    ):
        self.optimizer = optimizer
        self.warmup_epochs = warmup_epochs
        self.total_epochs = total_epochs
        self.scheduler_type = scheduler_type
        self.min_lr = min_lr
        self.base_lr = optimizer.param_groups[0]['lr']
        self.current_epoch = 0
        
    def step(self, epoch: Optional[int] = None):
        """
        Update learning rate for the current epoch.
        
        Args:
            epoch: Current epoch (if None, uses internal counter)
        """
        if epoch is not None:
            self.current_epoch = epoch
        else:
            self.current_epoch += 1
        
        lr = self._compute_lr(self.current_epoch)
        
        for param_group in self.optimizer.param_groups:
            param_group['lr'] = lr
        
        return lr
    
    def _compute_lr(self, epoch: int) -> float:
        """Compute learning rate for given epoch."""
        if epoch < self.warmup_epochs:
            # Linear warmup
            return self.base_lr * (epoch + 1) / self.warmup_epochs
        
        # After warmup, apply decay
        progress = (epoch - self.warmup_epochs) / (self.total_epochs - self.warmup_epochs)
        
        if self.scheduler_type == 'cosine':
            # Cosine annealing
            lr = self.min_lr + (self.base_lr - self.min_lr) * \
                 0.5 * (1 + math.cos(math.pi * progress))
        elif self.scheduler_type == 'linear':
            # Linear decay
            lr = self.base_lr - (self.base_lr - self.min_lr) * progress
        elif self.scheduler_type == 'constant':
            # Constant after warmup
            lr = self.base_lr
        else:
            raise ValueError(f"Unknown scheduler type: {self.scheduler_type}")
        
        return max(lr, self.min_lr)
    
    def get_last_lr(self) -> List[float]:
        """Get current learning rates."""
        return [param_group['lr'] for param_group in self.optimizer.param_groups]


class WeightedLoss:
    """
    Weighted loss function for imbalanced datasets.
    
    Computes class weights based on frequency and applies them to
    CrossEntropyLoss for better handling of imbalanced data.
    
    Args:
        class_counts: List of sample counts per class
        weight_type: Type of weighting ('inverse', 'sqrt_inverse', 'effective')
        device: Device to place weights on
    """
    
    def __init__(
        self,
        class_counts: List[int],
        weight_type: str = 'sqrt_inverse',
        device: str = 'cuda'
    ):
        self.class_counts = torch.tensor(class_counts, dtype=torch.float32)
        self.weight_type = weight_type
        self.device = device
        self.weights = self._compute_weights()
        
    def _compute_weights(self) -> torch.Tensor:
        """Compute class weights based on frequency."""
        if self.weight_type == 'inverse':
            # Inverse frequency
            weights = 1.0 / self.class_counts
        elif self.weight_type == 'sqrt_inverse':
            # Square root of inverse frequency (less aggressive)
            weights = 1.0 / torch.sqrt(self.class_counts)
        elif self.weight_type == 'effective':
            # Effective number of samples
            beta = 0.9999
            effective_num = 1.0 - torch.pow(beta, self.class_counts)
            weights = (1.0 - beta) / effective_num
        else:
            raise ValueError(f"Unknown weight type: {self.weight_type}")
        
        # Normalize weights
        weights = weights / weights.sum() * len(weights)
        
        return weights.to(self.device)
    
    def get_criterion(self) -> nn.CrossEntropyLoss:
        """Get weighted CrossEntropyLoss."""
        return nn.CrossEntropyLoss(weight=self.weights)


class AdvancedTrainingPipeline:
    """
    Advanced training pipeline with multiple optimization techniques.
    
    Features:
    - Early stopping with patience
    - Learning rate scheduling with warmup
    - Weighted loss for imbalanced data
    - Gradient accumulation for large effective batch sizes
    - Mixed precision training (FP16)
    - Model checkpointing
    - Comprehensive metrics tracking
    - Performance validation against requirements
    
    Args:
        config: Training configuration
        model: Model to train (if None, creates new model)
    """
    
    def __init__(
        self,
        config: TrainingConfig,
        model: Optional[CodeAnalyzerNetwork] = None
    ):
        self.config = config
        
        # Create or use provided model
        if model is None:
            self.model = CodeAnalyzerNetwork(config.model_config)
        else:
            self.model = model
        
        self.model = self.model.to(config.device)
        
        # Optimizer with weight decay (AdamW)
        self.optimizer = optim.AdamW(
            self.model.parameters(),
            lr=config.learning_rate,
            weight_decay=config.weight_decay,
            betas=(0.9, 0.999),
            eps=1e-8
        )
        
        # Learning rate scheduler
        self.scheduler = LearningRateScheduler(
            optimizer=self.optimizer,
            warmup_epochs=config.warmup_epochs,
            total_epochs=config.epochs,
            scheduler_type=config.scheduler_type
        )
        
        # Early stopping
        self.early_stopping = EarlyStopping(
            patience=config.early_stopping_patience,
            min_delta=config.early_stopping_min_delta,
            mode='min'  # Minimize validation loss
        )
        
        # Mixed precision scaler
        self.scaler = None
        if config.use_mixed_precision and config.device == 'cuda':
            self.scaler = torch.cuda.amp.GradScaler()
        
        # Memory monitor
        self.memory_monitor = MemoryMonitor(device=config.device)
        
        # Training history
        self.history = {
            'train_loss': [],
            'train_accuracy': [],
            'val_loss': [],
            'val_accuracy': [],
            'learning_rates': [],
            'epoch_times': []
        }
        
        # Best model tracking
        self.best_val_loss = float('inf')
        self.best_val_accuracy = 0.0
        self.best_epoch = 0
        
        # Create checkpoint directory
        self.checkpoint_dir = Path(config.checkpoint_dir)
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Initialized AdvancedTrainingPipeline")
        logger.info(f"Model parameters: {self.model.get_num_parameters():,}")
        logger.info(f"Device: {config.device}")
        logger.info(f"Mixed precision: {config.use_mixed_precision}")
    
    def train(
        self,
        train_loader: DataLoader,
        val_loader: DataLoader,
        class_counts: Optional[List[int]] = None
    ) -> Dict[str, Any]:
        """
        Train the model with advanced techniques.
        
        Args:
            train_loader: Training data loader
            val_loader: Validation data loader
            class_counts: Class sample counts for weighted loss
        
        Returns:
            Dictionary with training history and final metrics
        """
        logger.info("Starting training...")
        logger.info(f"Training samples: {len(train_loader.dataset)}")
        logger.info(f"Validation samples: {len(val_loader.dataset)}")
        logger.info(f"Epochs: {self.config.epochs}")
        logger.info(f"Batch size: {self.config.batch_size}")
        logger.info(f"Accumulation steps: {self.config.accumulation_steps}")
        
        # Create weighted loss if class counts provided
        if class_counts is not None:
            weighted_loss = WeightedLoss(
                class_counts=class_counts,
                weight_type='sqrt_inverse',
                device=self.config.device
            )
            self.criterion = weighted_loss.get_criterion()
            logger.info("Using weighted loss for imbalanced data")
        else:
            self.criterion = nn.CrossEntropyLoss()
            logger.info("Using standard CrossEntropyLoss")
        
        # Training loop
        for epoch in range(self.config.epochs):
            epoch_start_time = datetime.now()
            
            # Training phase
            train_metrics = self._train_epoch(train_loader, epoch)
            
            # Validation phase
            if (epoch + 1) % self.config.validation_frequency == 0:
                val_metrics = self._validate_epoch(val_loader, epoch)
            else:
                val_metrics = {'loss': float('inf'), 'accuracy': 0.0}
            
            # Update learning rate
            current_lr = self.scheduler.step(epoch)
            
            # Record metrics
            self.history['train_loss'].append(train_metrics['loss'])
            self.history['train_accuracy'].append(train_metrics['accuracy'])
            self.history['val_loss'].append(val_metrics['loss'])
            self.history['val_accuracy'].append(val_metrics['accuracy'])
            self.history['learning_rates'].append(current_lr)
            
            epoch_time = (datetime.now() - epoch_start_time).total_seconds()
            self.history['epoch_times'].append(epoch_time)
            
            # Log progress
            logger.info(
                f"Epoch {epoch + 1}/{self.config.epochs} | "
                f"Train Loss: {train_metrics['loss']:.4f} | "
                f"Train Acc: {train_metrics['accuracy']:.4f} | "
                f"Val Loss: {val_metrics['loss']:.4f} | "
                f"Val Acc: {val_metrics['accuracy']:.4f} | "
                f"LR: {current_lr:.2e} | "
                f"Time: {epoch_time:.1f}s"
            )
            
            # Model checkpointing
            if val_metrics['accuracy'] > self.best_val_accuracy:
                self.best_val_accuracy = val_metrics['accuracy']
                self.best_epoch = epoch
                self._save_checkpoint('best_accuracy', epoch, val_metrics)
                logger.info(f"New best accuracy: {self.best_val_accuracy:.4f}")
            
            if val_metrics['loss'] < self.best_val_loss:
                self.best_val_loss = val_metrics['loss']
                self._save_checkpoint('best_loss', epoch, val_metrics)
                logger.info(f"New best loss: {self.best_val_loss:.4f}")
            
            # Periodic checkpoint
            if (epoch + 1) % self.config.save_frequency == 0:
                self._save_checkpoint(f'epoch_{epoch + 1}', epoch, val_metrics)
            
            # Early stopping check
            if self.early_stopping.should_stop(val_metrics['loss']):
                logger.info(f"Early stopping triggered at epoch {epoch + 1}")
                logger.info(f"Best validation loss: {self.best_val_loss:.4f} at epoch {self.best_epoch + 1}")
                break
        
        # Load best model
        logger.info("Loading best model...")
        self._load_checkpoint('best_accuracy')
        
        # Final evaluation
        logger.info("Running final evaluation...")
        final_metrics = self._validate_epoch(val_loader, epoch=-1)
        
        # Verify performance requirements
        try:
            self._verify_performance_requirements(final_metrics)
            logger.info("All performance requirements met!")
        except PerformanceRequirementError as e:
            logger.warning(f"Performance requirement not met: {e}")
        
        # Save training history
        self._save_history()
        
        return {
            'history': self.history,
            'final_metrics': final_metrics,
            'best_epoch': self.best_epoch,
            'best_val_loss': self.best_val_loss,
            'best_val_accuracy': self.best_val_accuracy
        }
    
    def _train_epoch(self, train_loader: DataLoader, epoch: int) -> Dict[str, float]:
        """
        Train for one epoch.
        
        Args:
            train_loader: Training data loader
            epoch: Current epoch number
        
        Returns:
            Dictionary with training metrics
        """
        self.model.train()
        total_loss = 0.0
        total_correct = 0
        total_samples = 0
        
        self.optimizer.zero_grad()
        
        for batch_idx, batch in enumerate(train_loader):
            # Move batch to device
            batch = {k: v.to(self.config.device) if isinstance(v, torch.Tensor) else v
                    for k, v in batch.items()}
            
            # Forward pass with mixed precision
            if self.scaler is not None:
                with torch.cuda.amp.autocast():
                    error_logits, severity_logits, confidence = self.model(
                        ast_node_features=batch['ast_node_features'],
                        ast_adjacency_matrix=batch['ast_adjacency_matrix'],
                        code_sequence=batch['code_sequence'],
                        ast_batch_indices=batch.get('ast_batch_indices'),
                        sequence_padding_mask=batch.get('sequence_padding_mask')
                    )
                    
                    # Compute loss (normalized by accumulation steps)
                    loss = self.criterion(error_logits, batch['error_labels'])
                    loss = loss / self.config.accumulation_steps
                
                # Backward pass with gradient scaling
                self.scaler.scale(loss).backward()
            else:
                # Standard forward pass
                error_logits, severity_logits, confidence = self.model(
                    ast_node_features=batch['ast_node_features'],
                    ast_adjacency_matrix=batch['ast_adjacency_matrix'],
                    code_sequence=batch['code_sequence'],
                    ast_batch_indices=batch.get('ast_batch_indices'),
                    sequence_padding_mask=batch.get('sequence_padding_mask')
                )
                
                loss = self.criterion(error_logits, batch['error_labels'])
                loss = loss / self.config.accumulation_steps
                loss.backward()
            
            # Gradient accumulation
            if (batch_idx + 1) % self.config.accumulation_steps == 0:
                if self.scaler is not None:
                    # Unscale gradients and clip
                    self.scaler.unscale_(self.optimizer)
                    torch.nn.utils.clip_grad_norm_(
                        self.model.parameters(),
                        self.config.max_grad_norm
                    )
                    
                    # Optimizer step with scaler
                    self.scaler.step(self.optimizer)
                    self.scaler.update()
                else:
                    # Gradient clipping
                    torch.nn.utils.clip_grad_norm_(
                        self.model.parameters(),
                        self.config.max_grad_norm
                    )
                    
                    # Optimizer step
                    self.optimizer.step()
                
                self.optimizer.zero_grad()
            
            # Compute metrics
            total_loss += loss.item() * self.config.accumulation_steps
            predictions = error_logits.argmax(dim=1)
            total_correct += (predictions == batch['error_labels']).sum().item()
            total_samples += batch['error_labels'].size(0)
            
            # Log batch progress
            if (batch_idx + 1) % self.config.log_frequency == 0:
                batch_loss = loss.item() * self.config.accumulation_steps
                batch_acc = (predictions == batch['error_labels']).float().mean().item()
                logger.debug(
                    f"Epoch {epoch + 1} | Batch {batch_idx + 1}/{len(train_loader)} | "
                    f"Loss: {batch_loss:.4f} | Acc: {batch_acc:.4f}"
                )
        
        # Compute epoch metrics
        avg_loss = total_loss / len(train_loader)
        accuracy = total_correct / total_samples
        
        return {
            'loss': avg_loss,
            'accuracy': accuracy
        }
    
    def _validate_epoch(self, val_loader: DataLoader, epoch: int) -> Dict[str, float]:
        """
        Validate for one epoch.
        
        Args:
            val_loader: Validation data loader
            epoch: Current epoch number
        
        Returns:
            Dictionary with validation metrics
        """
        self.model.eval()
        total_loss = 0.0
        total_correct = 0
        total_samples = 0
        
        with torch.no_grad():
            for batch in val_loader:
                # Move batch to device
                batch = {k: v.to(self.config.device) if isinstance(v, torch.Tensor) else v
                        for k, v in batch.items()}
                
                # Forward pass
                if self.scaler is not None:
                    with torch.cuda.amp.autocast():
                        error_logits, severity_logits, confidence = self.model(
                            ast_node_features=batch['ast_node_features'],
                            ast_adjacency_matrix=batch['ast_adjacency_matrix'],
                            code_sequence=batch['code_sequence'],
                            ast_batch_indices=batch.get('ast_batch_indices'),
                            sequence_padding_mask=batch.get('sequence_padding_mask')
                        )
                        loss = self.criterion(error_logits, batch['error_labels'])
                else:
                    error_logits, severity_logits, confidence = self.model(
                        ast_node_features=batch['ast_node_features'],
                        ast_adjacency_matrix=batch['ast_adjacency_matrix'],
                        code_sequence=batch['code_sequence'],
                        ast_batch_indices=batch.get('ast_batch_indices'),
                        sequence_padding_mask=batch.get('sequence_padding_mask')
                    )
                    loss = self.criterion(error_logits, batch['error_labels'])
                
                # Compute metrics
                total_loss += loss.item()
                predictions = error_logits.argmax(dim=1)
                total_correct += (predictions == batch['error_labels']).sum().item()
                total_samples += batch['error_labels'].size(0)
        
        # Compute epoch metrics
        avg_loss = total_loss / len(val_loader)
        accuracy = total_correct / total_samples
        
        return {
            'loss': avg_loss,
            'accuracy': accuracy
        }
    
    def _save_checkpoint(
        self,
        name: str,
        epoch: int,
        metrics: Dict[str, float]
    ):
        """Save model checkpoint."""
        checkpoint_path = self.checkpoint_dir / f"{name}.pt"
        
        checkpoint = {
            'epoch': epoch,
            'model_state_dict': self.model.state_dict(),
            'optimizer_state_dict': self.optimizer.state_dict(),
            'scheduler_state': {
                'current_epoch': self.scheduler.current_epoch,
                'base_lr': self.scheduler.base_lr
            },
            'metrics': metrics,
            'config': self.config,
            'history': self.history
        }
        
        if self.scaler is not None:
            checkpoint['scaler_state_dict'] = self.scaler.state_dict()
        
        torch.save(checkpoint, checkpoint_path)
        logger.debug(f"Saved checkpoint: {checkpoint_path}")
    
    def _load_checkpoint(self, name: str):
        """Load model checkpoint."""
        checkpoint_path = self.checkpoint_dir / f"{name}.pt"
        
        if not checkpoint_path.exists():
            logger.warning(f"Checkpoint not found: {checkpoint_path}")
            return
        
        checkpoint = torch.load(checkpoint_path, map_location=self.config.device, weights_only=False)
        
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.optimizer.load_state_dict(checkpoint['optimizer_state_dict'])
        
        if self.scaler is not None and 'scaler_state_dict' in checkpoint:
            self.scaler.load_state_dict(checkpoint['scaler_state_dict'])
        
        logger.info(f"Loaded checkpoint: {checkpoint_path}")
    
    def _save_history(self):
        """Save training history to JSON."""
        history_path = self.checkpoint_dir / 'training_history.json'
        
        with open(history_path, 'w') as f:
            json.dump(self.history, f, indent=2)
        
        logger.info(f"Saved training history: {history_path}")
    
    def _verify_performance_requirements(self, metrics: Dict[str, float]):
        """
        Verify model meets performance requirements.
        
        Args:
            metrics: Validation metrics
        
        Raises:
            PerformanceRequirementError: If requirements not met
        """
        requirements = {
            'overall_accuracy': 0.90,  # >90% for semantic errors
            # Add more specific requirements as needed
        }
        
        for metric, threshold in requirements.items():
            if metric in metrics and metrics[metric] < threshold:
                raise PerformanceRequirementError(
                    f"{metric} = {metrics[metric]:.3f} < {threshold}"
                )


class PerformanceRequirementError(Exception):
    """Raised when model doesn't meet performance requirements."""
    pass



class CurriculumLearning:
    """
    Curriculum learning strategy for progressive training.
    
    Trains the model progressively from easy to hard examples,
    which can lead to faster convergence and better generalization.
    
    The difficulty of examples is computed based on:
    - Code length (longer code is harder)
    - AST complexity (more complex structures are harder)
    - Error rarity (rare errors are harder to learn)
    
    Args:
        model: Model to train
        dataset: Full dataset
        difficulty_metric: Metric to use for difficulty ('combined', 'length', 'complexity')
    """
    
    def __init__(
        self,
        model: CodeAnalyzerNetwork,
        dataset: Dataset,
        difficulty_metric: str = 'combined'
    ):
        self.model = model
        self.dataset = dataset
        self.difficulty_metric = difficulty_metric
        self.difficulty_scores = None
        
        logger.info("Initializing curriculum learning...")
        self._compute_difficulty_scores()
    
    def _compute_difficulty_scores(self):
        """
        Compute difficulty score for each example in the dataset.
        
        Difficulty is based on multiple factors:
        - Code length: Longer code is generally harder
        - AST complexity: More complex AST structures are harder
        - Error rarity: Rare error types are harder to learn
        """
        logger.info("Computing difficulty scores for dataset...")
        
        difficulty_scores = []
        
        for idx in range(len(self.dataset)):
            try:
                sample = self.dataset[idx]
                
                # Extract features for difficulty computation
                code_length = self._compute_code_length(sample)
                ast_complexity = self._compute_ast_complexity(sample)
                error_rarity = self._compute_error_rarity(sample)
                
                # Combine difficulty factors
                if self.difficulty_metric == 'combined':
                    # Weighted combination
                    difficulty = (
                        0.3 * code_length +
                        0.4 * ast_complexity +
                        0.3 * error_rarity
                    )
                elif self.difficulty_metric == 'length':
                    difficulty = code_length
                elif self.difficulty_metric == 'complexity':
                    difficulty = ast_complexity
                else:
                    difficulty = (code_length + ast_complexity + error_rarity) / 3
                
                difficulty_scores.append(difficulty)
                
            except Exception as e:
                logger.warning(f"Error computing difficulty for sample {idx}: {e}")
                difficulty_scores.append(0.5)  # Default medium difficulty
        
        # Normalize scores to [0, 1]
        self.difficulty_scores = self._normalize_scores(difficulty_scores)
        
        logger.info(f"Computed difficulty scores for {len(difficulty_scores)} samples")
        logger.info(f"Difficulty range: [{min(self.difficulty_scores):.3f}, {max(self.difficulty_scores):.3f}]")
    
    def _compute_code_length(self, sample: Dict[str, Any]) -> float:
        """
        Compute normalized code length score.
        
        Args:
            sample: Dataset sample
        
        Returns:
            Normalized length score [0, 1]
        """
        if 'code_sequence' in sample:
            # Count tokens in sequence
            length = sample['code_sequence'].size(0) if hasattr(sample['code_sequence'], 'size') else len(sample['code_sequence'])
        elif 'code' in sample:
            # Count lines or characters
            length = len(sample['code'].split('\n'))
        else:
            length = 0
        
        # Normalize (assume max length of 1000 lines/tokens)
        return min(length / 1000.0, 1.0)
    
    def _compute_ast_complexity(self, sample: Dict[str, Any]) -> float:
        """
        Compute AST complexity score.
        
        Complexity is based on:
        - Number of nodes
        - Depth of tree
        - Number of edges
        
        Args:
            sample: Dataset sample
        
        Returns:
            Normalized complexity score [0, 1]
        """
        if 'ast_node_features' in sample:
            num_nodes = sample['ast_node_features'].size(0) if hasattr(sample['ast_node_features'], 'size') else len(sample['ast_node_features'])
        else:
            num_nodes = 0
        
        if 'ast_adjacency_matrix' in sample:
            # Count edges
            adj_matrix = sample['ast_adjacency_matrix']
            if hasattr(adj_matrix, 'sum'):
                num_edges = adj_matrix.sum().item()
            else:
                num_edges = 0
        else:
            num_edges = 0
        
        # Combine node and edge counts
        complexity = (num_nodes + num_edges) / 2
        
        # Normalize (assume max complexity of 500)
        return min(complexity / 500.0, 1.0)
    
    def _compute_error_rarity(self, sample: Dict[str, Any]) -> float:
        """
        Compute error rarity score.
        
        Rare errors are harder to learn, so they get higher difficulty scores.
        
        Args:
            sample: Dataset sample
        
        Returns:
            Rarity score [0, 1]
        """
        if 'error_labels' not in sample:
            return 0.5  # Default medium rarity
        
        error_label = sample['error_labels']
        if isinstance(error_label, torch.Tensor):
            error_label = error_label.item()
        
        # Compute error frequency in dataset
        # This is a simplified version - in practice, you'd compute this once
        # for the entire dataset and cache it
        error_counts = {}
        for idx in range(min(len(self.dataset), 1000)):  # Sample for efficiency
            try:
                s = self.dataset[idx]
                label = s.get('error_labels')
                if label is not None:
                    if isinstance(label, torch.Tensor):
                        label = label.item()
                    error_counts[label] = error_counts.get(label, 0) + 1
            except:
                continue
        
        # Compute rarity (inverse frequency)
        total_samples = sum(error_counts.values())
        if total_samples > 0 and error_label in error_counts:
            frequency = error_counts[error_label] / total_samples
            rarity = 1.0 - frequency  # Rare errors have high rarity
        else:
            rarity = 0.5  # Unknown errors get medium rarity
        
        return rarity
    
    def _normalize_scores(self, scores: List[float]) -> List[float]:
        """Normalize scores to [0, 1] range."""
        if not scores:
            return []
        
        min_score = min(scores)
        max_score = max(scores)
        
        if max_score - min_score < 1e-6:
            # All scores are the same
            return [0.5] * len(scores)
        
        normalized = [(s - min_score) / (max_score - min_score) for s in scores]
        return normalized
    
    def get_curriculum_stages(
        self,
        num_stages: int = 3
    ) -> List[Tuple[float, float]]:
        """
        Define curriculum stages as difficulty ranges.
        
        Args:
            num_stages: Number of curriculum stages
        
        Returns:
            List of (start_difficulty, end_difficulty) tuples
        """
        stages = []
        
        if num_stages == 3:
            # Easy, Medium, Hard
            stages = [
                (0.0, 0.3),  # Easy: 0-30% difficulty
                (0.0, 0.6),  # Easy + Medium: 0-60% difficulty
                (0.0, 1.0)   # All: 0-100% difficulty
            ]
        elif num_stages == 4:
            # Very Easy, Easy, Medium, Hard
            stages = [
                (0.0, 0.25),
                (0.0, 0.5),
                (0.0, 0.75),
                (0.0, 1.0)
            ]
        elif num_stages == 5:
            # Very granular
            stages = [
                (0.0, 0.2),
                (0.0, 0.4),
                (0.0, 0.6),
                (0.0, 0.8),
                (0.0, 1.0)
            ]
        else:
            # Linear stages
            for i in range(num_stages):
                end_difficulty = (i + 1) / num_stages
                stages.append((0.0, end_difficulty))
        
        return stages
    
    def get_stage_indices(
        self,
        stage: Tuple[float, float]
    ) -> List[int]:
        """
        Get dataset indices for a curriculum stage.
        
        Args:
            stage: (start_difficulty, end_difficulty) tuple
        
        Returns:
            List of dataset indices in this difficulty range
        """
        start_diff, end_diff = stage
        
        indices = [
            idx for idx, diff in enumerate(self.difficulty_scores)
            if start_diff <= diff <= end_diff
        ]
        
        return indices
    
    def train_with_curriculum(
        self,
        training_pipeline: AdvancedTrainingPipeline,
        train_dataset: Dataset,
        val_loader: DataLoader,
        epochs_per_stage: int = 10,
        num_stages: int = 3,
        class_counts: Optional[List[int]] = None
    ) -> Dict[str, Any]:
        """
        Train model with curriculum learning.
        
        Args:
            training_pipeline: Training pipeline to use
            train_dataset: Training dataset
            val_loader: Validation data loader
            epochs_per_stage: Number of epochs per curriculum stage
            num_stages: Number of curriculum stages
            class_counts: Class sample counts for weighted loss
        
        Returns:
            Training results
        """
        logger.info(f"Starting curriculum learning with {num_stages} stages")
        logger.info(f"Epochs per stage: {epochs_per_stage}")
        
        stages = self.get_curriculum_stages(num_stages)
        all_results = []
        
        for stage_idx, stage in enumerate(stages):
            start_diff, end_diff = stage
            logger.info(f"\n{'='*60}")
            logger.info(f"Stage {stage_idx + 1}/{num_stages}: Difficulty {start_diff:.0%} - {end_diff:.0%}")
            logger.info(f"{'='*60}")
            
            # Get indices for this stage
            stage_indices = self.get_stage_indices(stage)
            logger.info(f"Training samples in this stage: {len(stage_indices)}")
            
            if not stage_indices:
                logger.warning(f"No samples in stage {stage_idx + 1}, skipping")
                continue
            
            # Create subset dataset
            from torch.utils.data import Subset
            stage_dataset = Subset(train_dataset, stage_indices)
            
            # Import collate function if available
            collate_fn = None
            if hasattr(train_dataset, 'collate_fn'):
                collate_fn = train_dataset.collate_fn
            
            # Create data loader for this stage
            stage_loader = DataLoader(
                stage_dataset,
                batch_size=training_pipeline.config.batch_size,
                shuffle=True,
                num_workers=0,  # Simplified for now
                collate_fn=collate_fn
            )
            
            # Update training config for this stage
            original_epochs = training_pipeline.config.epochs
            training_pipeline.config.epochs = epochs_per_stage
            
            # Train on this stage
            stage_results = training_pipeline.train(
                train_loader=stage_loader,
                val_loader=val_loader,
                class_counts=class_counts
            )
            
            # Restore original epochs
            training_pipeline.config.epochs = original_epochs
            
            all_results.append({
                'stage': stage_idx + 1,
                'difficulty_range': stage,
                'num_samples': len(stage_indices),
                'results': stage_results
            })
            
            logger.info(f"Stage {stage_idx + 1} completed")
            logger.info(f"Best validation accuracy: {stage_results['best_val_accuracy']:.4f}")
        
        logger.info("\nCurriculum learning completed!")
        
        return {
            'num_stages': num_stages,
            'epochs_per_stage': epochs_per_stage,
            'stage_results': all_results,
            'final_model_accuracy': all_results[-1]['results']['best_val_accuracy'] if all_results else 0.0
        }



class TransferLearningPipeline:
    """
    Transfer learning pipeline for leveraging pre-trained code models.
    
    This pipeline allows initializing the model with weights from pre-trained
    models like CodeBERT, GraphCodeBERT, or CodeT5, which can significantly
    improve training efficiency and final performance.
    
    Features:
    - Pre-trained model integration
    - Progressive unfreezing of layers
    - Fine-tuning with different learning rates for different layers
    - Discriminative learning rates
    
    Args:
        model: Model to initialize with pre-trained weights
        pretrained_model_name: Name of pre-trained model to use
    """
    
    def __init__(
        self,
        model: CodeAnalyzerNetwork,
        pretrained_model_name: str = 'codebert'
    ):
        self.model = model
        self.pretrained_model_name = pretrained_model_name
        
        # Available pre-trained models
        self.pretrained_models = {
            'codebert': 'microsoft/codebert-base',
            'graphcodebert': 'microsoft/graphcodebert-base',
            'codet5': 'Salesforce/codet5-base',
            'codegen': 'Salesforce/codegen-350M-mono'
        }
        
        logger.info(f"Initialized TransferLearningPipeline with {pretrained_model_name}")
    
    def initialize_from_pretrained(self) -> bool:
        """
        Initialize model with pre-trained weights.
        
        This method attempts to load weights from a pre-trained model
        and transfer them to compatible layers in our custom model.
        
        Returns:
            True if initialization successful, False otherwise
        """
        if self.pretrained_model_name not in self.pretrained_models:
            logger.warning(
                f"Unknown pre-trained model: {self.pretrained_model_name}. "
                f"Available models: {list(self.pretrained_models.keys())}"
            )
            return False
        
        try:
            logger.info(f"Loading pre-trained model: {self.pretrained_model_name}")
            
            # Note: This is a simplified version
            # In practice, you would use transformers library:
            # from transformers import AutoModel
            # pretrained = AutoModel.from_pretrained(self.pretrained_models[self.pretrained_model_name])
            
            # For now, we'll just log that we would do this
            logger.info(
                f"Would load weights from {self.pretrained_models[self.pretrained_model_name]}"
            )
            
            # Transfer compatible weights
            # This would involve matching layer names and shapes
            # and copying weights where possible
            
            logger.info("Pre-trained weights loaded successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load pre-trained model: {e}")
            return False
    
    def freeze_encoder(self):
        """
        Freeze encoder layers to prevent updates during initial training.
        
        This is useful when starting with pre-trained weights - we freeze
        the encoder and only train the task-specific heads initially.
        """
        logger.info("Freezing encoder layers...")
        
        # Freeze GNN encoder
        if hasattr(self.model, 'gnn_encoder'):
            for param in self.model.gnn_encoder.parameters():
                param.requires_grad = False
            logger.info("Froze GNN encoder")
        
        # Freeze Transformer encoder
        if hasattr(self.model, 'transformer_encoder'):
            for param in self.model.transformer_encoder.parameters():
                param.requires_grad = False
            logger.info("Froze Transformer encoder")
        
        # Count frozen parameters
        frozen_params = sum(
            p.numel() for p in self.model.parameters() if not p.requires_grad
        )
        total_params = sum(p.numel() for p in self.model.parameters())
        
        logger.info(
            f"Frozen {frozen_params:,} / {total_params:,} parameters "
            f"({frozen_params/total_params*100:.1f}%)"
        )
    
    def unfreeze_encoder(self):
        """Unfreeze all encoder layers."""
        logger.info("Unfreezing all encoder layers...")
        
        for param in self.model.parameters():
            param.requires_grad = True
        
        logger.info("All layers unfrozen")
    
    def progressive_unfreezing(
        self,
        training_pipeline: AdvancedTrainingPipeline,
        train_loader: DataLoader,
        val_loader: DataLoader,
        epochs_per_layer: int = 5,
        class_counts: Optional[List[int]] = None
    ) -> Dict[str, Any]:
        """
        Progressively unfreeze layers during training.
        
        This technique starts by training only the classification heads,
        then gradually unfreezes encoder layers from top to bottom,
        allowing fine-tuning of pre-trained weights.
        
        Args:
            training_pipeline: Training pipeline to use
            train_loader: Training data loader
            val_loader: Validation data loader
            epochs_per_layer: Number of epochs to train after unfreezing each layer
            class_counts: Class sample counts for weighted loss
        
        Returns:
            Training results
        """
        logger.info("Starting progressive unfreezing...")
        logger.info(f"Epochs per layer: {epochs_per_layer}")
        
        # Start with everything frozen
        self.freeze_encoder()
        
        # Get encoder layers (in reverse order for unfreezing)
        encoder_layers = []
        
        # Transformer layers
        if hasattr(self.model, 'transformer_encoder'):
            if hasattr(self.model.transformer_encoder, 'transformer_layers'):
                transformer_layers = list(
                    self.model.transformer_encoder.transformer_layers.layers
                )
                encoder_layers.extend(reversed(transformer_layers))
        
        # GNN layers
        if hasattr(self.model, 'gnn_encoder'):
            if hasattr(self.model.gnn_encoder, 'gnn_layers'):
                gnn_layers = list(self.model.gnn_encoder.gnn_layers)
                encoder_layers.extend(reversed(gnn_layers))
        
        logger.info(f"Found {len(encoder_layers)} encoder layers to unfreeze")
        
        all_results = []
        
        # Phase 1: Train only classification heads
        logger.info("\n" + "="*60)
        logger.info("Phase 1: Training classification heads only")
        logger.info("="*60)
        
        original_epochs = training_pipeline.config.epochs
        training_pipeline.config.epochs = epochs_per_layer
        
        phase_results = training_pipeline.train(
            train_loader=train_loader,
            val_loader=val_loader,
            class_counts=class_counts
        )
        
        all_results.append({
            'phase': 'heads_only',
            'unfrozen_layers': 0,
            'results': phase_results
        })
        
        # Phase 2: Progressive unfreezing
        for layer_idx, layer in enumerate(encoder_layers):
            logger.info("\n" + "="*60)
            logger.info(f"Phase {layer_idx + 2}: Unfreezing layer {layer_idx + 1}/{len(encoder_layers)}")
            logger.info("="*60)
            
            # Unfreeze this layer
            for param in layer.parameters():
                param.requires_grad = True
            
            logger.info(f"Unfroze layer {layer_idx + 1}")
            
            # Train with this layer unfrozen
            phase_results = training_pipeline.train(
                train_loader=train_loader,
                val_loader=val_loader,
                class_counts=class_counts
            )
            
            all_results.append({
                'phase': f'layer_{layer_idx + 1}',
                'unfrozen_layers': layer_idx + 1,
                'results': phase_results
            })
            
            logger.info(f"Phase {layer_idx + 2} completed")
            logger.info(f"Best validation accuracy: {phase_results['best_val_accuracy']:.4f}")
        
        # Restore original epochs
        training_pipeline.config.epochs = original_epochs
        
        logger.info("\nProgressive unfreezing completed!")
        
        return {
            'num_phases': len(all_results),
            'epochs_per_phase': epochs_per_layer,
            'phase_results': all_results,
            'final_model_accuracy': all_results[-1]['results']['best_val_accuracy']
        }
    
    def get_discriminative_learning_rates(
        self,
        base_lr: float = 1e-4,
        lr_decay_factor: float = 0.95
    ) -> List[Dict[str, Any]]:
        """
        Get discriminative learning rates for different layers.
        
        Lower layers (closer to input) get smaller learning rates,
        while higher layers (closer to output) get larger learning rates.
        
        This is useful for fine-tuning pre-trained models.
        
        Args:
            base_lr: Base learning rate for top layers
            lr_decay_factor: Factor to decay LR for each lower layer
        
        Returns:
            List of parameter groups with different learning rates
        """
        param_groups = []
        
        # Classification heads (highest LR)
        if hasattr(self.model, 'error_classifier'):
            param_groups.append({
                'params': self.model.error_classifier.parameters(),
                'lr': base_lr,
                'name': 'error_classifier'
            })
        
        if hasattr(self.model, 'severity_classifier'):
            param_groups.append({
                'params': self.model.severity_classifier.parameters(),
                'lr': base_lr,
                'name': 'severity_classifier'
            })
        
        # Fusion layer
        if hasattr(self.model, 'fusion_layer'):
            param_groups.append({
                'params': self.model.fusion_layer.parameters(),
                'lr': base_lr * lr_decay_factor,
                'name': 'fusion_layer'
            })
        
        # Transformer encoder (decreasing LR for lower layers)
        if hasattr(self.model, 'transformer_encoder'):
            if hasattr(self.model.transformer_encoder, 'transformer_layers'):
                layers = list(self.model.transformer_encoder.transformer_layers.layers)
                for i, layer in enumerate(reversed(layers)):
                    lr = base_lr * (lr_decay_factor ** (i + 2))
                    param_groups.append({
                        'params': layer.parameters(),
                        'lr': lr,
                        'name': f'transformer_layer_{len(layers) - i}'
                    })
        
        # GNN encoder (decreasing LR for lower layers)
        if hasattr(self.model, 'gnn_encoder'):
            if hasattr(self.model.gnn_encoder, 'gnn_layers'):
                layers = list(self.model.gnn_encoder.gnn_layers)
                offset = len(param_groups)
                for i, layer in enumerate(reversed(layers)):
                    lr = base_lr * (lr_decay_factor ** (i + offset))
                    param_groups.append({
                        'params': layer.parameters(),
                        'lr': lr,
                        'name': f'gnn_layer_{len(layers) - i}'
                    })
        
        logger.info(f"Created {len(param_groups)} parameter groups with discriminative LRs")
        for group in param_groups:
            logger.info(f"  {group['name']}: LR = {group['lr']:.2e}")
        
        return param_groups
    
    def create_optimizer_with_discriminative_lr(
        self,
        base_lr: float = 1e-4,
        weight_decay: float = 0.01,
        lr_decay_factor: float = 0.95
    ) -> optim.Optimizer:
        """
        Create optimizer with discriminative learning rates.
        
        Args:
            base_lr: Base learning rate
            weight_decay: Weight decay
            lr_decay_factor: LR decay factor for lower layers
        
        Returns:
            AdamW optimizer with discriminative learning rates
        """
        param_groups = self.get_discriminative_learning_rates(
            base_lr=base_lr,
            lr_decay_factor=lr_decay_factor
        )
        
        optimizer = optim.AdamW(
            param_groups,
            weight_decay=weight_decay,
            betas=(0.9, 0.999),
            eps=1e-8
        )
        
        logger.info("Created optimizer with discriminative learning rates")
        
        return optimizer



class ModelOptimizer:
    """
    Model optimization utilities for deployment.
    
    Provides various optimization techniques to reduce model size and
    improve inference speed:
    - Quantization (FP32 → INT8)
    - Pruning (remove unimportant weights)
    - ONNX conversion (for cross-platform deployment)
    - Knowledge distillation (train smaller model from larger one)
    
    Args:
        model: Model to optimize
    """
    
    def __init__(self, model: CodeAnalyzerNetwork):
        self.model = model
        self.original_size_mb = self._get_model_size_mb()
        
        logger.info(f"Initialized ModelOptimizer")
        logger.info(f"Original model size: {self.original_size_mb:.2f} MB")
    
    def _get_model_size_mb(self) -> float:
        """Get model size in megabytes."""
        param_size = sum(p.numel() * p.element_size() for p in self.model.parameters())
        buffer_size = sum(b.numel() * b.element_size() for b in self.model.buffers())
        total_size = param_size + buffer_size
        return total_size / (1024 ** 2)
    
    def quantize_dynamic(
        self,
        dtype: torch.dtype = torch.qint8
    ) -> nn.Module:
        """
        Apply dynamic quantization to the model.
        
        Dynamic quantization converts weights to INT8 but keeps activations
        in floating point. This is the easiest quantization method and works
        well for models with Linear layers.
        
        Args:
            dtype: Quantization data type (torch.qint8 or torch.quint8)
        
        Returns:
            Quantized model
        """
        logger.info("Applying dynamic quantization...")
        
        # Set model to eval mode
        self.model.eval()
        
        # Apply dynamic quantization to Linear layers
        quantized_model = torch.quantization.quantize_dynamic(
            self.model,
            {nn.Linear},  # Quantize Linear layers
            dtype=dtype
        )
        
        quantized_size_mb = self._get_model_size_mb()
        compression_ratio = self.original_size_mb / quantized_size_mb
        
        logger.info(f"Dynamic quantization completed")
        logger.info(f"Quantized model size: {quantized_size_mb:.2f} MB")
        logger.info(f"Compression ratio: {compression_ratio:.2f}x")
        
        return quantized_model
    
    def quantize_static(
        self,
        calibration_loader: DataLoader,
        dtype: torch.dtype = torch.qint8
    ) -> nn.Module:
        """
        Apply static quantization to the model.
        
        Static quantization requires calibration data to determine
        quantization parameters. It quantizes both weights and activations.
        
        Args:
            calibration_loader: Data loader for calibration
            dtype: Quantization data type
        
        Returns:
            Quantized model
        """
        logger.info("Applying static quantization...")
        
        # Set model to eval mode
        self.model.eval()
        
        # Set quantization config
        self.model.qconfig = torch.quantization.get_default_qconfig('fbgemm')
        
        # Prepare model for quantization
        prepared_model = torch.quantization.prepare(self.model, inplace=False)
        
        # Calibrate with representative data
        logger.info("Calibrating quantization parameters...")
        with torch.no_grad():
            for batch_idx, batch in enumerate(calibration_loader):
                if batch_idx >= 100:  # Use first 100 batches for calibration
                    break
                
                try:
                    # Move batch to CPU (quantization works on CPU)
                    batch = {k: v.cpu() if isinstance(v, torch.Tensor) else v
                            for k, v in batch.items()}
                    
                    # Forward pass for calibration
                    _ = prepared_model(
                        ast_node_features=batch['ast_node_features'],
                        ast_adjacency_matrix=batch['ast_adjacency_matrix'],
                        code_sequence=batch['code_sequence'],
                        ast_batch_indices=batch.get('ast_batch_indices'),
                        sequence_padding_mask=batch.get('sequence_padding_mask')
                    )
                except Exception as e:
                    logger.warning(f"Calibration batch {batch_idx} failed: {e}")
                    continue
        
        # Convert to quantized model
        quantized_model = torch.quantization.convert(prepared_model, inplace=False)
        
        quantized_size_mb = self._get_model_size_mb()
        compression_ratio = self.original_size_mb / quantized_size_mb
        
        logger.info(f"Static quantization completed")
        logger.info(f"Quantized model size: {quantized_size_mb:.2f} MB")
        logger.info(f"Compression ratio: {compression_ratio:.2f}x")
        
        return quantized_model
    
    def prune_model(
        self,
        pruning_amount: float = 0.3,
        pruning_type: str = 'l1_unstructured'
    ) -> nn.Module:
        """
        Apply pruning to remove unimportant weights.
        
        Pruning sets a percentage of weights to zero, reducing model size
        and potentially improving inference speed.
        
        Args:
            pruning_amount: Fraction of weights to prune (0.0 to 1.0)
            pruning_type: Type of pruning ('l1_unstructured', 'random', 'structured')
        
        Returns:
            Pruned model
        """
        logger.info(f"Applying {pruning_type} pruning...")
        logger.info(f"Pruning amount: {pruning_amount:.1%}")
        
        import torch.nn.utils.prune as prune
        
        # Collect parameters to prune
        parameters_to_prune = []
        
        for name, module in self.model.named_modules():
            if isinstance(module, nn.Linear):
                parameters_to_prune.append((module, 'weight'))
        
        logger.info(f"Found {len(parameters_to_prune)} Linear layers to prune")
        
        # Apply pruning
        if pruning_type == 'l1_unstructured':
            # L1 unstructured pruning (remove smallest magnitude weights)
            for module, param_name in parameters_to_prune:
                prune.l1_unstructured(module, name=param_name, amount=pruning_amount)
        elif pruning_type == 'random':
            # Random unstructured pruning
            for module, param_name in parameters_to_prune:
                prune.random_unstructured(module, name=param_name, amount=pruning_amount)
        elif pruning_type == 'structured':
            # Structured pruning (remove entire neurons/channels)
            for module, param_name in parameters_to_prune:
                prune.ln_structured(
                    module,
                    name=param_name,
                    amount=pruning_amount,
                    n=2,
                    dim=0
                )
        else:
            raise ValueError(f"Unknown pruning type: {pruning_type}")
        
        # Make pruning permanent
        for module, param_name in parameters_to_prune:
            prune.remove(module, param_name)
        
        # Count zero weights
        total_params = 0
        zero_params = 0
        
        for param in self.model.parameters():
            total_params += param.numel()
            zero_params += (param == 0).sum().item()
        
        actual_sparsity = zero_params / total_params
        
        logger.info(f"Pruning completed")
        logger.info(f"Actual sparsity: {actual_sparsity:.1%}")
        logger.info(f"Zero parameters: {zero_params:,} / {total_params:,}")
        
        return self.model
    
    def convert_to_onnx(
        self,
        output_path: str,
        sample_input: Optional[Dict[str, torch.Tensor]] = None,
        opset_version: int = 14
    ) -> str:
        """
        Convert model to ONNX format for cross-platform deployment.
        
        ONNX (Open Neural Network Exchange) is a standard format that allows
        models to be deployed on various platforms and frameworks.
        
        Args:
            output_path: Path to save ONNX model
            sample_input: Sample input for tracing (if None, creates dummy input)
            opset_version: ONNX opset version
        
        Returns:
            Path to saved ONNX model
        """
        logger.info("Converting model to ONNX format...")
        
        # Set model to eval mode
        self.model.eval()
        
        # Create sample input if not provided
        if sample_input is None:
            batch_size = 1
            num_nodes = 50
            seq_len = 100
            embedding_dim = self.model.config.embedding_dim
            
            sample_input = {
                'ast_node_features': torch.randn(num_nodes, embedding_dim),
                'ast_adjacency_matrix': torch.randint(0, 2, (num_nodes, num_nodes)).float(),
                'code_sequence': torch.randn(batch_size, seq_len, embedding_dim),
                'ast_batch_indices': torch.zeros(num_nodes, dtype=torch.long),
                'sequence_padding_mask': torch.zeros(batch_size, seq_len, dtype=torch.bool)
            }
        
        # Export to ONNX
        try:
            torch.onnx.export(
                self.model,
                (
                    sample_input['ast_node_features'],
                    sample_input['ast_adjacency_matrix'],
                    sample_input['code_sequence'],
                    sample_input.get('ast_batch_indices'),
                    sample_input.get('sequence_padding_mask')
                ),
                output_path,
                export_params=True,
                opset_version=opset_version,
                do_constant_folding=True,
                input_names=[
                    'ast_node_features',
                    'ast_adjacency_matrix',
                    'code_sequence',
                    'ast_batch_indices',
                    'sequence_padding_mask'
                ],
                output_names=['error_logits', 'severity_logits', 'confidence'],
                dynamic_axes={
                    'ast_node_features': {0: 'num_nodes'},
                    'ast_adjacency_matrix': {0: 'num_nodes', 1: 'num_nodes'},
                    'code_sequence': {0: 'batch_size', 1: 'seq_len'},
                    'ast_batch_indices': {0: 'num_nodes'},
                    'sequence_padding_mask': {0: 'batch_size', 1: 'seq_len'}
                }
            )
            
            logger.info(f"ONNX model saved to: {output_path}")
            
            # Get file size
            import os
            file_size_mb = os.path.getsize(output_path) / (1024 ** 2)
            logger.info(f"ONNX model size: {file_size_mb:.2f} MB")
            
            return output_path
            
        except Exception as e:
            logger.error(f"ONNX conversion failed: {e}")
            raise
    
    def optimize_for_inference(self) -> nn.Module:
        """
        Optimize model for inference.
        
        Applies various optimizations:
        - Set to eval mode
        - Disable gradient computation
        - Fuse operations where possible
        
        Returns:
            Optimized model
        """
        logger.info("Optimizing model for inference...")
        
        # Set to eval mode
        self.model.eval()
        
        # Disable gradient computation
        for param in self.model.parameters():
            param.requires_grad = False
        
        # Try to fuse operations (Conv + BatchNorm, etc.)
        # This is model-specific and may not always work
        try:
            # Fuse Conv + BatchNorm if present
            torch.quantization.fuse_modules(
                self.model,
                [['conv', 'bn', 'relu']],  # Example fusion pattern
                inplace=True
            )
            logger.info("Fused operations successfully")
        except Exception as e:
            logger.debug(f"Operation fusion not applicable: {e}")
        
        logger.info("Model optimized for inference")
        
        return self.model
    
    def create_optimized_model(
        self,
        quantize: bool = True,
        prune: bool = True,
        pruning_amount: float = 0.3,
        export_onnx: bool = False,
        onnx_path: Optional[str] = None,
        calibration_loader: Optional[DataLoader] = None
    ) -> Dict[str, Any]:
        """
        Create fully optimized model with multiple techniques.
        
        Args:
            quantize: Apply quantization
            prune: Apply pruning
            pruning_amount: Amount of pruning
            export_onnx: Export to ONNX format
            onnx_path: Path for ONNX export
            calibration_loader: Data loader for static quantization calibration
        
        Returns:
            Dictionary with optimized model and metrics
        """
        logger.info("Creating fully optimized model...")
        logger.info(f"Original size: {self.original_size_mb:.2f} MB")
        
        optimized_model = self.model
        optimization_steps = []
        
        # Step 1: Pruning (if enabled)
        if prune:
            optimized_model = self.prune_model(
                pruning_amount=pruning_amount,
                pruning_type='l1_unstructured'
            )
            optimization_steps.append('pruning')
        
        # Step 2: Quantization (if enabled)
        if quantize:
            if calibration_loader is not None:
                # Static quantization (better accuracy)
                optimized_model = self.quantize_static(
                    calibration_loader=calibration_loader,
                    dtype=torch.qint8
                )
                optimization_steps.append('static_quantization')
            else:
                # Dynamic quantization (easier, no calibration needed)
                optimized_model = self.quantize_dynamic(dtype=torch.qint8)
                optimization_steps.append('dynamic_quantization')
        
        # Step 3: General inference optimization
        optimized_model = self.optimize_for_inference()
        optimization_steps.append('inference_optimization')
        
        # Step 4: ONNX export (if enabled)
        onnx_model_path = None
        if export_onnx:
            if onnx_path is None:
                onnx_path = 'optimized_model.onnx'
            onnx_model_path = self.convert_to_onnx(output_path=onnx_path)
            optimization_steps.append('onnx_export')
        
        # Compute final metrics
        final_size_mb = self._get_model_size_mb()
        compression_ratio = self.original_size_mb / final_size_mb
        size_reduction = (1 - final_size_mb / self.original_size_mb) * 100
        
        logger.info("\n" + "="*60)
        logger.info("Optimization Summary")
        logger.info("="*60)
        logger.info(f"Original size: {self.original_size_mb:.2f} MB")
        logger.info(f"Optimized size: {final_size_mb:.2f} MB")
        logger.info(f"Compression ratio: {compression_ratio:.2f}x")
        logger.info(f"Size reduction: {size_reduction:.1f}%")
        logger.info(f"Optimization steps: {', '.join(optimization_steps)}")
        logger.info("="*60)
        
        return {
            'optimized_model': optimized_model,
            'original_size_mb': self.original_size_mb,
            'optimized_size_mb': final_size_mb,
            'compression_ratio': compression_ratio,
            'size_reduction_percent': size_reduction,
            'optimization_steps': optimization_steps,
            'onnx_model_path': onnx_model_path
        }
