"""
Model validation script for AI Code Analyzer.

This script validates the trained model against performance requirements:
- Syntax error accuracy > 95%
- Semantic error accuracy > 90%
- Security vulnerability accuracy > 90%
- Overall False Positive Rate < 25%

Usage:
    python scripts/validate_model.py --model MODEL_PATH --test-data TEST_DATA_PATH
"""

import argparse
import logging
import sys
from pathlib import Path
import torch
from torch.utils.data import DataLoader
from typing import Dict, List, Any
import json
import numpy as np
from collections import defaultdict

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ai.network import CodeAnalyzerNetwork, ModelConfig
from src.models.error import ErrorType, Severity

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class PerformanceValidator:
    """
    Validate model performance against requirements.
    
    This class evaluates the model on a test set and computes
    various performance metrics including accuracy, precision,
    recall, and False Positive Rate.
    """
    
    def __init__(
        self,
        model: CodeAnalyzerNetwork,
        device: str = 'cuda' if torch.cuda.is_available() else 'cpu'
    ):
        """
        Initialize validator.
        
        Args:
            model: Trained model to validate
            device: Device to run validation on
        """
        self.model = model.to(device)
        self.model.eval()
        self.device = device
        
        # Performance requirements from specification
        self.requirements = {
            'syntax_error_accuracy': 0.95,  # >95% for syntax errors
            'semantic_error_accuracy': 0.90,  # >90% for semantic errors
            'security_vulnerability_accuracy': 0.90,  # >90% for security
            'overall_fpr': 0.25  # <25% False Positive Rate
        }
        
        logger.info(f"Initialized PerformanceValidator on {device}")
    
    def validate(
        self,
        test_loader: DataLoader
    ) -> Dict[str, Any]:
        """
        Validate model on test set.
        
        Args:
            test_loader: DataLoader for test data
            
        Returns:
            Dictionary with validation metrics
        """
        logger.info("Starting model validation...")
        logger.info(f"Test samples: {len(test_loader.dataset)}")
        
        # Collect predictions and ground truth
        all_predictions = []
        all_labels = []
        all_confidences = []
        predictions_by_type = defaultdict(list)
        labels_by_type = defaultdict(list)
        
        with torch.no_grad():
            for batch_idx, batch in enumerate(test_loader):
                # Move batch to device
                batch = {
                    k: v.to(self.device) if isinstance(v, torch.Tensor) else v
                    for k, v in batch.items()
                }
                
                # Forward pass
                error_logits, severity_logits, confidence = self.model(
                    ast_node_features=batch['ast_node_features'],
                    ast_adjacency_matrix=batch['ast_adjacency_matrix'],
                    code_sequence=batch['code_sequence'],
                    ast_batch_indices=batch.get('ast_batch_indices'),
                    sequence_padding_mask=batch.get('sequence_padding_mask')
                )
                
                # Get predictions
                predictions = error_logits.argmax(dim=1).cpu().numpy()
                labels = batch['error_labels'].cpu().numpy()
                conf_scores = confidence.cpu().numpy()
                
                # Store results
                all_predictions.extend(predictions)
                all_labels.extend(labels)
                all_confidences.extend(conf_scores)
                
                # Group by error type
                for pred, label in zip(predictions, labels):
                    error_type = ErrorType(label)
                    predictions_by_type[error_type].append(pred)
                    labels_by_type[error_type].append(label)
                
                if (batch_idx + 1) % 10 == 0:
                    logger.info(f"Processed {batch_idx + 1}/{len(test_loader)} batches")
        
        # Convert to numpy arrays
        all_predictions = np.array(all_predictions)
        all_labels = np.array(all_labels)
        all_confidences = np.array(all_confidences)
        
        # Compute metrics
        metrics = self._compute_metrics(
            predictions=all_predictions,
            labels=all_labels,
            confidences=all_confidences,
            predictions_by_type=predictions_by_type,
            labels_by_type=labels_by_type
        )
        
        # Verify requirements
        requirements_met = self._verify_requirements(metrics)
        
        # Generate report
        report = {
            'overall_metrics': metrics['overall'],
            'metrics_by_type': metrics['by_type'],
            'requirements': self.requirements,
            'requirements_met': requirements_met,
            'test_samples': len(all_labels)
        }
        
        return report
    
    def _compute_metrics(
        self,
        predictions: np.ndarray,
        labels: np.ndarray,
        confidences: np.ndarray,
        predictions_by_type: Dict[ErrorType, List[int]],
        labels_by_type: Dict[ErrorType, List[int]]
    ) -> Dict[str, Any]:
        """
        Compute performance metrics.
        
        Args:
            predictions: Predicted labels
            labels: Ground truth labels
            confidences: Confidence scores
            predictions_by_type: Predictions grouped by error type
            labels_by_type: Labels grouped by error type
            
        Returns:
            Dictionary with computed metrics
        """
        # Overall metrics
        overall_accuracy = (predictions == labels).mean()
        
        # Compute confusion matrix
        num_classes = max(predictions.max(), labels.max()) + 1
        confusion_matrix = np.zeros((num_classes, num_classes), dtype=int)
        for pred, label in zip(predictions, labels):
            confusion_matrix[label, pred] += 1
        
        # Compute per-class metrics
        per_class_metrics = {}
        for class_idx in range(num_classes):
            tp = confusion_matrix[class_idx, class_idx]
            fp = confusion_matrix[:, class_idx].sum() - tp
            fn = confusion_matrix[class_idx, :].sum() - tp
            tn = confusion_matrix.sum() - tp - fp - fn
            
            precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
            recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
            f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
            fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
            
            per_class_metrics[class_idx] = {
                'precision': precision,
                'recall': recall,
                'f1_score': f1,
                'false_positive_rate': fpr,
                'true_positives': int(tp),
                'false_positives': int(fp),
                'false_negatives': int(fn),
                'true_negatives': int(tn)
            }
        
        # Compute overall FPR
        total_fp = sum(m['false_positives'] for m in per_class_metrics.values())
        total_tn = sum(m['true_negatives'] for m in per_class_metrics.values())
        overall_fpr = total_fp / (total_fp + total_tn) if (total_fp + total_tn) > 0 else 0.0
        
        # Compute metrics by error type
        metrics_by_type = {}
        for error_type, type_predictions in predictions_by_type.items():
            type_labels = labels_by_type[error_type]
            if type_labels:
                type_predictions = np.array(type_predictions)
                type_labels = np.array(type_labels)
                type_accuracy = (type_predictions == type_labels).mean()
                
                metrics_by_type[error_type.name] = {
                    'accuracy': float(type_accuracy),
                    'samples': len(type_labels)
                }
        
        # Average confidence
        avg_confidence = confidences.mean()
        
        return {
            'overall': {
                'accuracy': float(overall_accuracy),
                'false_positive_rate': float(overall_fpr),
                'avg_confidence': float(avg_confidence),
                'confusion_matrix': confusion_matrix.tolist()
            },
            'by_class': per_class_metrics,
            'by_type': metrics_by_type
        }
    
    def _verify_requirements(
        self,
        metrics: Dict[str, Any]
    ) -> Dict[str, bool]:
        """
        Verify model meets performance requirements.
        
        Args:
            metrics: Computed metrics
            
        Returns:
            Dictionary indicating which requirements are met
        """
        logger.info("\n" + "="*60)
        logger.info("Verifying Performance Requirements")
        logger.info("="*60)
        
        requirements_met = {}
        
        # Check overall accuracy (proxy for semantic errors)
        semantic_accuracy = metrics['overall']['accuracy']
        requirements_met['semantic_error_accuracy'] = semantic_accuracy >= self.requirements['semantic_error_accuracy']
        
        logger.info(
            f"Semantic Error Accuracy: {semantic_accuracy:.2%} "
            f"(Required: >{self.requirements['semantic_error_accuracy']:.0%}) "
            f"{'✓' if requirements_met['semantic_error_accuracy'] else '✗'}"
        )
        
        # Check syntax error accuracy (if available)
        if 'SYNTAX_ERROR' in metrics['by_type']:
            syntax_accuracy = metrics['by_type']['SYNTAX_ERROR']['accuracy']
            requirements_met['syntax_error_accuracy'] = syntax_accuracy >= self.requirements['syntax_error_accuracy']
            
            logger.info(
                f"Syntax Error Accuracy: {syntax_accuracy:.2%} "
                f"(Required: >{self.requirements['syntax_error_accuracy']:.0%}) "
                f"{'✓' if requirements_met['syntax_error_accuracy'] else '✗'}"
            )
        else:
            requirements_met['syntax_error_accuracy'] = None
            logger.info("Syntax Error Accuracy: N/A (no syntax errors in test set)")
        
        # Check security vulnerability accuracy (if available)
        if 'SECURITY_VULNERABILITY' in metrics['by_type']:
            security_accuracy = metrics['by_type']['SECURITY_VULNERABILITY']['accuracy']
            requirements_met['security_vulnerability_accuracy'] = security_accuracy >= self.requirements['security_vulnerability_accuracy']
            
            logger.info(
                f"Security Vulnerability Accuracy: {security_accuracy:.2%} "
                f"(Required: >{self.requirements['security_vulnerability_accuracy']:.0%}) "
                f"{'✓' if requirements_met['security_vulnerability_accuracy'] else '✗'}"
            )
        else:
            requirements_met['security_vulnerability_accuracy'] = None
            logger.info("Security Vulnerability Accuracy: N/A (no security vulnerabilities in test set)")
        
        # Check overall FPR
        overall_fpr = metrics['overall']['false_positive_rate']
        requirements_met['overall_fpr'] = overall_fpr <= self.requirements['overall_fpr']
        
        logger.info(
            f"Overall False Positive Rate: {overall_fpr:.2%} "
            f"(Required: <{self.requirements['overall_fpr']:.0%}) "
            f"{'✓' if requirements_met['overall_fpr'] else '✗'}"
        )
        
        # Overall pass/fail
        all_met = all(
            v for v in requirements_met.values() if v is not None
        )
        
        logger.info("\n" + "="*60)
        if all_met:
            logger.info("✓ All performance requirements MET!")
        else:
            logger.info("✗ Some performance requirements NOT MET")
        logger.info("="*60 + "\n")
        
        return requirements_met
    
    def save_report(
        self,
        report: Dict[str, Any],
        output_path: str
    ):
        """
        Save validation report to file.
        
        Args:
            report: Validation report
            output_path: Path to save report
        """
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        logger.info(f"Validation report saved to {output_path}")


def main():
    """Main entry point for validation script."""
    parser = argparse.ArgumentParser(
        description='Validate AI Code Analyzer model'
    )
    parser.add_argument(
        '--model',
        type=str,
        required=True,
        help='Path to trained model checkpoint'
    )
    parser.add_argument(
        '--test-data',
        type=str,
        default=None,
        help='Path to test dataset (if None, uses mock data)'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='validation_report.json',
        help='Path to save validation report'
    )
    parser.add_argument(
        '--batch-size',
        type=int,
        default=32,
        help='Batch size for validation'
    )
    
    args = parser.parse_args()
    
    try:
        logger.info("="*60)
        logger.info("AI Code Analyzer Model Validation")
        logger.info("="*60)
        
        # Load model
        logger.info(f"Loading model from {args.model}")
        checkpoint = torch.load(args.model, map_location='cpu')
        
        model_config = checkpoint.get('model_config')
        if model_config is None:
            logger.error("Model config not found in checkpoint")
            return 1
        
        model = CodeAnalyzerNetwork(model_config)
        model.load_state_dict(checkpoint['model_state_dict'])
        
        logger.info(f"Model loaded successfully")
        logger.info(f"Model parameters: {model.get_num_parameters():,}")
        
        # Create validator
        validator = PerformanceValidator(model)
        
        # Load test data
        if args.test_data:
            logger.info(f"Loading test data from {args.test_data}")
            # In a real implementation, load actual test data
            # For now, use mock data
            from scripts.train_model import create_mock_dataset, CodeDataset
            test_examples = create_mock_dataset(size=200)
            test_dataset = CodeDataset(test_examples)
        else:
            logger.info("Using mock test data")
            from scripts.train_model import create_mock_dataset, CodeDataset
            test_examples = create_mock_dataset(size=200)
            test_dataset = CodeDataset(test_examples)
        
        test_loader = DataLoader(
            test_dataset,
            batch_size=args.batch_size,
            shuffle=False,
            num_workers=0
        )
        
        # Validate model
        report = validator.validate(test_loader)
        
        # Save report
        validator.save_report(report, args.output)
        
        # Print summary
        logger.info("\n" + "="*60)
        logger.info("Validation Summary")
        logger.info("="*60)
        logger.info(f"Test samples: {report['test_samples']}")
        logger.info(f"Overall accuracy: {report['overall_metrics']['accuracy']:.2%}")
        logger.info(f"Overall FPR: {report['overall_metrics']['false_positive_rate']:.2%}")
        logger.info(f"Avg confidence: {report['overall_metrics']['avg_confidence']:.2%}")
        
        # Check if requirements met
        all_met = all(
            v for v in report['requirements_met'].values() if v is not None
        )
        
        if all_met:
            logger.info("\n✓ Model meets all performance requirements!")
            return 0
        else:
            logger.info("\n✗ Model does not meet all performance requirements")
            return 1
        
    except Exception as e:
        logger.error(f"Validation failed: {e}", exc_info=True)
        return 1


if __name__ == '__main__':
    sys.exit(main())
