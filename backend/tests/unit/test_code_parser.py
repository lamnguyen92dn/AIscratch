"""
Unit tests for CodeParser module.

Tests language detection, AST generation, and feature extraction
for 10+ programming languages.
"""

import pytest
from src.core.code_parser import CodeParser, ParsingError, LANGUAGE_PATTERNS
from src.models.project import CodeFile


class TestCodeParser:
    """Test suite for CodeParser class."""
    
    @pytest.fixture
    def parser(self):
        """Create CodeParser instance."""
        return CodeParser()
    
    # Language Detection Tests
    
    def test_detect_language_from_python_extension(self, parser):
        """Test Python language detection from .py extension."""
        language = parser.detect_language("test.py")
        assert language == "python"
    
    def test_detect_language_from_javascript_extension(self, parser):
        """Test JavaScript language detection from .js extension."""
        language = parser.detect_language("test.js")
        assert language == "javascript"
    
    def test_detect_language_from_typescript_extension(self, parser):
        """Test TypeScript language detection from .ts extension."""
        language = parser.detect_language("test.ts")
        assert language == "typescript"
    
    def test_detect_language_from_java_extension(self, parser):
        """Test Java language detection from .java extension."""
        language = parser.detect_language("Test.java")
        assert language == "java"
    
    def test_detect_language_from_cpp_extension(self, parser):
        """Test C++ language detection from .cpp extension."""
        language = parser.detect_language("test.cpp")
        assert language == "cpp"
    
    def test_detect_language_from_csharp_extension(self, parser):
        """Test C# language detection from .cs extension."""
        language = parser.detect_language("Test.cs")
        assert language == "csharp"
    
    def test_detect_language_from_go_extension(self, parser):
        """Test Go language detection from .go extension."""
        language = parser.detect_language("test.go")
        assert language == "go"
    
    def test_detect_language_from_rust_extension(self, parser):
        """Test Rust language detection from .rs extension."""
        language = parser.detect_language("test.rs")
        assert language == "rust"
    
    def test_detect_language_from_php_extension(self, parser):
        """Test PHP language detection from .php extension."""
        language = parser.detect_language("test.php")
        assert language == "php"
    
    def test_detect_language_from_ruby_extension(self, parser):
        """Test Ruby language detection from .rb extension."""
        language = parser.detect_language("test.rb")
        assert language == "ruby"
    
    def test_detect_language_unknown_extension(self, parser):
        """Test unknown language for unsupported extension."""
        language = parser.detect_language("test.xyz")
        assert language == "unknown"
    
    def test_detect_language_from_python_shebang(self, parser):
        """Test Python detection from shebang line."""
        content = "#!/usr/bin/env python\nprint('hello')"
        language = parser.detect_language("script", content)
        assert language == "python"
    
    def test_detect_language_from_python_keywords(self, parser):
        """Test Python detection from keywords."""
        content = "def main():\n    class MyClass:\n        pass"
        language = parser.detect_language("script", content)
        assert language == "python"
    
    def test_detect_language_from_javascript_keywords(self, parser):
        """Test JavaScript detection from keywords."""
        content = "const x = 5;\nfunction test() { return x; }"
        language = parser.detect_language("script", content)
        assert language == "javascript"
    
    # Python Parsing Tests
    
    def test_parse_python_simple_function(self, parser):
        """Test parsing simple Python function."""
        code = """
def hello():
    print("Hello, World!")
"""
        ast = parser.parse_file("test.py", "python", code)
        
        assert ast['type'] == 'Module'
        assert ast['language'] == 'python'
        assert ast['has_errors'] is False
        assert len(ast['functions']) == 1
        assert ast['functions'][0]['name'] == 'hello'
    
    def test_parse_python_class(self, parser):
        """Test parsing Python class."""
        code = """
class MyClass:
    def __init__(self):
        self.value = 0
    
    def increment(self):
        self.value += 1
"""
        ast = parser.parse_file("test.py", "python", code)
        
        assert len(ast['classes']) == 1
        assert ast['classes'][0]['name'] == 'MyClass'
        assert 'increment' in ast['classes'][0]['methods']
    
    def test_parse_python_imports(self, parser):
        """Test parsing Python imports."""
        code = """
import os
import sys
from pathlib import Path
from typing import List, Dict
"""
        ast = parser.parse_file("test.py", "python", code)
        
        assert len(ast['imports']) == 4
        assert any(imp['module'] == 'os' for imp in ast['imports'])
        assert any(imp['module'] == 'pathlib' for imp in ast['imports'])
    
    def test_parse_python_async_function(self, parser):
        """Test parsing async Python function."""
        code = """
async def fetch_data():
    return await get_data()
"""
        ast = parser.parse_file("test.py", "python", code)
        
        assert len(ast['functions']) == 1
        assert ast['functions'][0]['is_async'] is True
    
    def test_parse_python_decorators(self, parser):
        """Test parsing Python decorators."""
        code = """
@property
@staticmethod
def my_function():
    pass
"""
        ast = parser.parse_file("test.py", "python", code)
        
        assert len(ast['functions']) == 1
        assert len(ast['functions'][0]['decorators']) == 2
    
    def test_parse_python_syntax_error(self, parser):
        """Test handling Python syntax error."""
        code = """
def broken_function(
    # Missing closing parenthesis
    print("This won't work")
"""
        ast = parser.parse_file("test.py", "python", code)
        
        assert ast['has_errors'] is True
        assert ast['error_type'] == 'syntax_error'
        assert 'syntax error' in ast['error_message'].lower()
    
    def test_parse_python_complexity(self, parser):
        """Test complexity calculation for Python code."""
        code = """
def complex_function(x):
    if x > 0:
        for i in range(x):
            if i % 2 == 0:
                while i > 0:
                    i -= 1
    return x
"""
        ast = parser.parse_file("test.py", "python", code)
        
        # Should have complexity > 1 due to control flow
        assert ast['complexity'] > 1
    
    # JavaScript/TypeScript Parsing Tests
    
    def test_parse_javascript_function(self, parser):
        """Test parsing JavaScript function."""
        code = """
function greet(name) {
    return `Hello, ${name}!`;
}

const add = (a, b) => a + b;
"""
        ast = parser.parse_file("test.js", "javascript", code)
        
        assert ast['language'] == 'javascript'
        assert len(ast['functions']) >= 2
    
    def test_parse_javascript_class(self, parser):
        """Test parsing JavaScript class."""
        code = """
class Person {
    constructor(name) {
        this.name = name;
    }
    
    greet() {
        console.log(`Hello, I'm ${this.name}`);
    }
}
"""
        ast = parser.parse_file("test.js", "javascript", code)
        
        assert len(ast['classes']) == 1
        assert ast['classes'][0]['name'] == 'Person'
    
    def test_parse_javascript_imports(self, parser):
        """Test parsing JavaScript imports."""
        code = """
import React from 'react';
import { useState, useEffect } from 'react';
const fs = require('fs');
"""
        ast = parser.parse_file("test.js", "javascript", code)
        
        assert len(ast['imports']) >= 2
    
    def test_parse_typescript_interface(self, parser):
        """Test parsing TypeScript with interfaces."""
        code = """
interface User {
    name: string;
    age: number;
}

class UserManager implements User {
    name: string;
    age: number;
}
"""
        ast = parser.parse_file("test.ts", "typescript", code)
        
        assert ast['language'] == 'typescript'
        assert len(ast['classes']) >= 1
    
    # Other Languages Parsing Tests
    
    def test_parse_java_class(self, parser):
        """Test parsing Java class."""
        code = """
public class HelloWorld {
    public static void main(String[] args) {
        System.out.println("Hello, World!");
    }
}
"""
        ast = parser.parse_file("HelloWorld.java", "java", code)
        
        assert ast['language'] == 'java'
        assert 'class' in ast['elements']
    
    def test_parse_cpp_code(self, parser):
        """Test parsing C++ code."""
        code = """
#include <iostream>

class MyClass {
public:
    void print() {
        std::cout << "Hello" << std::endl;
    }
};
"""
        ast = parser.parse_file("test.cpp", "cpp", code)
        
        assert ast['language'] == 'cpp'
        assert 'class' in ast['elements']
    
    def test_parse_go_code(self, parser):
        """Test parsing Go code."""
        code = """
package main

import "fmt"

func main() {
    fmt.Println("Hello, World!")
}
"""
        ast = parser.parse_file("main.go", "go", code)
        
        assert ast['language'] == 'go'
        assert 'function' in ast['elements']
    
    def test_parse_rust_code(self, parser):
        """Test parsing Rust code."""
        code = """
fn main() {
    println!("Hello, World!");
}

struct Point {
    x: i32,
    y: i32,
}
"""
        ast = parser.parse_file("main.rs", "rust", code)
        
        assert ast['language'] == 'rust'
        assert 'function' in ast['elements']
        assert 'struct' in ast['elements']
    
    # Feature Extraction Tests
    
    def test_extract_features_python(self, parser):
        """Test feature extraction from Python AST."""
        code = """
import os

class MyClass:
    def method1(self):
        pass
    
    def method2(self):
        pass

def function1():
    pass
"""
        ast = parser.parse_file("test.py", "python", code)
        features = parser.extract_features(ast, code)
        
        assert features['language'] == 'python'
        assert features['num_functions'] == 1
        assert features['num_classes'] == 1
        assert features['num_imports'] == 1
        assert features['lines_of_code'] > 0
        assert 'complexity' in features
    
    def test_extract_features_javascript(self, parser):
        """Test feature extraction from JavaScript AST."""
        code = """
import React from 'react';

class Component extends React.Component {
    render() {
        return null;
    }
}

export default Component;
"""
        ast = parser.parse_file("test.js", "javascript", code)
        features = parser.extract_features(ast, code)
        
        assert features['language'] == 'javascript'
        assert features['num_classes'] >= 1
        assert features['num_imports'] >= 1
        assert features['num_exports'] >= 1
    
    def test_extract_code_metrics(self, parser):
        """Test code metrics calculation."""
        code = """
# This is a comment
def hello():
    # Another comment
    print("Hello")

# More comments
"""
        ast = parser.parse_file("test.py", "python", code)
        features = parser.extract_features(ast, code)
        
        assert 'total_lines' in features
        assert 'code_lines' in features
        assert 'comment_lines' in features
        assert 'blank_lines' in features
        assert 'comment_ratio' in features
        assert features['comment_lines'] > 0
    
    def test_extract_features_with_syntax_error(self, parser):
        """Test feature extraction with syntax error."""
        code = "def broken("
        ast = parser.parse_file("test.py", "python", code)
        features = parser.extract_features(ast, code)
        
        assert features['has_syntax_errors'] is True
    
    # Project Parsing Tests
    
    def test_parse_project_multiple_files(self, parser):
        """Test parsing multiple files in a project."""
        files = [
            CodeFile(
                path="main.py",
                language="python",
                content="def main():\n    pass"
            ),
            CodeFile(
                path="utils.py",
                language="python",
                content="def helper():\n    pass"
            ),
            CodeFile(
                path="app.js",
                language="javascript",
                content="function app() {}"
            )
        ]
        
        parsed_files = parser.parse_project(files)
        
        assert len(parsed_files) == 3
        assert all(f.ast is not None for f in parsed_files)
        assert all(f.features is not None for f in parsed_files)
    
    def test_parse_project_with_errors(self, parser):
        """Test parsing project with some files having errors."""
        files = [
            CodeFile(
                path="good.py",
                language="python",
                content="def good():\n    pass"
            ),
            CodeFile(
                path="bad.py",
                language="python",
                content="def bad(\n    # syntax error"
            )
        ]
        
        parsed_files = parser.parse_project(files)
        
        assert len(parsed_files) == 2
        assert parsed_files[0].ast['has_errors'] is False
        assert parsed_files[1].ast['has_errors'] is True
    
    def test_parse_project_empty_list(self, parser):
        """Test parsing empty project."""
        files = []
        parsed_files = parser.parse_project(files)
        
        assert len(parsed_files) == 0
    
    # Edge Cases and Error Handling
    
    def test_parse_empty_file(self, parser):
        """Test parsing empty file."""
        ast = parser.parse_file("empty.py", "python", "")
        
        assert ast['type'] == 'Module'
        assert ast['lines_of_code'] == 1  # Empty string has 1 line
    
    def test_parse_file_with_unicode(self, parser):
        """Test parsing file with Unicode characters."""
        code = """
def greet():
    print("Hello 世界 🌍")
"""
        ast = parser.parse_file("test.py", "python", code)
        
        assert ast['has_errors'] is False
        assert len(ast['functions']) == 1
    
    def test_parse_very_long_file(self, parser):
        """Test parsing very long file."""
        # Create a file with 1000 functions
        code = "\n".join([f"def func_{i}():\n    pass\n" for i in range(1000)])
        ast = parser.parse_file("long.py", "python", code)
        
        assert ast['has_errors'] is False
        assert len(ast['functions']) == 1000
    
    def test_parse_unsupported_language(self, parser):
        """Test parsing unsupported language."""
        code = "some code in unknown language"
        ast = parser.parse_file("test.xyz", "unknown", code)
        
        assert ast['language'] == 'unknown'
        assert 'note' in ast
    
    def test_supported_languages_count(self, parser):
        """Test that parser supports at least 10 languages."""
        assert len(parser.supported_languages) >= 10
    
    def test_all_languages_have_patterns(self):
        """Test that all languages have detection patterns."""
        for language in LANGUAGE_PATTERNS:
            assert 'extensions' in LANGUAGE_PATTERNS[language]
            assert 'keywords' in LANGUAGE_PATTERNS[language]
            assert 'shebang' in LANGUAGE_PATTERNS[language]
    
    # Integration Tests
    
    def test_full_parsing_workflow(self, parser):
        """Test complete parsing workflow."""
        code = """
import sys
from typing import List

# Calculator class for basic operations
class Calculator:
    '''A simple calculator class.'''
    
    def add(self, a: int, b: int) -> int:
        '''Add two numbers.'''
        return a + b
    
    def subtract(self, a: int, b: int) -> int:
        '''Subtract two numbers.'''
        return a - b

def main():
    # Create calculator instance
    calc = Calculator()
    result = calc.add(5, 3)
    print(f"Result: {result}")

if __name__ == "__main__":
    main()
"""
        # Parse file
        ast = parser.parse_file("calculator.py", "python", code)
        
        # Verify AST structure
        assert ast['type'] == 'Module'
        assert ast['language'] == 'python'
        assert ast['has_errors'] is False
        
        # Verify extracted elements
        assert len(ast['classes']) == 1
        assert ast['classes'][0]['name'] == 'Calculator'
        assert 'add' in ast['classes'][0]['methods']
        assert 'subtract' in ast['classes'][0]['methods']
        
        assert len(ast['functions']) == 1
        assert ast['functions'][0]['name'] == 'main'
        
        assert len(ast['imports']) == 2
        
        # Extract features
        features = parser.extract_features(ast, code)
        
        # Verify features
        assert features['language'] == 'python'
        assert features['num_classes'] == 1
        assert features['num_functions'] == 1
        assert features['num_imports'] == 2
        assert features['lines_of_code'] > 0
        assert features['complexity'] > 1
        assert features['comment_lines'] > 0  # Has actual comments now


class TestLanguagePatterns:
    """Test language detection patterns."""
    
    def test_python_extensions(self):
        """Test Python file extensions."""
        assert '.py' in LANGUAGE_PATTERNS['python']['extensions']
        assert '.pyw' in LANGUAGE_PATTERNS['python']['extensions']
    
    def test_javascript_extensions(self):
        """Test JavaScript file extensions."""
        assert '.js' in LANGUAGE_PATTERNS['javascript']['extensions']
        assert '.mjs' in LANGUAGE_PATTERNS['javascript']['extensions']
    
    def test_typescript_extensions(self):
        """Test TypeScript file extensions."""
        assert '.ts' in LANGUAGE_PATTERNS['typescript']['extensions']
        assert '.tsx' in LANGUAGE_PATTERNS['typescript']['extensions']
    
    def test_all_languages_have_keywords(self):
        """Test that all languages have keyword patterns."""
        for language, patterns in LANGUAGE_PATTERNS.items():
            assert len(patterns['keywords']) > 0, f"{language} has no keywords"


class TestCodeMetrics:
    """Test code metrics calculation."""
    
    @pytest.fixture
    def parser(self):
        """Create CodeParser instance."""
        return CodeParser()
    
    def test_metrics_all_code(self, parser):
        """Test metrics for file with only code."""
        code = "def func():\n    return 42\n"
        metrics = parser._calculate_code_metrics(code)
        
        assert metrics['code_lines'] > 0
        assert metrics['comment_lines'] == 0
        assert metrics['comment_ratio'] == 0
    
    def test_metrics_all_comments(self, parser):
        """Test metrics for file with only comments."""
        code = "# Comment 1\n# Comment 2\n# Comment 3\n"
        metrics = parser._calculate_code_metrics(code)
        
        assert metrics['comment_lines'] == 3
        assert metrics['comment_ratio'] > 0
    
    def test_metrics_mixed_content(self, parser):
        """Test metrics for file with mixed content."""
        code = """
# Header comment
def func():
    # Inline comment
    return 42

# Footer comment
"""
        metrics = parser._calculate_code_metrics(code)
        
        assert metrics['code_lines'] > 0
        assert metrics['comment_lines'] > 0
        assert metrics['blank_lines'] > 0
        assert 0 < metrics['comment_ratio'] < 1
    
    def test_metrics_average_line_length(self, parser):
        """Test average line length calculation."""
        code = "short\nmedium line\nvery long line here"
        metrics = parser._calculate_code_metrics(code)
        
        assert metrics['avg_line_length'] > 0
        expected_avg = (5 + 11 + 19) / 3
        assert abs(metrics['avg_line_length'] - expected_avg) < 0.1
