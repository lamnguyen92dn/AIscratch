"""
Property-based tests for Data Validation.

Feature: ai-code-analyzer
Property 14: Data Validation Requirements
Validates: Requirement 6.4

Tests that the data pipeline correctly validates training data
with minimum 1000 samples per error type.
"""

import pytest
from hypothesis import given, strategies as st, assume
from datetime import datetime

from src.core.data_pipeline import DataPipeline, DataValidationResult
from src.models.training import TrainingExample, GroundTruthError
from src.models.error import ErrorType, Severity, CodeLocation


# Strategies for generating test data
error_types = st.sampled_from(list(ErrorType))
severities = st.sampled_from(list(Severity))
languages = st.sampled_from(['python', 'javascript', 'java', 'typescript', 'cpp'])


def create_training_example(
    language: str,
    error_type: ErrorType,
    severity: Severity,
    is_synthetic: bool = False
) -> TrainingExample:
    """Helper to create a training example."""
    return TrainingExample(
        id=f"train_{error_type.value}_{language}",
        code_snippet=f"# Sample code with {error_type.value}",
        language=language,
        ast={},
        ground_truth_errors=[
            GroundTruthError(
                type=error_type,
                severity=severity,
                location=CodeLocation(
                    file_path="test.py",
                    line_start=1,
                    line_end=1,
                    column_start=0,
                    column_end=10
                ),
                verified_by=["test_tool"],
                confidence=1.0,
                description=f"Test {error_type.value}"
            )
        ],
        metadata={},
        is_synthetic=is_synthetic
    )


class TestDataValidationProperties:
    """
    Property-based tests for data validation.
    
    Property 14: Data Validation Requirements
    - Training data must have minimum 1000 samples per error type
    - Validation should reject data that doesn't meet requirements
    - Validation should accept data that meets requirements
    """
    
    @given(
        samples_per_type=st.integers(min_value=0, max_value=2000)
    )
    def test_minimum_samples_per_type_validation(
        self,
        samples_per_type: int
    ):
        """
        Feature: ai-code-analyzer, Property 14: Data Validation Requirements
        
        Property: The data pipeline should only accept training data with
        at least 1000 samples per error type.
        
        Validates: Requirement 6.4
        """
        # Arrange
        pipeline = DataPipeline()
        
        # Create training data with specific number of samples per type
        # Use a single error type for simplicity
        error_type = ErrorType.SYNTAX_ERROR
        training_data = [
            create_training_example('python', error_type, Severity.CRITICAL)
            for _ in range(samples_per_type)
        ]
        
        # Act
        result = pipeline.validate_data(training_data)
        
        # Assert - Property: Valid only if samples >= 1000
        if samples_per_type >= 1000:
            assert result.is_valid, \
                f"Should be valid with {samples_per_type} samples (>= 1000)"
            assert len(result.validation_errors) == 0
        else:
            assert not result.is_valid, \
                f"Should be invalid with {samples_per_type} samples (< 1000)"
            assert len(result.validation_errors) > 0
            # Check that error message mentions the minimum requirement
            assert any("1000" in error for error in result.validation_errors)
    
    @given(
        error_types_list=st.lists(
            error_types,
            min_size=1,
            max_size=5,
            unique=True
        ),
        samples_per_type=st.integers(min_value=1000, max_value=2000)
    )
    def test_multiple_error_types_validation(
        self,
        error_types_list: list,
        samples_per_type: int
    ):
        """
        Feature: ai-code-analyzer, Property 14: Data Validation Requirements
        
        Property: When training data contains multiple error types, each type
        must have at least 1000 samples for validation to pass.
        
        Validates: Requirement 6.4
        """
        # Arrange
        pipeline = DataPipeline()
        
        # Create training data with multiple error types
        training_data = []
        for error_type in error_types_list:
            for _ in range(samples_per_type):
                training_data.append(
                    create_training_example('python', error_type, Severity.MEDIUM)
                )
        
        # Act
        result = pipeline.validate_data(training_data)
        
        # Assert - All types have >= 1000 samples, so should be valid
        assert result.is_valid, \
            f"Should be valid with {samples_per_type} samples per type"
        assert len(result.validation_errors) == 0
        
        # Assert - Correct sample counts
        assert result.total_samples == len(training_data)
        for error_type in error_types_list:
            assert result.samples_by_type[error_type.value] == samples_per_type
    
    @given(
        sufficient_types=st.lists(
            error_types,
            min_size=1,
            max_size=3,
            unique=True
        ),
        insufficient_types=st.lists(
            error_types,
            min_size=1,
            max_size=3,
            unique=True
        )
    )
    def test_mixed_sample_counts_validation(
        self,
        sufficient_types: list,
        insufficient_types: list
    ):
        """
        Feature: ai-code-analyzer, Property 14: Data Validation Requirements
        
        Property: If any error type has < 1000 samples, validation should fail,
        even if other types have sufficient samples.
        
        Validates: Requirement 6.4
        """
        # Ensure no overlap between sufficient and insufficient types
        insufficient_types = [t for t in insufficient_types if t not in sufficient_types]
        
        if not insufficient_types:
            # Skip if no insufficient types after filtering
            return
        
        # Arrange
        pipeline = DataPipeline()
        
        # Create training data
        training_data = []
        
        # Add sufficient samples for some types
        for error_type in sufficient_types:
            for _ in range(1000):
                training_data.append(
                    create_training_example('python', error_type, Severity.HIGH)
                )
        
        # Add insufficient samples for other types
        for error_type in insufficient_types:
            for _ in range(500):  # Less than 1000
                training_data.append(
                    create_training_example('python', error_type, Severity.LOW)
                )
        
        # Act
        result = pipeline.validate_data(training_data)
        
        # Assert - Should be invalid due to insufficient types
        assert not result.is_valid, \
            "Should be invalid when any type has < 1000 samples"
        
        # Assert - Validation errors mention the insufficient types
        assert len(result.validation_errors) >= len(insufficient_types)
        
        for error_type in insufficient_types:
            # Check that this type is mentioned in errors
            assert any(
                error_type.value in error
                for error in result.validation_errors
            ), f"Error type {error_type.value} should be mentioned in validation errors"
    
    @given(
        samples_per_type=st.integers(min_value=1000, max_value=5000)
    )
    def test_add_training_data_with_validation(
        self,
        samples_per_type: int
    ):
        """
        Feature: ai-code-analyzer, Property 14: Data Validation Requirements
        
        Property: When adding training data with validation enabled,
        data should only be added if it passes validation.
        
        Validates: Requirement 6.4
        """
        # Arrange
        pipeline = DataPipeline()
        
        # Create valid training data
        training_data = [
            create_training_example('python', ErrorType.SEMANTIC_ERROR, Severity.MEDIUM)
            for _ in range(samples_per_type)
        ]
        
        # Act
        result = pipeline.add_training_data(training_data, validate=True)
        
        # Assert - Data should be added
        assert result.is_valid
        assert len(pipeline.get_training_data()) == samples_per_type
    
    @given(
        samples_per_type=st.integers(min_value=100, max_value=999)
    )
    def test_add_training_data_validation_failure(
        self,
        samples_per_type: int
    ):
        """
        Feature: ai-code-analyzer, Property 14: Data Validation Requirements
        
        Property: When adding training data with validation enabled,
        data should be rejected if it doesn't pass validation.
        
        Validates: Requirement 6.4
        """
        # Arrange
        pipeline = DataPipeline()
        
        # Create invalid training data (< 1000 samples)
        training_data = [
            create_training_example('python', ErrorType.CODE_SMELL, Severity.LOW)
            for _ in range(samples_per_type)
        ]
        
        # Act & Assert - Should raise ValueError
        with pytest.raises(ValueError, match="Data validation failed"):
            pipeline.add_training_data(training_data, validate=True)
        
        # Assert - Data should not be added
        assert len(pipeline.get_training_data()) == 0
    
    @given(
        frequency=st.sampled_from(['daily', 'weekly', 'monthly'])
    )
    def test_continuous_update_scheduling(
        self,
        frequency: str
    ):
        """
        Feature: ai-code-analyzer, Property 14: Data Validation Requirements
        
        Property: The data pipeline should support scheduling continuous
        updates with configurable frequency.
        
        Validates: Requirement 6.4
        """
        # Arrange
        pipeline = DataPipeline()
        
        # Act
        schedule = pipeline.setup_continuous_updates(frequency)
        
        # Assert - Schedule is created correctly
        assert schedule.frequency == frequency
        assert schedule.is_active is True
        assert schedule.last_update is not None
        assert schedule.next_update is not None
        
        # Assert - Next update is in the future
        assert schedule.next_update > schedule.last_update
        
        # Assert - Schedule is retrievable
        retrieved_schedule = pipeline.get_update_schedule()
        assert retrieved_schedule is not None
        assert retrieved_schedule.id == schedule.id
    
    @given(
        languages_list=st.lists(
            languages,
            min_size=1,
            max_size=5,
            unique=True
        ),
        samples_per_language=st.integers(min_value=1000, max_value=2000)
    )
    def test_dataset_statistics_consistency(
        self,
        languages_list: list,
        samples_per_language: int
    ):
        """
        Feature: ai-code-analyzer, Property 14: Data Validation Requirements
        
        Property: Dataset statistics should accurately reflect the
        composition of the training data.
        
        Validates: Requirement 6.4
        """
        # Arrange
        pipeline = DataPipeline()
        
        # Create training data with multiple languages
        training_data = []
        for language in languages_list:
            for _ in range(samples_per_language):
                training_data.append(
                    create_training_example(
                        language,
                        ErrorType.SYNTAX_ERROR,
                        Severity.CRITICAL
                    )
                )
        
        # Add data without validation (to test statistics calculation)
        pipeline.add_training_data(training_data, validate=False)
        
        # Act
        stats = pipeline.get_statistics()
        
        # Assert - Statistics are consistent
        assert stats.total_examples == len(training_data)
        
        # Assert - Language distribution is correct
        for language in languages_list:
            assert stats.examples_by_language[language] == samples_per_language
        
        # Assert - Total examples matches sum of language counts
        total_by_language = sum(stats.examples_by_language.values())
        assert total_by_language == stats.total_examples
    
    @given(
        synthetic_ratio=st.floats(min_value=0.0, max_value=1.0)
    )
    def test_synthetic_data_tracking(
        self,
        synthetic_ratio: float
    ):
        """
        Feature: ai-code-analyzer, Property 14: Data Validation Requirements
        
        Property: The data pipeline should accurately track the ratio
        of synthetic to real training data.
        
        Validates: Requirement 6.4
        """
        # Arrange
        pipeline = DataPipeline()
        
        # Create training data with specific synthetic ratio
        total_samples = 1000
        synthetic_count = int(total_samples * synthetic_ratio)
        real_count = total_samples - synthetic_count
        
        training_data = []
        
        # Add synthetic samples
        for _ in range(synthetic_count):
            training_data.append(
                create_training_example(
                    'python',
                    ErrorType.SEMANTIC_ERROR,
                    Severity.MEDIUM,
                    is_synthetic=True
                )
            )
        
        # Add real samples
        for _ in range(real_count):
            training_data.append(
                create_training_example(
                    'python',
                    ErrorType.SEMANTIC_ERROR,
                    Severity.MEDIUM,
                    is_synthetic=False
                )
            )
        
        # Add data without validation
        pipeline.add_training_data(training_data, validate=False)
        
        # Act
        stats = pipeline.get_statistics()
        
        # Assert - Synthetic ratio is tracked correctly (with small tolerance for rounding)
        assert abs(stats.synthetic_ratio - synthetic_ratio) < 0.01, \
            f"Expected synthetic ratio {synthetic_ratio:.2f}, got {stats.synthetic_ratio:.2f}"
    
    @given(
        error_type=error_types,
        samples_count=st.integers(min_value=1000, max_value=2000)
    )
    def test_data_filtering_by_type(
        self,
        error_type: ErrorType,
        samples_count: int
    ):
        """
        Feature: ai-code-analyzer, Property 14: Data Validation Requirements
        
        Property: The data pipeline should support filtering training data
        by error type.
        
        Validates: Requirement 6.4
        """
        # Arrange
        pipeline = DataPipeline()
        
        # Create training data with specific error type
        training_data = [
            create_training_example('python', error_type, Severity.HIGH)
            for _ in range(samples_count)
        ]
        
        # Add some data with different error type
        other_type = ErrorType.CODE_SMELL if error_type != ErrorType.CODE_SMELL else ErrorType.SYNTAX_ERROR
        training_data.extend([
            create_training_example('python', other_type, Severity.LOW)
            for _ in range(500)
        ])
        
        # Add data without validation
        pipeline.add_training_data(training_data, validate=False)
        
        # Act
        filtered_data = pipeline.get_data_by_type(error_type.value)
        
        # Assert - Filtered data contains only the specified type
        assert len(filtered_data) == samples_count
        
        for example in filtered_data:
            assert any(
                error.type == error_type
                for error in example.ground_truth_errors
            )
