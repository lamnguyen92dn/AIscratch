"""
Unit tests for DatasetManager.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from collections import Counter

from src.ai.data_sources.dataset_manager import (
    DatasetManager,
    DatasetError,
    DataQualityError
)
from src.models.training import TrainingExample, GroundTruthError
from src.models.error import ErrorType, Severity, CodeLocation


@pytest.fixture
def sample_training_examples():
    """Create sample training examples for testing."""
    examples = []
    
    for i in range(10):
        example = TrainingExample(
            id=f"test_{i}",
            code_snippet=f"def func_{i}():\n    return {i}",
            language='python',
            ast={},
            ground_truth_errors=[
                GroundTruthError(
                    type=ErrorType.SYNTAX_ERROR if i % 2 == 0 else ErrorType.TYPE_ERROR,
                    severity=Severity.CRITICAL,
                    location=CodeLocation(
                        file_path='test.py',
                        line_start=1,
                        line_end=1,
                        column_start=0,
                        column_end=10
                    ),
                    verified_by=['test_tool'],
                    confidence=0.9,
                    description='Test error'
                )
            ],
            metadata={'source': 'test'},
            is_synthetic=False
        )
        examples.append(example)
    
    return examples


class TestDatasetManager:
    """Test DatasetManager functionality."""
    
    def test_initialization(self):
        """Test DatasetManager initialization."""
        manager = DatasetManager(
            target_size=1000,
            quality_threshold=0.85,
            synthetic_ratio=3.0
        )
        
        assert manager.target_size == 1000
        assert manager.quality_threshold == 0.85
        assert manager.synthetic_ratio == 3.0
        assert 'github' in manager.data_sources
        assert 'cve' in manager.data_sources
        assert 'static_analysis' in manager.data_sources
    
    def test_validate_source_data(self, sample_training_examples):
        """Test source data validation."""
        manager = DatasetManager()
        
        # Valid data should pass
        validated = manager._validate_source_data(
            sample_training_examples,
            'test_source'
        )
        
        assert len(validated) == len(sample_training_examples)
    
    def test_validate_source_data_filters_invalid(self):
        """Test that invalid examples are filtered out."""
        manager = DatasetManager()
        
        # Create only valid examples (Pydantic validates on creation)
        # We'll test filtering by creating examples that pass Pydantic
        # but fail our business logic validation
        examples = [
            TrainingExample(
                id='valid',
                code_snippet='x = 1',
                language='python',
                ast={},
                ground_truth_errors=[
                    GroundTruthError(
                        type=ErrorType.SYNTAX_ERROR,
                        severity=Severity.CRITICAL,
                        location=CodeLocation(
                            file_path='test.py',
                            line_start=1,
                            line_end=1,
                            column_start=0,
                            column_end=5
                        ),
                        verified_by=['test'],
                        confidence=0.9,
                        description='Test error'
                    )
                ],
                metadata={'source': 'test'},
                is_synthetic=False
            ),
            TrainingExample(
                id='invalid_no_errors',
                code_snippet='x = 1',
                language='python',
                ast={},
                ground_truth_errors=[],  # No errors - will be filtered
                metadata={'source': 'test'},
                is_synthetic=False
            )
        ]
        
        validated = manager._validate_source_data(examples, 'test_source')
        
        # Only valid example with errors should pass
        assert len(validated) == 1
        assert validated[0].id == 'valid'
    
    def test_calculate_quality_metrics(self, sample_training_examples):
        """Test quality metrics calculation."""
        manager = DatasetManager()
        
        metrics = manager._calculate_quality_metrics(sample_training_examples)
        
        assert 'overall_quality' in metrics
        assert 'completeness' in metrics
        assert 'verification_quality' in metrics
        assert 'avg_confidence' in metrics
        
        # All metrics should be between 0 and 1
        for key, value in metrics.items():
            assert 0.0 <= value <= 1.0
    
    def test_calculate_quality_metrics_empty_data(self):
        """Test quality metrics with empty data."""
        manager = DatasetManager()
        
        metrics = manager._calculate_quality_metrics([])
        
        assert metrics['overall_quality'] == 0.0
    
    def test_validate_dataset_quality_success(self, sample_training_examples):
        """Test successful dataset quality validation."""
        manager = DatasetManager(quality_threshold=0.5)
        
        # Should not raise exception
        validated = manager._validate_dataset_quality(sample_training_examples)
        
        assert len(validated) == len(sample_training_examples)
    
    def test_validate_dataset_quality_failure(self):
        """Test dataset quality validation failure."""
        manager = DatasetManager(quality_threshold=0.99)  # Very high threshold
        
        # Create low-quality data (low confidence but valid)
        low_quality_data = [
            TrainingExample(
                id='test',
                code_snippet='x = 1',
                language='python',
                ast={},
                ground_truth_errors=[
                    GroundTruthError(
                        type=ErrorType.SYNTAX_ERROR,
                        severity=Severity.CRITICAL,
                        location=CodeLocation(
                            file_path='test.py',
                            line_start=1,
                            line_end=1,
                            column_start=0,
                            column_end=5
                        ),
                        verified_by=['test'],  # Has verification
                        confidence=0.1,  # Low confidence
                        description='Test error'
                    )
                ],
                metadata={'source': 'test'},
                is_synthetic=False
            )
        ]
        
        with pytest.raises(DataQualityError):
            manager._validate_dataset_quality(low_quality_data)
    
    def test_balance_error_types(self, sample_training_examples):
        """Test error type balancing."""
        manager = DatasetManager(min_samples_per_type=5)
        
        balanced = manager._balance_error_types(sample_training_examples)
        
        # Count error types
        error_counts = Counter()
        for example in balanced:
            for error in example.ground_truth_errors:
                error_counts[error.type] += 1
        
        # All error types should have at least min_samples_per_type
        for error_type, count in error_counts.items():
            assert count >= manager.min_samples_per_type
    
    def test_verify_dataset_requirements_success(self, sample_training_examples):
        """Test successful dataset requirements verification."""
        manager = DatasetManager(target_size=5, min_samples_per_type=2)
        
        # Should not raise exception
        manager._verify_dataset_requirements(sample_training_examples)
    
    def test_verify_dataset_requirements_failure(self, sample_training_examples):
        """Test dataset requirements verification failure."""
        manager = DatasetManager(target_size=1000)  # Too high
        
        with pytest.raises(DatasetError):
            manager._verify_dataset_requirements(sample_training_examples)
    
    def test_update_statistics(self, sample_training_examples):
        """Test statistics update."""
        manager = DatasetManager()
        
        manager._update_statistics(sample_training_examples)
        
        assert manager.stats['by_language']['python'] == len(sample_training_examples)
        assert sum(manager.stats['by_error_type'].values()) > 0
        assert sum(manager.stats['by_severity'].values()) > 0
    
    def test_get_statistics(self, sample_training_examples):
        """Test getting dataset statistics."""
        manager = DatasetManager()
        
        manager.stats['total_validated'] = len(sample_training_examples)
        manager.stats['total_synthetic'] = 0
        manager._update_statistics(sample_training_examples)
        
        stats = manager.get_statistics()
        
        assert stats.total_examples == len(sample_training_examples)
        assert stats.total_errors > 0
        assert 'python' in stats.examples_by_language
        assert 0.0 <= stats.synthetic_ratio <= 1.0
    
    @patch('src.ai.data_sources.dataset_manager.GitHubDataSource')
    @patch('src.ai.data_sources.dataset_manager.CVEDataSource')
    @patch('src.ai.data_sources.dataset_manager.StaticAnalysisSource')
    def test_collect_from_all_sources(
        self,
        mock_static,
        mock_cve,
        mock_github,
        sample_training_examples
    ):
        """Test collecting data from all sources."""
        # Mock source collect methods
        mock_github_instance = Mock()
        mock_github_instance.collect.return_value = sample_training_examples[:3]
        mock_github.return_value = mock_github_instance
        
        mock_cve_instance = Mock()
        mock_cve_instance.collect.return_value = sample_training_examples[3:6]
        mock_cve.return_value = mock_cve_instance
        
        mock_static_instance = Mock()
        mock_static_instance.collect.return_value = sample_training_examples[6:]
        mock_static.return_value = mock_static_instance
        
        manager = DatasetManager(github_token='test_token')
        
        all_data = manager._collect_from_all_sources()
        
        # Should collect from all sources
        assert len(all_data) > 0
        assert manager.stats['total_collected'] > 0
    
    @patch('src.ai.data_sources.dataset_manager.SyntheticDataGenerator')
    def test_generate_synthetic_data(
        self,
        mock_generator_class,
        sample_training_examples
    ):
        """Test synthetic data generation."""
        # Mock synthetic generator
        mock_generator = Mock()
        mock_generator.generate_synthetic_examples.return_value = sample_training_examples[:5]
        mock_generator.get_statistics.return_value = {
            'success_rate': 0.8,
            'semantic_preservation_rate': 0.9
        }
        mock_generator_class.return_value = mock_generator
        
        manager = DatasetManager()
        
        synthetic = manager._generate_synthetic_data(sample_training_examples)
        
        assert len(synthetic) > 0
        assert manager.stats['total_synthetic'] > 0
    
    def test_save_and_load_dataset(self, sample_training_examples, tmp_path):
        """Test saving and loading dataset."""
        manager = DatasetManager()
        
        # Save dataset
        output_path = tmp_path / "test_dataset.json"
        manager._update_statistics(sample_training_examples)
        manager.stats['total_validated'] = len(sample_training_examples)
        manager.save_dataset(sample_training_examples, str(output_path))
        
        assert output_path.exists()
        
        # Load dataset
        loaded = manager.load_dataset(str(output_path))
        
        assert len(loaded) == len(sample_training_examples)
        assert loaded[0].id == sample_training_examples[0].id
    
    def test_load_dataset_file_not_found(self):
        """Test loading dataset from non-existent file."""
        manager = DatasetManager()
        
        with pytest.raises(FileNotFoundError):
            manager.load_dataset('nonexistent.json')
    
    @patch('src.ai.data_sources.dataset_manager.GitHubDataSource')
    @patch('src.ai.data_sources.dataset_manager.CVEDataSource')
    @patch('src.ai.data_sources.dataset_manager.StaticAnalysisSource')
    @patch('src.ai.data_sources.dataset_manager.SyntheticDataGenerator')
    def test_collect_dataset_integration(
        self,
        mock_generator_class,
        mock_static,
        mock_cve,
        mock_github,
        sample_training_examples
    ):
        """Test full dataset collection pipeline."""
        # Mock all sources
        mock_github_instance = Mock()
        mock_github_instance.collect.return_value = sample_training_examples[:5]
        mock_github.return_value = mock_github_instance
        
        mock_cve_instance = Mock()
        mock_cve_instance.collect.return_value = sample_training_examples[5:]
        mock_cve.return_value = mock_cve_instance
        
        mock_static_instance = Mock()
        mock_static_instance.collect.return_value = []
        mock_static.return_value = mock_static_instance
        
        # Mock synthetic generator
        mock_generator = Mock()
        mock_generator.generate_synthetic_examples.return_value = sample_training_examples[:3]
        mock_generator.get_statistics.return_value = {
            'success_rate': 0.8,
            'semantic_preservation_rate': 0.9
        }
        mock_generator_class.return_value = mock_generator
        
        manager = DatasetManager(
            target_size=5,
            quality_threshold=0.5,
            min_samples_per_type=1,
            github_token='test_token'
        )
        
        # Collect dataset
        dataset = manager.collect_dataset()
        
        # Should have collected and balanced data
        assert len(dataset) >= manager.target_size
        
        # Statistics should be updated
        stats = manager.get_statistics()
        assert stats.total_examples > 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
