"""
Unit tests for error data models.

Tests the DetectedError, CodeLocation, and related Pydantic models.
"""

import pytest
from pydantic import ValidationError

from src.models.error import (
    CodeLocation,
    DetectedError,
    DetectionMethod,
    ErrorType,
    Severity,
)


class TestCodeLocation:
    """Test CodeLocation model."""
    
    def test_create_valid_location(self):
        """Test creating a valid CodeLocation."""
        location = CodeLocation(
            file_path="src/main.py",
            line_start=10,
            line_end=10,
            column_start=5,
            column_end=15
        )
        
        assert location.file_path == "src/main.py"
        assert location.line_start == 10
        assert location.line_end == 10
        assert location.column_start == 5
        assert location.column_end == 15
    
    def test_location_multiline(self):
        """Test location spanning multiple lines."""
        location = CodeLocation(
            file_path="src/utils.py",
            line_start=5,
            line_end=10,
            column_start=0,
            column_end=20
        )
        
        assert location.line_start == 5
        assert location.line_end == 10
    
    def test_location_line_end_before_start_fails(self):
        """Test that line_end < line_start raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            CodeLocation(
                file_path="test.py",
                line_start=10,
                line_end=5,
                column_start=0,
                column_end=10
            )
        
        assert "line_end must be >= line_start" in str(exc_info.value)
    
    def test_location_column_end_before_start_same_line_fails(self):
        """Test that column_end < column_start on same line raises error."""
        with pytest.raises(ValidationError) as exc_info:
            CodeLocation(
                file_path="test.py",
                line_start=10,
                line_end=10,
                column_start=15,
                column_end=5
            )
        
        assert "column_end must be >= column_start" in str(exc_info.value)
    
    def test_location_zero_indexed_columns(self):
        """Test that columns can be 0-indexed."""
        location = CodeLocation(
            file_path="test.py",
            line_start=1,
            line_end=1,
            column_start=0,
            column_end=0
        )
        
        assert location.column_start == 0
        assert location.column_end == 0


class TestDetectedError:
    """Test DetectedError model."""
    
    def test_create_valid_error(self):
        """Test creating a valid DetectedError."""
        error = DetectedError(
            id="err_123",
            type=ErrorType.SYNTAX_ERROR,
            severity=Severity.CRITICAL,
            confidence=1.0,
            location=CodeLocation(
                file_path="main.py",
                line_start=10,
                line_end=10,
                column_start=5,
                column_end=15
            ),
            message="Syntax Error: invalid syntax",
            explanation="Python compiler detected a syntax error",
            suggestion="Check for missing parentheses"
        )
        
        assert error.id == "err_123"
        assert error.type == ErrorType.SYNTAX_ERROR
        assert error.severity == Severity.CRITICAL
        assert error.confidence == 1.0
        assert error.message == "Syntax Error: invalid syntax"
        assert error.suggestion == "Check for missing parentheses"
    
    def test_error_with_detection_method(self):
        """Test error with detection method specified."""
        error = DetectedError(
            id="err_456",
            type=ErrorType.CODE_SMELL,
            severity=Severity.MEDIUM,
            confidence=0.75,
            location=CodeLocation(
                file_path="utils.py",
                line_start=20,
                line_end=25,
                column_start=0,
                column_end=10
            ),
            message="Long function detected",
            explanation="Function exceeds 50 lines",
            detection_method=DetectionMethod.AI_BASED
        )
        
        assert error.detection_method == DetectionMethod.AI_BASED
    
    def test_error_with_complexity_metrics(self):
        """Test error with cyclomatic complexity and function length."""
        error = DetectedError(
            id="err_789",
            type=ErrorType.HIGH_COMPLEXITY,
            severity=Severity.MEDIUM,
            confidence=1.0,
            location=CodeLocation(
                file_path="complex.py",
                line_start=1,
                line_end=100,
                column_start=0,
                column_end=0
            ),
            message="High cyclomatic complexity",
            explanation="Function has complexity of 20",
            cyclomatic_complexity=20,
            function_length=100
        )
        
        assert error.cyclomatic_complexity == 20
        assert error.function_length == 100
    
    def test_error_confidence_out_of_range_fails(self):
        """Test that confidence outside [0, 1] raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            DetectedError(
                id="err_bad",
                type=ErrorType.SYNTAX_ERROR,
                severity=Severity.CRITICAL,
                confidence=1.5,  # Invalid
                location=CodeLocation(
                    file_path="test.py",
                    line_start=1,
                    line_end=1,
                    column_start=0,
                    column_end=0
                ),
                message="Test error",
                explanation="Test explanation"
            )
        
        # Pydantic v2 generates different error messages
        assert "less than or equal to 1" in str(exc_info.value)
    
    def test_error_empty_message_fails(self):
        """Test that empty message raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            DetectedError(
                id="err_bad",
                type=ErrorType.SYNTAX_ERROR,
                severity=Severity.CRITICAL,
                confidence=1.0,
                location=CodeLocation(
                    file_path="test.py",
                    line_start=1,
                    line_end=1,
                    column_start=0,
                    column_end=0
                ),
                message="",
                explanation="Test explanation"
            )
        
        assert "Error message must not be empty" in str(exc_info.value)
    
    def test_error_empty_explanation_fails(self):
        """Test that empty explanation raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            DetectedError(
                id="err_bad",
                type=ErrorType.SYNTAX_ERROR,
                severity=Severity.CRITICAL,
                confidence=1.0,
                location=CodeLocation(
                    file_path="test.py",
                    line_start=1,
                    line_end=1,
                    column_start=0,
                    column_end=0
                ),
                message="Test message",
                explanation=""
            )
        
        assert "Error explanation must not be empty" in str(exc_info.value)
    
    def test_error_serialization(self):
        """Test DetectedError JSON serialization."""
        error = DetectedError(
            id="err_serialize",
            type=ErrorType.TYPE_ERROR,
            severity=Severity.HIGH,
            confidence=0.95,
            location=CodeLocation(
                file_path="app.ts",
                line_start=15,
                line_end=15,
                column_start=10,
                column_end=20
            ),
            message="Type mismatch",
            explanation="Expected string, got number"
        )
        
        json_data = error.model_dump()
        
        assert json_data["id"] == "err_serialize"
        assert json_data["type"] == "type_error"
        assert json_data["severity"] == "high"
        assert json_data["confidence"] == 0.95
        assert json_data["location"]["file_path"] == "app.ts"
    
    def test_error_deserialization(self):
        """Test DetectedError JSON deserialization."""
        json_data = {
            "id": "err_deserialize",
            "type": "security_vulnerability",
            "severity": "critical",
            "confidence": 0.9,
            "location": {
                "file_path": "auth.py",
                "line_start": 50,
                "line_end": 50,
                "column_start": 0,
                "column_end": 30
            },
            "message": "Hardcoded credentials detected",
            "explanation": "Password found in source code"
        }
        
        error = DetectedError(**json_data)
        
        assert error.id == "err_deserialize"
        assert error.type == ErrorType.SECURITY_VULNERABILITY
        assert error.severity == Severity.CRITICAL
        assert error.confidence == 0.9


class TestErrorEnums:
    """Test error-related enums."""
    
    def test_error_type_enum_values(self):
        """Test ErrorType enum has expected values."""
        assert ErrorType.SYNTAX_ERROR == "syntax_error"
        assert ErrorType.TYPE_ERROR == "type_error"
        assert ErrorType.SQL_INJECTION == "sql_injection"
        assert ErrorType.CODE_SMELL == "code_smell"
    
    def test_severity_enum_values(self):
        """Test Severity enum has expected values."""
        assert Severity.CRITICAL == "critical"
        assert Severity.HIGH == "high"
        assert Severity.MEDIUM == "medium"
        assert Severity.LOW == "low"
    
    def test_detection_method_enum_values(self):
        """Test DetectionMethod enum has expected values."""
        assert DetectionMethod.RULE_BASED == "rule_based"
        assert DetectionMethod.AI_BASED == "ai_based"
        assert DetectionMethod.HYBRID == "hybrid"
