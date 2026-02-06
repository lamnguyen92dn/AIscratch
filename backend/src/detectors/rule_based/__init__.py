"""
Rule-based error detectors for 100% accurate detection.

This package contains compiler-based and static analysis detectors that achieve
100% accuracy for deterministic error types like syntax errors and type errors.
"""

from .compiler_based import (
    CompilerBasedDetector,
    PythonCompilerDetector,
    JavaScriptTypeScriptDetector,
    JavaCompilerDetector,
    MultiLanguageCompilerDetector
)

from .type_checker import (
    StaticTypeChecker,
    MypyTypeChecker,
    TypeScriptTypeChecker,
    MultiLanguageTypeChecker
)

__all__ = [
    'CompilerBasedDetector',
    'PythonCompilerDetector',
    'JavaScriptTypeScriptDetector',
    'JavaCompilerDetector',
    'MultiLanguageCompilerDetector',
    'StaticTypeChecker',
    'MypyTypeChecker',
    'TypeScriptTypeChecker',
    'MultiLanguageTypeChecker',
]
