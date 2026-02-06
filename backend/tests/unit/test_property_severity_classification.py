"""
Property-based tests for Severity Classification.

Feature: ai-code-analyzer
Property 8: Severity Classification Correctness

Tests that the Severity_Classifier assigns severity levels according to quantitative criteria:
- Critical for crashes/security vulnerabilities
- High for O(n²) algorithms/memory leaks
- Medium for complexity > 15/functions > 50 lines
- Low for style issues

Validates: Requirements 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7, 4.8
"""

import pytest
from hypothesis import given, strategies as st, settings
from src.core.severity_classifier import SeverityClassifier
from src.models.error import DetectedError, ErrorType, Severity, CodeLocation


# Strategy for generating CodeLocation
@st.composite
def code_location_strategy(draw):
    """Generate valid CodeLocation instances."""
    line_start = draw(st.integers(min_value=1, max_value=1000))
    line_end = draw(st.integers(min_value=line_start, max_value=line_start + 100))
    
    if line_start == line_end:
        column_start = draw(st.integers(min_value=0, max_value=200))
        column_end = draw(st.integers(min_value=column_start, max_value=column_start + 100))
    else:
        column_start = draw(st.integers(min_value=0, max_value=200))
        column_end = draw(st.integers(min_value=0, max_value=200))
    
    return CodeLocation(
        file_path=draw(st.text(min_size=1, max_size=50, alphabet=st.characters(
            whitelist_categories=('Lu', 'Ll', 'Nd'),
            whitelist_characters='._-/'
        ))),
        line_start=line_start,
        line_end=line_end,
        column_start=column_start,
        column_end=column_end
    )


# Strategy for generating DetectedError
@st.composite
def detected_error_strategy(draw):
    """Generate valid DetectedError instances."""
    error_type = draw(st.sampled_from(list(ErrorType)))
    
    # Generate optional metadata
    cyclomatic_complexity = draw(st.one_of(
        st.none(),
        st.integers(min_value=1, max_value=100)
    ))
    function_length = draw(st.one_of(
        st.none(),
        st.integers(min_value=1, max_value=500)
    ))
    
    return DetectedError(
        id=draw(st.text(min_size=1, max_size=20, alphabet=st.characters(
            whitelist_categories=('Lu', 'Ll', 'Nd'),
            whitelist_characters='_-'
        ))),
        type=error_type,
        severity=draw(st.sampled_from(list(Severity))),  # Will be reclassified
        confidence=draw(st.floats(min_value=0.0, max_value=1.0)),
        location=draw(code_location_strategy()),
        message=draw(st.text(min_size=5, max_size=100, alphabet=st.characters(
            whitelist_categories=('Lu', 'Ll', 'Nd', 'Zs'),
            whitelist_characters='.,!?-_'
        ))),
        explanation=draw(st.text(min_size=10, max_size=200, alphabet=st.characters(
            whitelist_categories=('Lu', 'Ll', 'Nd', 'Zs'),
            whitelist_characters='.,!?-_'
        ))),
        suggestion=draw(st.one_of(st.none(), st.text(min_size=5, max_size=100, alphabet=st.characters(
            whitelist_categories=('Lu', 'Ll', 'Nd', 'Zs'),
            whitelist_characters='.,!?-_'
        )))),
        cyclomatic_complexity=cyclomatic_complexity,
        function_length=function_length
    )


class TestSeverityClassificationProperties:
    """Property-based tests for severity classification."""
    
    # Property 8.1: Critical severity for crash-causing errors (Req 4.2)
    @given(
        error_type=st.sampled_from([
            ErrorType.NULL_POINTER,
            ErrorType.BUFFER_OVERFLOW,
            ErrorType.INFINITE_LOOP
        ]),
        location=code_location_strategy(),
        confidence=st.floats(min_value=0.0, max_value=1.0)
    )
    @settings(max_examples=100, deadline=None)
    def test_crash_errors_always_critical(self, error_type, location, confidence):
        """
        Feature: ai-code-analyzer, Property 8.1: Critical Severity for Crashes
        
        For any error that can crash the application (null pointer, buffer overflow, 
        infinite loop), the severity should always be CRITICAL.
        
        Validates: Requirement 4.2
        """
        classifier = SeverityClassifier()
        error = DetectedError(
            id="test_err",
            type=error_type,
            severity=Severity.LOW,  # Will be reclassified
            confidence=confidence,
            location=location,
            message=f"{error_type.value} detected",
            explanation=f"This is a {error_type.value} error"
        )
        
        severity = classifier.classify_severity(error)
        
        assert severity == Severity.CRITICAL, (
            f"Error type {error_type.value} should be CRITICAL but got {severity.value}"
        )
    
    # Property 8.2: Critical severity for security vulnerabilities (Req 4.3)
    @given(
        error_type=st.sampled_from([
            ErrorType.SQL_INJECTION,
            ErrorType.XSS,
            ErrorType.HARDCODED_CREDENTIALS,
            ErrorType.SECURITY_VULNERABILITY
        ]),
        location=code_location_strategy(),
        confidence=st.floats(min_value=0.0, max_value=1.0)
    )
    @settings(max_examples=100, deadline=None)
    def test_security_vulnerabilities_always_critical(
        self, error_type, location, confidence
    ):
        """
        Feature: ai-code-analyzer, Property 8.2: Critical Severity for Security
        
        For any security vulnerability (SQL injection, XSS, hardcoded credentials),
        the severity should always be CRITICAL.
        
        Validates: Requirement 4.3
        """
        classifier = SeverityClassifier()
        error = DetectedError(
            id="test_err",
            type=error_type,
            severity=Severity.LOW,
            confidence=confidence,
            location=location,
            message=f"{error_type.value} detected",
            explanation=f"Security vulnerability: {error_type.value}"
        )
        
        severity = classifier.classify_severity(error)
        
        assert severity == Severity.CRITICAL, (
            f"Security vulnerability {error_type.value} should be CRITICAL but got {severity.value}"
        )
    
    # Property 8.3: High severity for memory leaks (Req 4.5)
    @given(
        location=code_location_strategy(),
        confidence=st.floats(min_value=0.0, max_value=1.0)
    )
    @settings(max_examples=100, deadline=None)
    def test_memory_leaks_always_high(self, location, confidence):
        """
        Feature: ai-code-analyzer, Property 8.3: High Severity for Memory Leaks
        
        For any memory leak error, the severity should always be HIGH.
        
        Validates: Requirement 4.5
        """
        classifier = SeverityClassifier()
        error = DetectedError(
            id="test_err",
            type=ErrorType.MEMORY_LEAK,
            severity=Severity.LOW,
            confidence=confidence,
            location=location,
            message="Memory leak detected",
            explanation="Allocated memory not freed"
        )
        
        severity = classifier.classify_severity(error)
        
        assert severity == Severity.HIGH, (
            f"Memory leak should be HIGH but got {severity.value}"
        )
    
    # Property 8.4: High severity for inefficient algorithms in main loop (Req 4.4)
    @given(
        location=code_location_strategy(),
        confidence=st.floats(min_value=0.0, max_value=1.0),
        complexity_indicator=st.sampled_from([
            "main loop",
            "nested loop",
            "O(n^2)",
            "O(n²)",
            "quadratic complexity"
        ])
    )
    @settings(max_examples=100, deadline=None)
    def test_inefficient_algorithm_in_main_loop_is_high(
        self, location, confidence, complexity_indicator
    ):
        """
        Feature: ai-code-analyzer, Property 8.4: High Severity for Inefficient Algorithms
        
        For any inefficient algorithm in main loop with complexity > O(n²),
        the severity should be HIGH.
        
        Validates: Requirement 4.4
        """
        classifier = SeverityClassifier()
        error = DetectedError(
            id="test_err",
            type=ErrorType.INEFFICIENT_ALGORITHM,
            severity=Severity.LOW,
            confidence=confidence,
            location=location,
            message="Inefficient algorithm detected",
            explanation=f"Algorithm has {complexity_indicator} causing performance issues"
        )
        
        severity = classifier.classify_severity(error)
        
        # The heuristic check looks for specific keywords in lowercase
        # If the explanation contains these keywords, it should be HIGH
        # Otherwise, it defaults to LOW (since INEFFICIENT_ALGORITHM alone isn't in rules)
        text_to_check = (error.message + " " + error.explanation).lower()
        main_loop_indicators = [
            'main loop', 'nested loop', 'o(n^2)', 'o(n²)', 'quadratic', 'cubic', 'exponential'
        ]
        has_indicator = any(indicator in text_to_check for indicator in main_loop_indicators)
        
        if has_indicator:
            assert severity == Severity.HIGH, (
                f"Inefficient algorithm with '{complexity_indicator}' should be HIGH but got {severity.value}"
            )
        else:
            # If no indicator found, it's acceptable to be LOW
            assert severity in [Severity.LOW, Severity.HIGH], (
                f"Inefficient algorithm should be LOW or HIGH but got {severity.value}"
            )
    
    # Property 8.5: Medium severity for high cyclomatic complexity (Req 4.6)
    @given(
        location=code_location_strategy(),
        confidence=st.floats(min_value=0.0, max_value=1.0),
        complexity=st.integers(min_value=16, max_value=100)  # > 15
    )
    @settings(max_examples=100, deadline=None)
    def test_high_complexity_is_medium(self, location, confidence, complexity):
        """
        Feature: ai-code-analyzer, Property 8.5: Medium Severity for High Complexity
        
        For any error with cyclomatic complexity > 15, the severity should be at least MEDIUM.
        
        Validates: Requirement 4.6
        """
        classifier = SeverityClassifier()
        error = DetectedError(
            id="test_err",
            type=ErrorType.HIGH_COMPLEXITY,
            severity=Severity.LOW,
            confidence=confidence,
            location=location,
            message="High cyclomatic complexity",
            explanation=f"Function has complexity of {complexity}",
            cyclomatic_complexity=complexity
        )
        
        severity = classifier.classify_severity(error)
        
        assert severity in [Severity.MEDIUM, Severity.HIGH, Severity.CRITICAL], (
            f"Complexity {complexity} > 15 should be at least MEDIUM but got {severity.value}"
        )
    
    # Property 8.6: Medium severity for long functions (Req 4.7)
    @given(
        location=code_location_strategy(),
        confidence=st.floats(min_value=0.0, max_value=1.0),
        length=st.integers(min_value=51, max_value=500)  # > 50
    )
    @settings(max_examples=100, deadline=None)
    def test_long_functions_are_medium(self, location, confidence, length):
        """
        Feature: ai-code-analyzer, Property 8.6: Medium Severity for Long Functions
        
        For any function with length > 50 lines, the severity should be at least MEDIUM.
        
        Validates: Requirement 4.7
        """
        classifier = SeverityClassifier()
        error = DetectedError(
            id="test_err",
            type=ErrorType.LONG_FUNCTION,
            severity=Severity.LOW,
            confidence=confidence,
            location=location,
            message="Function too long",
            explanation=f"Function has {length} lines",
            function_length=length
        )
        
        severity = classifier.classify_severity(error)
        
        assert severity in [Severity.MEDIUM, Severity.HIGH, Severity.CRITICAL], (
            f"Function length {length} > 50 should be at least MEDIUM but got {severity.value}"
        )
    
    # Property 8.7: Low severity for style issues (Req 4.8)
    @given(
        error_type=st.sampled_from([
            ErrorType.NAMING_CONVENTION,
            ErrorType.FORMATTING
        ]),
        location=code_location_strategy(),
        confidence=st.floats(min_value=0.0, max_value=1.0)
    )
    @settings(max_examples=100, deadline=None)
    def test_style_issues_always_low(self, error_type, location, confidence):
        """
        Feature: ai-code-analyzer, Property 8.7: Low Severity for Style Issues
        
        For any naming convention or formatting violation, the severity should always be LOW.
        
        Validates: Requirement 4.8
        """
        classifier = SeverityClassifier()
        error = DetectedError(
            id="test_err",
            type=error_type,
            severity=Severity.CRITICAL,  # Will be reclassified
            confidence=confidence,
            location=location,
            message=f"{error_type.value} violation",
            explanation=f"Code violates {error_type.value} standards"
        )
        
        severity = classifier.classify_severity(error)
        
        assert severity == Severity.LOW, (
            f"Style issue {error_type.value} should be LOW but got {severity.value}"
        )
    
    # Property 8.8: Severity classification is deterministic
    @given(error=detected_error_strategy())
    @settings(max_examples=100, deadline=None)
    def test_classification_is_deterministic(self, error):
        """
        Feature: ai-code-analyzer, Property 8.8: Deterministic Classification
        
        For any error, classifying it multiple times should always produce the same result.
        
        Validates: Requirements 4.1-4.8 (consistency)
        """
        classifier = SeverityClassifier()
        severity1 = classifier.classify_severity(error)
        severity2 = classifier.classify_severity(error)
        severity3 = classifier.classify_severity(error)
        
        assert severity1 == severity2 == severity3, (
            f"Classification should be deterministic but got {severity1}, {severity2}, {severity3}"
        )
    
    # Property 8.9: Batch classification preserves individual results
    @given(errors=st.lists(detected_error_strategy(), min_size=1, max_size=20))
    @settings(max_examples=50, deadline=None)
    def test_batch_classification_consistency(self, errors):
        """
        Feature: ai-code-analyzer, Property 8.9: Batch Classification Consistency
        
        For any list of errors, batch classification should produce the same results
        as individual classification.
        
        Validates: Requirements 4.1-4.8 (consistency)
        """
        classifier = SeverityClassifier()
        # Classify individually
        individual_severities = [classifier.classify_severity(error) for error in errors]
        
        # Classify as batch
        batch_classified = classifier.classify_batch(errors)
        batch_severities = [error.severity for error in batch_classified]
        
        assert individual_severities == batch_severities, (
            "Batch classification should match individual classification"
        )
    
    # Property 8.10: Severity distribution is valid
    @given(errors=st.lists(detected_error_strategy(), min_size=1, max_size=50))
    @settings(max_examples=50, deadline=None)
    def test_severity_distribution_validity(self, errors):
        """
        Feature: ai-code-analyzer, Property 8.10: Valid Severity Distribution
        
        For any list of errors, the severity distribution should:
        1. Sum to the total number of errors
        2. Have non-negative counts
        3. Include all severity levels
        
        Validates: Requirements 4.1-4.8 (completeness)
        """
        classifier = SeverityClassifier()
        distribution = classifier.get_severity_distribution(errors)
        
        # Check all severity levels are present
        assert set(distribution.keys()) == {'critical', 'high', 'medium', 'low'}, (
            "Distribution should include all severity levels"
        )
        
        # Check all counts are non-negative
        assert all(count >= 0 for count in distribution.values()), (
            "All severity counts should be non-negative"
        )
        
        # Check sum equals total errors
        total_count = sum(distribution.values())
        assert total_count == len(errors), (
            f"Distribution sum {total_count} should equal error count {len(errors)}"
        )
