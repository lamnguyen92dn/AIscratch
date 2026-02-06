"""
Demo script for HybridErrorDetector.

This script demonstrates the hybrid error detection approach combining
rule-based and AI-based detectors.
"""

import torch
from unittest.mock import Mock

from src.detectors.hybrid_detector import HybridErrorDetector
from src.ai.network import CodeAnalyzerNetwork


def create_mock_model():
    """Create a mock model for demonstration."""
    model = Mock(spec=CodeAnalyzerNetwork)
    model.eval = Mock()
    model.to = Mock(return_value=model)
    
    def mock_forward(*args, **kwargs):
        batch_size = kwargs.get('code_sequence').size(0) if 'code_sequence' in kwargs else 1
        num_error_types = 10
        num_severities = 4
        
        error_logits = torch.randn(batch_size, num_error_types)
        severity_logits = torch.randn(batch_size, num_severities)
        confidence_scores = torch.rand(batch_size) * 0.5 + 0.5
        
        return error_logits, severity_logits, confidence_scores
    
    model.forward = mock_forward
    model.__call__ = mock_forward
    model.get_num_parameters = Mock(return_value=1000000)
    
    return model


def demo_rule_based_detection():
    """Demonstrate rule-based detection (syntax errors)."""
    print("\n" + "="*70)
    print("DEMO 1: Rule-Based Detection (Syntax Errors)")
    print("="*70)
    
    # Create detector
    model = create_mock_model()
    detector = HybridErrorDetector(
        model=model,
        confidence_threshold=0.5,
        enable_rule_based=True,
        enable_ai_based=False  # Disable AI for this demo
    )
    
    # Python code with syntax error
    code_with_error = """
def calculate_sum(a, b):
    result = a + b
    print(result
    # Missing closing parenthesis
    return result
"""
    
    print("\nCode to analyze:")
    print(code_with_error)
    
    # Detect errors
    errors = detector.detect(
        code=code_with_error,
        language='python',
        file_path='example.py'
    )
    
    print(f"\nDetected {len(errors)} error(s):")
    for error in errors:
        print(f"\n  Type: {error.type.value}")
        print(f"  Severity: {error.severity.value}")
        print(f"  Confidence: {error.confidence:.2%}")
        print(f"  Location: Line {error.location.line_start}")
        print(f"  Message: {error.message}")
        print(f"  Detection Method: {error.detection_method.value}")


def demo_hybrid_detection():
    """Demonstrate hybrid detection (rule-based + AI-based)."""
    print("\n" + "="*70)
    print("DEMO 2: Hybrid Detection (Rule-Based + AI-Based)")
    print("="*70)
    
    # Create detector
    model = create_mock_model()
    detector = HybridErrorDetector(
        model=model,
        confidence_threshold=0.5,
        enable_rule_based=True,
        enable_ai_based=True
    )
    
    # Valid Python code (for AI analysis)
    valid_code = """
def calculate_average(numbers):
    total = 0
    for num in numbers:
        total += num
    return total / len(numbers)
"""
    
    print("\nCode to analyze:")
    print(valid_code)
    
    # Create mock AI features
    ast_node_features = torch.randn(10, 256)
    ast_adjacency_matrix = torch.eye(10)
    code_sequence = torch.randn(1, 50, 256)
    
    # Detect errors
    errors = detector.detect(
        code=valid_code,
        language='python',
        file_path='example.py',
        ast_node_features=ast_node_features,
        ast_adjacency_matrix=ast_adjacency_matrix,
        code_sequence=code_sequence
    )
    
    print(f"\nDetected {len(errors)} error(s):")
    if errors:
        for error in errors:
            print(f"\n  Type: {error.type.value}")
            print(f"  Severity: {error.severity.value}")
            print(f"  Confidence: {error.confidence:.2%}")
            print(f"  Location: Line {error.location.line_start}")
            print(f"  Message: {error.message}")
            print(f"  Detection Method: {error.detection_method.value}")
    else:
        print("  No errors detected (valid code)")


def demo_deduplication():
    """Demonstrate error deduplication."""
    print("\n" + "="*70)
    print("DEMO 3: Error Deduplication")
    print("="*70)
    
    from src.models.error import DetectedError, ErrorType, Severity, DetectionMethod, CodeLocation
    
    # Create detector
    model = create_mock_model()
    detector = HybridErrorDetector(model=model)
    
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
            message='Syntax error (rule-based)',
            explanation='Detected by compiler',
            detection_method=DetectionMethod.RULE_BASED
        ),
        DetectedError(
            id='err2',
            type=ErrorType.SYNTAX_ERROR,
            severity=Severity.CRITICAL,
            confidence=0.9,
            location=location,
            message='Syntax error (AI-based)',
            explanation='Detected by AI model',
            detection_method=DetectionMethod.AI_BASED
        )
    ]
    
    print(f"\nBefore deduplication: {len(errors)} errors")
    for i, error in enumerate(errors, 1):
        print(f"  {i}. {error.detection_method.value} - confidence: {error.confidence:.2%}")
    
    # Deduplicate
    deduplicated = detector._deduplicate_errors(errors)
    
    print(f"\nAfter deduplication: {len(deduplicated)} error(s)")
    for error in deduplicated:
        print(f"  Detection Method: {error.detection_method.value}")
        print(f"  Confidence: {error.confidence:.2%}")
        print(f"  Message: {error.message}")
        if 'AI-based analysis' in error.explanation:
            print("  ✓ Enhanced with AI insights")


def demo_statistics():
    """Demonstrate detector statistics."""
    print("\n" + "="*70)
    print("DEMO 4: Detector Statistics")
    print("="*70)
    
    # Create detector
    model = create_mock_model()
    detector = HybridErrorDetector(
        model=model,
        confidence_threshold=0.7,
        enable_rule_based=True,
        enable_ai_based=True
    )
    
    # Get statistics
    stats = detector.get_statistics()
    
    print("\nDetector Configuration:")
    print(f"  Confidence Threshold: {stats['confidence_threshold']}")
    print(f"  Rule-Based Enabled: {stats['rule_based_enabled']}")
    print(f"  AI-Based Enabled: {stats['ai_based_enabled']}")
    print(f"  Device: {stats['device']}")
    
    if 'rule_based_languages' in stats:
        print("\n  Supported Languages (Rule-Based):")
        print(f"    Compiler: {', '.join(stats['rule_based_languages']['compiler'][:5])}...")
        print(f"    Type Checker: {', '.join(stats['rule_based_languages']['type_checker'][:5])}...")


def main():
    """Run all demos."""
    print("\n" + "="*70)
    print("HybridErrorDetector Demonstration")
    print("="*70)
    print("\nThis demo shows the hybrid error detection approach that combines")
    print("rule-based (100% accuracy) and AI-based (>90% accuracy) detection.")
    
    try:
        demo_rule_based_detection()
        demo_hybrid_detection()
        demo_deduplication()
        demo_statistics()
        
        print("\n" + "="*70)
        print("Demo completed successfully!")
        print("="*70 + "\n")
        
    except Exception as e:
        print(f"\nError during demo: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
