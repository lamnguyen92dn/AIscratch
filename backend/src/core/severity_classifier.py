"""
Severity Classifier for detected errors.

This module implements quantitative rules for classifying error severity
based on Requirements 4.1-4.8.
"""

import logging
from typing import Callable, List
from src.models.error import DetectedError, ErrorType, Severity

logger = logging.getLogger(__name__)


class SeverityClassifier:
    """
    Classifies error severity using quantitative rules.
    
    Severity Levels (Requirements 4.1-4.8):
    - CRITICAL: Errors that can crash the application or cause security vulnerabilities
    - HIGH: Performance issues and memory leaks
    - MEDIUM: Code complexity and maintainability issues
    - LOW: Style and formatting violations
    """
    
    def __init__(self):
        """Initialize severity classifier with quantitative rules."""
        # Define rules for each severity level
        # Rules are evaluated in order: Critical -> High -> Medium -> Low
        self.rules = {
            Severity.CRITICAL: [
                # Requirement 4.2: Errors that can crash the application
                lambda error: error.type in [
                    ErrorType.NULL_POINTER,
                    ErrorType.BUFFER_OVERFLOW,
                    ErrorType.INFINITE_LOOP
                ],
                # Requirement 4.3: Security vulnerabilities
                lambda error: error.type in [
                    ErrorType.SQL_INJECTION,
                    ErrorType.XSS,
                    ErrorType.HARDCODED_CREDENTIALS,
                    ErrorType.SECURITY_VULNERABILITY
                ],
            ],
            Severity.HIGH: [
                # Requirement 4.4: Algorithm complexity > O(n²) in main loop
                lambda error: (
                    error.type == ErrorType.INEFFICIENT_ALGORITHM and
                    self._is_high_complexity_in_main_loop(error)
                ),
                # Requirement 4.5: Memory leaks
                lambda error: error.type == ErrorType.MEMORY_LEAK,
                # Performance issues are generally high severity
                lambda error: error.type == ErrorType.PERFORMANCE_ISSUE,
            ],
            Severity.MEDIUM: [
                # Requirement 4.6: Cyclomatic complexity > 15
                lambda error: (
                    error.cyclomatic_complexity is not None and
                    error.cyclomatic_complexity > 15
                ),
                # Requirement 4.7: Function length > 50 lines
                lambda error: (
                    error.function_length is not None and
                    error.function_length > 50
                ),
                # High complexity errors
                lambda error: error.type == ErrorType.HIGH_COMPLEXITY,
                # Long function errors
                lambda error: error.type == ErrorType.LONG_FUNCTION,
                # Semantic and logic errors
                lambda error: error.type in [
                    ErrorType.SEMANTIC_ERROR,
                    ErrorType.LOGIC_ERROR
                ],
                # Code smells
                lambda error: error.type == ErrorType.CODE_SMELL,
            ],
            Severity.LOW: [
                # Requirement 4.8: Naming conventions and formatting
                lambda error: error.type in [
                    ErrorType.NAMING_CONVENTION,
                    ErrorType.FORMATTING
                ],
            ]
        }
    
    def classify_severity(self, error: DetectedError) -> Severity:
        """
        Classify the severity of a detected error using quantitative rules.
        
        Args:
            error: The detected error to classify
            
        Returns:
            Severity level (CRITICAL, HIGH, MEDIUM, or LOW)
            
        Note:
            Rules are evaluated in order from CRITICAL to LOW.
            The first matching rule determines the severity.
            If no rules match, defaults to LOW severity.
        """
        # Evaluate rules in order of severity (highest to lowest)
        for severity in [Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW]:
            rules = self.rules[severity]
            
            # Check if any rule matches
            for rule in rules:
                try:
                    if rule(error):
                        logger.debug(
                            f"Error {error.id} classified as {severity.value} "
                            f"(type: {error.type.value})"
                        )
                        return severity
                except Exception as e:
                    logger.warning(
                        f"Rule evaluation failed for error {error.id}: {e}"
                    )
                    continue
        
        # Default to LOW if no rules match
        logger.debug(
            f"Error {error.id} defaulted to LOW severity "
            f"(type: {error.type.value})"
        )
        return Severity.LOW
    
    def _is_high_complexity_in_main_loop(self, error: DetectedError) -> bool:
        """
        Check if error is related to high complexity algorithm in main loop.
        
        This is a heuristic check based on error message and explanation.
        In a full implementation, this would analyze the AST to determine
        if the code is in a main execution loop.
        
        Args:
            error: The detected error
            
        Returns:
            True if error appears to be in a main loop with high complexity
        """
        # Check if error message or explanation mentions main loop or nested loops
        main_loop_indicators = [
            'main loop',
            'nested loop',
            'o(n^2)',  # lowercase since we convert text to lowercase
            'o(n²)',   # lowercase since we convert text to lowercase
            'quadratic',
            'cubic',
            'exponential'
        ]
        
        text_to_check = (error.message + " " + error.explanation).lower()
        
        return any(indicator in text_to_check for indicator in main_loop_indicators)
    
    def classify_batch(self, errors: List[DetectedError]) -> List[DetectedError]:
        """
        Classify severity for a batch of errors.
        
        Args:
            errors: List of detected errors to classify
            
        Returns:
            List of errors with updated severity classifications
        """
        classified_errors = []
        
        for error in errors:
            # Create a copy with updated severity
            classified_error = error.model_copy()
            classified_error.severity = self.classify_severity(error)
            classified_errors.append(classified_error)
        
        logger.info(
            f"Classified {len(classified_errors)} errors: "
            f"Critical={sum(1 for e in classified_errors if e.severity == Severity.CRITICAL)}, "
            f"High={sum(1 for e in classified_errors if e.severity == Severity.HIGH)}, "
            f"Medium={sum(1 for e in classified_errors if e.severity == Severity.MEDIUM)}, "
            f"Low={sum(1 for e in classified_errors if e.severity == Severity.LOW)}"
        )
        
        return classified_errors
    
    def get_severity_distribution(self, errors: List[DetectedError]) -> dict:
        """
        Get distribution of severity levels in a list of errors.
        
        Args:
            errors: List of detected errors
            
        Returns:
            Dictionary with counts for each severity level
        """
        distribution = {
            Severity.CRITICAL: 0,
            Severity.HIGH: 0,
            Severity.MEDIUM: 0,
            Severity.LOW: 0
        }
        
        for error in errors:
            distribution[error.severity] += 1
        
        return {
            severity.value: count 
            for severity, count in distribution.items()
        }
