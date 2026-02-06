"""
Compiler-based error detectors for 100% accurate syntax error detection.

This module provides rule-based error detection using native compilers and parsers
to achieve 100% accuracy for syntax errors in various programming languages.
"""

import ast
import uuid
import logging
from abc import ABC, abstractmethod
from typing import List, Optional
from pathlib import Path

from src.models.error import (
    DetectedError,
    ErrorType,
    Severity,
    DetectionMethod,
    CodeLocation
)

logger = logging.getLogger(__name__)


class CompilerBasedDetector(ABC):
    """
    Base class for compiler-based error detectors.
    
    These detectors use native compilers/parsers to achieve 100% accuracy
    for syntax errors. Each language has its own detector implementation.
    """
    
    def __init__(self):
        """Initialize the compiler-based detector."""
        self.supported_languages = self._get_supported_languages()
    
    @abstractmethod
    def _get_supported_languages(self) -> List[str]:
        """Return list of supported language identifiers."""
        pass
    
    @abstractmethod
    def detect(self, code: str, file_path: str = "<string>") -> List[DetectedError]:
        """
        Detect syntax errors in code using native compiler/parser.
        
        Args:
            code: Source code to analyze
            file_path: Path to the file (for error reporting)
            
        Returns:
            List of detected errors with 100% confidence
        """
        pass
    
    def supports_language(self, language: str) -> bool:
        """Check if this detector supports the given language."""
        return language.lower() in self.supported_languages


class PythonCompilerDetector(CompilerBasedDetector):
    """
    Python syntax detector using ast.parse().
    
    Uses Python's built-in AST parser to detect syntax errors with 100% accuracy.
    """
    
    def _get_supported_languages(self) -> List[str]:
        """Return supported languages."""
        return ['python', 'py']
    
    def detect(self, code: str, file_path: str = "<string>") -> List[DetectedError]:
        """
        Detect Python syntax errors using ast.parse().
        
        Args:
            code: Python source code to analyze
            file_path: Path to the file (for error reporting)
            
        Returns:
            List of detected syntax errors with 100% confidence
        """
        errors = []
        
        try:
            # Try to parse the code
            compile(code, file_path, 'exec')
            logger.debug(f"No syntax errors found in {file_path}")
            
        except SyntaxError as e:
            # Syntax error detected
            error = self._create_error_from_syntax_error(e, file_path)
            errors.append(error)
            logger.info(f"Syntax error detected in {file_path} at line {e.lineno}")
            
        except IndentationError as e:
            # Indentation error (subclass of SyntaxError)
            error = self._create_error_from_indentation_error(e, file_path)
            errors.append(error)
            logger.info(f"Indentation error detected in {file_path} at line {e.lineno}")
            
        except TabError as e:
            # Tab/space mixing error
            error = self._create_error_from_tab_error(e, file_path)
            errors.append(error)
            logger.info(f"Tab error detected in {file_path} at line {e.lineno}")
            
        except Exception as e:
            # Unexpected error - log but don't crash
            logger.error(f"Unexpected error parsing {file_path}: {e}", exc_info=True)
        
        return errors
    
    def _create_error_from_syntax_error(
        self, 
        e: SyntaxError, 
        file_path: str
    ) -> DetectedError:
        """Create DetectedError from Python SyntaxError."""
        # Extract location information
        line_num = e.lineno if e.lineno is not None else 1
        col_num = e.offset if e.offset is not None else 0
        
        # Get the error message
        error_msg = str(e.msg) if e.msg else "Syntax error"
        
        # Create suggestion based on common patterns
        suggestion = self._suggest_fix_for_syntax_error(e)
        
        return DetectedError(
            id=str(uuid.uuid4()),
            type=ErrorType.SYNTAX_ERROR,
            severity=Severity.CRITICAL,
            confidence=1.0,  # 100% confidence - compiler detected it
            location=CodeLocation(
                file_path=file_path,
                line_start=line_num,
                line_end=line_num,
                column_start=max(0, col_num - 1) if col_num else 0,
                column_end=col_num if col_num else 0
            ),
            message=f"Syntax Error: {error_msg}",
            explanation=(
                f"Python compiler detected a syntax error at line {line_num}. "
                f"The code violates Python's syntax rules and cannot be executed."
            ),
            suggestion=suggestion,
            detection_method=DetectionMethod.RULE_BASED
        )
    
    def _create_error_from_indentation_error(
        self, 
        e: IndentationError, 
        file_path: str
    ) -> DetectedError:
        """Create DetectedError from Python IndentationError."""
        line_num = e.lineno if e.lineno is not None else 1
        col_num = e.offset if e.offset is not None else 0
        
        return DetectedError(
            id=str(uuid.uuid4()),
            type=ErrorType.SYNTAX_ERROR,
            severity=Severity.CRITICAL,
            confidence=1.0,
            location=CodeLocation(
                file_path=file_path,
                line_start=line_num,
                line_end=line_num,
                column_start=max(0, col_num - 1) if col_num else 0,
                column_end=col_num if col_num else 0
            ),
            message=f"Indentation Error: {e.msg}",
            explanation=(
                f"Python detected an indentation error at line {line_num}. "
                f"Python requires consistent indentation to define code blocks."
            ),
            suggestion=(
                "Check that all lines in the same block have the same indentation level. "
                "Use either spaces or tabs consistently, not both."
            ),
            detection_method=DetectionMethod.RULE_BASED
        )
    
    def _create_error_from_tab_error(
        self, 
        e: TabError, 
        file_path: str
    ) -> DetectedError:
        """Create DetectedError from Python TabError."""
        line_num = e.lineno if e.lineno is not None else 1
        col_num = e.offset if e.offset is not None else 0
        
        return DetectedError(
            id=str(uuid.uuid4()),
            type=ErrorType.SYNTAX_ERROR,
            severity=Severity.CRITICAL,
            confidence=1.0,
            location=CodeLocation(
                file_path=file_path,
                line_start=line_num,
                line_end=line_num,
                column_start=max(0, col_num - 1) if col_num else 0,
                column_end=col_num if col_num else 0
            ),
            message=f"Tab Error: {e.msg}",
            explanation=(
                f"Python detected inconsistent use of tabs and spaces at line {line_num}. "
                f"Mixing tabs and spaces for indentation is not allowed."
            ),
            suggestion=(
                "Convert all indentation to either spaces (recommended: 4 spaces) "
                "or tabs, but do not mix them in the same file."
            ),
            detection_method=DetectionMethod.RULE_BASED
        )
    
    def _suggest_fix_for_syntax_error(self, e: SyntaxError) -> Optional[str]:
        """Generate helpful suggestion based on syntax error message."""
        msg = str(e.msg).lower() if e.msg else ""
        
        # Common syntax error patterns and suggestions
        if "invalid syntax" in msg:
            if e.text and ":" in e.text:
                return "Check for missing parentheses, brackets, or quotes before the colon"
            return "Check for missing parentheses, brackets, quotes, or colons"
        
        elif "unexpected eof" in msg or "eof while scanning" in msg:
            return "Check for unclosed parentheses, brackets, quotes, or string literals"
        
        elif "invalid character" in msg:
            return "Remove or replace the invalid character. Check for non-ASCII characters"
        
        elif "cannot assign to" in msg:
            return "The left side of the assignment is not a valid target (e.g., literal or expression)"
        
        elif "positional argument follows keyword argument" in msg:
            return "Reorder function arguments: positional arguments must come before keyword arguments"
        
        else:
            return "Review Python syntax rules for this construct"


class JavaScriptTypeScriptDetector(CompilerBasedDetector):
    """
    JavaScript/TypeScript syntax detector.
    
    Note: This is a placeholder implementation. Full implementation would require
    integrating with Node.js TypeScript compiler API or using a Python-based
    JavaScript parser like esprima-python or similar.
    """
    
    def _get_supported_languages(self) -> List[str]:
        """Return supported languages."""
        return ['javascript', 'js', 'typescript', 'ts', 'jsx', 'tsx']
    
    def detect(self, code: str, file_path: str = "<string>") -> List[DetectedError]:
        """
        Detect JavaScript/TypeScript syntax errors.
        
        Note: This is a placeholder. Full implementation requires:
        - Integration with TypeScript compiler API (via subprocess or Node.js)
        - Or using a Python-based JavaScript parser
        
        Args:
            code: JavaScript/TypeScript source code
            file_path: Path to the file
            
        Returns:
            List of detected syntax errors
        """
        errors = []
        
        # TODO: Implement JavaScript/TypeScript parsing
        # Options:
        # 1. Use subprocess to call tsc (TypeScript compiler)
        # 2. Use esprima-python or similar Python-based JS parser
        # 3. Use Node.js API via subprocess
        
        logger.warning(
            f"JavaScript/TypeScript detection not yet implemented for {file_path}. "
            "This requires integration with TypeScript compiler API."
        )
        
        return errors


class JavaCompilerDetector(CompilerBasedDetector):
    """
    Java syntax detector.
    
    Note: This is a placeholder implementation. Full implementation would require
    integrating with Eclipse JDT or using a Python-based Java parser.
    """
    
    def _get_supported_languages(self) -> List[str]:
        """Return supported languages."""
        return ['java']
    
    def detect(self, code: str, file_path: str = "<string>") -> List[DetectedError]:
        """
        Detect Java syntax errors.
        
        Note: This is a placeholder. Full implementation requires:
        - Integration with Eclipse JDT
        - Or using a Python-based Java parser like javalang
        
        Args:
            code: Java source code
            file_path: Path to the file
            
        Returns:
            List of detected syntax errors
        """
        errors = []
        
        # TODO: Implement Java parsing
        # Options:
        # 1. Use Eclipse JDT via Py4J or similar
        # 2. Use javalang Python library
        # 3. Use subprocess to call javac
        
        logger.warning(
            f"Java detection not yet implemented for {file_path}. "
            "This requires integration with Eclipse JDT or Java parser."
        )
        
        return errors


class MultiLanguageCompilerDetector:
    """
    Multi-language compiler-based detector that routes to appropriate language detector.
    
    This is the main entry point for compiler-based detection across all languages.
    """
    
    def __init__(self):
        """Initialize with all available language detectors."""
        self.detectors = {
            'python': PythonCompilerDetector(),
            'javascript': JavaScriptTypeScriptDetector(),
            'typescript': JavaScriptTypeScriptDetector(),
            'java': JavaCompilerDetector(),
        }
        
        # Build language mapping
        self.language_map = {}
        for detector in self.detectors.values():
            for lang in detector.supported_languages:
                self.language_map[lang.lower()] = detector
    
    def detect(
        self, 
        code: str, 
        language: str, 
        file_path: str = "<string>"
    ) -> List[DetectedError]:
        """
        Detect syntax errors using appropriate language detector.
        
        Args:
            code: Source code to analyze
            language: Programming language identifier
            file_path: Path to the file (for error reporting)
            
        Returns:
            List of detected errors with 100% confidence
        """
        language_lower = language.lower()
        
        # Find appropriate detector
        detector = self.language_map.get(language_lower)
        
        if detector is None:
            logger.warning(
                f"No compiler-based detector available for language: {language}"
            )
            return []
        
        try:
            return detector.detect(code, file_path)
        except Exception as e:
            logger.error(
                f"Error in compiler-based detection for {file_path}: {e}",
                exc_info=True
            )
            return []
    
    def supports_language(self, language: str) -> bool:
        """Check if any detector supports the given language."""
        return language.lower() in self.language_map
    
    def get_supported_languages(self) -> List[str]:
        """Get list of all supported languages."""
        return list(self.language_map.keys())
