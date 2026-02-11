"""
Unit tests for training data models.

Tests the TrainingExample, GroundTruthError, and related Pydantic models.
"""

import pytest
from pydantic import ValidationError

from src.models.error import CodeLocation, ErrorType, Severity
from src.models.training import (
    DatasetStatistics,
    GroundTruthError,
    ModelFeedback,
    TrainingExample,
)


class TestGroundTruthError:
    """Test GroundTruthError model."""
    
    def test_create_valid_ground_truth_error(self):
        """Test creating a valid GroundTruthError."""
        error = GroundTruthError(
            type=ErrorType.SYNTAX_ERROR,
            severity=Severity.CRITICAL,
            location=CodeLocation(
                file_path="test.py",
                line_start=10,
                line_end=10,
                column_start=5,
                column_end=15
            ),
            verified_by=["pylint", "mypy", "python_compiler"],
            confidence=1.0,
            description="Missing closing parenthesis"
        )
        
        assert error.type == ErrorType.SYNTAX_ERROR
        assert error.severity == Severity.CRITICAL
        assert len(error.verified_by) == 3
        assert error.confidence == 1.0
        assert error.description == "Missing closing parenthesis"
    
    def test_ground_truth_error_empty_verified_by_fails(self):
        """Test that empty verified_by list raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            GroundTruthError(
                type=ErrorType.TYPE_ERROR,
                severity=Severity.HIGH,
                location=CodeLocation(
                    file_path="test.py",
                    line_start=1,
                    line_end=1,
                    column_start=0,
                    column_end=10
                ),
                verified_by=[],  # Invalid
                confidence=0.9,
                description="Type mismatch"
            )
        
        assert "At least one verification source must be provided" in str(exc_info.value)
    
    def test_ground_truth_error_confidence_out_of_range_fails(self):
        """Test that confidence outside [0, 1] raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            GroundTruthError(
                type=ErrorType.SYNTAX_ERROR,
                severity=Severity.CRITICAL,
                location=CodeLocation(
                    file_path="test.py",
                    line_start=1,
                    line_end=1,
                    column_start=0,
                    column_end=10
                ),
                verified_by=["compiler"],
                confidence=1.5,  # Invalid
                description="Test error"
            )
        
        # Pydantic v2 generates different error messages
        assert "less than or equal to 1" in str(exc_info.value)
    
    def test_ground_truth_error_empty_description_fails(self):
        """Test that empty description raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            GroundTruthError(
                type=ErrorType.SYNTAX_ERROR,
                severity=Severity.CRITICAL,
                location=CodeLocation(
                    file_path="test.py",
                    line_start=1,
                    line_end=1,
                    column_start=0,
                    column_end=10
                ),
                verified_by=["compiler"],
                confidence=1.0,
                description=""  # Invalid
            )
        
        assert "Description must not be empty" in str(exc_info.value)


class TestTrainingExample:
    """Test TrainingExample model."""
    
    def test_create_valid_training_example(self):
        """Test creating a valid TrainingExample."""
        example = TrainingExample(
            id="train_001",
            code_snippet="def hello():\n    print('Hello, World!')",
            language="python",
            ast={"type": "Module", "body": []},
            ground_truth_errors=[
                GroundTruthError(
                    type=ErrorType.SYNTAX_ERROR,
                    severity=Severity.CRITICAL,
                    location=CodeLocation(
                        file_path="<snippet>",
                        line_start=2,
                        line_end=2,
                        column_start=27,
                        column_end=27
                    ),
                    verified_by=["python_compiler"],
                    confidence=1.0,
                    description="Missing closing parenthesis"
                )
            ],
            metadata={
                "source": "github",
                "repository": "example/repo"
            },
            is_synthetic=False
        )
        
        assert example.id == "train_001"
        assert example.language == "python"
        assert len(example.ground_truth_errors) == 1
        assert example.is_synthetic is False
    
    def test_training_example_language_normalized(self):
        """Test that language is normalized to lowercase."""
        example = TrainingExample(
            id="train_002",
            code_snippet="console.log('test');",
            language="JAVASCRIPT"
        )
        
        assert example.language == "javascript"
    
    def test_training_example_empty_code_fails(self):
        """Test that empty code snippet raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            TrainingExample(
                id="train_bad",
                code_snippet="",
                language="python"
            )
        
        assert "Code snippet must not be empty" in str(exc_info.value)
    
    def test_training_example_empty_language_fails(self):
        """Test that empty language raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            TrainingExample(
                id="train_bad",
                code_snippet="print('test')",
                language=""
            )
        
        assert "Language must not be empty" in str(exc_info.value)
    
    def test_training_example_synthetic_flag(self):
        """Test synthetic data flag."""
        example = TrainingExample(
            id="train_synthetic",
            code_snippet="def test(): pass",
            language="python",
            is_synthetic=True
        )
        
        assert example.is_synthetic is True
    
    def test_training_example_default_values(self):
        """Test TrainingExample with default values."""
        example = TrainingExample(
            id="train_minimal",
            code_snippet="print('test')",
            language="python"
        )
        
        assert example.ast == {}
        assert example.ground_truth_errors == []
        assert example.metadata == {}
        assert example.is_synthetic is False
    
    def test_training_example_serialization(self):
        """Test TrainingExample JSON serialization."""
        example = TrainingExample(
            id="train_serialize",
            code_snippet="def test(): pass",
            language="python",
            metadata={"source": "test"}
        )
        
        json_data = example.model_dump()
        
        assert json_data["id"] == "train_serialize"
        assert json_data["code_snippet"] == "def test(): pass"
        assert json_data["language"] == "python"
        assert json_data["metadata"]["source"] == "test"


class TestDatasetStatistics:
    """Test DatasetStatistics model."""
    
    def test_create_valid_statistics(self):
        """Test creating valid DatasetStatistics."""
        stats = DatasetStatistics(
            total_examples=100000,
            total_errors=150000,
            quality_score=0.92,
            examples_by_language={
                "python": 40000,
                "javascript": 30000,
                "java": 20000,
                "typescript": 10000
            },
            errors_by_type={
                "syntax_error": 50000,
                "type_error": 30000,
                "security_vulnerability": 20000,
                "code_smell": 50000
            },
            errors_by_severity={
                "critical": 30000,
                "high": 40000,
                "medium": 50000,
                "low": 30000
            },
            synthetic_ratio=0.75
        )
        
        assert stats.total_examples == 100000
        assert stats.total_errors == 150000
        assert stats.quality_score == 0.92
        assert stats.examples_by_language["python"] == 40000
        assert stats.synthetic_ratio == 0.75
    
    def test_statistics_synthetic_ratio_out_of_range_fails(self):
        """Test that synthetic ratio outside [0, 1] raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            DatasetStatistics(
                total_examples=1000,
                total_errors=1500,
                synthetic_ratio=1.5  # Invalid
            )
        
        # Pydantic v2 generates different error messages
        assert "less than or equal to 1" in str(exc_info.value)
    
    def test_statistics_default_dictionaries(self):
        """Test that dictionaries default to empty."""
        stats = DatasetStatistics(
            total_examples=1000,
            total_errors=1500,
            synthetic_ratio=0.5
        )
        
        assert stats.examples_by_language == {}
        assert stats.errors_by_type == {}
        assert stats.errors_by_severity == {}


class TestModelFeedback:
    """Test ModelFeedback model."""
    
    def test_create_valid_feedback(self):
        """Test creating valid ModelFeedback."""
        feedback = ModelFeedback(
            error_id="err_123",
            project_id="proj_456",
            rating=5,
            is_true_positive=True,
            comment="Correctly identified the issue",
            timestamp="2024-01-15T10:45:00Z"
        )
        
        assert feedback.error_id == "err_123"
        assert feedback.project_id == "proj_456"
        assert feedback.rating == 5
        assert feedback.is_true_positive is True
        assert feedback.comment == "Correctly identified the issue"
    
    def test_feedback_rating_out_of_range_fails(self):
        """Test that rating outside [1, 5] raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            ModelFeedback(
                error_id="err_123",
                project_id="proj_456",
                rating=6,  # Invalid
                is_true_positive=True,
                timestamp="2024-01-15T10:45:00Z"
            )
        
        # Pydantic v2 generates different error messages
        assert "less than or equal to 5" in str(exc_info.value)
    
    def test_feedback_rating_zero_fails(self):
        """Test that rating of 0 raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            ModelFeedback(
                error_id="err_123",
                project_id="proj_456",
                rating=0,  # Invalid
                is_true_positive=True,
                timestamp="2024-01-15T10:45:00Z"
            )
        
        # Pydantic v2 generates different error messages
        assert "greater than or equal to 1" in str(exc_info.value)
    
    def test_feedback_default_comment(self):
        """Test that comment defaults to empty string."""
        feedback = ModelFeedback(
            error_id="err_123",
            project_id="proj_456",
            rating=4,
            is_true_positive=True,
            timestamp="2024-01-15T10:45:00Z"
        )
        
        assert feedback.comment == ""
    
    def test_feedback_false_positive(self):
        """Test feedback for false positive."""
        feedback = ModelFeedback(
            error_id="err_789",
            project_id="proj_456",
            rating=1,
            is_true_positive=False,
            comment="This is not an error",
            timestamp="2024-01-15T10:45:00Z"
        )
        
        assert feedback.is_true_positive is False
        assert feedback.rating == 1
