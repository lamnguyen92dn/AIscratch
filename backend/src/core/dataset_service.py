"""
Dataset Service for managing training datasets.

This module provides functionality to manage training datasets including:
- Getting dataset statistics
- Validating dataset quality
- Listing data sources
- Starting data collection

Validates: Requirements 8.1, 8.5
"""

import logging
from datetime import datetime
from typing import Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, Field

from ..models.training import DatasetStatistics, TrainingExample
from ..ai.data_sources.dataset_manager import DatasetManager
from ..core.data_pipeline import DataPipeline, DataValidationResult
import os


logger = logging.getLogger(__name__)


class DataSourceInfo(BaseModel):
    """Information about a data source."""
    
    name: str = Field(..., description="Data source name")
    type: str = Field(..., description="Data source type")
    status: str = Field(..., description="Status (active, inactive, error)")
    last_updated: Optional[datetime] = Field(None, description="Last update timestamp")
    samples_collected: int = Field(default=0, ge=0, description="Number of samples collected")
    error_rate: float = Field(default=0.0, ge=0.0, le=1.0, description="Error rate during collection")
    description: str = Field(default="", description="Data source description")


class DataCollectionJob(BaseModel):
    """Data collection job information."""
    
    id: str = Field(default_factory=lambda: str(uuid4()), description="Job ID")
    status: str = Field(default="pending", description="Job status")
    started_at: Optional[datetime] = Field(None, description="Start timestamp")
    completed_at: Optional[datetime] = Field(None, description="Completion timestamp")
    total_collected: int = Field(default=0, ge=0, description="Total samples collected")
    sources: List[str] = Field(default_factory=list, description="Data sources used")
    error_message: Optional[str] = Field(None, description="Error message if failed")


class DatasetService:
    """
    Service for managing training datasets.
    
    This service provides functionality to:
    - Get dataset statistics
    - Validate dataset quality
    - List available data sources
    - Start data collection jobs
    
    Validates: Requirements 8.1, 8.5
    """
    
    def __init__(
        self,
        github_token: Optional[str] = None,
        target_size: int = 0,  # No minimum requirement - collect whatever is available
        quality_threshold: float = 0.85
    ):
        """
        Initialize DatasetService.
        
        Args:
            github_token: GitHub API token for data collection
            target_size: Target dataset size (0 = no minimum, collect all available data)
            quality_threshold: Minimum quality threshold
        """
        self.github_token = github_token or os.getenv('GITHUB_TOKEN')
        self.target_size = target_size
        self.quality_threshold = quality_threshold
        
        # Initialize data pipeline with no minimum requirements
        self.data_pipeline = DataPipeline(min_samples_per_type=0)  # No minimum
        
        # Initialize dataset manager with all tokens from environment
        self.dataset_manager = DatasetManager(
            target_size=target_size,
            quality_threshold=quality_threshold,
            github_token=self.github_token
        )
        
        # Track collection jobs
        self.collection_jobs: Dict[str, DataCollectionJob] = {}
        
        logger.info("DatasetService initialized")
    
    def get_statistics(self) -> DatasetStatistics:
        """
        Get dataset statistics.
        
        Validates: Requirement 8.5
        
        Returns:
            DatasetStatistics: Current dataset statistics
        
        Example:
            >>> service = DatasetService()
            >>> stats = service.get_statistics()
            >>> stats.total_examples
            50000
        """
        logger.info("Getting dataset statistics")
        
        # Get statistics from dataset manager
        stats = self.dataset_manager.get_statistics()
        
        logger.info(
            f"Dataset statistics: {stats.total_examples} examples, "
            f"quality score: {stats.quality_score:.2f}"
        )
        
        return stats
    
    def validate_dataset(self) -> DataValidationResult:
        """
        Validate dataset quality.
        
        Validates: Requirement 8.5
        
        Returns:
            DataValidationResult: Validation result with details
        
        Example:
            >>> service = DatasetService()
            >>> result = service.validate_dataset()
            >>> result.is_valid
            True
        """
        logger.info("Validating dataset quality")
        
        # Get current training data
        training_data = self.data_pipeline.get_training_data()
        
        # Validate using data pipeline
        validation_result = self.data_pipeline.validate_data(training_data)
        
        if validation_result.is_valid:
            logger.info("Dataset validation passed")
        else:
            logger.warning(
                f"Dataset validation failed: {validation_result.validation_errors}"
            )
        
        return validation_result
    
    def list_data_sources(self) -> List[DataSourceInfo]:
        """
        List available data sources.
        
        Validates: Requirement 8.1
        
        Returns:
            List[DataSourceInfo]: List of data source information
        
        Example:
            >>> service = DatasetService()
            >>> sources = service.list_data_sources()
            >>> len(sources)
            7
        """
        logger.info("Listing data sources")
        
        sources = []
        
        # 1. GitHub source
        github_token = os.getenv('GITHUB_TOKEN')
        github_source = DataSourceInfo(
            name="github",
            type="repository_mining",
            status="active" if github_token else "inactive",
            description="Mine GitHub repositories for bug fix commits",
            samples_collected=self.dataset_manager.stats['by_source'].get('github', 0),
            error_rate=0.0
        )
        sources.append(github_source)
        
        # 2. CVE source
        cve_source = DataSourceInfo(
            name="cve",
            type="vulnerability_database",
            status="active",
            description="Collect vulnerability examples from CVE database",
            samples_collected=self.dataset_manager.stats['by_source'].get('cve', 0),
            error_rate=0.0
        )
        sources.append(cve_source)
        
        # 3. Static analysis source
        static_source = DataSourceInfo(
            name="static_analysis",
            type="static_analysis_tools",
            status="active",
            description="Run static analysis tools (ESLint, Pylint, Bandit)",
            samples_collected=self.dataset_manager.stats['by_source'].get('static_analysis', 0),
            error_rate=0.0
        )
        sources.append(static_source)
        
        # 4. Competitive programming source
        leetcode_session = os.getenv('LEETCODE_SESSION')
        codeforces_key = os.getenv('CODEFORCES_API_KEY')
        comp_prog_source = DataSourceInfo(
            name="competitive_programming",
            type="competitive_platforms",
            status="active" if (leetcode_session or codeforces_key) else "inactive",
            description="Collect from LeetCode, Codeforces, HackerRank",
            samples_collected=self.dataset_manager.stats['by_source'].get('competitive_programming', 0),
            error_rate=0.0
        )
        sources.append(comp_prog_source)
        
        # 5. Academic datasets source
        academic_source = DataSourceInfo(
            name="academic_datasets",
            type="research_datasets",
            status="active",
            description="Collect from Defects4J, CodeXGLUE, BigCloneBench, Devign",
            samples_collected=self.dataset_manager.stats['by_source'].get('academic_datasets', 0),
            error_rate=0.0
        )
        sources.append(academic_source)
        
        # 6. Bug tracking source
        jira_url = os.getenv('JIRA_URL')
        bug_tracking_source = DataSourceInfo(
            name="bug_tracking",
            type="bug_tracking_systems",
            status="active" if (github_token or jira_url) else "inactive",
            description="Collect from JIRA, Bugzilla, GitHub Issues",
            samples_collected=self.dataset_manager.stats['by_source'].get('bug_tracking', 0),
            error_rate=0.0
        )
        sources.append(bug_tracking_source)
        
        # 7. Code review source
        code_review_source = DataSourceInfo(
            name="code_review",
            type="code_review_platforms",
            status="active" if github_token else "inactive",
            description="Collect from GitHub PRs, Gerrit, Phabricator",
            samples_collected=self.dataset_manager.stats['by_source'].get('code_review', 0),
            error_rate=0.0
        )
        sources.append(code_review_source)
        
        logger.info(f"Found {len(sources)} data sources")
        
        return sources
    
    def start_data_collection(
        self,
        sources: Optional[List[str]] = None
    ) -> DataCollectionJob:
        """
        Start data collection job.
        
        Validates: Requirement 8.1
        
        Args:
            sources: List of source names to collect from (None = all sources)
        
        Returns:
            DataCollectionJob: Information about the started job
        
        Example:
            >>> service = DatasetService()
            >>> job = service.start_data_collection()
            >>> job.status
            'running'
        """
        logger.info(f"Starting data collection job from sources: {sources}")
        
        # Create job
        job = DataCollectionJob(
            status="running",
            started_at=datetime.utcnow(),
            sources=sources or ["github", "cve", "static_analysis"]
        )
        
        # Store job
        self.collection_jobs[job.id] = job
        
        try:
            # Collect dataset
            collected_data = self.dataset_manager.collect_dataset()
            
            # Add to data pipeline (validation only checks for empty dataset)
            self.data_pipeline.add_training_data(collected_data, validate=True)
            
            # Update job status
            job.status = "completed"
            job.completed_at = datetime.utcnow()
            job.total_collected = len(collected_data)
            
            logger.info(
                f"Data collection job {job.id} completed. "
                f"Collected {job.total_collected} samples"
            )
            
        except Exception as e:
            logger.error(f"Data collection job {job.id} failed: {e}")
            job.status = "failed"
            job.completed_at = datetime.utcnow()
            job.error_message = str(e)
        
        return job
    
    def get_collection_job(self, job_id: str) -> Optional[DataCollectionJob]:
        """
        Get data collection job by ID.
        
        Args:
            job_id: Job ID
        
        Returns:
            Optional[DataCollectionJob]: Job information or None if not found
        """
        return self.collection_jobs.get(job_id)
    
    def list_collection_jobs(self) -> List[DataCollectionJob]:
        """
        List all data collection jobs.
        
        Returns:
            List[DataCollectionJob]: List of all jobs
        """
        return list(self.collection_jobs.values())
    
    def get_samples_by_type(self, error_type: str) -> List[TrainingExample]:
        """
        Get training samples filtered by error type.
        
        Args:
            error_type: Error type to filter by
        
        Returns:
            List[TrainingExample]: Filtered training examples
        """
        return self.data_pipeline.get_data_by_type(error_type)
    
    def get_samples_by_language(self, language: str) -> List[TrainingExample]:
        """
        Get training samples filtered by programming language.
        
        Args:
            language: Programming language to filter by
        
        Returns:
            List[TrainingExample]: Filtered training examples
        """
        return self.data_pipeline.get_data_by_language(language)
    
    def clear_dataset(self):
        """Clear all training data."""
        logger.info("Clearing dataset")
        self.data_pipeline.clear_data()
        self.dataset_manager.stats = {
            'total_collected': 0,
            'total_validated': 0,
            'total_synthetic': 0,
            'by_source': {},
            'by_language': {},
            'by_error_type': {},
            'by_severity': {}
        }
        logger.info("Dataset cleared")
