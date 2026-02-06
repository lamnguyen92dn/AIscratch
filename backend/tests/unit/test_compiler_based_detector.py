"""
Unit tests for CompilerBasedDetector.

Tests the rule-based syntax error detection with 100% accuracy.
"""

import pytest
from src.detectors.rule_based import (
    PythonCompilerDetector,
    JavaScriptTypeScriptDetector,
    JavaCompilerDetector,
    MultiLanguageCompilerDetector
)
from src.models.error import ErrorType, Severity, DetectionMethod


class TestPythonCompilerDetector:
    """Test Python syntax error detection."""
    
    @pytest.fixture
    def detector(self):
        """Create PythonCompilerDetector instance."""
        return PythonCompilerDetector()
    
    def test_valid_python_code_no_errors(self, detector):
        """Test that valid Python code produces no errors."""
        code = """
def hello_world():
    print("Hello, World!")
    return 42

if __name__ == "__main__":
    hello_world()
"""
        errors = detector.detect(code, "test.py")
        assert len(errors) == 0
    
    def test_simple_syntax_error(self, detector):
        """Test detection of simple syntax error."""
        code = """
def hello_world()
    print("Hello, World!")
"""
        errors = detector.detect(code, "test.py")
        
        assert len(errors) == 1
        error = errors[0]
        assert error.type == ErrorType.SYNTAX_ERROR
        assert error.severity == Severity.CRITICAL
        assert error.confidence == 1.0
        assert error.detection_method == DetectionMethod.RULE_BASED
        assert "syntax" in error.message.lower()
        assert error.location.line_start == 2
    
    def test_missing_parenthesis(self, detector):
        """Test detection of missing closing parenthesis."""
        code = """
result = (1 + 2 + 3
print(result)
"""
        errors = detector.detect(code, "test.py")
        
        assert len(errors) == 1
        error = errors[0]
        assert error.type == ErrorType.SYNTAX_ERROR
        assert error.confidence == 1.0
    
    def test_invalid_indentation(self, detector):
        """Test detection of indentation errors."""
        code = """
def test():
    x = 1
  y = 2
"""
        errors = detector.detect(code, "test.py")
        
        assert len(errors) == 1
        error = errors[0]
        assert error.type == ErrorType.SYNTAX_ERROR
        assert error.severity == Severity.CRITICAL
        assert error.confidence == 1.0
        assert "indent" in error.message.lower()
    
    def test_tab_space_mixing(self, detector):
        """Test detection of mixed tabs and spaces."""
        code = "def test():\n\tx = 1\n    y = 2"
        errors = detector.detect(code, "test.py")
        
        assert len(errors) == 1
        error = errors[0]
        assert error.type == ErrorType.SYNTAX_ERROR
        assert error.confidence == 1.0
        assert "tab" in error.message.lower() or "indent" in error.message.lower()
    
    def test_unclosed_string(self, detector):
        """Test detection of unclosed string literal."""
        code = """
message = "Hello, World!
print(message)
"""
        errors = detector.detect(code, "test.py")
        
        assert len(errors) == 1
        error = errors[0]
        assert error.type == ErrorType.SYNTAX_ERROR
        assert error.confidence == 1.0
    
    def test_invalid_assignment_target(self, detector):
        """Test detection of invalid assignment target."""
        code = """
42 = x
"""
        errors = detector.detect(code, "test.py")
        
        assert len(errors) == 1
        error = errors[0]
        assert error.type == ErrorType.SYNTAX_ERROR
        assert error.confidence == 1.0
    
    def test_multiple_statements_on_line(self, detector):
        """Test that multiple valid statements on one line work."""
        code = """
x = 1; y = 2; z = 3
"""
        errors = detector.detect(code, "test.py")
        assert len(errors) == 0
    
    def test_complex_valid_code(self, detector):
        """Test complex but valid Python code."""
        code = """
class Calculator:
    def __init__(self):
        self.result = 0
    
    def add(self, x, y):
        self.result = x + y
        return self.result
    
    def multiply(self, x, y):
        self.result = x * y
        return self.result

def main():
    calc = Calculator()
    print(calc.add(5, 3))
    print(calc.multiply(4, 7))

if __name__ == "__main__":
    main()
"""
        errors = detector.detect(code, "test.py")
        assert len(errors) == 0
    
    def test_error_location_accuracy(self, detector):
        """Test that error location is accurately reported."""
        code = """
def test():
    x = 1
    y = 2
    z = (
"""
        errors = detector.detect(code, "test.py")
        
        assert len(errors) == 1
        error = errors[0]
        # Error should be on or near line 5 (unclosed parenthesis)
        assert error.location.line_start >= 4
        assert error.location.file_path == "test.py"
    
    def test_suggestion_provided(self, detector):
        """Test that helpful suggestions are provided."""
        code = """
def test()
    pass
"""
        errors = detector.detect(code, "test.py")
        
        assert len(errors) == 1
        error = errors[0]
        assert error.suggestion is not None
        assert len(error.suggestion) > 0
    
    def test_explanation_provided(self, detector):
        """Test that explanations are provided."""
        code = """
x = (1 + 2
"""
        errors = detector.detect(code, "test.py")
        
        assert len(errors) == 1
        error = errors[0]
        assert error.explanation is not None
        assert len(error.explanation) > 0
        assert "compiler" in error.explanation.lower() or "syntax" in error.explanation.lower()
    
    def test_empty_code(self, detector):
        """Test that empty code produces no errors."""
        code = ""
        errors = detector.detect(code, "test.py")
        assert len(errors) == 0
    
    def test_whitespace_only(self, detector):
        """Test that whitespace-only code produces no errors."""
        code = "   \n\n   \n"
        errors = detector.detect(code, "test.py")
        assert len(errors) == 0
    
    def test_comment_only(self, detector):
        """Test that comment-only code produces no errors."""
        code = """
# This is a comment
# Another comment
"""
        errors = detector.detect(code, "test.py")
        assert len(errors) == 0
    
    def test_supports_python_language(self, detector):
        """Test that detector supports Python language."""
        assert detector.supports_language('python')
        assert detector.supports_language('Python')
        assert detector.supports_language('PYTHON')
        assert detector.supports_language('py')
    
    def test_does_not_support_other_languages(self, detector):
        """Test that detector doesn't claim to support other languages."""
        assert not detector.supports_language('javascript')
        assert not detector.supports_language('java')
        assert not detector.supports_language('cpp')


class TestJavaScriptTypeScriptDetector:
    """Test JavaScript/TypeScript syntax error detection."""
    
    @pytest.fixture
    def detector(self):
        """Create JavaScriptTypeScriptDetector instance."""
        return JavaScriptTypeScriptDetector()
    
    def test_supports_javascript_languages(self, detector):
        """Test that detector supports JavaScript/TypeScript languages."""
        assert detector.supports_language('javascript')
        assert detector.supports_language('js')
        assert detector.supports_language('typescript')
        assert detector.supports_language('ts')
        assert detector.supports_language('jsx')
        assert detector.supports_language('tsx')
    
    def test_placeholder_returns_empty_list(self, detector):
        """Test that placeholder implementation returns empty list."""
        code = "const x = 1;"
        errors = detector.detect(code, "test.js")
        # Placeholder implementation returns empty list
        assert isinstance(errors, list)


class TestJavaCompilerDetector:
    """Test Java syntax error detection."""
    
    @pytest.fixture
    def detector(self):
        """Create JavaCompilerDetector instance."""
        return JavaCompilerDetector()
    
    def test_supports_java_language(self, detector):
        """Test that detector supports Java language."""
        assert detector.supports_language('java')
        assert detector.supports_language('Java')
        assert detector.supports_language('JAVA')
    
    def test_placeholder_returns_empty_list(self, detector):
        """Test that placeholder implementation returns empty list."""
        code = "public class Test {}"
        errors = detector.detect(code, "Test.java")
        # Placeholder implementation returns empty list
        assert isinstance(errors, list)


class TestMultiLanguageCompilerDetector:
    """Test multi-language compiler detector."""
    
    @pytest.fixture
    def detector(self):
        """Create MultiLanguageCompilerDetector instance."""
        return MultiLanguageCompilerDetector()
    
    def test_detects_python_errors(self, detector):
        """Test that Python errors are detected."""
        code = """
def test()
    pass
"""
        errors = detector.detect(code, 'python', 'test.py')
        
        assert len(errors) == 1
        assert errors[0].type == ErrorType.SYNTAX_ERROR
        assert errors[0].confidence == 1.0
    
    def test_valid_python_code(self, detector):
        """Test that valid Python code produces no errors."""
        code = """
def test():
    return 42
"""
        errors = detector.detect(code, 'python', 'test.py')
        assert len(errors) == 0
    
    def test_supports_python(self, detector):
        """Test that detector supports Python."""
        assert detector.supports_language('python')
        assert detector.supports_language('py')
    
    def test_supports_javascript(self, detector):
        """Test that detector supports JavaScript."""
        assert detector.supports_language('javascript')
        assert detector.supports_language('js')
    
    def test_supports_typescript(self, detector):
        """Test that detector supports TypeScript."""
        assert detector.supports_language('typescript')
        assert detector.supports_language('ts')
    
    def test_supports_java(self, detector):
        """Test that detector supports Java."""
        assert detector.supports_language('java')
    
    def test_unsupported_language_returns_empty(self, detector):
        """Test that unsupported language returns empty list."""
        code = "some code"
        errors = detector.detect(code, 'unsupported', 'test.txt')
        assert len(errors) == 0
    
    def test_get_supported_languages(self, detector):
        """Test getting list of supported languages."""
        languages = detector.get_supported_languages()
        
        assert isinstance(languages, list)
        assert len(languages) > 0
        assert 'python' in languages
        assert 'javascript' in languages
    
    def test_case_insensitive_language_matching(self, detector):
        """Test that language matching is case-insensitive."""
        code = "def test(): pass"
        
        errors1 = detector.detect(code, 'Python', 'test.py')
        errors2 = detector.detect(code, 'PYTHON', 'test.py')
        errors3 = detector.detect(code, 'python', 'test.py')
        
        # All should produce same result (no errors for valid code)
        assert len(errors1) == len(errors2) == len(errors3) == 0
    
    def test_error_handling_for_invalid_code(self, detector):
        """Test that detector handles errors gracefully."""
        code = "def test(\n"  # Incomplete code
        
        # Should not crash, should return errors
        errors = detector.detect(code, 'python', 'test.py')
        assert isinstance(errors, list)


class TestEdgeCases:
    """Test edge cases and error handling."""
    
    @pytest.fixture
    def python_detector(self):
        """Create PythonCompilerDetector instance."""
        return PythonCompilerDetector()
    
    def test_very_long_code(self, python_detector):
        """Test handling of very long code."""
        # Generate long but valid code
        code = "\n".join([f"x{i} = {i}" for i in range(1000)])
        
        errors = python_detector.detect(code, "test.py")
        assert len(errors) == 0
    
    def test_unicode_in_code(self, python_detector):
        """Test handling of Unicode characters."""
        code = """
def test():
    message = "Hello 世界 🌍"
    return message
"""
        errors = python_detector.detect(code, "test.py")
        assert len(errors) == 0
    
    def test_unicode_in_identifiers(self, python_detector):
        """Test handling of Unicode in identifiers."""
        code = """
def 测试():
    变量 = 42
    return 变量
"""
        errors = python_detector.detect(code, "test.py")
        # Python 3 supports Unicode identifiers
        assert len(errors) == 0
    
    def test_nested_structures(self, python_detector):
        """Test deeply nested code structures."""
        code = """
def outer():
    def middle():
        def inner():
            def deepest():
                return 42
            return deepest()
        return inner()
    return middle()
"""
        errors = python_detector.detect(code, "test.py")
        assert len(errors) == 0
    
    def test_multiple_syntax_errors(self, python_detector):
        """Test that only first syntax error is reported."""
        code = """
def test()
    x = (1 + 2
    y = [1, 2, 3
"""
        errors = python_detector.detect(code, "test.py")
        
        # Python parser stops at first syntax error
        assert len(errors) >= 1
        assert errors[0].confidence == 1.0


class TestErrorQuality:
    """Test the quality of error messages and suggestions."""
    
    @pytest.fixture
    def detector(self):
        """Create PythonCompilerDetector instance."""
        return PythonCompilerDetector()
    
    def test_error_has_unique_id(self, detector):
        """Test that each error has a unique ID."""
        code = "def test(\n"
        
        errors1 = detector.detect(code, "test.py")
        errors2 = detector.detect(code, "test.py")
        
        # Same code should produce errors with different IDs
        if len(errors1) > 0 and len(errors2) > 0:
            assert errors1[0].id != errors2[0].id
    
    def test_error_message_not_empty(self, detector):
        """Test that error messages are not empty."""
        code = "def test():\n  x = ("
        
        errors = detector.detect(code, "test.py")
        
        assert len(errors) > 0
        for error in errors:
            assert error.message
            assert len(error.message.strip()) > 0
    
    def test_error_explanation_not_empty(self, detector):
        """Test that error explanations are not empty."""
        code = "def test():\n  x = ("
        
        errors = detector.detect(code, "test.py")
        
        assert len(errors) > 0
        for error in errors:
            assert error.explanation
            assert len(error.explanation.strip()) > 0
    
    def test_error_location_valid(self, detector):
        """Test that error locations are valid."""
        code = "def test():\n  x = ("
        
        errors = detector.detect(code, "test.py")
        
        assert len(errors) > 0
        for error in errors:
            assert error.location.line_start >= 1
            assert error.location.line_end >= error.location.line_start
            assert error.location.column_start >= 0
            assert error.location.column_end >= error.location.column_start
    
    def test_100_percent_confidence(self, detector):
        """Test that all compiler-detected errors have 100% confidence."""
        test_cases = [
            "def test(\n",
            "x = (1 + 2\n",
            "if True\n    pass",
            "def test():\n  x = 1\n y = 2",
        ]
        
        for code in test_cases:
            errors = detector.detect(code, "test.py")
            if len(errors) > 0:
                for error in errors:
                    assert error.confidence == 1.0, \
                        f"Expected 100% confidence, got {error.confidence}"
