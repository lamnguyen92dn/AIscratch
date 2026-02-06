"""
Integration tests for HybridErrorDetector.

Tests end-to-end detection workflow and error deduplication.
"""

import pytest
import torch
from unittest.mock import Mock, MagicMock

from src.detectors.hybrid_detector import HybridErrorDetector
from src.ai.network import CodeAnalyzerNetwork, ModelConfig
from src.models.error import (
    DetectedError,
    ErrorType,
    Severity,
    DetectionMethod,
    CodeLocation
)


@pytest.fixture
def mock_model():
    """Create a mock CodeAnalyzerNetwork model."""
    model = Mock(spec=CodeAnalyzerNetwork)
    model.eval = Mock()
    model.to = Mock(return_value=model)
    
    # Mock forward pass to return predictable outputs
    def mock_forward(*args, **kwargs):
        batch_size = kwargs.get('code_sequence').size(0) if 'code_sequence' in kwargs else 1
        num_error_types = 10
        num_severities = 4
        
        # Return mock logits and confidence scores
        error_logits = torch.randn(batch_size, num_error_types)
        severity_logits = torch.randn(batch_size, num_severities)
        confidence_scores = torch.rand(batch_size) * 0.5 + 0.5  # 0.5 to 1.0
        
        return error_logits, severity_logits, confidence_scores
    
    model.forward = mock_forward
    model.__call__ = mock_forward
    
    # Mock get_num_parameters
    model.get_num_parameters = Mock(return_value=1000000)
    
    return model


@pytest.fixture
def hybrid_detector(mock_model):
    """Create HybridErrorDetector instance."""
    return HybridErrorDetector(
        model=mock_model,
        confidence_threshold=0.5,
        enable_rule_based=True,
        enable_ai_based=True,
        device='cpu'
    )


class TestHybridDetectorInitialization:
    """Test HybridErrorDetector initialization."""
    
    def test_initialization_with_defaults(self, mock_model):
        """Test detector initializes with default settings."""
        detector = HybridErrorDetector(model=mock_model)
        
        assert detector.confidence_threshold == 0.5
        assert detector.enable_rule_based is True
        assert detector.enable_ai_based is True
        assert detector.device in ['cpu', 'cuda']
    
    def test_initialization_rule_based_only(self, mock_model):
        """Test detector with only rule-based detection."""
        detector = HybridErrorDetector(
            model=mock_model,
            enable_rule_based=True,
            enable_ai_based=False
        )
        
        assert detector.enable_rule_based is True
        assert detector.enable_ai_based is False
        assert hasattr(detector, 'compiler_detector')
        assert hasattr(detector, 'type_checker')
    
    def test_initialization_ai_based_only(self, mock_model):
        """Test detector with only AI-based detection."""
        detector = HybridErrorDetector(
            model=mock_model,
            enable_rule_based=False,
            enable_ai_based=True
        )
        
        assert detector.enable_rule_based is False
        assert detector.enable_ai_based is True
        assert hasattr(detector, 'semantic_detector')
        assert hasattr(detector, 'security_detector')


class TestEndToEndDetection:
    """Test end-to-end error detection workflow."""
    
    def test_detect_python_syntax_error(self, hybrid_detector):
        """Test detection of Python syntax error (rule-based)."""
        # Code with syntax error
        code = """
def hello():
    print("Hello"
    # Missing closing parenthesis
"""
        
        errors = hybrid_detector.detect(
            code=code,
            language='python',
            file_path='test.py'
        )
        
        # Should detect syntax error via rule-based detector
        assert len(errors) > 0
        assert any(e.type == ErrorType.SYNTAX_ERROR for e in errors)
        assert any(e.confidence == 1.0 for e in errors)  # Rule-based = 100% confidence
        assert any(e.detection_method == DetectionMethod.RULE_BASED for e in errors)
    
    def test_detect_with_ai_features(self, hybrid_detector):
        """Test detection with AI features provided."""
        # Valid Python code
        code = """
def calculate_sum(a, b):
    return a + b
"""
        
        # Create mock AI features
        ast_node_features = torch.randn(10, 256)  # 10 nodes, 256 features
        ast_adjacency_matrix = torch.eye(10)  # Identity matrix
        code_sequence = torch.randn(1, 50, 256)  # 1 batch, 50 tokens, 256 features
        
        errors = hybrid_detector.detect(
            code=code,
            language='python',
            file_path='test.py',
            ast_node_features=ast_node_features,
            ast_adjacency_matrix=ast_adjacency_matrix,
            code_sequence=code_sequence
        )
        
        # Should run both rule-based and AI-based detection
        # May or may not find errors depending on mock model output
        assert isinstance(errors, list)
    
    def test_detect_without_ai_features(self, hybrid_detector):
        """Test detection without AI features (rule-based only)."""
        code = """
def valid_function():
    return 42
"""
        
        errors = hybrid_detector.detect(
            code=code,
            language='python',
            file_path='test.py'
        )
        
        # Should only run rule-based detection
        # Valid code should have no errors
        assert isinstance(errors, list)
    
    def test_detect_unsupported_language(self, hybrid_detector):
        """Test detection with unsupported language."""
        code = "some code"
        
        errors = hybrid_detector.detect(
            code=code,
            language='unsupported_lang',
            file_path='test.txt'
        )
        
        # Should return empty list for unsupported language
        assert errors == []


class TestErrorDeduplication:
    """Test error deduplication and confidence aggregation."""
    
    def test_deduplicate_identical_errors(self, hybrid_detector):
        """Test deduplication of identical errors."""
        # Create duplicate errors at same location
        location = CodeLocation(
            file_path='test.py',
            line_start=10,
            line_end=10,
            column_start=5,
            column_end=15
        )
        
        errors = [
            DetectedError(
                id='err1',
                type=ErrorType.SYNTAX_ERROR,
                severity=Severity.CRITICAL,
                confidence=1.0,
                location=location,
                message='Syntax error',
                explanation='Test error',
                detection_method=DetectionMethod.RULE_BASED
            ),
            DetectedError(
                id='err2',
                type=ErrorType.SYNTAX_ERROR,
                severity=Severity.CRITICAL,
                confidence=0.9,
                location=location,
                message='Syntax error',
                explanation='Test error',
                detection_method=DetectionMethod.AI_BASED
            )
        ]
        
        deduplicated = hybrid_detector._deduplicate_errors(errors)
        
        # Should keep only one error
        assert len(deduplicated) == 1
        
        # Should prioritize rule-based detection
        assert deduplicated[0].confidence == 1.0
        assert deduplicated[0].detection_method == DetectionMethod.HYBRID
    
    def test_deduplicate_different_locations(self, hybrid_detector):
        """Test that errors at different locations are not deduplicated."""
        errors = [
            DetectedError(
                id='err1',
                type=ErrorType.SYNTAX_ERROR,
                severity=Severity.CRITICAL,
                confidence=1.0,
                location=CodeLocation(
                    file_path='test.py',
                    line_start=10,
                    line_end=10,
                    column_start=5,
                    column_end=15
                ),
                message='Syntax error',
                explanation='Test error',
                detection_method=DetectionMethod.RULE_BASED
            ),
            DetectedError(
                id='err2',
                type=ErrorType.SYNTAX_ERROR,
                severity=Severity.CRITICAL,
                confidence=1.0,
                location=CodeLocation(
                    file_path='test.py',
                    line_start=20,
                    line_end=20,
                    column_start=5,
                    column_end=15
                ),
                message='Syntax error',
                explanation='Test error',
                detection_method=DetectionMethod.RULE_BASED
            )
        ]
        
        deduplicated = hybrid_detector._deduplicate_errors(errors)
        
        # Should keep both errors (different locations)
        assert len(deduplicated) == 2
    
    def test_deduplicate_different_types_same_location(self, hybrid_detector):
        """Test that different error types at same location are not deduplicated."""
        location = CodeLocation(
            file_path='test.py',
            line_start=10,
            line_end=10,
            column_start=5,
            column_end=15
        )
        
        errors = [
            DetectedError(
                id='err1',
                type=ErrorType.SYNTAX_ERROR,
                severity=Severity.CRITICAL,
                confidence=1.0,
                location=location,
                message='Syntax error',
                explanation='Test error',
                detection_method=DetectionMethod.RULE_BASED
            ),
            DetectedError(
                id='err2',
                type=ErrorType.TYPE_ERROR,
                severity=Severity.HIGH,
                confidence=1.0,
                location=location,
                message='Type error',
                explanation='Test error',
                detection_method=DetectionMethod.RULE_BASED
            )
        ]
        
        deduplicated = hybrid_detector._deduplicate_errors(errors)
        
        # Should keep both errors (different types)
        assert len(deduplicated) == 2
    
    def test_aggregate_multiple_ai_detections(self, hybrid_detector):
        """Test aggregation of multiple AI detections of same error."""
        location = CodeLocation(
            file_path='test.py',
            line_start=10,
            line_end=10,
            column_start=5,
            column_end=15
        )
        
        errors = [
            DetectedError(
                id='err1',
                type=ErrorType.SEMANTIC_ERROR,
                severity=Severity.HIGH,
                confidence=0.8,
                location=location,
                message='Semantic error',
                explanation='Test error',
                detection_method=DetectionMethod.AI_BASED
            ),
            DetectedError(
                id='err2',
                type=ErrorType.SEMANTIC_ERROR,
                severity=Severity.HIGH,
                confidence=0.7,
                location=location,
                message='Semantic error',
                explanation='Test error',
                detection_method=DetectionMethod.AI_BASED
            )
        ]
        
        deduplicated = hybrid_detector._deduplicate_errors(errors)
        
        # Should keep one error with aggregated confidence
        assert len(deduplicated) == 1
        
        # Confidence should be boosted for agreement
        assert deduplicated[0].confidence > 0.8
        assert 'Multiple AI detectors' in deduplicated[0].explanation


class TestConfidenceThreshold:
    """Test confidence threshold functionality."""
    
    def test_set_confidence_threshold(self, hybrid_detector):
        """Test updating confidence threshold."""
        new_threshold = 0.7
        hybrid_detector.set_confidence_threshold(new_threshold)
        
        assert hybrid_detector.confidence_threshold == new_threshold
    
    def test_set_invalid_confidence_threshold(self, hybrid_detector):
        """Test setting invalid confidence threshold raises error."""
        with pytest.raises(ValueError):
            hybrid_detector.set_confidence_threshold(1.5)
        
        with pytest.raises(ValueError):
            hybrid_detector.set_confidence_threshold(-0.1)


class TestStatistics:
    """Test detector statistics."""
    
    def test_get_statistics(self, hybrid_detector):
        """Test getting detector statistics."""
        stats = hybrid_detector.get_statistics()
        
        assert 'confidence_threshold' in stats
        assert 'rule_based_enabled' in stats
        assert 'ai_based_enabled' in stats
        assert 'device' in stats
        
        assert stats['confidence_threshold'] == 0.5
        assert stats['rule_based_enabled'] is True
        assert stats['ai_based_enabled'] is True


class TestRealWorldScenarios:
    """Test real-world detection scenarios."""
    
    def test_python_code_with_multiple_errors(self, hybrid_detector):
        """Test Python code with multiple error types."""
        code = """
def calculate(x, y):
    # Missing closing parenthesis (syntax error)
    result = x + y
    print(result
    return result

# Undefined variable (would be caught by scope analyzer)
z = undefined_var + 1
"""
        
        errors = hybrid_detector.detect(
            code=code,
            language='python',
            file_path='test.py'
        )
        
        # Should detect at least the syntax error
        assert len(errors) > 0
        assert any(e.type == ErrorType.SYNTAX_ERROR for e in errors)
    
    def test_valid_python_code(self, hybrid_detector):
        """Test valid Python code produces no rule-based errors."""
        code = """
def greet(name: str) -> str:
    return f"Hello, {name}!"

result = greet("World")
print(result)
"""
        
        errors = hybrid_detector.detect(
            code=code,
            language='python',
            file_path='test.py'
        )
        
        # Valid code should have no rule-based errors
        # May have AI-based detections depending on model
        rule_based_errors = [
            e for e in errors
            if e.detection_method == DetectionMethod.RULE_BASED
        ]
        assert len(rule_based_errors) == 0
    
    def test_empty_code(self, hybrid_detector):
        """Test detection on empty code."""
        errors = hybrid_detector.detect(
            code='',
            language='python',
            file_path='test.py'
        )
        
        # Empty code should produce no errors
        assert errors == []


class TestDetectorModes:
    """Test different detector mode combinations."""
    
    def test_rule_based_only_mode(self, mock_model):
        """Test detector in rule-based only mode."""
        detector = HybridErrorDetector(
            model=mock_model,
            enable_rule_based=True,
            enable_ai_based=False
        )
        
        code = """
def test():
    print("test"
"""
        
        errors = detector.detect(
            code=code,
            language='python',
            file_path='test.py'
        )
        
        # Should detect syntax error via rule-based
        assert len(errors) > 0
        assert all(
            e.detection_method == DetectionMethod.RULE_BASED
            for e in errors
        )
    
    def test_ai_based_only_mode(self, mock_model):
        """Test detector in AI-based only mode."""
        detector = HybridErrorDetector(
            model=mock_model,
            enable_rule_based=False,
            enable_ai_based=True
        )
        
        code = "def test(): pass"
        
        # Create mock AI features
        ast_node_features = torch.randn(5, 256)
        ast_adjacency_matrix = torch.eye(5)
        code_sequence = torch.randn(1, 20, 256)
        
        errors = detector.detect(
            code=code,
            language='python',
            file_path='test.py',
            ast_node_features=ast_node_features,
            ast_adjacency_matrix=ast_adjacency_matrix,
            code_sequence=code_sequence
        )
        
        # Should only run AI-based detection
        assert isinstance(errors, list)
        # All errors should be AI-based
        if errors:
            assert all(
                e.detection_method == DetectionMethod.AI_BASED
                for e in errors
            )


class TestErrorSorting:
    """Test error sorting by severity and confidence."""
    
    def test_errors_sorted_by_severity(self, hybrid_detector):
        """Test that errors are sorted by severity."""
        location = CodeLocation(
            file_path='test.py',
            line_start=10,
            line_end=10,
            column_start=0,
            column_end=10
        )
        
        errors = [
            DetectedError(
                id='err1',
                type=ErrorType.CODE_SMELL,
                severity=Severity.LOW,
                confidence=0.9,
                location=location,
                message='Low severity',
                explanation='Test',
                detection_method=DetectionMethod.AI_BASED
            ),
            DetectedError(
                id='err2',
                type=ErrorType.SYNTAX_ERROR,
                severity=Severity.CRITICAL,
                confidence=1.0,
                location=CodeLocation(
                    file_path='test.py',
                    line_start=20,
                    line_end=20,
                    column_start=0,
                    column_end=10
                ),
                message='Critical severity',
                explanation='Test',
                detection_method=DetectionMethod.RULE_BASED
            ),
            DetectedError(
                id='err3',
                type=ErrorType.PERFORMANCE_ISSUE,
                severity=Severity.MEDIUM,
                confidence=0.8,
                location=CodeLocation(
                    file_path='test.py',
                    line_start=30,
                    line_end=30,
                    column_start=0,
                    column_end=10
                ),
                message='Medium severity',
                explanation='Test',
                detection_method=DetectionMethod.AI_BASED
            )
        ]
        
        deduplicated = hybrid_detector._deduplicate_errors(errors)
        
        # Should be sorted: CRITICAL, MEDIUM, LOW
        assert deduplicated[0].severity == Severity.CRITICAL
        assert deduplicated[1].severity == Severity.MEDIUM
        assert deduplicated[2].severity == Severity.LOW
