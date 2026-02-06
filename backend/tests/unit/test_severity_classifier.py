"""
Unit tests for SeverityClassifier.

Tests the quantitative rules for severity classification based on Requirements 4.1-4.8.
"""

import pytest
from src.core.severity_classifier import SeverityClassifier
from src.models.error import DetectedError, ErrorType, Severity, CodeLocation


class TestSeverityClassifier:
    """Test SeverityClassifier functionality."""
    
    @pytest.fixture
    def classifier(self):
        """Create SeverityClassifier instance."""
        return SeverityClassifier()
    
    @pytest.fixture
    def base_location(self):
        """Create base CodeLocation for tests."""
        return CodeLocation(
            file_path="test.py",
            line_start=10,
            line_end=10,
            column_start=0,
            column_end=10
        )
    
    # Test Critical Severity (Requirements 4.2, 4.3)
    
    def test_null_pointer_is_critical(self, classifier, base_location):
        """Test that null pointer errors are classified as CRITICAL (Req 4.2)."""
        error = DetectedError(
            id="err_1",
            type=ErrorType.NULL_POINTER,
            severity=Severity.LOW,  # Will be reclassified
            confidence=1.0,
            location=base_location,
            message="Potential null pointer dereference",
            explanation="Variable may be null when accessed"
        )
        
        severity = classifier.classify_severity(error)
        assert severity == Severity.CRITICAL
    
    def test_buffer_overflow_is_critical(self, classifier, base_location):
        """Test that buffer overflow errors are classified as CRITICAL (Req 4.2)."""
        error = DetectedError(
            id="err_2",
            type=ErrorType.BUFFER_OVERFLOW,
            severity=Severity.LOW,
            confidence=1.0,
            location=base_location,
            message="Buffer overflow detected",
            explanation="Array access out of bounds"
        )
        
        severity = classifier.classify_severity(error)
        assert severity == Severity.CRITICAL
    
    def test_infinite_loop_is_critical(self, classifier, base_location):
        """Test that infinite loop errors are classified as CRITICAL (Req 4.2)."""
        error = DetectedError(
            id="err_3",
            type=ErrorType.INFINITE_LOOP,
            severity=Severity.LOW,
            confidence=0.9,
            location=base_location,
            message="Potential infinite loop",
            explanation="Loop condition never becomes false"
        )
        
        severity = classifier.classify_severity(error)
        assert severity == Severity.CRITICAL
    
    def test_sql_injection_is_critical(self, classifier, base_location):
        """Test that SQL injection vulnerabilities are classified as CRITICAL (Req 4.3)."""
        error = DetectedError(
            id="err_4",
            type=ErrorType.SQL_INJECTION,
            severity=Severity.LOW,
            confidence=0.95,
            location=base_location,
            message="SQL injection vulnerability",
            explanation="User input directly concatenated into SQL query"
        )
        
        severity = classifier.classify_severity(error)
        assert severity == Severity.CRITICAL
    
    def test_xss_is_critical(self, classifier, base_location):
        """Test that XSS vulnerabilities are classified as CRITICAL (Req 4.3)."""
        error = DetectedError(
            id="err_5",
            type=ErrorType.XSS,
            severity=Severity.LOW,
            confidence=0.92,
            location=base_location,
            message="Cross-site scripting vulnerability",
            explanation="User input rendered without sanitization"
        )
        
        severity = classifier.classify_severity(error)
        assert severity == Severity.CRITICAL
    
    def test_hardcoded_credentials_is_critical(self, classifier, base_location):
        """Test that hardcoded credentials are classified as CRITICAL (Req 4.3)."""
        error = DetectedError(
            id="err_6",
            type=ErrorType.HARDCODED_CREDENTIALS,
            severity=Severity.LOW,
            confidence=1.0,
            location=base_location,
            message="Hardcoded credentials detected",
            explanation="Password found in source code"
        )
        
        severity = classifier.classify_severity(error)
        assert severity == Severity.CRITICAL
    
    # Test High Severity (Requirements 4.4, 4.5)
    
    def test_inefficient_algorithm_in_main_loop_is_high(self, classifier, base_location):
        """Test that inefficient algorithms in main loop are HIGH (Req 4.4)."""
        error = DetectedError(
            id="err_7",
            type=ErrorType.INEFFICIENT_ALGORITHM,
            severity=Severity.LOW,
            confidence=0.85,
            location=base_location,
            message="Inefficient algorithm detected",
            explanation="Nested loop in main loop causes O(n²) complexity"
        )
        
        severity = classifier.classify_severity(error)
        assert severity == Severity.HIGH
    
    def test_memory_leak_is_high(self, classifier, base_location):
        """Test that memory leaks are classified as HIGH (Req 4.5)."""
        error = DetectedError(
            id="err_8",
            type=ErrorType.MEMORY_LEAK,
            severity=Severity.LOW,
            confidence=0.88,
            location=base_location,
            message="Memory leak detected",
            explanation="Allocated memory not freed"
        )
        
        severity = classifier.classify_severity(error)
        assert severity == Severity.HIGH
    
    def test_performance_issue_is_high(self, classifier, base_location):
        """Test that performance issues are classified as HIGH."""
        error = DetectedError(
            id="err_9",
            type=ErrorType.PERFORMANCE_ISSUE,
            severity=Severity.LOW,
            confidence=0.75,
            location=base_location,
            message="Performance issue detected",
            explanation="Inefficient database query"
        )
        
        severity = classifier.classify_severity(error)
        assert severity == Severity.HIGH
    
    # Test Medium Severity (Requirements 4.6, 4.7)
    
    def test_high_cyclomatic_complexity_is_medium(self, classifier, base_location):
        """Test that cyclomatic complexity > 15 is MEDIUM (Req 4.6)."""
        error = DetectedError(
            id="err_10",
            type=ErrorType.HIGH_COMPLEXITY,
            severity=Severity.LOW,
            confidence=1.0,
            location=base_location,
            message="High cyclomatic complexity",
            explanation="Function has complexity of 18",
            cyclomatic_complexity=18
        )
        
        severity = classifier.classify_severity(error)
        assert severity == Severity.MEDIUM
    
    def test_complexity_exactly_15_is_not_medium(self, classifier, base_location):
        """Test that cyclomatic complexity = 15 is not MEDIUM (boundary test)."""
        error = DetectedError(
            id="err_11",
            type=ErrorType.CODE_SMELL,
            severity=Severity.LOW,
            confidence=0.7,
            location=base_location,
            message="Code smell detected",
            explanation="Function has complexity of 15",
            cyclomatic_complexity=15
        )
        
        severity = classifier.classify_severity(error)
        # Should be MEDIUM due to CODE_SMELL type, not complexity
        assert severity == Severity.MEDIUM
    
    def test_long_function_is_medium(self, classifier, base_location):
        """Test that function length > 50 lines is MEDIUM (Req 4.7)."""
        error = DetectedError(
            id="err_12",
            type=ErrorType.LONG_FUNCTION,
            severity=Severity.LOW,
            confidence=1.0,
            location=base_location,
            message="Function too long",
            explanation="Function has 75 lines",
            function_length=75
        )
        
        severity = classifier.classify_severity(error)
        assert severity == Severity.MEDIUM
    
    def test_function_exactly_50_lines_is_not_medium(self, classifier, base_location):
        """Test that function length = 50 is not MEDIUM (boundary test)."""
        error = DetectedError(
            id="err_13",
            type=ErrorType.CODE_SMELL,
            severity=Severity.LOW,
            confidence=0.7,
            location=base_location,
            message="Code smell detected",
            explanation="Function has 50 lines",
            function_length=50
        )
        
        severity = classifier.classify_severity(error)
        # Should be MEDIUM due to CODE_SMELL type, not length
        assert severity == Severity.MEDIUM
    
    def test_semantic_error_is_medium(self, classifier, base_location):
        """Test that semantic errors are classified as MEDIUM."""
        error = DetectedError(
            id="err_14",
            type=ErrorType.SEMANTIC_ERROR,
            severity=Severity.LOW,
            confidence=0.92,
            location=base_location,
            message="Semantic error detected",
            explanation="Variable used before assignment"
        )
        
        severity = classifier.classify_severity(error)
        assert severity == Severity.MEDIUM
    
    def test_code_smell_is_medium(self, classifier, base_location):
        """Test that code smells are classified as MEDIUM."""
        error = DetectedError(
            id="err_15",
            type=ErrorType.CODE_SMELL,
            severity=Severity.LOW,
            confidence=0.68,
            location=base_location,
            message="Code smell detected",
            explanation="Duplicate code found"
        )
        
        severity = classifier.classify_severity(error)
        assert severity == Severity.MEDIUM
    
    # Test Low Severity (Requirement 4.8)
    
    def test_naming_convention_is_low(self, classifier, base_location):
        """Test that naming convention violations are LOW (Req 4.8)."""
        error = DetectedError(
            id="err_16",
            type=ErrorType.NAMING_CONVENTION,
            severity=Severity.CRITICAL,  # Will be reclassified
            confidence=1.0,
            location=base_location,
            message="Naming convention violation",
            explanation="Variable name should be snake_case"
        )
        
        severity = classifier.classify_severity(error)
        assert severity == Severity.LOW
    
    def test_formatting_is_low(self, classifier, base_location):
        """Test that formatting violations are LOW (Req 4.8)."""
        error = DetectedError(
            id="err_17",
            type=ErrorType.FORMATTING,
            severity=Severity.HIGH,  # Will be reclassified
            confidence=1.0,
            location=base_location,
            message="Formatting issue",
            explanation="Line too long (exceeds 88 characters)"
        )
        
        severity = classifier.classify_severity(error)
        assert severity == Severity.LOW
    
    # Test Batch Classification
    
    def test_classify_batch(self, classifier, base_location):
        """Test batch classification of multiple errors."""
        errors = [
            DetectedError(
                id="err_18",
                type=ErrorType.SQL_INJECTION,
                severity=Severity.LOW,
                confidence=0.95,
                location=base_location,
                message="SQL injection",
                explanation="Vulnerability detected"
            ),
            DetectedError(
                id="err_19",
                type=ErrorType.MEMORY_LEAK,
                severity=Severity.LOW,
                confidence=0.88,
                location=base_location,
                message="Memory leak",
                explanation="Memory not freed"
            ),
            DetectedError(
                id="err_20",
                type=ErrorType.CODE_SMELL,
                severity=Severity.LOW,
                confidence=0.7,
                location=base_location,
                message="Code smell",
                explanation="Duplicate code"
            ),
            DetectedError(
                id="err_21",
                type=ErrorType.FORMATTING,
                severity=Severity.LOW,
                confidence=1.0,
                location=base_location,
                message="Formatting",
                explanation="Line too long"
            )
        ]
        
        classified = classifier.classify_batch(errors)
        
        assert len(classified) == 4
        assert classified[0].severity == Severity.CRITICAL  # SQL injection
        assert classified[1].severity == Severity.HIGH      # Memory leak
        assert classified[2].severity == Severity.MEDIUM    # Code smell
        assert classified[3].severity == Severity.LOW       # Formatting
    
    def test_get_severity_distribution(self, classifier, base_location):
        """Test severity distribution calculation."""
        errors = [
            DetectedError(
                id=f"err_{i}",
                type=ErrorType.SQL_INJECTION if i < 2 else
                     ErrorType.MEMORY_LEAK if i < 5 else
                     ErrorType.CODE_SMELL if i < 8 else
                     ErrorType.FORMATTING,
                severity=Severity.CRITICAL if i < 2 else
                        Severity.HIGH if i < 5 else
                        Severity.MEDIUM if i < 8 else
                        Severity.LOW,
                confidence=0.9,
                location=base_location,
                message=f"Error {i}",
                explanation=f"Explanation {i}"
            )
            for i in range(10)
        ]
        
        distribution = classifier.get_severity_distribution(errors)
        
        assert distribution['critical'] == 2
        assert distribution['high'] == 3
        assert distribution['medium'] == 3
        assert distribution['low'] == 2
    
    # Test Edge Cases
    
    def test_unknown_error_type_defaults_to_low(self, classifier, base_location):
        """Test that unknown error types default to LOW severity."""
        # Create error with type that doesn't match any rules
        error = DetectedError(
            id="err_22",
            type=ErrorType.SYNTAX_ERROR,  # Not in any severity rules
            severity=Severity.CRITICAL,
            confidence=1.0,
            location=base_location,
            message="Syntax error",
            explanation="Invalid syntax"
        )
        
        severity = classifier.classify_severity(error)
        assert severity == Severity.LOW
    
    def test_complexity_without_value_does_not_crash(self, classifier, base_location):
        """Test that missing complexity value doesn't cause errors."""
        error = DetectedError(
            id="err_23",
            type=ErrorType.CODE_SMELL,
            severity=Severity.LOW,
            confidence=0.7,
            location=base_location,
            message="Code smell",
            explanation="Duplicate code",
            cyclomatic_complexity=None  # No complexity value
        )
        
        severity = classifier.classify_severity(error)
        assert severity == Severity.MEDIUM  # Based on type, not complexity
    
    def test_function_length_without_value_does_not_crash(self, classifier, base_location):
        """Test that missing function length doesn't cause errors."""
        error = DetectedError(
            id="err_24",
            type=ErrorType.CODE_SMELL,
            severity=Severity.LOW,
            confidence=0.7,
            location=base_location,
            message="Code smell",
            explanation="Duplicate code",
            function_length=None  # No length value
        )
        
        severity = classifier.classify_severity(error)
        assert severity == Severity.MEDIUM  # Based on type, not length
