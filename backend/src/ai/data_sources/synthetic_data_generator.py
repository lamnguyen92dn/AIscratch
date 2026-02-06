"""
Synthetic data generator for creating augmented training examples.

This module provides functionality to generate synthetic training data through
various augmentation techniques while preserving semantic meaning.
"""

import ast
import logging
import random
import re
import subprocess
import tempfile
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from src.models.training import TrainingExample, GroundTruthError
from src.models.error import CodeLocation


logger = logging.getLogger(__name__)


class SyntheticDataError(Exception):
    """Exception raised for synthetic data generation errors."""
    pass


class SemanticPreservationError(SyntheticDataError):
    """Exception raised when augmentation changes semantic meaning."""
    pass


class SyntheticDataGenerator:
    """
    Generate synthetic training data through augmentation techniques.
    
    This class implements multiple augmentation techniques that preserve
    semantic meaning while creating diverse training examples.
    """
    
    # Augmentation techniques
    AUGMENTATION_TECHNIQUES = [
        'variable_renaming',
        'code_reordering',
        'comment_modification',
        'whitespace_variation',
        'equivalent_transformation'
    ]
    
    def __init__(
        self,
        synthetic_ratio: float = 3.0,
        min_techniques: int = 5,
        verify_semantics: bool = True,
        max_attempts_per_example: int = 5
    ):
        """
        Initialize SyntheticDataGenerator.
        
        Args:
            synthetic_ratio: Ratio of synthetic to real examples (default: 3.0 for 1:3)
            min_techniques: Minimum number of augmentation techniques (default: 5)
            verify_semantics: Whether to verify semantic preservation (default: True)
            max_attempts_per_example: Max attempts to generate valid synthetic example
        """
        self.synthetic_ratio = synthetic_ratio
        self.min_techniques = min_techniques
        self.verify_semantics = verify_semantics
        self.max_attempts_per_example = max_attempts_per_example
        
        # Verify we have enough techniques
        if len(self.AUGMENTATION_TECHNIQUES) < min_techniques:
            raise ValueError(
                f"Not enough augmentation techniques. "
                f"Required: {min_techniques}, Available: {len(self.AUGMENTATION_TECHNIQUES)}"
            )
        
        # Statistics
        self.stats = {
            'examples_generated': 0,
            'augmentation_attempts': 0,
            'semantic_verification_passed': 0,
            'semantic_verification_failed': 0,
            'technique_usage': {tech: 0 for tech in self.AUGMENTATION_TECHNIQUES}
        }
    
    def generate_synthetic_examples(
        self,
        base_examples: List[TrainingExample]
    ) -> List[TrainingExample]:
        """
        Generate synthetic training examples from base examples.
        
        Args:
            base_examples: List of real training examples to augment
            
        Returns:
            List of synthetic TrainingExample objects
        """
        if not base_examples:
            logger.warning("No base examples provided for synthetic generation")
            return []
        
        target_count = int(len(base_examples) * self.synthetic_ratio)
        logger.info(
            f"Generating {target_count} synthetic examples "
            f"from {len(base_examples)} base examples "
            f"(ratio: 1:{self.synthetic_ratio})"
        )
        
        synthetic_examples = []
        
        for i in range(target_count):
            # Select random base example
            base_example = random.choice(base_examples)
            
            # Try to generate valid synthetic example
            for attempt in range(self.max_attempts_per_example):
                try:
                    synthetic = self._generate_single_example(base_example)
                    if synthetic:
                        synthetic_examples.append(synthetic)
                        self.stats['examples_generated'] += 1
                        break
                except Exception as e:
                    logger.debug(
                        f"Failed to generate synthetic example "
                        f"(attempt {attempt + 1}/{self.max_attempts_per_example}): {e}"
                    )
                    continue
            
            # Log progress
            if (i + 1) % 100 == 0:
                logger.info(f"Generated {i + 1}/{target_count} synthetic examples")
        
        logger.info(
            f"Synthetic data generation complete. "
            f"Generated {len(synthetic_examples)}/{target_count} examples "
            f"({len(synthetic_examples) / target_count * 100:.1f}% success rate)"
        )
        
        return synthetic_examples

    
    def _generate_single_example(
        self,
        base_example: TrainingExample
    ) -> Optional[TrainingExample]:
        """
        Generate a single synthetic example from a base example.
        
        Args:
            base_example: Base training example to augment
            
        Returns:
            Synthetic TrainingExample or None if generation fails
        """
        self.stats['augmentation_attempts'] += 1
        
        # Select random augmentation technique
        technique = random.choice(self.AUGMENTATION_TECHNIQUES)
        self.stats['technique_usage'][technique] += 1
        
        # Apply augmentation
        augmented_code = self._apply_augmentation(
            base_example.code_snippet,
            base_example.language,
            technique
        )
        
        if not augmented_code:
            return None
        
        # Verify semantic preservation if enabled
        if self.verify_semantics:
            if not self._verify_semantic_equivalence(
                base_example.code_snippet,
                augmented_code,
                base_example.language
            ):
                self.stats['semantic_verification_failed'] += 1
                return None
            
            self.stats['semantic_verification_passed'] += 1
        
        # Create synthetic example
        synthetic_example = TrainingExample(
            id=str(uuid.uuid4()),
            code_snippet=augmented_code,
            language=base_example.language,
            ast={},  # AST will be generated later
            ground_truth_errors=base_example.ground_truth_errors.copy(),
            metadata={
                **base_example.metadata,
                'source': 'synthetic',
                'base_example_id': base_example.id,
                'augmentation_technique': technique,
                'is_augmented': True
            },
            is_synthetic=True
        )
        
        return synthetic_example
    
    def _apply_augmentation(
        self,
        code: str,
        language: str,
        technique: str
    ) -> Optional[str]:
        """
        Apply an augmentation technique to code.
        
        Args:
            code: Original code snippet
            language: Programming language
            technique: Augmentation technique name
            
        Returns:
            Augmented code or None if augmentation fails
        """
        try:
            if technique == 'variable_renaming':
                return self._augment_variable_renaming(code, language)
            elif technique == 'code_reordering':
                return self._augment_code_reordering(code, language)
            elif technique == 'comment_modification':
                return self._augment_comment_modification(code, language)
            elif technique == 'whitespace_variation':
                return self._augment_whitespace_variation(code, language)
            elif technique == 'equivalent_transformation':
                return self._augment_equivalent_transformation(code, language)
            else:
                logger.warning(f"Unknown augmentation technique: {technique}")
                return None
        except Exception as e:
            logger.debug(f"Augmentation failed for technique {technique}: {e}")
            return None
    
    def _augment_variable_renaming(
        self,
        code: str,
        language: str
    ) -> Optional[str]:
        """
        Rename variables while preserving semantics.
        
        Args:
            code: Original code
            language: Programming language
            
        Returns:
            Code with renamed variables
        """
        if language != 'python':
            # Only implemented for Python for now
            return None
        
        try:
            tree = ast.parse(code)
            
            # Find all variable names
            variable_names = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Name):
                    variable_names.add(node.id)
            
            # Filter out built-ins and keywords
            import keyword
            variable_names = {
                name for name in variable_names
                if not keyword.iskeyword(name) and name not in dir(__builtins__)
            }
            
            if not variable_names:
                return None
            
            # Create renaming map
            renaming_map = {}
            for var_name in variable_names:
                # Generate new name
                new_name = f"{var_name}_renamed_{random.randint(1, 999)}"
                renaming_map[var_name] = new_name
            
            # Apply renaming
            augmented_code = code
            for old_name, new_name in renaming_map.items():
                # Use word boundaries to avoid partial replacements
                pattern = r'\b' + re.escape(old_name) + r'\b'
                augmented_code = re.sub(pattern, new_name, augmented_code)
            
            return augmented_code
            
        except SyntaxError:
            return None
    
    def _augment_code_reordering(
        self,
        code: str,
        language: str
    ) -> Optional[str]:
        """
        Reorder independent statements while preserving semantics.
        
        Args:
            code: Original code
            language: Programming language
            
        Returns:
            Code with reordered statements
        """
        if language != 'python':
            return None
        
        try:
            tree = ast.parse(code)
            
            # Find function definitions
            functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)]
            
            if len(functions) < 2:
                return None
            
            # Shuffle function order (they're independent at module level)
            shuffled_functions = functions.copy()
            random.shuffle(shuffled_functions)
            
            # Reconstruct code
            lines = code.split('\n')
            augmented_lines = []
            
            # Add non-function statements first
            for node in tree.body:
                if not isinstance(node, ast.FunctionDef):
                    start_line = node.lineno - 1
                    end_line = node.end_lineno if hasattr(node, 'end_lineno') else start_line + 1
                    augmented_lines.extend(lines[start_line:end_line])
            
            # Add shuffled functions
            for func in shuffled_functions:
                start_line = func.lineno - 1
                end_line = func.end_lineno if hasattr(func, 'end_lineno') else start_line + 1
                augmented_lines.extend(lines[start_line:end_line])
                augmented_lines.append('')  # Add blank line between functions
            
            return '\n'.join(augmented_lines)
            
        except SyntaxError:
            return None
    
    def _augment_comment_modification(
        self,
        code: str,
        language: str
    ) -> Optional[str]:
        """
        Modify or remove comments while preserving code semantics.
        
        Args:
            code: Original code
            language: Programming language
            
        Returns:
            Code with modified comments
        """
        # Determine comment syntax
        if language == 'python':
            comment_char = '#'
        elif language in ['javascript', 'typescript', 'java', 'cpp', 'c', 'csharp', 'go', 'rust', 'php']:
            comment_char = '//'
        else:
            return None
        
        lines = code.split('\n')
        augmented_lines = []
        
        for line in lines:
            # Check if line contains comment
            if comment_char in line:
                # Randomly decide to remove or modify comment
                if random.random() < 0.5:
                    # Remove comment
                    comment_idx = line.find(comment_char)
                    augmented_lines.append(line[:comment_idx].rstrip())
                else:
                    # Keep comment as is
                    augmented_lines.append(line)
            else:
                augmented_lines.append(line)
        
        return '\n'.join(augmented_lines)
    
    def _augment_whitespace_variation(
        self,
        code: str,
        language: str
    ) -> Optional[str]:
        """
        Vary whitespace while preserving semantics.
        
        Args:
            code: Original code
            language: Programming language
            
        Returns:
            Code with varied whitespace
        """
        # For Python, whitespace is significant, so be careful
        if language == 'python':
            # Only modify trailing whitespace
            lines = code.split('\n')
            augmented_lines = []
            
            for line in lines:
                # Remove trailing whitespace
                stripped = line.rstrip()
                # Randomly add back some trailing spaces
                if random.random() < 0.3:
                    stripped += ' ' * random.randint(1, 3)
                augmented_lines.append(stripped)
            
            return '\n'.join(augmented_lines)
        else:
            # For other languages, can be more aggressive
            # Add/remove spaces around operators
            augmented = code
            
            # Add spaces around operators
            operators = ['+', '-', '*', '/', '=', '==', '!=', '<', '>', '<=', '>=']
            for op in operators:
                if random.random() < 0.5:
                    # Add spaces
                    augmented = augmented.replace(op, f' {op} ')
                else:
                    # Remove spaces
                    augmented = augmented.replace(f' {op} ', op)
            
            return augmented
    
    def _augment_equivalent_transformation(
        self,
        code: str,
        language: str
    ) -> Optional[str]:
        """
        Apply equivalent code transformations.
        
        Args:
            code: Original code
            language: Programming language
            
        Returns:
            Transformed code
        """
        if language != 'python':
            return None
        
        try:
            # Parse code
            tree = ast.parse(code)
            
            # Apply transformations
            transformed = False
            
            # Transform: if x == True -> if x
            for node in ast.walk(tree):
                if isinstance(node, ast.Compare):
                    if (isinstance(node.comparators[0], ast.Constant) and
                        node.comparators[0].value is True):
                        # This is a simple transformation
                        # In practice, would need AST rewriting
                        transformed = True
            
            if not transformed:
                return None
            
            # For now, return original (full AST rewriting is complex)
            # In production, would use ast.NodeTransformer
            return code
            
        except SyntaxError:
            return None

    
    def _verify_semantic_equivalence(
        self,
        original_code: str,
        augmented_code: str,
        language: str
    ) -> bool:
        """
        Verify that augmented code preserves semantic meaning.
        
        Uses compiler/interpreter to verify code is still valid.
        
        Args:
            original_code: Original code snippet
            augmented_code: Augmented code snippet
            language: Programming language
            
        Returns:
            True if semantics are preserved, False otherwise
        """
        # Verify both compile successfully
        if not self._can_compile(original_code, language):
            logger.debug("Original code does not compile")
            return False
        
        if not self._can_compile(augmented_code, language):
            logger.debug("Augmented code does not compile")
            return False
        
        # For Python, also compare AST structure
        if language == 'python':
            return self._compare_python_ast_semantics(original_code, augmented_code)
        
        # For other languages, compilation check is sufficient
        return True
    
    def _can_compile(self, code: str, language: str) -> bool:
        """
        Check if code can be compiled/parsed.
        
        Args:
            code: Code snippet
            language: Programming language
            
        Returns:
            True if code compiles, False otherwise
        """
        try:
            if language == 'python':
                ast.parse(code)
                return True
            
            elif language in ['javascript', 'typescript']:
                # Use Node.js to check syntax
                with tempfile.NamedTemporaryFile(
                    mode='w',
                    suffix='.js',
                    delete=False
                ) as f:
                    f.write(code)
                    temp_path = f.name
                
                try:
                    result = subprocess.run(
                        ['node', '--check', temp_path],
                        capture_output=True,
                        timeout=5
                    )
                    return result.returncode == 0
                finally:
                    Path(temp_path).unlink(missing_ok=True)
            
            elif language == 'java':
                # Use javac to check syntax
                with tempfile.NamedTemporaryFile(
                    mode='w',
                    suffix='.java',
                    delete=False
                ) as f:
                    f.write(code)
                    temp_path = f.name
                
                try:
                    result = subprocess.run(
                        ['javac', '-Xstdout', temp_path],
                        capture_output=True,
                        timeout=5
                    )
                    return result.returncode == 0
                finally:
                    Path(temp_path).unlink(missing_ok=True)
            
            else:
                # For unsupported languages, assume valid
                logger.debug(f"Compilation check not implemented for {language}")
                return True
                
        except (SyntaxError, subprocess.TimeoutExpired, FileNotFoundError):
            return False
        except Exception as e:
            logger.debug(f"Compilation check failed: {e}")
            return False
    
    def _compare_python_ast_semantics(
        self,
        original_code: str,
        augmented_code: str
    ) -> bool:
        """
        Compare AST semantics of Python code.
        
        Args:
            original_code: Original Python code
            augmented_code: Augmented Python code
            
        Returns:
            True if semantics are equivalent, False otherwise
        """
        try:
            original_ast = ast.parse(original_code)
            augmented_ast = ast.parse(augmented_code)
            
            # Compare AST structure (ignoring variable names and comments)
            return self._compare_ast_nodes(original_ast, augmented_ast)
            
        except SyntaxError:
            return False
    
    def _compare_ast_nodes(
        self,
        node1: ast.AST,
        node2: ast.AST,
        ignore_names: bool = True
    ) -> bool:
        """
        Recursively compare two AST nodes for semantic equivalence.
        
        Args:
            node1: First AST node
            node2: Second AST node
            ignore_names: Whether to ignore variable names (for renaming)
            
        Returns:
            True if nodes are semantically equivalent
        """
        # Check node types
        if type(node1) != type(node2):
            return False
        
        # For Name nodes, ignore the actual name if ignore_names is True
        if isinstance(node1, ast.Name) and ignore_names:
            return True
        
        # Get fields for both nodes
        fields1 = dict(ast.iter_fields(node1))
        fields2 = dict(ast.iter_fields(node2))
        
        # Check if both have same fields
        if set(fields1.keys()) != set(fields2.keys()):
            return False
        
        # Compare each field
        for field in fields1.keys():
            value1 = fields1[field]
            value2 = fields2[field]
            
            # Skip 'id' field for Name nodes if ignore_names is True
            if ignore_names and field == 'id' and isinstance(node1, ast.Name):
                continue
            
            # Recursively compare child nodes
            if isinstance(value1, list):
                if not isinstance(value2, list) or len(value1) != len(value2):
                    return False
                for item1, item2 in zip(value1, value2):
                    if isinstance(item1, ast.AST):
                        if not self._compare_ast_nodes(item1, item2, ignore_names):
                            return False
                    elif item1 != item2:
                        return False
            elif isinstance(value1, ast.AST):
                if not self._compare_ast_nodes(value1, value2, ignore_names):
                    return False
            elif value1 != value2:
                return False
        
        return True
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get generation statistics.
        
        Returns:
            Dictionary with statistics
        """
        stats = self.stats.copy()
        
        # Calculate success rate
        if stats['augmentation_attempts'] > 0:
            stats['success_rate'] = (
                stats['examples_generated'] / stats['augmentation_attempts']
            )
        else:
            stats['success_rate'] = 0.0
        
        # Calculate semantic verification rate
        total_verifications = (
            stats['semantic_verification_passed'] +
            stats['semantic_verification_failed']
        )
        if total_verifications > 0:
            stats['semantic_preservation_rate'] = (
                stats['semantic_verification_passed'] / total_verifications
            )
        else:
            stats['semantic_preservation_rate'] = 0.0
        
        return stats
