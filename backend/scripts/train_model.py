"""
Training script for AI Code Analyzer model.

This script trains the initial model using the collected dataset.
It implements the training pipeline with monitoring, checkpointing,
and performance validation.

Usage:
    python scripts/train_model.py [--config CONFIG_PATH] [--resume CHECKPOINT]
"""

import argparse
import logging
import sys
import os
from pathlib import Path
import torch
from torch.utils.data import DataLoader, Dataset, random_split
from typing import Dict, List, Any, Optional
import json

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ai.network import CodeAnalyzerNetwork, ModelConfig
from src.ai.training import (
    AdvancedTrainingPipeline,
    TrainingConfig,
    CurriculumLearning,
    TransferLearningPipeline,
    ModelOptimizer
)
from src.ai.data_sources.dataset_manager import DatasetManager
from src.models.training import TrainingExample

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('training.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class CodeDataset(Dataset):
    """
    PyTorch Dataset for code analysis training.
    
    This dataset wraps TrainingExample objects and provides
    the interface required by PyTorch DataLoader.
    """
    
    def __init__(self, examples: List[TrainingExample]):
        """
        Initialize dataset.
        
        Args:
            examples: List of TrainingExample objects
        """
        self.examples = examples
        logger.info(f"Initialized CodeDataset with {len(examples)} examples")
    
    def __len__(self) -> int:
        """Get dataset size."""
        return len(self.examples)
    
    def __getitem__(self, idx: int) -> Dict[str, Any]:
        """
        Get a single training example.
        
        Args:
            idx: Index of example
            
        Returns:
            Dictionary with model inputs and labels
        """
        example = self.examples[idx]
        
        # For now, return simplified data
        # In a real implementation, this would parse the code,
        # generate AST, extract features, etc.
        
        # Create dummy tensors for demonstration
        # These would be replaced with actual parsed data
        embedding_dim = 256
        num_nodes = 50
        seq_len = 100
        
        return {
            'ast_node_features': torch.randn(num_nodes, embedding_dim),
            'ast_adjacency_matrix': torch.randint(0, 2, (num_nodes, num_nodes)).float(),
            'code_sequence': torch.randn(seq_len, embedding_dim),
            'ast_batch_indices': torch.zeros(num_nodes, dtype=torch.long),
            'sequence_padding_mask': torch.zeros(seq_len, dtype=torch.bool),
            'error_labels': torch.tensor(
                example.ground_truth_errors[0].type.value if example.ground_truth_errors else 0,
                dtype=torch.long
            ),
            'severity_labels': torch.tensor(
                example.ground_truth_errors[0].severity.value if example.ground_truth_errors else 0,
                dtype=torch.long
            )
        }


def create_mock_dataset(size: int = 1000) -> List[TrainingExample]:
    """
    Create a mock dataset for testing.
    
    In production, this would be replaced with actual data collection.
    
    Args:
        size: Number of examples to create
        
    Returns:
        List of TrainingExample objects
    """
    from src.models.training import TrainingExample, GroundTruthError
    from src.models.error import ErrorType, Severity, CodeLocation
    import uuid
    
    logger.info(f"Creating mock dataset with {size} examples...")
    
    examples = []
    
    for i in range(size):
        # Create mock training example
        example = TrainingExample(
            id=str(uuid.uuid4()),
            code_snippet=f"def example_{i}():\n    pass",
            language="python",
            ground_truth_errors=[
                GroundTruthError(
                    type=ErrorType(i % 5),  # Cycle through error types
                    severity=Severity(i % 4),  # Cycle through severities
                    location=CodeLocation(
                        file_path=f"file_{i}.py",
                        line_start=1,
                        line_end=2,
                        column_start=0,
                        column_end=10
                    ),
                    verified_by=["mock_tool"],
                    confidence=0.9
                )
            ],
            metadata={"source": "mock", "index": i}
        )
        examples.append(example)
    
    logger.info(f"Created {len(examples)} mock examples")
    return examples


def train_model(
    config_path: Optional[str] = None,
    resume_checkpoint: Optional[str] = None,
    use_mock_data: bool = True
) -> Dict[str, Any]:
    """
    Train the AI Code Analyzer model.
    
    Args:
        config_path: Path to training configuration file
        resume_checkpoint: Path to checkpoint to resume from
        use_mock_data: Whether to use mock data (for testing)
        
    Returns:
        Dictionary with training results
    """
    logger.info("="*60)
    logger.info("Starting AI Code Analyzer Model Training")
    logger.info("="*60)
    
    # Step 1: Load or create configuration
    if config_path and Path(config_path).exists():
        logger.info(f"Loading configuration from {config_path}")
        with open(config_path, 'r') as f:
            config_dict = json.load(f)
        # Create config from dict (simplified)
        model_config = ModelConfig()
        training_config = TrainingConfig(model_config=model_config)
    else:
        logger.info("Using default configuration")
        model_config = ModelConfig(
            embedding_dim=256,
            hidden_dim=512,
            num_gnn_layers=4,
            num_transformer_layers=6,
            num_attention_heads=8,
            dropout=0.1,
            num_error_types=10,
            num_severity_levels=4
        )
        training_config = TrainingConfig(
            model_config=model_config,
            learning_rate=1e-4,
            weight_decay=0.01,
            epochs=50,
            batch_size=32,
            accumulation_steps=4,
            warmup_epochs=5,
            early_stopping_patience=10,
            use_mixed_precision=torch.cuda.is_available(),
            device='cuda' if torch.cuda.is_available() else 'cpu'
        )
    
    logger.info(f"Device: {training_config.device}")
    logger.info(f"Mixed precision: {training_config.use_mixed_precision}")
    logger.info(f"Epochs: {training_config.epochs}")
    logger.info(f"Batch size: {training_config.batch_size}")
    
    # Step 2: Load or create dataset
    if use_mock_data:
        logger.info("Using mock dataset for testing")
        examples = create_mock_dataset(size=1000)
    else:
        logger.info("Collecting real dataset...")
        dataset_manager = DatasetManager(
            target_size=100_000,
            quality_threshold=0.85,
            synthetic_ratio=3.0,
            github_token=os.getenv('GITHUB_TOKEN')
        )
        examples = dataset_manager.collect_dataset()
        
        # Save dataset
        dataset_path = 'data/training_dataset.json'
        dataset_manager.save_dataset(examples, dataset_path)
        logger.info(f"Dataset saved to {dataset_path}")
    
    # Step 3: Create PyTorch dataset
    full_dataset = CodeDataset(examples)
    
    # Step 4: Split dataset (70% train, 15% val, 15% test)
    train_size = int(0.7 * len(full_dataset))
    val_size = int(0.15 * len(full_dataset))
    test_size = len(full_dataset) - train_size - val_size
    
    train_dataset, val_dataset, test_dataset = random_split(
        full_dataset,
        [train_size, val_size, test_size],
        generator=torch.Generator().manual_seed(42)
    )
    
    logger.info(f"Dataset split: Train={train_size}, Val={val_size}, Test={test_size}")
    
    # Step 5: Create data loaders
    train_loader = DataLoader(
        train_dataset,
        batch_size=training_config.batch_size,
        shuffle=True,
        num_workers=0,  # Simplified for now
        pin_memory=training_config.device == 'cuda'
    )
    
    val_loader = DataLoader(
        val_dataset,
        batch_size=training_config.batch_size,
        shuffle=False,
        num_workers=0,
        pin_memory=training_config.device == 'cuda'
    )
    
    test_loader = DataLoader(
        test_dataset,
        batch_size=training_config.batch_size,
        shuffle=False,
        num_workers=0,
        pin_memory=training_config.device == 'cuda'
    )
    
    # Step 6: Create model
    logger.info("Creating model...")
    model = CodeAnalyzerNetwork(model_config)
    logger.info(f"Model parameters: {model.get_num_parameters():,}")
    
    # Step 7: Create training pipeline
    logger.info("Initializing training pipeline...")
    pipeline = AdvancedTrainingPipeline(
        config=training_config,
        model=model
    )
    
    # Step 8: Resume from checkpoint if specified
    if resume_checkpoint and Path(resume_checkpoint).exists():
        logger.info(f"Resuming from checkpoint: {resume_checkpoint}")
        pipeline._load_checkpoint(Path(resume_checkpoint).stem)
    
    # Step 9: Train model
    logger.info("\n" + "="*60)
    logger.info("Starting Training")
    logger.info("="*60 + "\n")
    
    # Calculate class counts for weighted loss
    # In a real implementation, this would count actual error types
    class_counts = [100] * model_config.num_error_types  # Mock counts
    
    training_results = pipeline.train(
        train_loader=train_loader,
        val_loader=val_loader,
        class_counts=class_counts
    )
    
    # Step 10: Final evaluation on test set
    logger.info("\n" + "="*60)
    logger.info("Final Evaluation on Test Set")
    logger.info("="*60 + "\n")
    
    test_metrics = pipeline._validate_epoch(test_loader, epoch=-1)
    
    logger.info(f"Test Loss: {test_metrics['loss']:.4f}")
    logger.info(f"Test Accuracy: {test_metrics['accuracy']:.4f}")
    
    # Step 11: Save final model
    final_model_path = Path(training_config.checkpoint_dir) / 'final_model.pt'
    torch.save({
        'model_state_dict': model.state_dict(),
        'model_config': model_config,
        'training_config': training_config,
        'test_metrics': test_metrics,
        'training_results': training_results
    }, final_model_path)
    
    logger.info(f"Final model saved to {final_model_path}")
    
    # Step 12: Model optimization (optional)
    logger.info("\n" + "="*60)
    logger.info("Model Optimization")
    logger.info("="*60 + "\n")
    
    optimizer = ModelOptimizer(model)
    
    # Quantize model
    quantized_model = optimizer.quantize_dynamic()
    quantized_path = Path(training_config.checkpoint_dir) / 'quantized_model.pt'
    torch.save(quantized_model.state_dict(), quantized_path)
    logger.info(f"Quantized model saved to {quantized_path}")
    
    # Step 13: Generate training report
    report = {
        'training_config': {
            'epochs': training_config.epochs,
            'batch_size': training_config.batch_size,
            'learning_rate': training_config.learning_rate,
            'device': training_config.device
        },
        'dataset': {
            'total_examples': len(full_dataset),
            'train_size': train_size,
            'val_size': val_size,
            'test_size': test_size
        },
        'model': {
            'parameters': model.get_num_parameters(),
            'embedding_dim': model_config.embedding_dim,
            'hidden_dim': model_config.hidden_dim
        },
        'results': {
            'best_epoch': training_results['best_epoch'],
            'best_val_loss': training_results['best_val_loss'],
            'best_val_accuracy': training_results['best_val_accuracy'],
            'test_loss': test_metrics['loss'],
            'test_accuracy': test_metrics['accuracy']
        }
    }
    
    report_path = Path(training_config.checkpoint_dir) / 'training_report.json'
    with open(report_path, 'w') as f:
        json.dump(report, f, indent=2)
    
    logger.info(f"Training report saved to {report_path}")
    
    logger.info("\n" + "="*60)
    logger.info("Training Complete!")
    logger.info("="*60)
    logger.info(f"Best validation accuracy: {training_results['best_val_accuracy']:.4f}")
    logger.info(f"Test accuracy: {test_metrics['accuracy']:.4f}")
    logger.info(f"Model saved to: {final_model_path}")
    
    return report


def main():
    """Main entry point for training script."""
    parser = argparse.ArgumentParser(
        description='Train AI Code Analyzer model'
    )
    parser.add_argument(
        '--config',
        type=str,
        default=None,
        help='Path to training configuration file'
    )
    parser.add_argument(
        '--resume',
        type=str,
        default=None,
        help='Path to checkpoint to resume from'
    )
    parser.add_argument(
        '--real-data',
        action='store_true',
        help='Use real data instead of mock data'
    )
    
    args = parser.parse_args()
    
    try:
        report = train_model(
            config_path=args.config,
            resume_checkpoint=args.resume,
            use_mock_data=not args.real_data
        )
        
        logger.info("\nTraining completed successfully!")
        logger.info(f"Final test accuracy: {report['results']['test_accuracy']:.4f}")
        
        return 0
        
    except Exception as e:
        logger.error(f"Training failed: {e}", exc_info=True)
        return 1


if __name__ == '__main__':
    sys.exit(main())
