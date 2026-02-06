"""
Unit tests for DatasetService.

Tests:
- Stats calculation
- Data collection
- Dataset validation
"""

import pytest
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock

from src.core.dataset_service import (
    DatasetService,
    DataSourceInfo,
    DataCollectionJob
)
from src.models.training import (
    TrainingExample,
    GroundTruthError,
    DatasetStatistics
)
from src.models.error import CodeLocation, ErrorType, Severity
from src.core.data_pipeline import DataValidationResult


class TestDatasetService:
    """Test DatasetService functionality."""
    
    @pytest.fixture
    def service(self):
        """Create DatasetService instance with mocked DatasetManager."""
        with patch('src.core.dataset_service.DatasetManager'):
            service = DatasetService(
                github_token="test_token",
                target_size=1000,
                quality_threshold=0.85
            )
            # Mock the dataset manager's methods
            service.dataset_manager._calculate_quality_metrics = Mock(
                return_value={'overall_quality': 0.9}
            )
            service.dataset_manager.stats = {
                'by_source': {},
                'by_language': {},
                'by_error_type': {},
                'by_severity': {}
            }
            return service
    
    @pytest.fixture
    def sample_training_data(self):
        """Create sample training data."""
        return [
            TrainingExample(
                id=f"example_{i}",
                code_snippet=f"def test_{i}(): pass",
                language="python",
                ground_truth_errors=[
                    GroundTruthError(
                        type=ErrorType.SYNTAX_ERROR,
                        severity=Severity.HIGH,
                        location=CodeLocation(
                            file_path="test.py",
                            line_start=1,
                            line_end=1,
                            column_start=0,
                            column_end=10
                        ),
                        verified_by=["pylint"],
                        confidence=0.95,
                        description="Test error"
                    )
                ],
                is_synthetic=False
            )
            for i in range(10)
        ]
    
    def test_initialization(self, service):
        """Test DatasetService initialization."""
        assert service.github_token == "test_token"
        assert service.target_size == 1000
        assert service.quality_threshold == 0.85
        assert service.data_pipeline is not None
        assert service.dataset_manager is not None
        assert isinstance(service.collection_jobs, dict)
    
    def test_get_statistics_empty_dataset(self, service):
        """Test getting statistics for empty dataset."""
        stats = service.get_statistics()
        
        assert isinstance(stats, DatasetStatistics)
        assert stats.total_examples == 0
        assert stats.total_errors == 0
        assert stats.quality_score == 0.0
        assert isinstance(stats.last_updated, datetime)
    
    def test_get_statistics_with_data(self, service, sample_training_data):
        """Test getting statistics with data."""
        # Add training data
        service.data_pipeline.add_training_data(
            sample_training_data,
            validate=False
        )
        
        # Get statistics
        stats = service.get_statistics()
        
        assert stats.total_examples == 10
        assert stats.total_errors == 10  # 1 error per example
        assert "python" in stats.examples_by_language
        assert stats.examples_by_language["python"] == 10
    
    def test_validate_dataset_empty(self, service):
        """Test validating empty dataset."""
        result = service.validate_dataset()
        
        assert isinstance(result, DataValidationResult)
        assert not result.is_valid
        assert len(result.validation_errors) > 0
        assert result.total_samples == 0
    
    def test_validate_dataset_insufficient_samples(self, service, sample_training_data):
        """Test validating dataset with insufficient samples per type."""
        # Add only 10 samples (need 1000 per type)
        service.data_pipeline.add_training_data(
            sample_training_data,
            validate=False
        )
        
        result = service.validate_dataset()
        
        assert isinstance(result, DataValidationResult)
        assert not result.is_valid
        assert len(result.validation_errors) > 0
        assert "syntax_error" in result.samples_by_type
    
    def test_validate_dataset_sufficient_samples(self, service):
        """Test validating dataset with sufficient samples."""
        # Create dataset with 1000+ samples per type
        training_data = []
        for i in range(1500):
            training_data.append(
                TrainingExample(
                    id=f"example_{i}",
                    code_snippet=f"def test_{i}(): pass",
                    language="python",
                    ground_truth_errors=[
                        GroundTruthError(
                            type=ErrorType.SYNTAX_ERROR,
                            severity=Severity.HIGH,
                            location=CodeLocation(
                                file_path="test.py",
                                line_start=1,
                                line_end=1,
                                column_start=0,
                                column_end=10
                            ),
                            verified_by=["pylint"],
                            confidence=0.95,
                            description="Test error"
                        )
                    ],
                    is_synthetic=False
                )
            )
        
        service.data_pipeline.add_training_data(training_data, validate=False)
        
        result = service.validate_dataset()
        
        assert isinstance(result, DataValidationResult)
        assert result.is_valid
        assert len(result.validation_errors) == 0
        assert result.total_samples == 1500
    
    def test_list_data_sources(self, service):
        """Test listing data sources."""
        sources = service.list_data_sources()
        
        assert isinstance(sources, list)
        assert len(sources) == 3  # github, cve, static_analysis
        
        # Check source names
        source_names = [s.name for s in sources]
        assert "github" in source_names
        assert "cve" in source_names
        assert "static_analysis" in source_names
        
        # Check source structure
        for source in sources:
            assert isinstance(source, DataSourceInfo)
            assert source.name
            assert source.type
            assert source.status in ["active", "inactive", "error"]
            assert source.samples_collected >= 0
            assert 0.0 <= source.error_rate <= 1.0
    
    def test_list_data_sources_github_inactive(self):
        """Test listing data sources when GitHub token not provided."""
        service = DatasetService(github_token=None)
        sources = service.list_data_sources()
        
        github_source = next(s for s in sources if s.name == "github")
        assert github_source.status == "inactive"
    
    def test_start_data_collection_success(
        self,
        service,
        sample_training_data
    ):
        """Test starting data collection successfully."""
        # Mock the dataset manager's collect method directly on the instance
        service.dataset_manager.collect_dataset = Mock(
            return_value=sample_training_data
        )
        
        # Start collection
        job = service.start_data_collection()
        
        assert isinstance(job, DataCollectionJob)
        assert job.id
        assert job.status == "completed"
        assert job.started_at is not None
        assert job.completed_at is not None
        assert job.total_collected == 10
        assert job.error_message is None
        
        # Verify job is stored
        assert job.id in service.collection_jobs
    
    def test_start_data_collection_with_sources(
        self,
        service,
        sample_training_data
    ):
        """Test starting data collection with specific sources."""
        service.dataset_manager.collect_dataset = Mock(
            return_value=sample_training_data
        )
        
        # Start collection with specific sources
        job = service.start_data_collection(sources=["github", "cve"])
        
        assert job.sources == ["github", "cve"]
        assert job.status == "completed"
    
    def test_start_data_collection_failure(self, service):
        """Test data collection failure handling."""
        # Mock collection failure
        service.dataset_manager.collect_dataset = Mock(
            side_effect=Exception("Collection failed")
        )
        
        # Start collection
        job = service.start_data_collection()
        
        assert job.status == "failed"
        assert "Collection failed" in job.error_message
        assert job.completed_at is not None
    
    def test_get_collection_job_exists(self, service):
        """Test getting existing collection job."""
        # Create a job
        job = DataCollectionJob(
            id="test_job_123",
            status="completed",
            total_collected=100
        )
        service.collection_jobs[job.id] = job
        
        # Get job
        retrieved_job = service.get_collection_job("test_job_123")
        
        assert retrieved_job is not None
        assert retrieved_job.id == "test_job_123"
        assert retrieved_job.status == "completed"
    
    def test_get_collection_job_not_exists(self, service):
        """Test getting non-existent collection job."""
        job = service.get_collection_job("nonexistent_job")
        assert job is None
    
    def test_list_collection_jobs_empty(self, service):
        """Test listing collection jobs when none exist."""
        jobs = service.list_collection_jobs()
        assert isinstance(jobs, list)
        assert len(jobs) == 0
    
    def test_list_collection_jobs_with_jobs(self, service):
        """Test listing collection jobs."""
        # Create jobs
        job1 = DataCollectionJob(id="job1", status="completed")
        job2 = DataCollectionJob(id="job2", status="running")
        
        service.collection_jobs["job1"] = job1
        service.collection_jobs["job2"] = job2
        
        # List jobs
        jobs = service.list_collection_jobs()
        
        assert len(jobs) == 2
        assert any(j.id == "job1" for j in jobs)
        assert any(j.id == "job2" for j in jobs)
    
    def test_get_samples_by_type(self, service, sample_training_data):
        """Test getting samples filtered by error type."""
        # Add training data
        service.data_pipeline.add_training_data(
            sample_training_data,
            validate=False
        )
        
        # Get samples by type
        samples = service.get_samples_by_type("syntax_error")
        
        assert isinstance(samples, list)
        assert len(samples) == 10
        
        # Verify all samples have the correct error type
        for sample in samples:
            assert any(
                error.type.value == "syntax_error"
                for error in sample.ground_truth_errors
            )
    
    def test_get_samples_by_type_no_matches(self, service, sample_training_data):
        """Test getting samples by type with no matches."""
        service.data_pipeline.add_training_data(
            sample_training_data,
            validate=False
        )
        
        samples = service.get_samples_by_type("nonexistent_type")
        assert len(samples) == 0
    
    def test_get_samples_by_language(self, service, sample_training_data):
        """Test getting samples filtered by language."""
        # Add training data
        service.data_pipeline.add_training_data(
            sample_training_data,
            validate=False
        )
        
        # Get samples by language
        samples = service.get_samples_by_language("python")
        
        assert isinstance(samples, list)
        assert len(samples) == 10
        
        # Verify all samples are Python
        for sample in samples:
            assert sample.language == "python"
    
    def test_get_samples_by_language_case_insensitive(
        self,
        service,
        sample_training_data
    ):
        """Test getting samples by language is case-insensitive."""
        service.data_pipeline.add_training_data(
            sample_training_data,
            validate=False
        )
        
        # Test with different cases
        samples_lower = service.get_samples_by_language("python")
        samples_upper = service.get_samples_by_language("PYTHON")
        samples_mixed = service.get_samples_by_language("Python")
        
        assert len(samples_lower) == 10
        assert len(samples_upper) == 10
        assert len(samples_mixed) == 10
    
    def test_clear_dataset(self, service, sample_training_data):
        """Test clearing dataset."""
        # Add training data
        service.data_pipeline.add_training_data(
            sample_training_data,
            validate=False
        )
        
        # Verify data exists
        stats_before = service.get_statistics()
        assert stats_before.total_examples == 10
        
        # Clear dataset
        service.clear_dataset()
        
        # Verify data is cleared
        stats_after = service.get_statistics()
        assert stats_after.total_examples == 0
        assert stats_after.total_errors == 0
        
        # Verify stats are reset
        assert service.dataset_manager.stats['total_collected'] == 0
        assert service.dataset_manager.stats['total_validated'] == 0
        assert service.dataset_manager.stats['total_synthetic'] == 0
    
    def test_get_statistics_with_quality_score(
        self,
        service,
        sample_training_data
    ):
        """Test getting statistics includes quality score."""
        # Add training data
        service.data_pipeline.add_training_data(
            sample_training_data,
            validate=False
        )
        
        # Get statistics
        stats = service.get_statistics()
        
        # Quality score should be set (from mocked _calculate_quality_metrics in fixture)
        assert stats.quality_score == 0.9
