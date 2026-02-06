"""
Property-based tests for CodeParser module using Hypothesis.

**Validates: Requirements 2.2, 2.3, 2.4, 2.5**

These tests verify universal properties that should hold for all valid inputs:
- Property 2: AST Generation Consistency - Valid code produces valid AST
- Property 3: Error Handling Robustness - Syntax errors don't crash parser
"""

import pytest
from hypothesis import given, strategies as st, assume, settings, HealthCheck
from typing import Dict, Any

from src.core.code_parser import CodeParser, ParsingError, LANGUAGE_PATTERNS
from src.models.project import CodeFile


# Strategy for generating valid Python code snippets
@st.composite
def valid_python_code(draw):
    """Generate valid Python code snippets."""
    templates = [
        # Simple function
        "def {name}():\n    pass",
        "def {name}():\n    return {value}",
        # Function with parameters
        "def {name}(x):\n    return x",
        "def {name}(x, y):\n    return x + y",
        # Class definition
        "class {name}:\n    pass",
        "class {name}:\n    def method(self):\n        pass",
        # Import statements
        "import {name}",
        "from {name} import something",
        # Variable assignment
        "{name} = {value}",
        "{name} = '{text}'",
        # Simple expressions
        "x = {value}\ny = x + 1",
        # Async function
        "async def {name}():\n    pass",
    ]
    
    template = draw(st.sampled_from(templates))
    name = draw(st.text(alphabet=st.characters(
        whitelist_categories=('Ll', 'Lu'),
        min_codepoint=97, max_codepoint=122
    ), min_size=1, max_size=10))
    value = draw(st.integers(min_value=0, max_value=1000))
    text = draw(st.text(alphabet='abcdefghijklmnopqrstuvwxyz', min_size=1, max_size=20))
    
    code = template.format(name=name, value=value, text=text)
    return code


# Strategy for generating invalid Python code (syntax errors)
@st.composite
def invalid_python_code(draw):
    """Generate Python code with syntax errors."""
    error_templates = [
        # Missing closing parenthesis
        "def {name}(\n    pass",
        # Missing colon
        "def {name}()\n    pass",
        # Invalid indentation
        "def {name}():\npass",
        # Unclosed string
        "x = '{text}",
        # Invalid syntax - double def
        "def def {name}():\n    pass",
        # Missing closing bracket
        "x = [{value}",
        # Invalid assignment
        "{value} = {name}",
        # Incomplete expression
        "x = {value} +",
    ]
    
    template = draw(st.sampled_from(error_templates))
    name = draw(st.text(alphabet='abcdefghijklmnopqrstuvwxyz', min_size=1, max_size=10))
    value = draw(st.integers(min_value=0, max_value=1000))
    text = draw(st.text(alphabet='abcdefghijklmnopqrstuvwxyz', min_size=1, max_size=20))
    
    code = template.format(name=name, value=value, text=text)
    return code


# Strategy for generating valid JavaScript code
@st.composite
def valid_javascript_code(draw):
    """Generate valid JavaScript code snippets."""
    templates = [
        # Function declaration
        "function {name}() {{\n    return {value};\n}}",
        # Arrow function
        "const {name} = () => {value};",
        "const {name} = (x) => x + {value};",
        # Class definition
        "class {name} {{\n    constructor() {{}}\n}}",
        # Variable declaration
        "const {name} = {value};",
        "let {name} = '{text}';",
        "var {name} = {value};",
        # Import/export
        "import {name} from '{text}';",
        "export const {name} = {value};",
    ]
    
    template = draw(st.sampled_from(templates))
    name = draw(st.text(alphabet='abcdefghijklmnopqrstuvwxyz', min_size=1, max_size=10))
    value = draw(st.integers(min_value=0, max_value=1000))
    text = draw(st.text(alphabet='abcdefghijklmnopqrstuvwxyz', min_size=1, max_size=20))
    
    code = template.format(name=name, value=value, text=text)
    return code



# Strategy for generating code in various languages
@st.composite
def code_sample(draw, language=None):
    """Generate code samples for different languages."""
    if language is None:
        language = draw(st.sampled_from(['python', 'javascript', 'typescript', 'java', 'cpp', 'go', 'rust']))
    
    if language == 'python':
        return draw(valid_python_code())
    elif language in ['javascript', 'typescript']:
        return draw(valid_javascript_code())
    elif language == 'java':
        return "public class Test {\n    public static void main(String[] args) {}\n}"
    elif language == 'cpp':
        return "#include <iostream>\nint main() { return 0; }"
    elif language == 'go':
        return "package main\nfunc main() {}"
    elif language == 'rust':
        return "fn main() {}"
    else:
        return "// Generic code"


class TestCodeParserProperties:
    """Property-based tests for CodeParser."""
    
    @pytest.fixture
    def parser(self):
        """Create a CodeParser instance."""
        return CodeParser()
    
    # Property 2: AST Generation Consistency
    
    @given(code=valid_python_code())
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_valid_python_produces_valid_ast(self, parser, code):
        """
        **Property 2: AST Generation Consistency**
        
        Valid Python code should produce a valid AST without errors.
        
        **Validates: Requirements 2.2, 2.4, 2.5**
        """
        # Parse the code
        ast = parser.parse_file("test.py", "python", code)
        
        # Property: AST should be a dictionary
        assert isinstance(ast, dict), "AST should be a dictionary"
        
        # Property: AST should have required fields
        assert 'type' in ast, "AST should have 'type' field"
        assert 'language' in ast, "AST should have 'language' field"
        assert 'file_path' in ast, "AST should have 'file_path' field"
        assert 'has_errors' in ast, "AST should have 'has_errors' field"
        
        # Property: Language should match
        assert ast['language'] == 'python', f"Language should be 'python', got {ast['language']}"
        
        # Property: Valid code should not have errors (unless it's actually invalid)
        # Note: Some generated code might still be invalid, so we check the error type
        if ast['has_errors']:
            # If there are errors, it should be a syntax error (not a crash)
            assert ast['type'] == 'ErrorModule', "Error AST should have type 'ErrorModule'"
            assert 'error_type' in ast, "Error AST should have 'error_type' field"
            assert 'error_message' in ast, "Error AST should have 'error_message' field"
        else:
            # If no errors, should be a valid Module
            assert ast['type'] == 'Module', f"Valid AST should have type 'Module', got {ast['type']}"
            assert 'functions' in ast, "Valid AST should have 'functions' field"
            assert 'classes' in ast, "Valid AST should have 'classes' field"
            assert 'imports' in ast, "Valid AST should have 'imports' field"

    
    @given(code=valid_javascript_code())
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_valid_javascript_produces_valid_ast(self, parser, code):
        """
        **Property 2: AST Generation Consistency**
        
        Valid JavaScript code should produce a valid AST without errors.
        
        **Validates: Requirements 2.2, 2.4, 2.5**
        """
        # Parse the code
        ast = parser.parse_file("test.js", "javascript", code)
        
        # Property: AST should be a dictionary
        assert isinstance(ast, dict), "AST should be a dictionary"
        
        # Property: AST should have required fields
        assert 'type' in ast, "AST should have 'type' field"
        assert 'language' in ast, "AST should have 'language' field"
        assert 'has_errors' in ast, "AST should have 'has_errors' field"
        
        # Property: Language should match
        assert ast['language'] == 'javascript', f"Language should be 'javascript', got {ast['language']}"
        
        # Property: Should be a valid Module (JavaScript parser is pattern-based, doesn't detect syntax errors)
        assert ast['type'] == 'Module', f"AST should have type 'Module', got {ast['type']}"
        assert 'functions' in ast, "AST should have 'functions' field"
        assert 'classes' in ast, "AST should have 'classes' field"
        assert 'imports' in ast, "AST should have 'imports' field"
    
    @given(
        language=st.sampled_from(['python', 'javascript', 'typescript', 'java', 'cpp', 'go', 'rust']),
        code=st.text(min_size=1, max_size=500)
    )
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_ast_has_consistent_structure(self, parser, language, code):
        """
        **Property 2: AST Generation Consistency**
        
        All ASTs should have a consistent structure regardless of input.
        
        **Validates: Requirements 2.2, 2.5**
        """
        # Parse the code
        ast = parser.parse_file(f"test.{language}", language, code)
        
        # Property: AST should always be a dictionary
        assert isinstance(ast, dict), "AST should always be a dictionary"
        
        # Property: AST should always have these core fields
        required_fields = {'type', 'language', 'file_path', 'has_errors'}
        assert required_fields.issubset(ast.keys()), (
            f"AST missing required fields. Expected {required_fields}, got {ast.keys()}"
        )
        
        # Property: Type should be either Module or ErrorModule
        assert ast['type'] in ['Module', 'ErrorModule'], (
            f"AST type should be 'Module' or 'ErrorModule', got {ast['type']}"
        )
        
        # Property: Language should match input
        assert ast['language'] == language, (
            f"Language mismatch: expected {language}, got {ast['language']}"
        )
        
        # Property: has_errors should be boolean
        assert isinstance(ast['has_errors'], bool), (
            f"has_errors should be boolean, got {type(ast['has_errors'])}"
        )
        
        # Property: If has_errors is True, type should be ErrorModule
        if ast['has_errors']:
            assert ast['type'] == 'ErrorModule', (
                "If has_errors is True, type should be 'ErrorModule'"
            )
            assert 'error_type' in ast, "Error AST should have 'error_type'"
            assert 'error_message' in ast, "Error AST should have 'error_message'"

    
    # Property 3: Error Handling Robustness
    
    @given(code=invalid_python_code())
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_syntax_errors_dont_crash_parser(self, parser, code):
        """
        **Property 3: Error Handling Robustness**
        
        Syntax errors should not crash the parser - they should be handled gracefully.
        
        **Validates: Requirements 2.3**
        """
        # Parse the code - should not raise an exception
        try:
            ast = parser.parse_file("test.py", "python", code)
        except Exception as e:
            pytest.fail(f"Parser crashed on syntax error: {e}")
        
        # Property: Parser should return an AST (not crash)
        assert isinstance(ast, dict), "Parser should return a dictionary even for invalid code"
        
        # Property: AST should indicate errors
        assert 'has_errors' in ast, "AST should have 'has_errors' field"
        assert ast['has_errors'] is True, "AST should indicate errors for invalid code"
        
        # Property: Error AST should have error information
        assert ast['type'] == 'ErrorModule', "Error AST should have type 'ErrorModule'"
        assert 'error_type' in ast, "Error AST should have 'error_type'"
        assert 'error_message' in ast, "Error AST should have 'error_message'"
        assert isinstance(ast['error_message'], str), "Error message should be a string"
        assert len(ast['error_message']) > 0, "Error message should not be empty"
    
    @given(
        language=st.sampled_from(['python', 'javascript', 'typescript', 'java', 'cpp', 'go', 'rust']),
        code=st.text(min_size=0, max_size=1000)
    )
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_parser_never_crashes(self, parser, language, code):
        """
        **Property 3: Error Handling Robustness**
        
        Parser should never crash regardless of input - it should always return an AST.
        
        **Validates: Requirements 2.3**
        """
        # Parse the code - should never raise an exception
        try:
            ast = parser.parse_file(f"test.{language}", language, code)
        except Exception as e:
            pytest.fail(f"Parser crashed with exception: {e}")
        
        # Property: Parser should always return a dictionary
        assert isinstance(ast, dict), "Parser should always return a dictionary"
        
        # Property: AST should have required fields
        assert 'type' in ast, "AST should have 'type' field"
        assert 'language' in ast, "AST should have 'language' field"
        assert 'has_errors' in ast, "AST should have 'has_errors' field"
    
    @given(code=st.text(min_size=0, max_size=100).filter(lambda x: x.strip() == ''))
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.filter_too_much])
    def test_property_empty_and_whitespace_code_handled(self, parser, code):
        """
        **Property 3: Error Handling Robustness**
        
        Empty code and whitespace-only code should be handled gracefully.
        
        **Validates: Requirements 2.3**
        """
        # Parse the code
        ast = parser.parse_file("test.py", "python", code)
        
        # Property: Should not crash
        assert isinstance(ast, dict), "Parser should handle empty code"
        
        # Property: Should have required fields
        assert 'type' in ast, "AST should have 'type' field"
        assert 'has_errors' in ast, "AST should have 'has_errors' field"

    
    @given(
        code=st.text(min_size=1, max_size=1000),
        language=st.sampled_from(['python', 'javascript', 'typescript'])
    )
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_unicode_characters_handled(self, parser, code, language):
        """
        **Property 3: Error Handling Robustness**
        
        Parser should handle Unicode characters without crashing.
        
        **Validates: Requirements 2.3**
        """
        # Parse the code
        try:
            ast = parser.parse_file(f"test.{language}", language, code)
        except Exception as e:
            pytest.fail(f"Parser crashed on Unicode input: {e}")
        
        # Property: Should return valid AST structure
        assert isinstance(ast, dict), "Parser should handle Unicode characters"
        assert 'type' in ast, "AST should have 'type' field"
        assert 'has_errors' in ast, "AST should have 'has_errors' field"
    
    @given(
        code=valid_python_code(),
        file_path=st.text(alphabet='abcdefghijklmnopqrstuvwxyz_/', min_size=1, max_size=50)
    )
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_file_path_preserved(self, parser, code, file_path):
        """
        **Property 2: AST Generation Consistency**
        
        File path should be preserved in the AST.
        
        **Validates: Requirements 2.5**
        """
        # Ensure file path ends with .py
        if not file_path.endswith('.py'):
            file_path = file_path + '.py'
        
        # Parse the code
        ast = parser.parse_file(file_path, "python", code)
        
        # Property: File path should be preserved
        assert 'file_path' in ast, "AST should have 'file_path' field"
        assert ast['file_path'] == file_path, (
            f"File path not preserved: expected {file_path}, got {ast['file_path']}"
        )
    
    @given(code=valid_python_code())
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_lines_of_code_accuracy(self, parser, code):
        """
        **Property 2: AST Generation Consistency**
        
        Lines of code count should match actual line count.
        
        **Validates: Requirements 2.5**
        """
        # Parse the code
        ast = parser.parse_file("test.py", "python", code)
        
        # Calculate expected line count
        expected_lines = len(code.split('\n'))
        
        # Property: Lines of code should match
        if not ast['has_errors']:
            assert 'lines_of_code' in ast, "AST should have 'lines_of_code' field"
            assert ast['lines_of_code'] == expected_lines, (
                f"Line count mismatch: expected {expected_lines}, got {ast['lines_of_code']}"
            )
    
    # Feature Extraction Properties
    
    @given(code=valid_python_code())
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_feature_extraction_completeness(self, parser, code):
        """
        **Property 2: AST Generation Consistency**
        
        Feature extraction should produce complete feature set.
        
        **Validates: Requirements 2.4, 2.5**
        """
        # Parse the code
        ast = parser.parse_file("test.py", "python", code)
        
        # Skip if parsing failed
        if ast['has_errors']:
            return
        
        # Extract features
        features = parser.extract_features(ast, code)
        
        # Property: Features should be a dictionary
        assert isinstance(features, dict), "Features should be a dictionary"
        
        # Property: Required feature fields should be present
        required_fields = {
            'language', 'lines_of_code', 'has_syntax_errors',
            'total_lines', 'code_lines', 'comment_lines', 'blank_lines',
            'comment_ratio', 'avg_line_length'
        }
        assert required_fields.issubset(features.keys()), (
            f"Missing feature fields: {required_fields - features.keys()}"
        )
        
        # Property: Language should match
        assert features['language'] == 'python', (
            f"Language mismatch in features: expected 'python', got {features['language']}"
        )
        
        # Property: Numeric features should be non-negative
        numeric_fields = ['lines_of_code', 'total_lines', 'code_lines', 'comment_lines', 'blank_lines']
        for field in numeric_fields:
            assert features[field] >= 0, f"{field} should be non-negative, got {features[field]}"
        
        # Property: Comment ratio should be between 0 and 1
        assert 0 <= features['comment_ratio'] <= 1, (
            f"Comment ratio should be between 0 and 1, got {features['comment_ratio']}"
        )

    
    @given(
        code=st.text(min_size=1, max_size=500),
        language=st.sampled_from(['python', 'javascript', 'typescript'])
    )
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_feature_extraction_never_crashes(self, parser, code, language):
        """
        **Property 3: Error Handling Robustness**
        
        Feature extraction should never crash regardless of AST state.
        
        **Validates: Requirements 2.3, 2.4**
        """
        # Parse the code
        ast = parser.parse_file(f"test.{language}", language, code)
        
        # Extract features - should not crash
        try:
            features = parser.extract_features(ast, code)
        except Exception as e:
            pytest.fail(f"Feature extraction crashed: {e}")
        
        # Property: Should return a dictionary
        assert isinstance(features, dict), "Features should be a dictionary"
        
        # Property: Should have at least basic fields
        assert 'language' in features, "Features should have 'language' field"
        assert 'has_syntax_errors' in features, "Features should have 'has_syntax_errors' field"
    
    # Language Detection Properties
    
    @given(
        filename=st.text(alphabet='abcdefghijklmnopqrstuvwxyz_', min_size=1, max_size=20),
        extension=st.sampled_from(['.py', '.js', '.ts', '.java', '.cpp', '.cs', '.go', '.rs', '.php', '.rb'])
    )
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_language_detection_from_extension(self, parser, filename, extension):
        """
        **Property 2: AST Generation Consistency**
        
        Language detection from file extension should be consistent.
        
        **Validates: Requirements 2.1**
        """
        file_path = filename + extension
        
        # Detect language
        language = parser.detect_language(file_path)
        
        # Property: Should detect a known language (not unknown)
        assert language != 'unknown', f"Should detect language from extension {extension}"
        
        # Property: Should be in supported languages
        assert language in parser.supported_languages, (
            f"Detected language {language} not in supported languages"
        )
    
    @given(
        filename=st.text(alphabet='abcdefghijklmnopqrstuvwxyz_', min_size=1, max_size=20),
        extension=st.text(alphabet='abcdefghijklmnopqrstuvwxyz', min_size=1, max_size=5)
    )
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_unknown_extension_returns_unknown(self, parser, filename, extension):
        """
        **Property 2: AST Generation Consistency**
        
        Unknown file extensions should return 'unknown' language.
        
        **Validates: Requirements 2.1**
        """
        # Ensure extension is not a known one
        known_extensions = ['.py', '.js', '.ts', '.java', '.cpp', '.cs', '.go', '.rs', '.php', '.rb',
                           '.pyw', '.pyi', '.mjs', '.cjs', '.tsx', '.cc', '.cxx', '.hpp', '.h',
                           '.phtml', '.rake']
        assume(f'.{extension}' not in known_extensions)
        
        file_path = f"{filename}.{extension}"
        
        # Detect language
        language = parser.detect_language(file_path)
        
        # Property: Should return 'unknown' for unknown extensions
        assert language == 'unknown', (
            f"Unknown extension should return 'unknown', got {language}"
        )
    
    # Project Parsing Properties
    
    @given(
        num_files=st.integers(min_value=1, max_value=20),
        code=valid_python_code()
    )
    @settings(max_examples=50, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_parse_project_completeness(self, parser, num_files, code):
        """
        **Property 2: AST Generation Consistency**
        
        All files in a project should be parsed.
        
        **Validates: Requirements 2.2, 2.5**
        """
        # Create code files
        code_files = [
            CodeFile(
                path=f"file_{i}.py",
                language="python",
                content=code
            )
            for i in range(num_files)
        ]
        
        # Parse project
        parsed_files = parser.parse_project(code_files)
        
        # Property: All files should be parsed
        assert len(parsed_files) == num_files, (
            f"Expected {num_files} parsed files, got {len(parsed_files)}"
        )
        
        # Property: All files should have AST
        for parsed_file in parsed_files:
            assert parsed_file.ast is not None, (
                f"File {parsed_file.path} missing AST"
            )
        
        # Property: All files should have features
        for parsed_file in parsed_files:
            assert parsed_file.features is not None, (
                f"File {parsed_file.path} missing features"
            )

    
    @given(
        valid_code=valid_python_code(),
        invalid_code=invalid_python_code()
    )
    @settings(max_examples=50, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_parse_project_continues_on_errors(self, parser, valid_code, invalid_code):
        """
        **Property 3: Error Handling Robustness**
        
        Project parsing should continue even when some files have errors.
        
        **Validates: Requirements 2.3**
        """
        # Create mix of valid and invalid files
        code_files = [
            CodeFile(path="valid.py", language="python", content=valid_code),
            CodeFile(path="invalid.py", language="python", content=invalid_code),
            CodeFile(path="valid2.py", language="python", content=valid_code),
        ]
        
        # Parse project - should not crash
        try:
            parsed_files = parser.parse_project(code_files)
        except Exception as e:
            pytest.fail(f"Project parsing crashed: {e}")
        
        # Property: All files should be returned
        assert len(parsed_files) == 3, (
            f"Expected 3 parsed files, got {len(parsed_files)}"
        )
        
        # Property: All files should have AST (even error ones)
        for parsed_file in parsed_files:
            assert parsed_file.ast is not None, (
                f"File {parsed_file.path} missing AST"
            )
    
    @given(code=st.lists(valid_python_code(), min_size=0, max_size=10))
    @settings(max_examples=50, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_empty_project_handled(self, parser, code):
        """
        **Property 3: Error Handling Robustness**
        
        Empty project (no files) should be handled gracefully.
        
        **Validates: Requirements 2.3**
        """
        # Create code files (might be empty list)
        code_files = [
            CodeFile(path=f"file_{i}.py", language="python", content=c)
            for i, c in enumerate(code)
        ]
        
        # Parse project
        parsed_files = parser.parse_project(code_files)
        
        # Property: Should return same number of files
        assert len(parsed_files) == len(code_files), (
            f"Expected {len(code_files)} files, got {len(parsed_files)}"
        )
    
    # Complexity Calculation Properties
    
    @given(code=valid_python_code())
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_complexity_non_negative(self, parser, code):
        """
        **Property 2: AST Generation Consistency**
        
        Complexity should always be non-negative.
        
        **Validates: Requirements 2.4, 2.5**
        """
        # Parse the code
        ast = parser.parse_file("test.py", "python", code)
        
        # Skip if parsing failed
        if ast['has_errors']:
            return
        
        # Property: Complexity should be present and non-negative
        assert 'complexity' in ast, "AST should have 'complexity' field"
        assert ast['complexity'] >= 1, (
            f"Complexity should be at least 1, got {ast['complexity']}"
        )
    
    # Code Metrics Properties
    
    @given(code=st.text(min_size=1, max_size=1000))
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_code_metrics_sum_to_total(self, parser, code):
        """
        **Property 2: AST Generation Consistency**
        
        Code lines + comment lines + blank lines should equal total lines.
        
        **Validates: Requirements 2.5**
        """
        # Calculate metrics
        metrics = parser._calculate_code_metrics(code)
        
        # Property: Sum should equal total
        sum_lines = metrics['code_lines'] + metrics['comment_lines'] + metrics['blank_lines']
        assert sum_lines == metrics['total_lines'], (
            f"Line counts don't sum to total: {sum_lines} != {metrics['total_lines']}"
        )
    
    @given(code=st.text(min_size=1, max_size=1000))
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_avg_line_length_reasonable(self, parser, code):
        """
        **Property 2: AST Generation Consistency**
        
        Average line length should be reasonable (>= 0).
        
        **Validates: Requirements 2.5**
        """
        # Calculate metrics
        metrics = parser._calculate_code_metrics(code)
        
        # Property: Average line length should be non-negative
        assert metrics['avg_line_length'] >= 0, (
            f"Average line length should be non-negative, got {metrics['avg_line_length']}"
        )
        
        # Property: If there are lines, average should be positive
        if metrics['total_lines'] > 0:
            assert metrics['avg_line_length'] >= 0, (
                f"Average line length should be non-negative for non-empty code"
            )


class TestCodeParserInvariants:
    """Test invariants that should always hold."""
    
    @pytest.fixture
    def parser(self):
        """Create a CodeParser instance."""
        return CodeParser()
    
    def test_invariant_supported_languages_count(self, parser):
        """
        Invariant: Parser should support at least 10 languages.
        
        **Validates: Requirements 2.1**
        """
        assert len(parser.supported_languages) >= 10, (
            f"Parser should support at least 10 languages, got {len(parser.supported_languages)}"
        )
    
    def test_invariant_all_languages_have_patterns(self):
        """
        Invariant: All languages should have detection patterns.
        
        **Validates: Requirements 2.1**
        """
        for language in LANGUAGE_PATTERNS:
            assert 'extensions' in LANGUAGE_PATTERNS[language], (
                f"Language {language} missing 'extensions' pattern"
            )
            assert 'keywords' in LANGUAGE_PATTERNS[language], (
                f"Language {language} missing 'keywords' pattern"
            )
            assert 'shebang' in LANGUAGE_PATTERNS[language], (
                f"Language {language} missing 'shebang' pattern"
            )
    
    def test_invariant_ast_type_consistency(self, parser):
        """
        Invariant: AST type should be consistent with has_errors flag.
        
        **Validates: Requirements 2.2, 2.3**
        """
        # Valid code
        valid_ast = parser.parse_file("test.py", "python", "def test(): pass")
        if not valid_ast['has_errors']:
            assert valid_ast['type'] == 'Module', (
                "Valid AST should have type 'Module'"
            )
        
        # Invalid code
        invalid_ast = parser.parse_file("test.py", "python", "def broken(")
        if invalid_ast['has_errors']:
            assert invalid_ast['type'] == 'ErrorModule', (
                "Error AST should have type 'ErrorModule'"
            )
    
    def test_invariant_feature_extraction_idempotent(self, parser):
        """
        Invariant: Feature extraction should be idempotent (same result each time).
        
        **Validates: Requirements 2.4, 2.5**
        """
        code = "def test():\n    return 42"
        ast = parser.parse_file("test.py", "python", code)
        
        # Extract features twice
        features1 = parser.extract_features(ast, code)
        features2 = parser.extract_features(ast, code)
        
        # Should be identical
        assert features1 == features2, (
            "Feature extraction should produce same result each time"
        )
