"""
Unit tests for static type checker detectors.

Tests the MypyTypeChecker, TypeScriptTypeChecker, and MultiLanguageTypeChecker
for detecting type errors with 100% accuracy.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import subprocess

from src.detectors.rule_based.type_checker import (
    MypyTypeChecker,
    TypeScriptTypeChecker,
    MultiLanguageTypeChecker,
    StaticTypeChecker
)
from src.models.error import (
    DetectedError,
    ErrorType,
    Severity,
    DetectionMethod
)


class TestMypyTypeChecker:
    """Test MypyTypeChecker for Python type checking."""
    
    @pytest.fixture
    def checker(self):
        """Create MypyTypeChecker instance."""
        return MypyTypeChecker()
    
    def test_supported_languages(self, checker):
        """Test that Python languages are supported."""
        assert checker.supports_language('python')
        assert checker.supports_language('py')
        assert not checker.supports_language('javascript')
    
    def test_has_type_hints_positive(self, checker):
        """Test detection of type hints in code."""
        code_with_hints = """
def add(x: int, y: int) -> int:
    return x + y
"""
        assert checker._has_type_hints(code_with_hints)
    
    def test_has_type_hints_with_typing_imports(self, checker):
        """Test detection of typing module imports."""
        code_with_typing = """
from typing import List, Dict

def process(items: List[str]) -> Dict[str, int]:
    return {}
"""
        assert checker._has_type_hints(code_with_typing)
    
    def test_has_type_hints_negative(self, checker):
        """Test that code without type hints is detected."""
        code_without_hints = """
def add(x, y):
    return x + y
"""
        assert not checker._has_type_hints(code_without_hints)
    
    def test_detect_no_type_hints(self, checker):
        """Test that code without type hints is skipped."""
        code = """
def add(x, y):
    return x + y
"""
        errors = checker.detect(code, "test.py")
        assert errors == []
    
    @patch('subprocess.run')
    def test_detect_with_mypy_unavailable(self, mock_run, checker):
        """Test behavior when mypy is not available."""
        # Simulate mypy not being available
        checker.tool_available = False
        
        code = """
def add(x: int, y: int) -> int:
    return x + y
"""
        errors = checker.detect(code, "test.py")
        assert errors == []
    
    @patch('subprocess.run')
    @patch('tempfile.NamedTemporaryFile')
    def test_detect_type_error(self, mock_temp, mock_run, checker):
        """Test detection of type errors with mypy."""
        # Simulate mypy being available
        checker.tool_available = True
        
        # Mock temporary file
        mock_file = MagicMock()
        mock_file.name = '/tmp/test.py'
        mock_file.__enter__ = Mock(return_value=mock_file)
        mock_file.__exit__ = Mock(return_value=False)
        mock_temp.return_value = mock_file
        
        # Mock mypy output with type error
        mock_result = Mock()
        mock_result.returncode = 1
        mock_result.stdout = "/tmp/test.py:2:5: error: Incompatible types in assignment\n"
        mock_result.stderr = ""
        mock_run.return_value = mock_result
        
        code = """
x: int = "hello"  # Type error
"""
        
        with patch('pathlib.Path.unlink'):
            errors = checker.detect(code, "test.py")
        
        assert len(errors) == 1
        assert errors[0].type == ErrorType.TYPE_ERROR
        assert errors[0].severity == Severity.HIGH
        assert errors[0].confidence == 1.0
        assert errors[0].detection_method == DetectionMethod.RULE_BASED
        assert "Incompatible types" in errors[0].message
    
    @patch('subprocess.run')
    @patch('tempfile.NamedTemporaryFile')
    def test_detect_no_errors(self, mock_temp, mock_run, checker):
        """Test detection when no type errors exist."""
        checker.tool_available = True
        
        # Mock temporary file
        mock_file = MagicMock()
        mock_file.name = '/tmp/test.py'
        mock_file.__enter__ = Mock(return_value=mock_file)
        mock_file.__exit__ = Mock(return_value=False)
        mock_temp.return_value = mock_file
        
        # Mock mypy output with no errors
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = ""
        mock_result.stderr = ""
        mock_run.return_value = mock_result
        
        code = """
def add(x: int, y: int) -> int:
    return x + y
"""
        
        with patch('pathlib.Path.unlink'):
            errors = checker.detect(code, "test.py")
        
        assert len(errors) == 0
    
    def test_parse_mypy_output(self, checker):
        """Test parsing of mypy output."""
        output = """
/tmp/test.py:5:10: error: Incompatible types in assignment
/tmp/test.py:8:5: error: Argument 1 has incompatible type
/tmp/test.py:10:1: note: This is just a note
"""
        errors = checker._parse_mypy_output(output, "test.py")
        
        # Should only parse errors, not notes
        assert len(errors) == 2
        assert all(e.type in [ErrorType.TYPE_ERROR, ErrorType.UNDEFINED_VARIABLE, ErrorType.SEMANTIC_ERROR] for e in errors)
        assert all(e.confidence == 1.0 for e in errors)
    
    def test_classify_mypy_error(self, checker):
        """Test classification of mypy error messages."""
        assert checker._classify_mypy_error("Incompatible types in assignment") == ErrorType.TYPE_ERROR
        assert checker._classify_mypy_error("Name 'x' is not defined") == ErrorType.UNDEFINED_VARIABLE
        assert checker._classify_mypy_error("'str' object has no attribute 'foo'") == ErrorType.UNDEFINED_VARIABLE
        assert checker._classify_mypy_error("Missing positional argument") == ErrorType.SEMANTIC_ERROR
    
    def test_suggest_fix_for_type_error(self, checker):
        """Test suggestion generation for type errors."""
        suggestion = checker._suggest_fix_for_type_error("Incompatible types in assignment")
        assert suggestion is not None
        assert "type" in suggestion.lower()
        
        suggestion = checker._suggest_fix_for_type_error("has no attribute")
        assert suggestion is not None
        assert "attribute" in suggestion.lower()
    
    @patch('subprocess.run')
    def test_timeout_handling(self, mock_run, checker):
        """Test handling of mypy timeout."""
        checker.tool_available = True
        
        # Simulate timeout
        mock_run.side_effect = subprocess.TimeoutExpired('mypy', 30)
        
        code = """
def add(x: int, y: int) -> int:
    return x + y
"""
        
        with patch('tempfile.NamedTemporaryFile'):
            errors = checker.detect(code, "test.py")
        
        # Should handle timeout gracefully
        assert errors == []


class TestTypeScriptTypeChecker:
    """Test TypeScriptTypeChecker for TypeScript type checking."""
    
    @pytest.fixture
    def checker(self):
        """Create TypeScriptTypeChecker instance."""
        return TypeScriptTypeChecker()
    
    def test_supported_languages(self, checker):
        """Test that TypeScript languages are supported."""
        assert checker.supports_language('typescript')
        assert checker.supports_language('ts')
        assert checker.supports_language('tsx')
        assert not checker.supports_language('python')
    
    @patch('subprocess.run')
    def test_detect_with_tsc_unavailable(self, mock_run, checker):
        """Test behavior when tsc is not available."""
        # Simulate tsc not being available
        checker.tool_available = False
        
        code = """
const x: number = 42;
"""
        errors = checker.detect(code, "test.ts")
        assert errors == []
    
    @patch('subprocess.run')
    @patch('tempfile.TemporaryDirectory')
    def test_detect_type_error(self, mock_temp_dir, mock_run, checker):
        """Test detection of TypeScript type errors."""
        checker.tool_available = True
        
        # Mock temporary directory
        mock_dir = MagicMock()
        mock_dir.__enter__ = Mock(return_value='/tmp/test_dir')
        mock_dir.__exit__ = Mock(return_value=False)
        mock_temp_dir.return_value = mock_dir
        
        # Mock tsc output with type error
        mock_result = Mock()
        mock_result.returncode = 1
        mock_result.stdout = ""
        mock_result.stderr = "temp.ts(2,7): error TS2322: Type 'string' is not assignable to type 'number'.\n"
        mock_run.return_value = mock_result
        
        code = """
const x: number = "hello";  // Type error
"""
        
        with patch('pathlib.Path.write_text'):
            errors = checker.detect(code, "test.ts")
        
        assert len(errors) == 1
        assert errors[0].type == ErrorType.TYPE_ERROR
        assert errors[0].severity == Severity.HIGH
        assert errors[0].confidence == 1.0
        assert errors[0].detection_method == DetectionMethod.RULE_BASED
        assert "not assignable" in errors[0].message
    
    @patch('subprocess.run')
    @patch('tempfile.TemporaryDirectory')
    def test_detect_no_errors(self, mock_temp_dir, mock_run, checker):
        """Test detection when no type errors exist."""
        checker.tool_available = True
        
        # Mock temporary directory
        mock_dir = MagicMock()
        mock_dir.__enter__ = Mock(return_value='/tmp/test_dir')
        mock_dir.__exit__ = Mock(return_value=False)
        mock_temp_dir.return_value = mock_dir
        
        # Mock tsc output with no errors
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = ""
        mock_result.stderr = ""
        mock_run.return_value = mock_result
        
        code = """
const x: number = 42;
"""
        
        with patch('pathlib.Path.write_text'):
            errors = checker.detect(code, "test.ts")
        
        assert len(errors) == 0
    
    def test_parse_tsc_output(self, checker):
        """Test parsing of tsc output."""
        output = """
temp.ts(5,10): error TS2322: Type 'string' is not assignable to type 'number'.
temp.ts(8,5): error TS2339: Property 'foo' does not exist on type 'Bar'.
"""
        errors = checker._parse_tsc_output(output, "test.ts")
        
        assert len(errors) == 2
        assert all(e.type == ErrorType.TYPE_ERROR for e in errors)
        assert all(e.confidence == 1.0 for e in errors)
        assert errors[0].location.line_start == 5
        assert errors[1].location.line_start == 8
    
    def test_suggest_fix_for_ts_error(self, checker):
        """Test suggestion generation for TypeScript errors."""
        suggestion = checker._suggest_fix_for_ts_error("Type 'string' is not assignable to type 'number'")
        assert suggestion is not None
        assert "type" in suggestion.lower()
        
        suggestion = checker._suggest_fix_for_ts_error("Property 'foo' does not exist on type 'Bar'")
        assert suggestion is not None
        assert "property" in suggestion.lower()
    
    @patch('subprocess.run')
    def test_timeout_handling(self, mock_run, checker):
        """Test handling of tsc timeout."""
        checker.tool_available = True
        
        # Simulate timeout
        mock_run.side_effect = subprocess.TimeoutExpired('tsc', 30)
        
        code = """
const x: number = 42;
"""
        
        with patch('tempfile.TemporaryDirectory'):
            errors = checker.detect(code, "test.ts")
        
        # Should handle timeout gracefully
        assert errors == []


class TestMultiLanguageTypeChecker:
    """Test MultiLanguageTypeChecker for routing to appropriate checkers."""
    
    @pytest.fixture
    def checker(self):
        """Create MultiLanguageTypeChecker instance."""
        return MultiLanguageTypeChecker()
    
    def test_initialization(self, checker):
        """Test that all checkers are initialized."""
        assert 'python' in checker.checkers
        assert 'typescript' in checker.checkers
        assert len(checker.language_map) > 0
    
    def test_supports_language(self, checker):
        """Test language support checking."""
        assert checker.supports_language('python')
        assert checker.supports_language('py')
        assert checker.supports_language('typescript')
        assert checker.supports_language('ts')
        assert not checker.supports_language('java')
    
    def test_get_supported_languages(self, checker):
        """Test getting list of supported languages."""
        languages = checker.get_supported_languages()
        assert 'python' in languages
        assert 'typescript' in languages
        assert len(languages) > 0
    
    @patch.object(MypyTypeChecker, 'detect')
    def test_detect_routes_to_python_checker(self, mock_detect, checker):
        """Test that Python code is routed to MypyTypeChecker."""
        mock_detect.return_value = []
        
        code = "x: int = 42"
        checker.detect(code, 'python', 'test.py')
        
        mock_detect.assert_called_once_with(code, 'test.py')
    
    @patch.object(TypeScriptTypeChecker, 'detect')
    def test_detect_routes_to_typescript_checker(self, mock_detect, checker):
        """Test that TypeScript code is routed to TypeScriptTypeChecker."""
        mock_detect.return_value = []
        
        code = "const x: number = 42;"
        checker.detect(code, 'typescript', 'test.ts')
        
        mock_detect.assert_called_once_with(code, 'test.ts')
    
    def test_detect_unsupported_language(self, checker):
        """Test detection with unsupported language."""
        code = "public class Test {}"
        errors = checker.detect(code, 'java', 'Test.java')
        
        # Should return empty list for unsupported language
        assert errors == []
    
    @patch.object(MypyTypeChecker, 'detect')
    def test_detect_handles_exceptions(self, mock_detect, checker):
        """Test that exceptions in checkers are handled gracefully."""
        mock_detect.side_effect = Exception("Test error")
        
        code = "x: int = 42"
        errors = checker.detect(code, 'python', 'test.py')
        
        # Should return empty list on exception
        assert errors == []
    
    def test_case_insensitive_language_matching(self, checker):
        """Test that language matching is case-insensitive."""
        assert checker.supports_language('Python')
        assert checker.supports_language('PYTHON')
        assert checker.supports_language('TypeScript')
        assert checker.supports_language('TYPESCRIPT')


class TestStaticTypeCheckerIntegration:
    """Integration tests for static type checkers."""
    
    def test_mypy_integration_if_available(self):
        """Test mypy integration if mypy is installed."""
        checker = MypyTypeChecker()
        
        if not checker.tool_available:
            pytest.skip("mypy not available")
        
        # Code with type error
        code_with_error = """
def add(x: int, y: int) -> int:
    return x + y

result: str = add(1, 2)  # Type error: int assigned to str
"""
        
        errors = checker.detect(code_with_error, "test.py")
        
        # Should detect the type error
        assert len(errors) >= 1
        assert any(e.type == ErrorType.TYPE_ERROR for e in errors)
        assert all(e.confidence == 1.0 for e in errors)
    
    def test_tsc_integration_if_available(self):
        """Test tsc integration if TypeScript is installed."""
        checker = TypeScriptTypeChecker()
        
        if not checker.tool_available:
            pytest.skip("tsc not available")
        
        # Code with type error
        code_with_error = """
function add(x: number, y: number): number {
    return x + y;
}

const result: string = add(1, 2);  // Type error
"""
        
        errors = checker.detect(code_with_error, "test.ts")
        
        # Should detect the type error
        assert len(errors) >= 1
        assert all(e.type == ErrorType.TYPE_ERROR for e in errors)
        assert all(e.confidence == 1.0 for e in errors)


class TestEdgeCases:
    """Test edge cases and error conditions."""
    
    def test_empty_code(self):
        """Test handling of empty code."""
        checker = MypyTypeChecker()
        errors = checker.detect("", "test.py")
        assert errors == []
    
    def test_malformed_mypy_output(self):
        """Test handling of malformed mypy output."""
        checker = MypyTypeChecker()
        
        # Malformed output that doesn't match expected pattern
        output = "Some random text\nNot a valid error line\n"
        errors = checker._parse_mypy_output(output, "test.py")
        
        # Should handle gracefully
        assert errors == []
    
    def test_malformed_tsc_output(self):
        """Test handling of malformed tsc output."""
        checker = TypeScriptTypeChecker()
        
        # Malformed output
        output = "Some random text\nNot a valid error line\n"
        errors = checker._parse_tsc_output(output, "test.ts")
        
        # Should handle gracefully
        assert errors == []
    
    def test_unicode_in_code(self):
        """Test handling of Unicode characters in code."""
        checker = MypyTypeChecker()
        
        code = """
def greet(name: str) -> str:
    return f"Hello, {name}! 你好！"
"""
        
        # Should not crash on Unicode
        errors = checker.detect(code, "test.py")
        assert isinstance(errors, list)
    
    def test_very_long_code(self):
        """Test handling of very long code files."""
        checker = MypyTypeChecker()
        
        # Generate long code
        code = "x: int = 1\n" * 10000
        
        # Should handle large files
        errors = checker.detect(code, "test.py")
        assert isinstance(errors, list)
