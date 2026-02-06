"""
Code Parser module for parsing code and generating ASTs.

This module provides functionality to:
- Detect programming languages
- Generate Abstract Syntax Trees (AST) for 10+ languages
- Extract features from code for ML processing
- Handle parsing errors gracefully
"""

import ast
import logging
import json
from typing import Dict, Any, Optional, List, Set
from pathlib import Path
import re

# Import astroid for Python parsing
import astroid

from src.models.project import CodeFile


logger = logging.getLogger(__name__)


# Language detection patterns
LANGUAGE_PATTERNS = {
    'python': {
        'extensions': ['.py', '.pyw', '.pyi'],
        'keywords': ['def ', 'class ', 'import ', 'from ', '__init__', 'self.'],
        'shebang': ['#!/usr/bin/env python', '#!/usr/bin/python']
    },
    'javascript': {
        'extensions': ['.js', '.mjs', '.cjs'],
        'keywords': ['function ', 'const ', 'let ', 'var ', '=>', 'require(', 'export '],
        'shebang': ['#!/usr/bin/env node', '#!/usr/bin/node']
    },
    'typescript': {
        'extensions': ['.ts', '.tsx'],
        'keywords': ['interface ', 'type ', ': string', ': number', 'implements ', 'extends '],
        'shebang': []
    },
    'java': {
        'extensions': ['.java'],
        'keywords': ['public class ', 'private ', 'protected ', 'package ', 'import java.'],
        'shebang': []
    },
    'cpp': {
        'extensions': ['.cpp', '.cc', '.cxx', '.hpp', '.h'],
        'keywords': ['#include ', 'namespace ', 'std::', 'template<', 'class ', 'struct '],
        'shebang': []
    },
    'csharp': {
        'extensions': ['.cs'],
        'keywords': ['using System', 'namespace ', 'public class ', 'private ', 'protected '],
        'shebang': []
    },
    'go': {
        'extensions': ['.go'],
        'keywords': ['package ', 'func ', 'import ', 'type ', 'struct ', 'interface '],
        'shebang': []
    },
    'rust': {
        'extensions': ['.rs'],
        'keywords': ['fn ', 'let ', 'mut ', 'impl ', 'trait ', 'use ', 'pub '],
        'shebang': []
    },
    'php': {
        'extensions': ['.php', '.phtml'],
        'keywords': ['<?php', 'function ', '$_GET', '$_POST', 'namespace ', 'use '],
        'shebang': ['#!/usr/bin/env php', '#!/usr/bin/php']
    },
    'ruby': {
        'extensions': ['.rb', '.rake'],
        'keywords': ['def ', 'class ', 'module ', 'require ', 'end', 'do |'],
        'shebang': ['#!/usr/bin/env ruby', '#!/usr/bin/ruby']
    }
}


class ParsingError(Exception):
    """Raised when code parsing fails."""
    pass


class CodeParser:
    """
    Parses code files and generates Abstract Syntax Trees.
    
    Supports 10+ programming languages:
    - Python, JavaScript, TypeScript
    - Java, C++, C#
    - Go, Rust, PHP, Ruby
    """
    
    def __init__(self):
        """Initialize CodeParser with language-specific parsers."""
        self.supported_languages = set(LANGUAGE_PATTERNS.keys())
        logger.info(f"CodeParser initialized with support for: {', '.join(sorted(self.supported_languages))}")
    
    def detect_language(self, file_path: str, content: Optional[str] = None) -> str:
        """
        Detect programming language from file path and optionally content.
        
        Args:
            file_path: Path to the file
            content: Optional file content for content-based detection
        
        Returns:
            Language identifier string (e.g., 'python', 'javascript')
        """
        # First try extension-based detection
        ext = Path(file_path).suffix.lower()
        
        for lang, patterns in LANGUAGE_PATTERNS.items():
            if ext in patterns['extensions']:
                logger.debug(f"Detected language '{lang}' from extension '{ext}'")
                return lang
        
        # If content is provided, try content-based detection
        if content:
            return self._detect_language_from_content(content, file_path)
        
        logger.warning(f"Could not detect language for: {file_path}")
        return 'unknown'
    
    def _detect_language_from_content(self, content: str, file_path: str) -> str:
        """
        Detect language from file content using keywords and patterns.
        
        Args:
            content: File content
            file_path: File path for logging
        
        Returns:
            Language identifier
        """
        # Check shebang line
        lines = content.split('\n')
        if lines and lines[0].startswith('#!'):
            shebang = lines[0].lower()
            for lang, patterns in LANGUAGE_PATTERNS.items():
                for shebang_pattern in patterns['shebang']:
                    if shebang_pattern.lower() in shebang:
                        logger.debug(f"Detected language '{lang}' from shebang")
                        return lang
        
        # Count keyword matches for each language
        scores = {}
        content_lower = content.lower()
        
        for lang, patterns in LANGUAGE_PATTERNS.items():
            score = 0
            for keyword in patterns['keywords']:
                if keyword.lower() in content_lower:
                    score += 1
            scores[lang] = score
        
        # Return language with highest score
        if scores:
            best_lang = max(scores, key=scores.get)
            if scores[best_lang] > 0:
                logger.debug(f"Detected language '{best_lang}' from content analysis")
                return best_lang
        
        logger.warning(f"Could not detect language from content: {file_path}")
        return 'unknown'
    
    def parse_file(self, file_path: str, language: str, content: str) -> Dict[str, Any]:
        """
        Parse a code file and generate its AST.
        
        Args:
            file_path: Path to the file
            language: Programming language
            content: Source code content
        
        Returns:
            Dictionary containing AST representation
        
        Raises:
            ParsingError: If parsing fails critically
        """
        logger.debug(f"Parsing file: {file_path} (language: {language})")
        
        try:
            if language == 'python':
                return self._parse_python(content, file_path)
            elif language in ['javascript', 'typescript']:
                return self._parse_javascript_typescript(content, file_path, language)
            elif language == 'java':
                return self._parse_java(content, file_path)
            elif language == 'cpp':
                return self._parse_cpp(content, file_path)
            elif language == 'csharp':
                return self._parse_csharp(content, file_path)
            elif language == 'go':
                return self._parse_go(content, file_path)
            elif language == 'rust':
                return self._parse_rust(content, file_path)
            elif language == 'php':
                return self._parse_php(content, file_path)
            elif language == 'ruby':
                return self._parse_ruby(content, file_path)
            else:
                logger.warning(f"No parser available for language: {language}")
                return self._create_basic_ast(content, file_path, language)
        
        except SyntaxError as e:
            # Syntax errors are expected and should be recorded, not raised
            logger.info(f"Syntax error in {file_path}: {e}")
            return self._create_error_ast(str(e), file_path, language, 'syntax_error')
        
        except Exception as e:
            # Other errors should be logged but not crash the parser
            logger.error(f"Unexpected error parsing {file_path}: {e}", exc_info=True)
            return self._create_error_ast(str(e), file_path, language, 'parsing_error')
    
    def _parse_python(self, content: str, file_path: str) -> Dict[str, Any]:
        """
        Parse Python code using astroid for enhanced AST.
        
        Args:
            content: Python source code
            file_path: File path for error reporting
        
        Returns:
            AST dictionary
        """
        try:
            # Use astroid for better Python parsing
            module = astroid.parse(content, path=file_path)
            
            # Extract key information
            ast_dict = {
                'type': 'Module',
                'language': 'python',
                'file_path': file_path,
                'functions': self._extract_python_functions(module),
                'classes': self._extract_python_classes(module),
                'imports': self._extract_python_imports(module),
                'variables': self._extract_python_variables(module),
                'complexity': self._calculate_complexity(module),
                'lines_of_code': len(content.split('\n')),
                'has_errors': False
            }
            
            return ast_dict
        
        except astroid.AstroidSyntaxError as e:
            # Syntax error - return error AST
            # Extract line number from error message if available
            error_msg = str(e)
            line_num = None
            # Try to extract line number from error message
            import re
            match = re.search(r'line (\d+)', error_msg)
            if match:
                line_num = int(match.group(1))
            
            error_text = f"Python syntax error{f' at line {line_num}' if line_num else ''}: {error_msg}"
            raise SyntaxError(error_text)
        
        except Exception as e:
            logger.error(f"Error parsing Python file {file_path}: {e}")
            raise ParsingError(f"Failed to parse Python: {e}")
    
    def _extract_python_functions(self, module: astroid.Module) -> List[Dict[str, Any]]:
        """Extract function definitions from Python AST (module-level only, not methods)."""
        functions = []
        
        # Only get top-level functions, not methods inside classes
        for node in module.body:
            if isinstance(node, (astroid.FunctionDef, astroid.AsyncFunctionDef)):
                func_info = {
                    'name': node.name,
                    'line_start': node.lineno,
                    'line_end': node.end_lineno or node.lineno,
                    'args': [arg.name for arg in node.args.args],
                    'decorators': [d.as_string() for d in node.decorators.nodes] if node.decorators else [],
                    'is_async': isinstance(node, astroid.AsyncFunctionDef),
                    'docstring': node.doc_node.value if node.doc_node else None
                }
                functions.append(func_info)
        
        return functions
    
    def _extract_python_classes(self, module: astroid.Module) -> List[Dict[str, Any]]:
        """Extract class definitions from Python AST."""
        classes = []
        
        for node in module.nodes_of_class(astroid.ClassDef):
            class_info = {
                'name': node.name,
                'line_start': node.lineno,
                'line_end': node.end_lineno or node.lineno,
                'bases': [base.as_string() for base in node.bases],
                'methods': [m.name for m in node.methods()],
                'decorators': [d.as_string() for d in node.decorators.nodes] if node.decorators else [],
                'docstring': node.doc_node.value if node.doc_node else None
            }
            classes.append(class_info)
        
        return classes
    
    def _extract_python_imports(self, module: astroid.Module) -> List[Dict[str, Any]]:
        """Extract import statements from Python AST."""
        imports = []
        
        # Regular imports
        for node in module.nodes_of_class(astroid.Import):
            for name, alias in node.names:
                imports.append({
                    'type': 'import',
                    'module': name,
                    'alias': alias,
                    'line': node.lineno
                })
        
        # From imports - each imported name is a separate import
        for node in module.nodes_of_class(astroid.ImportFrom):
            # If importing multiple names, count as one import statement
            imports.append({
                'type': 'from_import',
                'module': node.modname,
                'names': [name for name, alias in node.names],
                'line': node.lineno
            })
        
        return imports
    
    def _extract_python_variables(self, module: astroid.Module) -> List[Dict[str, Any]]:
        """Extract variable assignments from Python AST."""
        variables = []
        
        for node in module.nodes_of_class(astroid.Assign):
            for target in node.targets:
                if isinstance(target, astroid.AssignName):
                    variables.append({
                        'name': target.name,
                        'line': node.lineno,
                        'scope': 'module'
                    })
        
        return variables
    
    def _calculate_complexity(self, module: astroid.Module) -> int:
        """
        Calculate cyclomatic complexity of the module.
        
        Simplified complexity calculation based on control flow statements.
        """
        complexity = 1  # Base complexity
        
        # Count decision points
        decision_nodes = (
            astroid.If, astroid.While, astroid.For,
            astroid.ExceptHandler, astroid.With,
            astroid.BoolOp, astroid.Compare
        )
        
        for node in module.nodes_of_class(decision_nodes):
            complexity += 1
        
        return complexity
    
    def _parse_javascript_typescript(self, content: str, file_path: str, language: str) -> Dict[str, Any]:
        """
        Parse JavaScript/TypeScript code.
        
        Note: This is a simplified parser. For production, consider using
        tree-sitter or esprima for full AST parsing.
        """
        # Basic pattern-based parsing for JavaScript/TypeScript
        ast_dict = {
            'type': 'Module',
            'language': language,
            'file_path': file_path,
            'functions': self._extract_js_functions(content),
            'classes': self._extract_js_classes(content),
            'imports': self._extract_js_imports(content),
            'exports': self._extract_js_exports(content),
            'lines_of_code': len(content.split('\n')),
            'has_errors': False
        }
        
        return ast_dict
    
    def _extract_js_functions(self, content: str) -> List[Dict[str, Any]]:
        """Extract function definitions from JavaScript/TypeScript."""
        functions = []
        
        # Pattern for function declarations
        func_pattern = r'(?:async\s+)?(?:function\s+(\w+)|(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?(?:function|\([^)]*\)\s*=>))'
        
        for match in re.finditer(func_pattern, content):
            func_name = match.group(1) or match.group(2)
            line_num = content[:match.start()].count('\n') + 1
            
            functions.append({
                'name': func_name,
                'line_start': line_num,
                'type': 'function'
            })
        
        return functions
    
    def _extract_js_classes(self, content: str) -> List[Dict[str, Any]]:
        """Extract class definitions from JavaScript/TypeScript."""
        classes = []
        
        # Pattern for class declarations
        class_pattern = r'class\s+(\w+)(?:\s+extends\s+(\w+))?'
        
        for match in re.finditer(class_pattern, content):
            class_name = match.group(1)
            extends = match.group(2)
            line_num = content[:match.start()].count('\n') + 1
            
            classes.append({
                'name': class_name,
                'line_start': line_num,
                'extends': extends
            })
        
        return classes
    
    def _extract_js_imports(self, content: str) -> List[Dict[str, Any]]:
        """Extract import statements from JavaScript/TypeScript."""
        imports = []
        
        # ES6 imports
        import_pattern = r'import\s+(?:{[^}]+}|[\w*]+)\s+from\s+[\'"]([^\'"]+)[\'"]'
        for match in re.finditer(import_pattern, content):
            line_num = content[:match.start()].count('\n') + 1
            imports.append({
                'module': match.group(1),
                'line': line_num,
                'type': 'es6_import'
            })
        
        # CommonJS requires
        require_pattern = r'require\([\'"]([^\'"]+)[\'"]\)'
        for match in re.finditer(require_pattern, content):
            line_num = content[:match.start()].count('\n') + 1
            imports.append({
                'module': match.group(1),
                'line': line_num,
                'type': 'commonjs_require'
            })
        
        return imports
    
    def _extract_js_exports(self, content: str) -> List[Dict[str, Any]]:
        """Extract export statements from JavaScript/TypeScript."""
        exports = []
        
        # Export patterns
        export_pattern = r'export\s+(?:default\s+)?(?:class|function|const|let|var)?\s*(\w+)?'
        
        for match in re.finditer(export_pattern, content):
            name = match.group(1) or 'default'
            line_num = content[:match.start()].count('\n') + 1
            
            exports.append({
                'name': name,
                'line': line_num
            })
        
        return exports
    
    def _parse_java(self, content: str, file_path: str) -> Dict[str, Any]:
        """Parse Java code using pattern matching."""
        return self._create_pattern_based_ast(content, file_path, 'java', {
            'class_pattern': r'(?:public|private|protected)?\s*class\s+(\w+)',
            'method_pattern': r'(?:public|private|protected)?\s+(?:static\s+)?[\w<>\[\]]+\s+(\w+)\s*\([^)]*\)',
            'import_pattern': r'import\s+([\w.]+);'
        })
    
    def _parse_cpp(self, content: str, file_path: str) -> Dict[str, Any]:
        """Parse C++ code using pattern matching."""
        return self._create_pattern_based_ast(content, file_path, 'cpp', {
            'class_pattern': r'class\s+(\w+)',
            'function_pattern': r'[\w:<>*&]+\s+(\w+)\s*\([^)]*\)\s*(?:const)?\s*{',
            'include_pattern': r'#include\s+[<"]([^>"]+)[>"]'
        })
    
    def _parse_csharp(self, content: str, file_path: str) -> Dict[str, Any]:
        """Parse C# code using pattern matching."""
        return self._create_pattern_based_ast(content, file_path, 'csharp', {
            'class_pattern': r'(?:public|private|protected|internal)?\s*class\s+(\w+)',
            'method_pattern': r'(?:public|private|protected|internal)?\s+(?:static\s+)?[\w<>\[\]]+\s+(\w+)\s*\([^)]*\)',
            'using_pattern': r'using\s+([\w.]+);'
        })
    
    def _parse_go(self, content: str, file_path: str) -> Dict[str, Any]:
        """Parse Go code using pattern matching."""
        return self._create_pattern_based_ast(content, file_path, 'go', {
            'function_pattern': r'func\s+(?:\([^)]+\)\s+)?(\w+)\s*\(',
            'struct_pattern': r'type\s+(\w+)\s+struct',
            'import_pattern': r'import\s+"([^"]+)"'
        })
    
    def _parse_rust(self, content: str, file_path: str) -> Dict[str, Any]:
        """Parse Rust code using pattern matching."""
        return self._create_pattern_based_ast(content, file_path, 'rust', {
            'function_pattern': r'fn\s+(\w+)\s*\(',
            'struct_pattern': r'struct\s+(\w+)',
            'use_pattern': r'use\s+([\w:]+);'
        })
    
    def _parse_php(self, content: str, file_path: str) -> Dict[str, Any]:
        """Parse PHP code using pattern matching."""
        return self._create_pattern_based_ast(content, file_path, 'php', {
            'class_pattern': r'class\s+(\w+)',
            'function_pattern': r'function\s+(\w+)\s*\(',
            'use_pattern': r'use\s+([\w\\]+);'
        })
    
    def _parse_ruby(self, content: str, file_path: str) -> Dict[str, Any]:
        """Parse Ruby code using pattern matching."""
        return self._create_pattern_based_ast(content, file_path, 'ruby', {
            'class_pattern': r'class\s+(\w+)',
            'method_pattern': r'def\s+(\w+)',
            'require_pattern': r'require\s+[\'"]([^\'"]+)[\'"]'
        })
    
    def _create_pattern_based_ast(
        self,
        content: str,
        file_path: str,
        language: str,
        patterns: Dict[str, str]
    ) -> Dict[str, Any]:
        """
        Create AST using regex pattern matching.
        
        This is a fallback for languages without full parser support.
        """
        ast_dict = {
            'type': 'Module',
            'language': language,
            'file_path': file_path,
            'lines_of_code': len(content.split('\n')),
            'has_errors': False,
            'elements': {}
        }
        
        # Extract elements based on patterns
        for element_type, pattern in patterns.items():
            matches = []
            for match in re.finditer(pattern, content):
                line_num = content[:match.start()].count('\n') + 1
                matches.append({
                    'name': match.group(1) if match.groups() else 'anonymous',
                    'line': line_num
                })
            
            ast_dict['elements'][element_type.replace('_pattern', '')] = matches
        
        return ast_dict
    
    def _create_basic_ast(self, content: str, file_path: str, language: str) -> Dict[str, Any]:
        """Create a basic AST with minimal information."""
        return {
            'type': 'Module',
            'language': language,
            'file_path': file_path,
            'lines_of_code': len(content.split('\n')),
            'has_errors': False,
            'note': 'Basic AST - full parsing not available for this language'
        }
    
    def _create_error_ast(
        self,
        error_message: str,
        file_path: str,
        language: str,
        error_type: str
    ) -> Dict[str, Any]:
        """Create an AST representing a parsing error."""
        return {
            'type': 'ErrorModule',
            'language': language,
            'file_path': file_path,
            'has_errors': True,
            'error_type': error_type,
            'error_message': error_message,
            'lines_of_code': 0
        }
    
    def extract_features(self, ast: Dict[str, Any], content: str) -> Dict[str, Any]:
        """
        Extract features from AST for ML processing.
        
        Args:
            ast: AST dictionary
            content: Source code content
        
        Returns:
            Dictionary of extracted features
        """
        features = {
            'language': ast.get('language', 'unknown'),
            'lines_of_code': ast.get('lines_of_code', 0),
            'has_syntax_errors': ast.get('has_errors', False),
        }
        
        # Language-specific feature extraction
        if ast.get('language') == 'python':
            features.update({
                'num_functions': len(ast.get('functions', [])),
                'num_classes': len(ast.get('classes', [])),
                'num_imports': len(ast.get('imports', [])),
                'num_variables': len(ast.get('variables', [])),
                'complexity': ast.get('complexity', 1),
                'has_async': any(f.get('is_async', False) for f in ast.get('functions', [])),
                'has_decorators': any(f.get('decorators', []) for f in ast.get('functions', [])),
            })
        
        elif ast.get('language') in ['javascript', 'typescript']:
            features.update({
                'num_functions': len(ast.get('functions', [])),
                'num_classes': len(ast.get('classes', [])),
                'num_imports': len(ast.get('imports', [])),
                'num_exports': len(ast.get('exports', [])),
            })
        
        else:
            # Generic features for other languages
            elements = ast.get('elements', {})
            features.update({
                'num_classes': len(elements.get('class', [])),
                'num_functions': len(elements.get('function', [])) + len(elements.get('method', [])),
                'num_imports': len(elements.get('import', [])) + len(elements.get('use', [])) + len(elements.get('require', [])),
            })
        
        # Code metrics
        features.update(self._calculate_code_metrics(content))
        
        return features
    
    def _calculate_code_metrics(self, content: str) -> Dict[str, Any]:
        """Calculate basic code metrics."""
        lines = content.split('\n')
        
        # Count different types of lines
        code_lines = 0
        comment_lines = 0
        blank_lines = 0
        
        for line in lines:
            stripped = line.strip()
            if not stripped:
                blank_lines += 1
            elif stripped.startswith('#') or stripped.startswith('//'):
                comment_lines += 1
            else:
                code_lines += 1
        
        # Calculate comment ratio as comments / (comments + code)
        total_meaningful_lines = code_lines + comment_lines
        comment_ratio = comment_lines / max(total_meaningful_lines, 1)
        
        return {
            'total_lines': len(lines),
            'code_lines': code_lines,
            'comment_lines': comment_lines,
            'blank_lines': blank_lines,
            'comment_ratio': comment_ratio,
            'avg_line_length': sum(len(line) for line in lines) / max(len(lines), 1)
        }
    
    def parse_project(self, code_files: List[CodeFile]) -> List[CodeFile]:
        """
        Parse all files in a project and populate AST and features.
        
        Args:
            code_files: List of CodeFile objects
        
        Returns:
            List of CodeFile objects with AST and features populated
        """
        logger.info(f"Parsing {len(code_files)} files...")
        
        parsed_files = []
        success_count = 0
        error_count = 0
        
        for code_file in code_files:
            try:
                # Parse file and generate AST
                ast_dict = self.parse_file(
                    code_file.path,
                    code_file.language,
                    code_file.content
                )
                
                # Extract features
                features = self.extract_features(ast_dict, code_file.content)
                
                # Update code file
                code_file.ast = ast_dict
                code_file.features = features
                
                parsed_files.append(code_file)
                
                if ast_dict.get('has_errors'):
                    error_count += 1
                else:
                    success_count += 1
                
            except Exception as e:
                logger.error(f"Failed to parse {code_file.path}: {e}")
                error_count += 1
                # Still add the file, but without AST/features
                parsed_files.append(code_file)
        
        logger.info(
            f"Parsing complete: {success_count} successful, "
            f"{error_count} with errors"
        )
        
        return parsed_files
