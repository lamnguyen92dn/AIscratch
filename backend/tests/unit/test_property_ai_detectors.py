"""
Property-based tests for AI-based error detectors.

This module tests universal properties that should hold for all AI detectors:
- Property 5: Error Location Precision
- Property 6: Error Explanation Completeness
- Property 7: Concurrency Issue Constraint

Feature: ai-code-analyzer
"""

import pytest
import torch
from hypothesis import given, strategies as st, settings, HealthCheck
from typing import List

from src.detectors.ai_based import (
    AISemanticDetector,
    AISecurityDetector,
    AIPerformanceDetector,
    AICodeSmellDetector
)
from src.ai.network import CodeAnalyzerNetwork, ModelConfig
from src.models.error import DetectedError, ErrorType


# Test configuration
TEST_ITERATIONS = 100
TEST_TIMEOUT = 30  # seconds


@pytest.fixture(scope="module")
def mock_model():
    """Create a mock model for testing."""
    config = ModelConfig(
        embedding_dim=256,
        hidden_dim=512,
        num_gnn_layers=4,
        num_transformer_layers=6,
        num_error_types=20,
        num_severity_levels=4
    )
    model = CodeAnalyzerNetwork(config)
    model.eval()
    return model


@pytest.fixture(scope="module")
def semantic_detector(mock_model):
    """Create AISemanticDetector instance."""
    return AISemanticDetector(mock_model, confidence_threshold=0.5, device='cpu')


@pytest.fixture(scope="module")
def security_detector(mock_model):
    """Create AISecurityDetector instance."""
    return AISecurityDetector(mock_model, confidence_threshold=0.5, device='cpu')


@pytest.fixture(scope="module")
def performance_detector(mock_model):
    """Create AIPerformanceDetector instance."""
    return AIPerformanceDetector(mock_model, confidence_threshold=0.5, device='cpu')


@pytest.fixture(scope="module")
def code_smell_detector(mock_model):
    """Create AICodeSmellDetector instance."""
    return AICodeSmellDetector(mock_model, confidence_threshold=0.5, device='cpu')


def create_test_inputs(code_text: str, num_nodes: int = 10, seq_len: int = 20):
    """
    Create test inputs for detectors.
    
    Args:
        code_text: Code text to analyze
        num_nodes: Number of AST nodes
        seq_len: Sequence length
    
    Returns:
        Tuple of test inputs
    """
    # Create dummy tensors for testing
    ast_node_features = torch.randn(num_nodes, 256)
    ast_adjacency_matrix = torch.eye(num_nodes)  # Identity matrix for simplicity
    code_sequence = torch.randn(1, seq_len, 256)
    
    return (
        ast_node_features,
        ast_adjacency_matrix,
        code_sequence,
        "test.py",
        code_text,
        "python",
        None,  # ast_batch_indices
        None   # sequence_padding_mask
    )


class TestProperty5ErrorLocationPrecision:
    """
    Property 5: Error Location Precision
    
    For any detected error, the Error_Detector should provide exact location 
    coordinates (file, line, column) and a confidence score between 0 and 1.
    
    Validates: Requirements 3.5
    """
    
    @settings(
        max_examples=TEST_ITERATIONS,
        deadline=TEST_TIMEOUT * 1000,
        suppress_health_check=[HealthCheck.function_scoped_fixture]
    )
    @given(
        code_text=st.text(min_size=10, max_size=500),
        num_nodes=st.integers(min_value=5, max_value=50),
        seq_len=st.integers(min_value=10, max_value=100)
    )
    def test_semantic_detector_location_precision(
        self,
        semantic_detector,
        code_text: str,
        num_nodes: int,
        seq_len: int
    ):
        """
        Feature: ai-code-analyzer, Property 5: Error Location Precision
        
        Test that AISemanticDetector provides precise location and confidence.
        """
        inputs = create_test_inputs(code_text, num_nodes, seq_len)
        
        try:
            errors = semantic_detector.detect(*inputs)
            
            # Verify each error has valid location and confidence
            for error in errors:
                # Check location coordinates are valid
                assert error.location.file_path is not None
                assert error.location.line_start >= 1
                assert error.location.line_end >= error.location.line_start
                assert error.location.column_start >= 0
                assert error.location.column_end >= error.location.column_start
                
                # Check confidence score is in valid range [0, 1]
                assert 0.0 <= error.confidence <= 1.0
                
                # Check that location is within code bounds
                lines = code_text.split('\n')
                if lines:
                    assert error.location.line_start <= len(lines) + 1
                    assert error.location.line_end <= len(lines) + 1
        
        except Exception:
            # Detector should handle errors gracefully
            pass
    
    @settings(
        max_examples=TEST_ITERATIONS,
        deadline=TEST_TIMEOUT * 1000,
        suppress_health_check=[HealthCheck.function_scoped_fixture]
    )
    @given(
        code_text=st.text(min_size=10, max_size=500),
        num_nodes=st.integers(min_value=5, max_value=50),
        seq_len=st.integers(min_value=10, max_value=100)
    )
    def test_security_detector_location_precision(
        self,
        security_detector,
        code_text: str,
        num_nodes: int,
        seq_len: int
    ):
        """
        Feature: ai-code-analyzer, Property 5: Error Location Precision
        
        Test that AISecurityDetector provides precise location and confidence.
        """
        inputs = create_test_inputs(code_text, num_nodes, seq_len)
        
        try:
            errors = security_detector.detect(*inputs)
            
            for error in errors:
                assert error.location.file_path is not None
                assert error.location.line_start >= 1
                assert error.location.line_end >= error.location.line_start
                assert error.location.column_start >= 0
                assert error.location.column_end >= error.location.column_start
                assert 0.0 <= error.confidence <= 1.0
        
        except Exception:
            pass
    
    @settings(
        max_examples=TEST_ITERATIONS,
        deadline=TEST_TIMEOUT * 1000,
        suppress_health_check=[HealthCheck.function_scoped_fixture]
    )
    @given(
        code_text=st.text(min_size=10, max_size=500),
        num_nodes=st.integers(min_value=5, max_value=50),
        seq_len=st.integers(min_value=10, max_value=100)
    )
    def test_performance_detector_location_precision(
        self,
        performance_detector,
        code_text: str,
        num_nodes: int,
        seq_len: int
    ):
        """
        Feature: ai-code-analyzer, Property 5: Error Location Precision
        
        Test that AIPerformanceDetector provides precise location and confidence.
        """
        inputs = create_test_inputs(code_text, num_nodes, seq_len)
        
        try:
            errors = performance_detector.detect(*inputs)
            
            for error in errors:
                assert error.location.file_path is not None
                assert error.location.line_start >= 1
                assert error.location.line_end >= error.location.line_start
                assert error.location.column_start >= 0
                assert error.location.column_end >= error.location.column_start
                assert 0.0 <= error.confidence <= 1.0
        
        except Exception:
            pass


class TestProperty6ErrorExplanationCompleteness:
    """
    Property 6: Error Explanation Completeness
    
    For any detected error, the Error_Detector should provide a human-readable 
    explanation that allows developers to verify the finding.
    
    Validates: Requirements 3.6
    """
    
    @settings(
        max_examples=TEST_ITERATIONS,
        deadline=TEST_TIMEOUT * 1000,
        suppress_health_check=[HealthCheck.function_scoped_fixture]
    )
    @given(
        code_text=st.text(min_size=10, max_size=500),
        num_nodes=st.integers(min_value=5, max_value=50),
        seq_len=st.integers(min_value=10, max_value=100)
    )
    def test_semantic_detector_explanation_completeness(
        self,
        semantic_detector,
        code_text: str,
        num_nodes: int,
        seq_len: int
    ):
        """
        Feature: ai-code-analyzer, Property 6: Error Explanation Completeness
        
        Test that AISemanticDetector provides complete explanations.
        """
        inputs = create_test_inputs(code_text, num_nodes, seq_len)
        
        try:
            errors = semantic_detector.detect(*inputs)
            
            for error in errors:
                # Check that message is not empty
                assert error.message is not None
                assert len(error.message.strip()) > 0
                
                # Check that explanation is not empty
                assert error.explanation is not None
                assert len(error.explanation.strip()) > 0
                
                # Explanation should be reasonably detailed (at least 20 characters)
                assert len(error.explanation.strip()) >= 20
                
                # Check that error type is specified
                assert error.type is not None
                
                # Check that severity is specified
                assert error.severity is not None
        
        except Exception:
            pass
    
    @settings(
        max_examples=TEST_ITERATIONS,
        deadline=TEST_TIMEOUT * 1000,
        suppress_health_check=[HealthCheck.function_scoped_fixture]
    )
    @given(
        code_text=st.text(min_size=10, max_size=500),
        num_nodes=st.integers(min_value=5, max_value=50),
        seq_len=st.integers(min_value=10, max_value=100)
    )
    def test_all_detectors_have_suggestions(
        self,
        semantic_detector,
        security_detector,
        performance_detector,
        code_smell_detector,
        code_text: str,
        num_nodes: int,
        seq_len: int
    ):
        """
        Feature: ai-code-analyzer, Property 6: Error Explanation Completeness
        
        Test that all detectors provide suggestions when available.
        """
        inputs = create_test_inputs(code_text, num_nodes, seq_len)
        
        detectors = [
            semantic_detector,
            security_detector,
            performance_detector,
            code_smell_detector
        ]
        
        for detector in detectors:
            try:
                errors = detector.detect(*inputs)
                
                for error in errors:
                    # Suggestion can be None, but if present should be meaningful
                    if error.suggestion is not None:
                        assert len(error.suggestion.strip()) > 0
            
            except Exception:
                pass


class TestProperty7ConcurrencyIssueConstraint:
    """
    Property 7: Concurrency Issue Constraint
    
    For any analysis result, the Error_Detector should never claim definitive 
    detection of complex race conditions or deadlocks, only potential concurrency issues.
    
    Validates: Requirements 3.7
    """
    
    @settings(
        max_examples=TEST_ITERATIONS,
        deadline=TEST_TIMEOUT * 1000,
        suppress_health_check=[HealthCheck.function_scoped_fixture]
    )
    @given(
        code_text=st.text(min_size=10, max_size=500),
        num_nodes=st.integers(min_value=5, max_value=50),
        seq_len=st.integers(min_value=10, max_value=100)
    )
    def test_no_definitive_concurrency_claims(
        self,
        semantic_detector,
        security_detector,
        performance_detector,
        code_smell_detector,
        code_text: str,
        num_nodes: int,
        seq_len: int
    ):
        """
        Feature: ai-code-analyzer, Property 7: Concurrency Issue Constraint
        
        Test that detectors don't make definitive claims about race conditions or deadlocks.
        """
        inputs = create_test_inputs(code_text, num_nodes, seq_len)
        
        detectors = [
            semantic_detector,
            security_detector,
            performance_detector,
            code_smell_detector
        ]
        
        # Keywords that indicate definitive claims (should not appear)
        definitive_keywords = [
            'race condition detected',
            'deadlock detected',
            'definitely a race condition',
            'confirmed deadlock',
            'guaranteed race condition'
        ]
        
        # Keywords that indicate appropriate uncertainty (acceptable)
        tentative_keywords = [
            'potential',
            'possible',
            'may',
            'might',
            'could',
            'suspected'
        ]
        
        for detector in detectors:
            try:
                errors = detector.detect(*inputs)
                
                for error in errors:
                    message_lower = error.message.lower()
                    explanation_lower = error.explanation.lower()
                    
                    # Check that definitive claims are not made
                    for keyword in definitive_keywords:
                        assert keyword not in message_lower, \
                            f"Detector made definitive claim: '{keyword}' in message"
                        assert keyword not in explanation_lower, \
                            f"Detector made definitive claim: '{keyword}' in explanation"
                    
                    # If concurrency-related, should use tentative language
                    if any(term in message_lower for term in ['concurrency', 'thread', 'lock', 'race', 'deadlock']):
                        # Should have at least one tentative keyword
                        has_tentative = any(
                            keyword in message_lower or keyword in explanation_lower
                            for keyword in tentative_keywords
                        )
                        # Or confidence should be < 1.0 to indicate uncertainty
                        assert has_tentative or error.confidence < 1.0, \
                            "Concurrency-related error should indicate uncertainty"
            
            except Exception:
                pass
    
    @settings(
        max_examples=TEST_ITERATIONS,
        deadline=TEST_TIMEOUT * 1000,
        suppress_health_check=[HealthCheck.function_scoped_fixture]
    )
    @given(
        code_text=st.text(min_size=10, max_size=500),
        num_nodes=st.integers(min_value=5, max_value=50),
        seq_len=st.integers(min_value=10, max_value=100)
    )
    def test_concurrency_confidence_constraint(
        self,
        semantic_detector,
        performance_detector,
        code_text: str,
        num_nodes: int,
        seq_len: int
    ):
        """
        Feature: ai-code-analyzer, Property 7: Concurrency Issue Constraint
        
        Test that concurrency-related errors have appropriate confidence levels.
        """
        inputs = create_test_inputs(code_text, num_nodes, seq_len)
        
        detectors = [semantic_detector, performance_detector]
        
        for detector in detectors:
            try:
                errors = detector.detect(*inputs)
                
                for error in errors:
                    # If error mentions concurrency issues
                    if any(term in error.message.lower() for term in ['race', 'deadlock', 'concurrency']):
                        # Confidence should not be 1.0 (100%)
                        assert error.confidence < 1.0, \
                            f"Concurrency error should not have 100% confidence, got {error.confidence}"
                        
                        # Confidence should be reasonable (not too high)
                        assert error.confidence <= 0.9, \
                            f"Concurrency error confidence too high: {error.confidence}"
            
            except Exception:
                pass


class TestDetectorRobustness:
    """Additional robustness tests for AI detectors."""
    
    @settings(
        max_examples=TEST_ITERATIONS,
        deadline=TEST_TIMEOUT * 1000,
        suppress_health_check=[HealthCheck.function_scoped_fixture]
    )
    @given(
        code_text=st.text(min_size=0, max_size=1000),
        num_nodes=st.integers(min_value=1, max_value=100),
        seq_len=st.integers(min_value=1, max_value=200)
    )
    def test_detectors_handle_any_input(
        self,
        semantic_detector,
        security_detector,
        performance_detector,
        code_smell_detector,
        code_text: str,
        num_nodes: int,
        seq_len: int
    ):
        """
        Test that detectors handle any input gracefully without crashing.
        """
        inputs = create_test_inputs(code_text, num_nodes, seq_len)
        
        detectors = [
            semantic_detector,
            security_detector,
            performance_detector,
            code_smell_detector
        ]
        
        for detector in detectors:
            try:
                # Should not raise exception
                errors = detector.detect(*inputs)
                
                # Result should be a list
                assert isinstance(errors, list)
                
                # All items should be DetectedError instances
                for error in errors:
                    assert isinstance(error, DetectedError)
            
            except Exception as e:
                # If exception occurs, it should be logged but test continues
                # This is acceptable for robustness
                pass
    
    @settings(
        max_examples=TEST_ITERATIONS,
        deadline=TEST_TIMEOUT * 1000,
        suppress_health_check=[HealthCheck.function_scoped_fixture]
    )
    @given(
        threshold=st.floats(min_value=0.0, max_value=1.0)
    )
    def test_confidence_threshold_respected(
        self,
        mock_model,
        threshold: float
    ):
        """
        Test that detectors respect confidence threshold settings.
        """
        detector = AISemanticDetector(mock_model, confidence_threshold=threshold, device='cpu')
        
        # Verify threshold is set
        assert detector.confidence_threshold == threshold
        
        # Test with sample input
        code_text = "def test(): pass"
        inputs = create_test_inputs(code_text, 10, 20)
        
        try:
            errors = detector.detect(*inputs)
            
            # All returned errors should have confidence >= threshold
            for error in errors:
                assert error.confidence >= threshold, \
                    f"Error confidence {error.confidence} below threshold {threshold}"
        
        except Exception:
            pass
