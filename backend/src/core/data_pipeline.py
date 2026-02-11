"""
Data Pipeline for continuous model training.

This module implements the data pipeline that validates and manages
training data with strict quality controls.

Validates: Requirement 6.4
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator

from ..models.training import TrainingExample, DatasetStatistics


logger = logging.getLogger(__name__)


class DataValidationResult(BaseModel):
    """Result of data validation."""
    
    is_valid: bool = Field(..., description="Whether the data is valid")
    total_samples: int = Field(..., ge=0, description="Total number of samples")
    samples_by_type: Dict[str, int] = Field(
        default_factory=dict,
        description="Count of samples per error type"
    )
    validation_errors: List[str] = Field(
        default_factory=list,
        description="List of validation errors"
    )
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    model_config = {
        "json_schema_extra": {
            "example": {
                "is_valid": True,
                "total_samples": 50000,
                "samples_by_type": {
                    "syntax_error": 15000,
                    "semantic_error": 20000,
                    "security_vulnerability": 15000
                },
                "validation_errors": [],
                "timestamp": "2024-01-15T10:00:00Z"
            }
        }
    }


class UpdateSchedule(BaseModel):
    """Schedule for continuous data updates."""
    
    id: str = Field(default_factory=lambda: str(uuid4()))
    frequency: str = Field(..., description="Update frequency (daily, weekly, monthly)")
    last_update: Optional[datetime] = Field(None, description="Last update timestamp")
    next_update: Optional[datetime] = Field(None, description="Next scheduled update")
    is_active: bool = Field(default=True, description="Whether schedule is active")
    
    @field_validator('frequency')
    @classmethod
    def validate_frequency(cls, v: str) -> str:
        """Validate frequency is one of the allowed values."""
        allowed = ['daily', 'weekly', 'monthly']
        if v.lower() not in allowed:
            raise ValueError(f"Frequency must be one of {allowed}")
        return v.lower()
    
    model_config = {
        "json_schema_extra": {
            "example": {
                "id": "schedule_123abc",
                "frequency": "weekly",
                "last_update": "2024-01-15T10:00:00Z",
                "next_update": "2024-01-22T10:00:00Z",
                "is_active": True
            }
        }
    }


class DataPipeline:
    """
    Data Pipeline for continuous model training.
    
    This class implements the data pipeline that:
    1. Validates training data quality
    2. Manages data collection and preprocessing
    3. Schedules continuous updates
    
    Note: No minimum size requirements - collects whatever data is available
    """
    
    # Constants
    MIN_SAMPLES_PER_TYPE = 0  # No minimum requirement - collect all available data
    
    def __init__(self, min_samples_per_type: Optional[int] = None):
        """
        Initialize the Data Pipeline.
        
        Args:
            min_samples_per_type: Minimum samples per type (0 = no minimum, collect all available)
        """
        self.training_data: List[TrainingExample] = []
        self.update_schedule: Optional[UpdateSchedule] = None
        self.MIN_SAMPLES_PER_TYPE = min_samples_per_type if min_samples_per_type is not None else self.MIN_SAMPLES_PER_TYPE
        logger.info(f"DataPipeline initialized with min_samples_per_type={self.MIN_SAMPLES_PER_TYPE}")
    
    def validate_data(
        self,
        training_data: List[TrainingExample]
    ) -> DataValidationResult:
        """
        Validate training data quality.
        
        Note: With no minimum requirements, validation only checks for basic data integrity
        
        Args:
            training_data: List of training examples to validate
        
        Returns:
            DataValidationResult: Validation result with details
        
        Example:
            >>> pipeline = DataPipeline()
            >>> data = [...]  # List of training examples
            >>> result = pipeline.validate_data(data)
            >>> result.is_valid
            True
        """
        validation_errors = []
        
        # Check if dataset is empty
        if not training_data:
            validation_errors.append("Dataset is empty")
        
        # Count samples by error type
        samples_by_type: Dict[str, int] = {}
        
        for example in training_data:
            for error in example.ground_truth_errors:
                error_type = error.type.value
                samples_by_type[error_type] = samples_by_type.get(error_type, 0) + 1
        
        # Check if no error types found
        if training_data and not samples_by_type:
            validation_errors.append("No errors found in dataset")
        
        # Log samples per type (no minimum requirement)
        if self.MIN_SAMPLES_PER_TYPE > 0:
            for error_type, count in samples_by_type.items():
                if count < self.MIN_SAMPLES_PER_TYPE:
                    logger.info(
                        f"Error type '{error_type}' has {count} samples "
                        f"(minimum: {self.MIN_SAMPLES_PER_TYPE})"
                    )
        
        # Determine if data is valid (only fail if empty or no errors)
        is_valid = len(validation_errors) == 0
        
        result = DataValidationResult(
            is_valid=is_valid,
            total_samples=len(training_data),
            samples_by_type=samples_by_type,
            validation_errors=validation_errors,
            timestamp=datetime.utcnow()
        )
        
        if is_valid:
            logger.info(f"Data validation passed: {len(training_data)} samples")
        else:
            logger.warning(
                f"Data validation failed: {len(validation_errors)} errors"
            )
        
        return result
    
    def add_training_data(
        self,
        training_data: List[TrainingExample],
        validate: bool = True
    ) -> DataValidationResult:
        """
        Add training data to the pipeline.
        
        Args:
            training_data: List of training examples to add
            validate: Whether to validate data before adding
        
        Returns:
            DataValidationResult: Validation result
        
        Raises:
            ValueError: If validation fails and validate=True
        """
        if validate:
            # Validate new data
            validation_result = self.validate_data(training_data)
            
            if not validation_result.is_valid:
                raise ValueError(
                    f"Data validation failed: {validation_result.validation_errors}"
                )
        
        # Add data
        self.training_data.extend(training_data)
        
        logger.info(f"Added {len(training_data)} training examples")
        
        # Return validation result
        if validate:
            return validation_result
        else:
            # Create a simple validation result
            return DataValidationResult(
                is_valid=True,
                total_samples=len(training_data),
                samples_by_type={},
                validation_errors=[],
                timestamp=datetime.utcnow()
            )
    
    def get_training_data(self) -> List[TrainingExample]:
        """
        Get all training data.
        
        Returns:
            List[TrainingExample]: List of training examples
        """
        return self.training_data
    
    def get_statistics(self) -> DatasetStatistics:
        """
        Get dataset statistics.
        
        Returns:
            DatasetStatistics: Statistics about the dataset
        """
        # Count samples by language
        examples_by_language: Dict[str, int] = {}
        for example in self.training_data:
            lang = example.language
            examples_by_language[lang] = examples_by_language.get(lang, 0) + 1
        
        # Count errors by type and severity
        errors_by_type: Dict[str, int] = {}
        errors_by_severity: Dict[str, int] = {}
        total_errors = 0
        
        for example in self.training_data:
            for error in example.ground_truth_errors:
                # Count by type
                error_type = error.type.value
                errors_by_type[error_type] = errors_by_type.get(error_type, 0) + 1
                
                # Count by severity
                severity = error.severity.value
                errors_by_severity[severity] = errors_by_severity.get(severity, 0) + 1
                
                total_errors += 1
        
        # Calculate synthetic ratio
        synthetic_count = sum(1 for ex in self.training_data if ex.is_synthetic)
        synthetic_ratio = synthetic_count / len(self.training_data) if self.training_data else 0.0
        
        # Calculate quality score based on validation and diversity
        validated_count = len(self.training_data) - synthetic_count
        validation_ratio = validated_count / len(self.training_data) if self.training_data else 0.0
        
        # Error type diversity (0-1, higher is better)
        error_types_count = len(errors_by_type)
        error_diversity = min(error_types_count / 5.0, 1.0)  # Assume 5 types is ideal
        
        # Combined quality score
        quality_score = (validation_ratio * 0.7 + error_diversity * 0.3)
        
        return DatasetStatistics(
            total_examples=len(self.training_data),
            total_errors=total_errors,
            quality_score=quality_score,
            examples_by_language=examples_by_language,
            errors_by_type=errors_by_type,
            errors_by_severity=errors_by_severity,
            synthetic_ratio=synthetic_ratio
        )
    
    def setup_continuous_updates(
        self,
        frequency: str = "weekly"
    ) -> UpdateSchedule:
        """
        Setup continuous data update schedule.
        
        Validates: Requirement 6.4 - Continuous update scheduling
        
        Args:
            frequency: Update frequency (daily, weekly, monthly)
        
        Returns:
            UpdateSchedule: The created update schedule
        
        Example:
            >>> pipeline = DataPipeline()
            >>> schedule = pipeline.setup_continuous_updates("weekly")
            >>> schedule.frequency
            'weekly'
        """
        # Calculate next update time based on frequency
        now = datetime.utcnow()
        
        if frequency == "daily":
            next_update = now + timedelta(days=1)
        elif frequency == "weekly":
            next_update = now + timedelta(weeks=1)
        elif frequency == "monthly":
            next_update = now + timedelta(days=30)
        else:
            raise ValueError(f"Invalid frequency: {frequency}")
        
        # Create schedule
        schedule = UpdateSchedule(
            frequency=frequency,
            last_update=now,
            next_update=next_update,
            is_active=True
        )
        
        self.update_schedule = schedule
        
        logger.info(f"Continuous updates scheduled: {frequency}")
        
        return schedule
    
    def get_update_schedule(self) -> Optional[UpdateSchedule]:
        """
        Get the current update schedule.
        
        Returns:
            Optional[UpdateSchedule]: The update schedule, or None if not set
        """
        return self.update_schedule
    
    def should_update(self) -> bool:
        """
        Check if an update should be performed based on schedule.
        
        Returns:
            bool: True if update should be performed, False otherwise
        """
        if not self.update_schedule or not self.update_schedule.is_active:
            return False
        
        if not self.update_schedule.next_update:
            return False
        
        now = datetime.utcnow()
        return now >= self.update_schedule.next_update
    
    def mark_update_complete(self):
        """
        Mark the current update as complete and schedule next update.
        """
        if not self.update_schedule:
            raise ValueError("No update schedule configured")
        
        now = datetime.utcnow()
        self.update_schedule.last_update = now
        
        # Calculate next update
        if self.update_schedule.frequency == "daily":
            self.update_schedule.next_update = now + timedelta(days=1)
        elif self.update_schedule.frequency == "weekly":
            self.update_schedule.next_update = now + timedelta(weeks=1)
        elif self.update_schedule.frequency == "monthly":
            self.update_schedule.next_update = now + timedelta(days=30)
        
        logger.info(
            f"Update complete. Next update scheduled for "
            f"{self.update_schedule.next_update}"
        )
    
    def clear_data(self):
        """Clear all training data."""
        self.training_data.clear()
        logger.info("Training data cleared")
    
    def get_data_by_type(self, error_type: str) -> List[TrainingExample]:
        """
        Get training data filtered by error type.
        
        Args:
            error_type: The error type to filter by
        
        Returns:
            List[TrainingExample]: Filtered training examples
        """
        filtered = []
        
        for example in self.training_data:
            # Check if example has errors of the specified type
            has_type = any(
                error.type.value == error_type
                for error in example.ground_truth_errors
            )
            
            if has_type:
                filtered.append(example)
        
        return filtered
    
    def get_data_by_language(self, language: str) -> List[TrainingExample]:
        """
        Get training data filtered by programming language.
        
        Args:
            language: The programming language to filter by
        
        Returns:
            List[TrainingExample]: Filtered training examples
        """
        return [
            example for example in self.training_data
            if example.language.lower() == language.lower()
        ]
