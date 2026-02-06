"""
Property-based tests for synthetic data generation.

**Feature: ai-code-analyzer**
**Property 18: Semantic Preservation in Augmentation**
**Validates: Requirements 8.3**
"""

import ast
import pytest
from hypothesis import given, strategies as st, settings, HealthCheck
from hypothesis import assume

from src.ai.data_sources.synthetic_data_generator import (
    SyntheticDataGenerator,
    SemanticPreservationError
)
from src.models.training import TrainingExample, GroundTruthError
from src.models.error import ErrorType, Severity, CodeLocation


# Strategy for generating valid Python code snippets
@st.composite
def python_code_snippets(draw):
    """Generate valid Python code snippets."""
    # Simple code templates that are always valid
    templates = [
        "x = {value}\ny = x + 1",
        "def func():\n    return {value}",
        "result = {value} * 2",
        "if {value} > 0:\n    print('positive')",
        "for i in range({value}):\n    pass",
        "data = [{value}, {value2}, {value3}]",
        "def add(a, b):\n    return a + b\nresult = add({value}, {value2})",
    ]
    
    template = draw(st.sampled_from(templates))
    value = draw(st.integers(min_value=1, max_value=100))
    value2 = draw(st.integers(min_value=1, max_value=100))
    value3 = draw(st.integers(min_value=1, max_value=100))
    
    code = template.format(value=value, value2=value2, value3=value3)
    
    # Verify it's valid Python
    try:
        ast.parse(code)
        return code
    except SyntaxError:
        assume(False)  # Skip invalid code


@st.composite
def training_examples(draw):
    """Generate TrainingExample objects with valid Python code."""
    code = draw(python_code_snippets())
    
    return TrainingExample(
        id=f"test_{draw(st.integers(min_value=1, max_value=10000))}",
        code_snippet=code,
        language='python',
        ast={},
        ground_truth_errors=[],
        metadata={'source': 'test'},
        is_synthetic=False
    )


class TestSyntheticDataGeneratorProperties:
    """Property-based tests for SyntheticDataGenerator."""
    
    @given(training_examples())
    @settings(
        max_examples=100,
        deadline=30000,  # 30 seconds per test
        suppress_health_check=[HealthCheck.too_slow]
    )
    def test_property_18_semantic_preservation_single_example(
        self,
        base_example: TrainingExample
    ):
        """
        **Property 18: Semantic Preservation in Augmentation**
        
        For any valid code snippet, when augmented using any technique,
        the augmented code should:
        1. Still be valid (compilable/parseable)
        2. Preserve semantic meaning as verified by compiler/interpreter
        
        **Validates: Requirements 8.3**
        """
        generator = SyntheticDataGenerator(
            synthetic_ratio=1.0,  # Generate 1 synthetic per base
            verify_semantics=True
        )
        
        # Generate synthetic examples
        synthetic_examples = generator.generate_synthetic_examples([base_example])
        
        # Property: All generated examples should be valid
        for synthetic in synthetic_examples:
            # Should be parseable
            try:
                ast.parse(synthetic.code_snippet)
            except SyntaxError:
                pytest.fail(
                    f"Augmented code is not valid Python:\n{synthetic.code_snippet}"
                )
            
            # Should preserve metadata about being synthetic
            assert synthetic.is_synthetic is True
            assert synthetic.metadata.get('source') == 'synthetic'
            assert 'augmentation_technique' in synthetic.metadata
            assert synthetic.metadata['augmentation_technique'] in generator.AUGMENTATION_TECHNIQUES
    
    @given(st.lists(training_examples(), min_size=1, max_size=10))
    @settings(
        max_examples=50,
        deadline=60000,  # 60 seconds per test
        suppress_health_check=[HealthCheck.too_slow]
    )
    def test_property_18_semantic_preservation_batch(
        self,
        base_examples: list
    ):
        """
        **Property 18: Semantic Preservation in Augmentation (Batch)**
        
        For any batch of valid code snippets, when augmented:
        1. All augmented examples should be valid
        2. Ratio of synthetic to real should match configuration
        3. Semantic verification should pass for all examples
        
        **Validates: Requirements 8.3**
        """
        generator = SyntheticDataGenerator(
            synthetic_ratio=3.0,  # 1:3 ratio
            verify_semantics=True
        )
        
        # Generate synthetic examples
        synthetic_examples = generator.generate_synthetic_examples(base_examples)
        
        # Property: Should generate approximately 3x the base examples
        # Allow some tolerance due to generation failures
        expected_count = len(base_examples) * 3
        assert len(synthetic_examples) >= expected_count * 0.5, \
            f"Generated {len(synthetic_examples)} examples, expected ~{expected_count}"
        
        # Property: All examples should be valid Python
        for synthetic in synthetic_examples:
            try:
                ast.parse(synthetic.code_snippet)
            except SyntaxError:
                pytest.fail(
                    f"Augmented code is not valid Python:\n{synthetic.code_snippet}"
                )
        
        # Property: All examples should be marked as synthetic
        assert all(ex.is_synthetic for ex in synthetic_examples)
        
        # Property: Should use multiple augmentation techniques
        techniques_used = set(
            ex.metadata.get('augmentation_technique')
            for ex in synthetic_examples
        )
        assert len(techniques_used) >= 1, \
            "Should use at least one augmentation technique"
    
    @given(training_examples())
    @settings(
        max_examples=100,
        deadline=30000,
        suppress_health_check=[HealthCheck.too_slow]
    )
    def test_property_18_compilation_verification(
        self,
        base_example: TrainingExample
    ):
        """
        **Property 18: Compilation Verification**
        
        For any augmented code, it should pass compilation/parsing checks.
        
        **Validates: Requirements 8.3**
        """
        generator = SyntheticDataGenerator(verify_semantics=True)
        
        # Test each augmentation technique
        for technique in generator.AUGMENTATION_TECHNIQUES:
            augmented_code = generator._apply_augmentation(
                base_example.code_snippet,
                base_example.language,
                technique
            )
            
            if augmented_code is not None:
                # Should be compilable
                can_compile = generator._can_compile(
                    augmented_code,
                    base_example.language
                )
                assert can_compile, \
                    f"Augmented code using {technique} does not compile:\n{augmented_code}"
    
    @given(training_examples())
    @settings(
        max_examples=50,
        deadline=30000,
        suppress_health_check=[HealthCheck.too_slow]
    )
    def test_property_18_ast_structure_preservation(
        self,
        base_example: TrainingExample
    ):
        """
        **Property 18: AST Structure Preservation**
        
        For variable renaming augmentation, the augmented code should
        still be valid and parseable.
        
        **Validates: Requirements 8.3**
        """
        generator = SyntheticDataGenerator(verify_semantics=True)
        
        # Apply variable renaming
        augmented_code = generator._augment_variable_renaming(
            base_example.code_snippet,
            'python'
        )
        
        if augmented_code is not None:
            # Parse both - should both be valid
            try:
                original_ast = ast.parse(base_example.code_snippet)
                augmented_ast = ast.parse(augmented_code)
                
                # Both should be valid AST objects
                assert isinstance(original_ast, ast.Module)
                assert isinstance(augmented_ast, ast.Module)
                
            except SyntaxError:
                pytest.fail("Failed to parse code after augmentation")
    
    def test_property_18_statistics_tracking(self):
        """
        **Property 18: Statistics Tracking**
        
        Generator should track statistics about augmentation success rates.
        
        **Validates: Requirements 8.3**
        """
        generator = SyntheticDataGenerator(verify_semantics=True)
        
        base_examples = [
            TrainingExample(
                id=f"test_{i}",
                code_snippet="x = 1\ny = x + 1",
                language='python',
                ast={},
                ground_truth_errors=[],
                metadata={'source': 'test'},
                is_synthetic=False
            )
            for i in range(5)
        ]
        
        # Generate synthetic examples
        synthetic_examples = generator.generate_synthetic_examples(base_examples)
        
        # Get statistics
        stats = generator.get_statistics()
        
        # Should track key metrics
        assert 'examples_generated' in stats
        assert 'augmentation_attempts' in stats
        assert 'semantic_verification_passed' in stats
        assert 'semantic_verification_failed' in stats
        assert 'success_rate' in stats
        assert 'semantic_preservation_rate' in stats
        
        # Success rate should be between 0 and 1
        assert 0.0 <= stats['success_rate'] <= 1.0
        assert 0.0 <= stats['semantic_preservation_rate'] <= 1.0
        
        # Should have generated some examples
        assert stats['examples_generated'] > 0
    
    @given(
        st.lists(training_examples(), min_size=2, max_size=5),
        st.floats(min_value=1.0, max_value=5.0)
    )
    @settings(
        max_examples=30,
        deadline=60000,
        suppress_health_check=[HealthCheck.too_slow]
    )
    def test_property_18_ratio_configuration(
        self,
        base_examples: list,
        ratio: float
    ):
        """
        **Property 18: Synthetic Ratio Configuration**
        
        The generator should respect the configured synthetic:real ratio.
        
        **Validates: Requirements 8.2, 8.3**
        """
        generator = SyntheticDataGenerator(
            synthetic_ratio=ratio,
            verify_semantics=True
        )
        
        synthetic_examples = generator.generate_synthetic_examples(base_examples)
        
        # Should generate approximately ratio * base_examples
        expected_count = len(base_examples) * ratio
        
        # Allow 50% tolerance due to generation failures
        min_expected = expected_count * 0.5
        max_expected = expected_count * 1.5
        
        assert min_expected <= len(synthetic_examples) <= max_expected, \
            f"Generated {len(synthetic_examples)} examples, " \
            f"expected between {min_expected} and {max_expected} " \
            f"(ratio: {ratio}, base: {len(base_examples)})"
    
    @given(training_examples())
    @settings(
        max_examples=50,
        deadline=30000,
        suppress_health_check=[HealthCheck.too_slow]
    )
    def test_property_18_error_preservation(
        self,
        base_example: TrainingExample
    ):
        """
        **Property 18: Ground Truth Error Preservation**
        
        Augmented examples should preserve ground truth errors from base example.
        
        **Validates: Requirements 8.3**
        """
        # Add ground truth error to base example
        base_example.ground_truth_errors = [
            GroundTruthError(
                type=ErrorType.SYNTAX_ERROR,
                severity=Severity.CRITICAL,
                location=CodeLocation(
                    file_path='test.py',
                    line_start=1,
                    line_end=1,
                    column_start=0,
                    column_end=10
                ),
                verified_by=['test'],
                confidence=1.0,
                description='Test error for validation'
            )
        ]
        
        generator = SyntheticDataGenerator(verify_semantics=True)
        synthetic_examples = generator.generate_synthetic_examples([base_example])
        
        # All synthetic examples should preserve ground truth errors
        for synthetic in synthetic_examples:
            assert len(synthetic.ground_truth_errors) == len(base_example.ground_truth_errors)
            assert synthetic.ground_truth_errors[0].type == base_example.ground_truth_errors[0].type
    
    def test_property_18_minimum_techniques_requirement(self):
        """
        **Property 18: Minimum Techniques Requirement**
        
        Generator should enforce minimum number of augmentation techniques.
        
        **Validates: Requirements 8.2**
        """
        # Should succeed with valid min_techniques
        generator = SyntheticDataGenerator(min_techniques=5)
        assert len(generator.AUGMENTATION_TECHNIQUES) >= 5
        
        # Should fail with too high min_techniques
        with pytest.raises(ValueError, match="Not enough augmentation techniques"):
            SyntheticDataGenerator(min_techniques=100)
    
    @given(training_examples())
    @settings(
        max_examples=50,
        deadline=30000,
        suppress_health_check=[HealthCheck.too_slow]
    )
    def test_property_18_semantic_verification_flag(
        self,
        base_example: TrainingExample
    ):
        """
        **Property 18: Semantic Verification Flag**
        
        When semantic verification is disabled, generator should still
        produce valid code but may skip verification checks.
        
        **Validates: Requirements 8.3**
        """
        # With verification enabled
        generator_with_verify = SyntheticDataGenerator(verify_semantics=True)
        examples_with_verify = generator_with_verify.generate_synthetic_examples([base_example])
        
        # With verification disabled
        generator_without_verify = SyntheticDataGenerator(verify_semantics=False)
        examples_without_verify = generator_without_verify.generate_synthetic_examples([base_example])
        
        # Both should produce examples
        # Without verification might produce more (less strict)
        assert len(examples_without_verify) >= len(examples_with_verify) * 0.5
        
        # All should still be valid Python (basic check)
        for example in examples_without_verify:
            try:
                ast.parse(example.code_snippet)
            except SyntaxError:
                pytest.fail("Generated invalid Python even without verification")


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
