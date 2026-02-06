"""
Learning Engine for continuous model improvement.

This module implements the learning engine that updates the model based on
user feedback and new training data with strict quality controls.

Validates: Requirements 6.3, 6.5, 6.6, 6.7
"""

import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from uuid import uuid4

import torch
from pydantic import BaseModel, Field, field_validator

from .feedback_collector import FeedbackCollector, FeedbackStatistics


logger = logging.getLogger(__name__)


class ModelMetrics(BaseModel):
    """Performance metrics for a model version."""
    
    version: str = Field(..., description="Model version identifier")
    accuracy: float = Field(..., ge=0.0, le=1.0, description="Overall accuracy")
    precision: float = Field(..., ge=0.0, le=1.0, description="Precision score")
    recall: float = Field(..., ge=0.0, le=1.0, description="Recall score")
    f1_score: float = Field(..., ge=0.0, le=1.0, description="F1 score")
    false_positive_rate: float = Field(..., ge=0.0, le=1.0, description="False positive rate")
    
    # Per-error-type accuracy
    syntax_error_accuracy: float = Field(..., ge=0.0, le=1.0)
    semantic_error_accuracy: float = Field(..., ge=0.0, le=1.0)
    security_vulnerability_accuracy: float = Field(..., ge=0.0, le=1.0)
    
    # Metadata
    validation_samples: int = Field(..., ge=0, description="Number of validation samples")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    model_config = {
        "json_schema_extra": {
            "example": {
                "version": "1.0.0",
                "accuracy": 0.92,
                "precision": 0.90,
                "recall": 0.88,
                "f1_score": 0.89,
                "false_positive_rate": 0.18,
                "syntax_error_accuracy": 1.0,
                "semantic_error_accuracy": 0.91,
                "security_vulnerability_accuracy": 0.90,
                "validation_samples": 10000,
                "timestamp": "2024-01-15T10:00:00Z"
            }
        }
    }


class ModelVersion(BaseModel):
    """Represents a model version with its metadata."""
    
    id: str = Field(default_factory=lambda: str(uuid4()), description="Unique version ID")
    version: str = Field(..., description="Version string (e.g., '1.0.0')")
    model_path: str = Field(..., description="Path to model checkpoint")
    metrics: ModelMetrics = Field(..., description="Performance metrics")
    is_active: bool = Field(default=False, description="Whether this is the active model")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    created_by: str = Field(default="system", description="Who created this version")
    
    model_config = {
        "json_schema_extra": {
            "example": {
                "id": "model_123abc",
                "version": "1.0.0",
                "model_path": "checkpoints/model_v1.0.0.pt",
                "metrics": {
                    "version": "1.0.0",
                    "accuracy": 0.92,
                    "precision": 0.90,
                    "recall": 0.88,
                    "f1_score": 0.89,
                    "false_positive_rate": 0.18,
                    "syntax_error_accuracy": 1.0,
                    "semantic_error_accuracy": 0.91,
                    "security_vulnerability_accuracy": 0.90,
                    "validation_samples": 10000,
                    "timestamp": "2024-01-15T10:00:00Z"
                },
                "is_active": True,
                "created_at": "2024-01-15T10:00:00Z",
                "created_by": "system"
            }
        }
    }


class ErrorPattern(BaseModel):
    """Represents a newly discovered error pattern."""
    
    id: str = Field(default_factory=lambda: str(uuid4()))
    pattern_type: str = Field(..., description="Type of error pattern")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score")
    occurrences: int = Field(..., ge=1, description="Number of times pattern was observed")
    verified_by_models: List[str] = Field(
        default_factory=list,
        description="List of models that verified this pattern"
    )
    description: str = Field(..., description="Description of the pattern")
    
    @field_validator('confidence')
    @classmethod
    def validate_confidence(cls, v: float) -> float:
        """Validate confidence is in valid range."""
        if not 0.0 <= v <= 1.0:
            raise ValueError("Confidence must be between 0.0 and 1.0")
        return v
    
    model_config = {
        "json_schema_extra": {
            "example": {
                "id": "pattern_456def",
                "pattern_type": "null_pointer_dereference",
                "confidence": 0.85,
                "occurrences": 150,
                "verified_by_models": ["model_v1.0.0", "model_v1.1.0", "model_v1.2.0"],
                "description": "Null pointer dereference after conditional check"
            }
        }
    }


class LearningEngine:
    """
    Learning Engine for continuous model improvement.
    
    This class implements the learning engine that:
    1. Collects feedback from users
    2. Validates new training data
    3. Updates models when accuracy improvement > 2%
    4. Uses ensemble voting (3+ models) for pattern integration
    5. Maintains version history and supports rollback
    
    Validates: Requirements 6.3, 6.5, 6.6, 6.7
    """
    
    # Constants
    MIN_ACCURACY_IMPROVEMENT = 0.02  # 2% minimum improvement (Requirement 6.3)
    MIN_ENSEMBLE_MODELS = 3  # Minimum 3 models for voting (Requirement 6.7)
    MIN_PATTERN_CONFIDENCE = 0.8  # Minimum confidence for pattern integration (Requirement 6.5)
    MAX_PERFORMANCE_DEGRADATION = 0.05  # 5% max degradation before rollback (Requirement 6.6)
    
    def __init__(
        self,
        feedback_collector: Optional[FeedbackCollector] = None,
        model_storage_path: str = "checkpoints"
    ):
        """
        Initialize the Learning Engine.
        
        Args:
            feedback_collector: Optional FeedbackCollector instance
            model_storage_path: Path to store model checkpoints
        """
        self.feedback_collector = feedback_collector or FeedbackCollector()
        self.model_storage_path = Path(model_storage_path)
        self.model_storage_path.mkdir(parents=True, exist_ok=True)
        
        # Model version history
        self.model_versions: List[ModelVersion] = []
        self.active_model: Optional[ModelVersion] = None
        
        # Discovered patterns
        self.discovered_patterns: List[ErrorPattern] = []
        
        logger.info("LearningEngine initialized")
    
    def should_update_model(
        self,
        current_metrics: ModelMetrics,
        new_metrics: ModelMetrics
    ) -> Tuple[bool, str]:
        """
        Determine if model should be updated based on accuracy improvement.
        
        Validates: Requirement 6.3 - Only update if accuracy improvement > 2%
        
        Args:
            current_metrics: Metrics of current model
            new_metrics: Metrics of proposed new model
        
        Returns:
            Tuple[bool, str]: (should_update, reason)
        
        Example:
            >>> engine = LearningEngine()
            >>> current = ModelMetrics(
            ...     version="1.0.0",
            ...     accuracy=0.90,
            ...     precision=0.88,
            ...     recall=0.86,
            ...     f1_score=0.87,
            ...     false_positive_rate=0.20,
            ...     syntax_error_accuracy=1.0,
            ...     semantic_error_accuracy=0.89,
            ...     security_vulnerability_accuracy=0.88,
            ...     validation_samples=10000
            ... )
            >>> new = ModelMetrics(
            ...     version="1.1.0",
            ...     accuracy=0.93,
            ...     precision=0.91,
            ...     recall=0.89,
            ...     f1_score=0.90,
            ...     false_positive_rate=0.18,
            ...     syntax_error_accuracy=1.0,
            ...     semantic_error_accuracy=0.92,
            ...     security_vulnerability_accuracy=0.91,
            ...     validation_samples=10000
            ... )
            >>> should_update, reason = engine.should_update_model(current, new)
            >>> should_update
            True
        """
        # Calculate accuracy improvement
        accuracy_improvement = new_metrics.accuracy - current_metrics.accuracy
        
        # Check if improvement meets threshold
        if accuracy_improvement >= self.MIN_ACCURACY_IMPROVEMENT:
            return True, f"Accuracy improved by {accuracy_improvement:.2%} (>= {self.MIN_ACCURACY_IMPROVEMENT:.2%})"
        else:
            return False, f"Accuracy improvement {accuracy_improvement:.2%} < threshold {self.MIN_ACCURACY_IMPROVEMENT:.2%}"
    
    def update_model(
        self,
        new_model_path: str,
        new_metrics: ModelMetrics,
        version: str
    ) -> ModelVersion:
        """
        Update to a new model version.
        
        Validates: Requirement 6.3 - Only update if accuracy improvement > 2%
        
        Args:
            new_model_path: Path to new model checkpoint
            new_metrics: Performance metrics of new model
            version: Version string for new model
        
        Returns:
            ModelVersion: The new model version
        
        Raises:
            ValueError: If accuracy improvement is insufficient
        """
        # Check if we have an active model
        if self.active_model is None:
            # First model - accept it
            logger.info("No active model, accepting first model")
        else:
            # Check if update is warranted
            should_update, reason = self.should_update_model(
                self.active_model.metrics,
                new_metrics
            )
            
            if not should_update:
                raise ValueError(f"Model update rejected: {reason}")
            
            logger.info(f"Model update approved: {reason}")
        
        # Create new model version
        new_version = ModelVersion(
            version=version,
            model_path=new_model_path,
            metrics=new_metrics,
            is_active=True,
            created_at=datetime.utcnow()
        )
        
        # Deactivate current model
        if self.active_model:
            self.active_model.is_active = False
        
        # Set new model as active
        self.active_model = new_version
        self.model_versions.append(new_version)
        
        logger.info(f"Model updated to version {version}")
        
        return new_version
    
    def should_integrate_pattern(
        self,
        pattern: ErrorPattern,
        ensemble_models: List[str]
    ) -> Tuple[bool, str]:
        """
        Determine if a new error pattern should be integrated.
        
        Validates: Requirements 6.5, 6.7
        - Confidence score > 0.8 (Requirement 6.5)
        - Ensemble voting from minimum 3 models (Requirement 6.7)
        
        Args:
            pattern: The error pattern to evaluate
            ensemble_models: List of models that verified the pattern
        
        Returns:
            Tuple[bool, str]: (should_integrate, reason)
        
        Example:
            >>> engine = LearningEngine()
            >>> pattern = ErrorPattern(
            ...     pattern_type="null_pointer",
            ...     confidence=0.85,
            ...     occurrences=100,
            ...     verified_by_models=["model_v1", "model_v2", "model_v3"],
            ...     description="Null pointer pattern"
            ... )
            >>> should_integrate, reason = engine.should_integrate_pattern(
            ...     pattern,
            ...     ["model_v1", "model_v2", "model_v3"]
            ... )
            >>> should_integrate
            True
        """
        # Check confidence threshold
        if pattern.confidence < self.MIN_PATTERN_CONFIDENCE:
            return False, f"Confidence {pattern.confidence:.2f} < threshold {self.MIN_PATTERN_CONFIDENCE}"
        
        # Check ensemble voting
        if len(ensemble_models) < self.MIN_ENSEMBLE_MODELS:
            return False, f"Only {len(ensemble_models)} models verified, need {self.MIN_ENSEMBLE_MODELS}"
        
        # Check that pattern was verified by the ensemble models
        verified_count = sum(1 for model in ensemble_models if model in pattern.verified_by_models)
        if verified_count < self.MIN_ENSEMBLE_MODELS:
            return False, f"Only {verified_count} ensemble models verified the pattern"
        
        return True, f"Pattern meets criteria: confidence={pattern.confidence:.2f}, verified_by={len(ensemble_models)} models"
    
    def integrate_pattern(
        self,
        pattern: ErrorPattern,
        ensemble_models: List[str]
    ) -> bool:
        """
        Integrate a new error pattern into the rule set.
        
        Validates: Requirements 6.5, 6.7
        
        Args:
            pattern: The error pattern to integrate
            ensemble_models: List of models that verified the pattern
        
        Returns:
            bool: True if pattern was integrated, False otherwise
        
        Raises:
            ValueError: If pattern doesn't meet integration criteria
        """
        # Check if pattern should be integrated
        should_integrate, reason = self.should_integrate_pattern(pattern, ensemble_models)
        
        if not should_integrate:
            raise ValueError(f"Pattern integration rejected: {reason}")
        
        # Add pattern to discovered patterns
        self.discovered_patterns.append(pattern)
        
        logger.info(f"Pattern integrated: {pattern.pattern_type} ({reason})")
        
        return True
    
    def should_rollback(
        self,
        current_metrics: ModelMetrics,
        previous_metrics: ModelMetrics
    ) -> Tuple[bool, str]:
        """
        Determine if model should be rolled back due to performance degradation.
        
        Validates: Requirement 6.6 - Rollback if performance degrades > 5%
        
        Args:
            current_metrics: Metrics of current model
            previous_metrics: Metrics of previous model
        
        Returns:
            Tuple[bool, str]: (should_rollback, reason)
        
        Example:
            >>> engine = LearningEngine()
            >>> current = ModelMetrics(
            ...     version="1.1.0",
            ...     accuracy=0.85,
            ...     precision=0.83,
            ...     recall=0.81,
            ...     f1_score=0.82,
            ...     false_positive_rate=0.25,
            ...     syntax_error_accuracy=1.0,
            ...     semantic_error_accuracy=0.84,
            ...     security_vulnerability_accuracy=0.83,
            ...     validation_samples=10000
            ... )
            >>> previous = ModelMetrics(
            ...     version="1.0.0",
            ...     accuracy=0.92,
            ...     precision=0.90,
            ...     recall=0.88,
            ...     f1_score=0.89,
            ...     false_positive_rate=0.18,
            ...     syntax_error_accuracy=1.0,
            ...     semantic_error_accuracy=0.91,
            ...     security_vulnerability_accuracy=0.90,
            ...     validation_samples=10000
            ... )
            >>> should_rollback, reason = engine.should_rollback(current, previous)
            >>> should_rollback
            True
        """
        # Calculate performance degradation
        accuracy_degradation = previous_metrics.accuracy - current_metrics.accuracy
        
        # Check if degradation exceeds threshold
        if accuracy_degradation > self.MAX_PERFORMANCE_DEGRADATION:
            return True, f"Performance degraded by {accuracy_degradation:.2%} (> {self.MAX_PERFORMANCE_DEGRADATION:.2%})"
        else:
            return False, f"Performance degradation {accuracy_degradation:.2%} within acceptable range"
    
    def rollback_model(self) -> Optional[ModelVersion]:
        """
        Rollback to previous model version.
        
        Validates: Requirement 6.6 - Support rollback when performance degrades
        
        Returns:
            Optional[ModelVersion]: The previous model version, or None if no previous version
        
        Raises:
            ValueError: If there's no previous version to rollback to
        """
        if len(self.model_versions) < 2:
            raise ValueError("No previous model version to rollback to")
        
        # Find previous version (second to last)
        previous_version = self.model_versions[-2]
        
        # Deactivate current model
        if self.active_model:
            self.active_model.is_active = False
        
        # Activate previous version
        previous_version.is_active = True
        self.active_model = previous_version
        
        logger.info(f"Rolled back to model version {previous_version.version}")
        
        return previous_version
    
    def get_model_version_history(self) -> List[ModelVersion]:
        """
        Get the history of all model versions.
        
        Validates: Requirement 6.6 - Maintain version history
        
        Returns:
            List[ModelVersion]: List of all model versions, ordered by creation time
        """
        return sorted(self.model_versions, key=lambda v: v.created_at)
    
    def get_active_model(self) -> Optional[ModelVersion]:
        """
        Get the currently active model version.
        
        Returns:
            Optional[ModelVersion]: The active model, or None if no model is active
        """
        return self.active_model
    
    def get_feedback_statistics(self) -> FeedbackStatistics:
        """
        Get aggregated feedback statistics.
        
        Returns:
            FeedbackStatistics: Aggregated feedback statistics
        """
        return self.feedback_collector.get_feedback_statistics()
    
    def get_discovered_patterns(self) -> List[ErrorPattern]:
        """
        Get all discovered error patterns.
        
        Returns:
            List[ErrorPattern]: List of discovered patterns
        """
        return self.discovered_patterns
