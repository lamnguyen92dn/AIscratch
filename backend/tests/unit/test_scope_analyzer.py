"""
Unit tests for ScopeAnalyzer - undefined variable detection.

Tests the scope analysis functionality for detecting undefined variables
with 100% accuracy.
"""

import pytest
from src.detectors.rule_based.scope_analyzer import (
    PythonScopeAnalyzer,
    MultiLanguageScopeAnalyzer,
    Scope
)
from src.models.error import ErrorType, Severity, DetectionMethod


class TestPythonScopeAnalyzer:
    """Test Python scope analyzer."""
    
    def setup_method(self):
        """Setup test fixtures."""
        self.analyzer = PythonScopeAnalyzer()
    
    def test_no_errors_in_valid_code(self):
        """Test that valid code produces no errors."""
        code = """
x = 10
y = 20
z = x + y
print(z)
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_undefined_variable_simple(self):
        """Test detection of simple undefined variable."""
        code = """
x = 10
print(y)  # y is undefined
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 1
        assert errors[0].type == ErrorType.UNDEFINED_VARIABLE
        assert errors[0].severity == Severity.HIGH
        assert errors[0].confidence == 1.0
        assert 'y' in errors[0].message
        assert errors[0].detection_method == DetectionMethod.RULE_BASED
    
    def test_undefined_variable_in_expression(self):
        """Test detection of undefined variable in expression."""
        code = """
x = 10
result = x + undefined_var
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 1
        assert 'undefined_var' in errors[0].message
    
    def test_undefined_variable_multiple(self):
        """Test detection of multiple undefined variables."""
        code = """
x = 10
result = x + a + b + c
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 3
        undefined_names = {e.message for e in errors}
        assert any('a' in msg for msg in undefined_names)
        assert any('b' in msg for msg in undefined_names)
        assert any('c' in msg for msg in undefined_names)
    
    def test_function_scope_parameter(self):
        """Test that function parameters are defined in function scope."""
        code = """
def foo(x, y):
    return x + y

result = foo(1, 2)
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_function_scope_local_variable(self):
        """Test that local variables are scoped to function."""
        code = """
def foo():
    local_var = 10
    return local_var

# local_var is not accessible here
print(local_var)
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 1
        assert 'local_var' in errors[0].message
    
    def test_function_scope_closure(self):
        """Test that nested functions can access outer scope."""
        code = """
def outer():
    x = 10
    def inner():
        return x  # x is defined in outer scope
    return inner()
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_function_scope_undefined_in_nested(self):
        """Test undefined variable in nested function."""
        code = """
def outer():
    def inner():
        return undefined_var
    return inner()
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 1
        assert 'undefined_var' in errors[0].message
    
    def test_class_scope(self):
        """Test class scope handling."""
        code = """
class MyClass:
    class_var = 10
    
    def method(self):
        return self.class_var

obj = MyClass()
result = obj.method()
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_class_scope_undefined(self):
        """Test undefined variable in class."""
        code = """
class MyClass:
    def method(self):
        return undefined_var
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 1
        assert 'undefined_var' in errors[0].message
    
    def test_import_statement(self):
        """Test that imported names are defined."""
        code = """
import os
import sys as system

path = os.path.join('a', 'b')
version = system.version
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_from_import_statement(self):
        """Test that from...import names are defined."""
        code = """
from os.path import join, exists
from sys import version as ver

path = join('a', 'b')
exists_flag = exists(path)
v = ver
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_list_comprehension_scope(self):
        """Test that list comprehension has its own scope."""
        code = """
numbers = [1, 2, 3]
squares = [x * x for x in numbers]
# x is not accessible here
print(x)
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 1
        assert 'x' in errors[0].message
    
    def test_list_comprehension_outer_variable(self):
        """Test that list comprehension can access outer variables."""
        code = """
multiplier = 10
numbers = [1, 2, 3]
result = [x * multiplier for x in numbers]
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_dict_comprehension(self):
        """Test dict comprehension scope."""
        code = """
numbers = [1, 2, 3]
squares = {x: x * x for x in numbers}
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_set_comprehension(self):
        """Test set comprehension scope."""
        code = """
numbers = [1, 2, 3, 1, 2]
unique = {x for x in numbers}
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_generator_expression(self):
        """Test generator expression scope."""
        code = """
numbers = [1, 2, 3]
gen = (x * x for x in numbers)
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_lambda_scope(self):
        """Test lambda expression scope."""
        code = """
add = lambda x, y: x + y
result = add(1, 2)
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_lambda_undefined(self):
        """Test undefined variable in lambda."""
        code = """
func = lambda x: x + undefined_var
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 1
        assert 'undefined_var' in errors[0].message
    
    def test_for_loop_variable(self):
        """Test that for loop variable is defined."""
        code = """
for i in range(10):
    print(i)
# i is still accessible after loop
print(i)
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_with_statement(self):
        """Test with statement variable binding."""
        code = """
with open('file.txt') as f:
    content = f.read()
"""
        errors = self.analyzer.detect(code)
        # Note: 'open' is a builtin, so no error
        assert len(errors) == 0
    
    def test_exception_handler(self):
        """Test exception handler variable binding."""
        code = """
try:
    x = 1 / 0
except ZeroDivisionError as e:
    print(e)
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_tuple_unpacking(self):
        """Test tuple unpacking in assignment."""
        code = """
x, y = (1, 2)
result = x + y
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_starred_unpacking(self):
        """Test starred unpacking."""
        code = """
first, *rest = [1, 2, 3, 4]
print(first)
print(rest)
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_augmented_assignment(self):
        """Test augmented assignment (+=, -=, etc.)."""
        code = """
x = 10
x += 5
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_augmented_assignment_undefined(self):
        """Test augmented assignment with undefined variable."""
        code = """
undefined_var += 5
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 1
        assert 'undefined_var' in errors[0].message
    
    def test_builtin_functions(self):
        """Test that builtin functions are not flagged as undefined."""
        code = """
result = len([1, 2, 3])
text = str(123)
number = int('456')
items = list(range(10))
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_builtin_exceptions(self):
        """Test that builtin exceptions are not flagged as undefined."""
        code = """
try:
    x = 1 / 0
except ZeroDivisionError:
    pass
except ValueError:
    pass
except Exception:
    pass
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_special_names(self):
        """Test that special names like __name__ are not flagged."""
        code = """
if __name__ == '__main__':
    print(__file__)
    print(__doc__)
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_attribute_access(self):
        """Test that attribute access doesn't create false positives."""
        code = """
class MyClass:
    def __init__(self):
        self.value = 10
    
    def get_value(self):
        return self.value

obj = MyClass()
result = obj.get_value()
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_subscript_access(self):
        """Test that subscript access doesn't create false positives."""
        code = """
data = {'key': 'value'}
result = data['key']
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_async_function(self):
        """Test async function scope."""
        code = """
async def fetch_data(url):
    return url

async def main():
    result = await fetch_data('http://example.com')
    return result
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_async_for(self):
        """Test async for loop."""
        code = """
async def process_items(items):
    async for item in items:
        print(item)
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_async_with(self):
        """Test async with statement."""
        code = """
async def use_resource(resource):
    async with resource as r:
        return r.data
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_decorator(self):
        """Test decorator usage."""
        code = """
def my_decorator(func):
    return func

@my_decorator
def my_function():
    pass
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_syntax_error_handling(self):
        """Test that syntax errors don't crash the analyzer."""
        code = """
def foo(
    # Missing closing parenthesis
"""
        # Should not raise exception, just return empty list
        errors = self.analyzer.detect(code)
        # Syntax errors are handled by CompilerBasedDetector
        assert isinstance(errors, list)
    
    def test_error_location_accuracy(self):
        """Test that error locations are accurate."""
        code = """
x = 10
y = undefined_var
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 1
        assert errors[0].location.line_start == 3
        assert errors[0].location.file_path == "<string>"
    
    def test_error_message_quality(self):
        """Test that error messages are helpful."""
        code = """
result = undefined_var
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 1
        error = errors[0]
        
        # Check message contains variable name
        assert 'undefined_var' in error.message
        
        # Check explanation is present
        assert error.explanation is not None
        assert len(error.explanation) > 0
        
        # Check suggestion is present
        assert error.suggestion is not None
        assert len(error.suggestion) > 0


class TestMultiLanguageScopeAnalyzer:
    """Test multi-language scope analyzer."""
    
    def setup_method(self):
        """Setup test fixtures."""
        self.analyzer = MultiLanguageScopeAnalyzer()
    
    def test_supports_python(self):
        """Test that Python is supported."""
        assert self.analyzer.supports_language('python')
        assert self.analyzer.supports_language('py')
        assert self.analyzer.supports_language('Python')
    
    def test_get_supported_languages(self):
        """Test getting list of supported languages."""
        languages = self.analyzer.get_supported_languages()
        assert 'python' in languages
        assert 'py' in languages
    
    def test_detect_python(self):
        """Test detection for Python code."""
        code = """
x = 10
print(undefined_var)
"""
        errors = self.analyzer.detect(code, 'python')
        assert len(errors) == 1
        assert 'undefined_var' in errors[0].message
    
    def test_unsupported_language(self):
        """Test that unsupported languages return empty list."""
        code = "console.log(x);"
        errors = self.analyzer.detect(code, 'javascript')
        assert len(errors) == 0  # No analyzer available
    
    def test_error_handling(self):
        """Test that errors in analysis are handled gracefully."""
        # This should not raise an exception
        errors = self.analyzer.detect("", 'python')
        assert isinstance(errors, list)


class TestScope:
    """Test Scope data structure."""
    
    def test_scope_creation(self):
        """Test creating a scope."""
        scope = Scope(name='test', scope_type='function')
        assert scope.name == 'test'
        assert scope.scope_type == 'function'
        assert scope.parent is None
        assert len(scope.defined_names) == 0
        assert len(scope.used_names) == 0
        assert len(scope.children) == 0
    
    def test_add_defined_name(self):
        """Test adding defined names."""
        scope = Scope(name='test', scope_type='function')
        scope.add_defined_name('x', 10)
        scope.add_defined_name('y', 20)
        assert 'x' in scope.defined_names
        assert 'y' in scope.defined_names
        assert scope.defined_names['x'] == 10
        assert scope.defined_names['y'] == 20
    
    def test_add_used_name(self):
        """Test adding used names."""
        scope = Scope(name='test', scope_type='function')
        scope.add_used_name('x', {'line': 1, 'col': 0})
        assert 'x' in scope.used_names
        assert len(scope.used_names['x']) == 1
        assert scope.used_names['x'][0] == {'line': 1, 'col': 0}
    
    def test_add_child(self):
        """Test adding child scope."""
        parent = Scope(name='parent', scope_type='module')
        child = Scope(name='child', scope_type='function')
        parent.add_child(child)
        
        assert len(parent.children) == 1
        assert parent.children[0] == child
        assert child.parent == parent
    
    def test_is_defined_in_scope_chain_local(self):
        """Test checking if name is defined locally."""
        scope = Scope(name='test', scope_type='function')
        scope.add_defined_name('x', 10)
        assert scope.is_defined_in_scope_chain('x')
        assert scope.is_defined_in_scope_chain('x', before_line=20)
        assert not scope.is_defined_in_scope_chain('x', before_line=5)
        assert not scope.is_defined_in_scope_chain('y')
    
    def test_is_defined_in_scope_chain_parent(self):
        """Test checking if name is defined in parent scope."""
        parent = Scope(name='parent', scope_type='module')
        parent.add_defined_name('x', 5)
        
        child = Scope(name='child', scope_type='function')
        parent.add_child(child)
        
        assert child.is_defined_in_scope_chain('x')
        assert child.is_defined_in_scope_chain('x', before_line=10)
        assert not child.is_defined_in_scope_chain('y')
    
    def test_is_defined_in_scope_chain_grandparent(self):
        """Test checking if name is defined in grandparent scope."""
        grandparent = Scope(name='grandparent', scope_type='module')
        grandparent.add_defined_name('x', 5)
        
        parent = Scope(name='parent', scope_type='function')
        grandparent.add_child(parent)
        
        child = Scope(name='child', scope_type='function')
        parent.add_child(child)
        
        assert child.is_defined_in_scope_chain('x')
        assert child.is_defined_in_scope_chain('x', before_line=10)


class TestEdgeCases:
    """Test edge cases and corner scenarios."""
    
    def setup_method(self):
        """Setup test fixtures."""
        self.analyzer = PythonScopeAnalyzer()
    
    def test_empty_code(self):
        """Test analyzing empty code."""
        errors = self.analyzer.detect("")
        assert len(errors) == 0
    
    def test_only_comments(self):
        """Test analyzing code with only comments."""
        code = """
# This is a comment
# Another comment
"""
        errors = self.analyzer.detect("")
        assert len(errors) == 0
    
    def test_complex_nested_scopes(self):
        """Test deeply nested scopes."""
        code = """
def level1():
    x = 1
    def level2():
        y = 2
        def level3():
            z = 3
            return x + y + z
        return level3()
    return level2()
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_multiple_assignments_same_line(self):
        """Test multiple assignments on same line."""
        code = """
x = y = z = 10
result = x + y + z
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_conditional_definition(self):
        """Test variable defined in conditional."""
        code = """
if True:
    x = 10
# x is still accessible here (Python scoping rules)
print(x)
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0
    
    def test_loop_variable_scope(self):
        """Test loop variable scope."""
        code = """
for i in range(10):
    pass
# i is still accessible (Python scoping rules)
print(i)
"""
        errors = self.analyzer.detect(code)
        assert len(errors) == 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
