"""
Pytest configuration and shared fixtures
"""
import pytest


@pytest.fixture
def sample_python_code() -> str:
    """Sample Python code for testing"""
    return '''
def hello_world():
    print("Hello, World!")
    return True
'''


@pytest.fixture
def sample_javascript_code() -> str:
    """Sample JavaScript code for testing"""
    return '''
function helloWorld() {
    console.log("Hello, World!");
    return true;
}
'''
