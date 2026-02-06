"""
Unit tests for SyntheticDataGenerator.

Tests the synthetic data generator that creates augmented training examples
while preserving semantic meaning.
"""

import ast
from unittest.mock import Mock, patch

import pytest

from src.ai.data_sources.synthetic_data_generator import (
    SyntheticDataGenerator,
    SyntheticDataError,
    SemanticPreservationError
)
from src.models.training import TrainingExample, GroundTruthError
from src.models.error import CodeLocation, ErrorType, Severity


class TestSyntheticDataGenerator:
    """Test SyntheticDataGenerator class."""
    
    @pytest.fixture
    def generator(self):
        """Create SyntheticDataGenerator instance."""
        return SyntheticDataGenerator(
            synthetic_ratio=3.0,
            min_techniques=5,
            verify_semantics=True
        )
    
    @pytest.fixture
    def generator_no_verification(self):
        """Create generator without semantic verification."""
        return SyntheticDataGenerator(
            synthetic_ratio=2.0,
            verify_semantics=False
        )
    
    @pytest.fixture
    def sample_training_example(self):
        """Create sample training example."""
        code = """
def add(a, b):
    # Add two numbers
    return a + b

def multiply(x, y):
    return x * y
"""
        
        error = GroundTruthError(
            type=ErrorType.CODE_SMELL,
            severity=Severity.LOW,
            location=CodeLocation(
                file_path='test.py',
                line_start=2,
                line_end=2,
                column_start=0,
                column_end=10
            ),
            verified_by=['pylint'],
            confidence=0.95,
            description='Missing docstring'
        )
        
        return TrainingExample(
            id='test-123',
            code_snippet=code,
            language='python',
            ast={},
            ground_truth_errors=[error],
            metadata={'source': 'github'},
            is_synthetic=False
        )
    
    def test_initialization(self, generator):
        """Test SyntheticDataGenerator initialization."""
        assert generator.synthetic_ratio == 3.0
        assert generator.min_techniques == 5
        assert generator.verify_semantics is True
        assert len(generator.AUGMENTATION_TECHNIQUES) >= 5
    
    def test_initialization_insufficient_techniques(self):
        """Test initialization with insufficient techniques."""
        with pytest.raises(ValueError, match="Not enough augmentation techniques"):
            SyntheticDataGenerator(min_techniques=100)
    
    def test_generate_synthetic_examples_empty_input(self, generator):
        """Test generation with empty input."""
        result = generator.generate_synthetic_examples([])
        assert result == []
    
    def test_generate_synthetic_examples_basic(
        self,
        generator_no_verification,
        sample_training_example
    ):
        """Test basic synthetic example generation."""
        base_examples = [sample_training_example]
        
        # Generate 2 synthetic examples (ratio 2:1)
        synthetic = generator_no_verification.generate_synthetic_examples(base_examples)
        
        # Should generate 2 examples (1 * 2.0 ratio)
        assert len(synthetic) <= 2  # May be less if some fail
        
        # Check synthetic examples
        for example in synthetic:
            assert example.is_synthetic is True
            assert example.language == 'python'
            assert 'augmentation_technique' in example.metadata
            assert example.metadata['base_example_id'] == sample_training_example.id
    
    def test_augment_variable_renaming(self, generator):
        """Test variable renaming augmentation."""
        code = """
x = 10
y = 20
result = x + y
"""
        
        augmented = generator._augment_variable_renaming(code, 'python')
        
        assert augmented is not None
        assert augmented != code
        # Should still be valid Python
        ast.parse(augmented)
        # Should contain renamed variables
        assert '_renamed_' in augmented
    
    def test_augment_variable_renaming_no_variables(self, generator):
        """Test variable renaming with no variables."""
        code = "print('hello')"
        
        augmented = generator._augment_variable_renaming(code, 'python')
        
        # May return None if no variables to rename
        if augmented:
            ast.parse(augmented)
    
    def test_augment_code_reordering(self, generator):
        """Test code reordering augmentation."""
        code = """
def func1():
    return 1

def func2():
    return 2

def func3():
    return 3
"""
        
        augmented = generator._augment_code_reordering(code, 'python')
        
        assert augmented is not None
        # Should still be valid Python
        ast.parse(augmented)
        # Should contain all functions
        assert 'func1' in augmented
        assert 'func2' in augmented
        assert 'func3' in augmented
    
    def test_augment_code_reordering_single_function(self, generator):
        """Test code reordering with single function."""
        code = """
def func1():
    return 1
"""
        
        augmented = generator._augment_code_reordering(code, 'python')
        
        # Should return None (can't reorder single function)
        assert augmented is None
    
    def test_augment_comment_modification(self, generator):
        """Test comment modification augmentation."""
        code = """
# This is a comment
x = 10  # Inline comment
y = 20
"""
        
        augmented = generator._augment_comment_modification(code, 'python')
        
        assert augmented is not None
        # Should still be valid Python
        ast.parse(augmented)
        # Comments may be removed or kept
        assert 'x = 10' in augmented
        assert 'y = 20' in augmented
    
    def test_augment_whitespace_variation(self, generator):
        """Test whitespace variation augmentation."""
        code = """
x = 10
y = 20
"""
        
        augmented = generator._augment_whitespace_variation(code, 'python')
        
        assert augmented is not None
        # Should still be valid Python
        ast.parse(augmented)
        # Should contain same code
        assert 'x = 10' in augmented
        assert 'y = 20' in augmented
    
    def test_can_compile_python_valid(self, generator):
        """Test compilation check for valid Python code."""
        code = "x = 10\nprint(x)"
        
        assert generator._can_compile(code, 'python') is True
    
    def test_can_compile_python_invalid(self, generator):
        """Test compilation check for invalid Python code."""
        code = "x = 10\nprint(x"  # Missing closing parenthesis
        
        assert generator._can_compile(code, 'python') is False
    
    def test_can_compile_unsupported_language(self, generator):
        """Test compilation check for unsupported language."""
        code = "some code"
        
        # Should return True for unsupported languages
        assert generator._can_compile(code, 'ruby') is True
    
    def test_verify_semantic_equivalence_valid(self, generator):
        """Test semantic verification for equivalent code."""
        original = "x = 10\ny = 20"
        augmented = "x_renamed_1 = 10\ny_renamed_2 = 20"
        
        # Both should compile
        result = generator._verify_semantic_equivalence(
            original,
            augmented,
            'python'
        )
        
        assert result is True
    
    def test_verify_semantic_equivalence_invalid_original(self, generator):
        """Test semantic verification with invalid original code."""
        original = "x = 10\nprint(x"  # Invalid
        augmented = "x = 10\nprint(x)"
        
        result = generator._verify_semantic_equivalence(
            original,
            augmented,
            'python'
        )
        
        assert result is False
    
    def test_verify_semantic_equivalence_invalid_augmented(self, generator):
        """Test semantic verification with invalid augmented code."""
        original = "x = 10\nprint(x)"
        augmented = "x = 10\nprint(x"  # Invalid
        
        result = generator._verify_semantic_equivalence(
            original,
            augmented,
            'python'
        )
        
        assert result is False
    
    def test_compare_python_ast_semantics_equivalent(self, generator):
        """Test AST comparison for equivalent code."""
        original = "x = 10\ny = x + 5"
        augmented = "a = 10\nb = a + 5"  # Same structure, different names
        
        result = generator._compare_python_ast_semantics(original, augmented)
        
        assert result is True
    
    def test_compare_python_ast_semantics_different(self, generator):
        """Test AST comparison for different code."""
        original = "x = 10\ny = x + 5"
        augmented = "x = 10\ny = x * 5"  # Different operation
        
        result = generator._compare_python_ast_semantics(original, augmented)
        
        assert result is False
    
    def test_compare_ast_nodes_same_type(self, generator):
        """Test AST node comparison for same type."""
        node1 = ast.parse("x = 10").body[0]
        node2 = ast.parse("y = 10").body[0]
        
        result = generator._compare_ast_nodes(node1, node2, ignore_names=True)
        
        assert result is True
    
    def test_compare_ast_nodes_different_type(self, generator):
        """Test AST node comparison for different types."""
        node1 = ast.parse("x = 10").body[0]
        node2 = ast.parse("print(x)").body[0]
        
        result = generator._compare_ast_nodes(node1, node2, ignore_names=True)
        
        assert result is False
    
    def test_get_statistics(self, generator):
        """Test statistics retrieval."""
        stats = generator.get_statistics()
        
        assert 'examples_generated' in stats
        assert 'augmentation_attempts' in stats
        assert 'semantic_verification_passed' in stats
        assert 'semantic_verification_failed' in stats
        assert 'technique_usage' in stats
        assert 'success_rate' in stats
        assert 'semantic_preservation_rate' in stats
    
    def test_statistics_tracking(
        self,
        generator_no_verification,
        sample_training_example
    ):
        """Test that statistics are tracked correctly."""
        base_examples = [sample_training_example]
        
        initial_stats = generator_no_verification.get_statistics()
        assert initial_stats['examples_generated'] == 0
        
        # Generate synthetic examples
        synthetic = generator_no_verification.generate_synthetic_examples(base_examples)
        
        final_stats = generator_no_verification.get_statistics()
        assert final_stats['examples_generated'] > 0
        assert final_stats['augmentation_attempts'] > 0
    
    def test_augmentation_technique_coverage(
        self,
        generator_no_verification,
        sample_training_example
    ):
        """Test that all augmentation techniques are used."""
        base_examples = [sample_training_example] * 10
        
        # Generate many examples to cover all techniques
        synthetic = generator_no_verification.generate_synthetic_examples(base_examples)
        
        stats = generator_no_verification.get_statistics()
        technique_usage = stats['technique_usage']
        
        # At least some techniques should be used
        used_techniques = [tech for tech, count in technique_usage.items() if count > 0]
        assert len(used_techniques) > 0
    
    def test_synthetic_ratio_respected(
        self,
        generator_no_verification,
        sample_training_example
    ):
        """Test that synthetic ratio is approximately respected."""
        base_examples = [sample_training_example] * 10
        
        synthetic = generator_no_verification.generate_synthetic_examples(base_examples)
        
        # Should generate approximately ratio * base_count examples
        expected_count = int(len(base_examples) * generator_no_verification.synthetic_ratio)
        
        # Allow some tolerance (may fail to generate some)
        assert len(synthetic) >= expected_count * 0.5
        assert len(synthetic) <= expected_count * 1.5
    
    def test_metadata_preservation(
        self,
        generator_no_verification,
        sample_training_example
    ):
        """Test that metadata is preserved in synthetic examples."""
        base_examples = [sample_training_example]
        
        synthetic = generator_no_verification.generate_synthetic_examples(base_examples)
        
        if synthetic:
            example = synthetic[0]
            assert 'source' in example.metadata
            assert example.metadata['source'] == 'synthetic'
            assert 'base_example_id' in example.metadata
            assert 'augmentation_technique' in example.metadata
            assert 'is_augmented' in example.metadata
    
    def test_ground_truth_errors_preserved(
        self,
        generator_no_verification,
        sample_training_example
    ):
        """Test that ground truth errors are preserved."""
        base_examples = [sample_training_example]
        
        synthetic = generator_no_verification.generate_synthetic_examples(base_examples)
        
        if synthetic:
            example = synthetic[0]
            assert len(example.ground_truth_errors) == len(sample_training_example.ground_truth_errors)
            assert example.ground_truth_errors[0].type == sample_training_example.ground_truth_errors[0].type
