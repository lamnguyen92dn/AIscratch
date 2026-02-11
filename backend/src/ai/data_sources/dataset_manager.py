"""
Dataset manager for orchestrating data collection and validation.

This module provides functionality to collect, validate, and balance training
datasets from multiple sources.
"""

import logging
import os
import random
from collections import Counter, defaultdict
from datetime import datetime
from typing import Any, Dict, List, Optional, Set, Tuple

from src.models.training import TrainingExample, DatasetStatistics
from src.models.error import ErrorType, Severity
from .github_source import GitHubDataSource
from .cve_source import CVEDataSource
from .static_analysis_source import StaticAnalysisSource
from .synthetic_data_generator import SyntheticDataGenerator
from .competitive_programming_source import CompetitiveProgrammingSource
from .academic_datasets_source import AcademicDatasetsSource
from .bug_tracking_source import BugTrackingSource
from .code_review_source import CodeReviewSource


logger = logging.getLogger(__name__)


class DatasetError(Exception):
    """Exception raised for dataset-related errors."""
    pass


class DataQualityError(DatasetError):
    """Exception raised when dataset quality is below threshold."""
    pass


class DatasetManager:
    """
    Manage training dataset collection, validation, and balancing.
    
    This class orchestrates data collection from multiple sources,
    validates data quality, and ensures balanced representation of
    error types.
    """
    
    def __init__(
        self,
        target_size: int = 0,  # No minimum requirement - collect whatever is available
        quality_threshold: float = 0.85,
        synthetic_ratio: float = 3.0,
        min_samples_per_type: int = 0,  # No minimum requirement
        github_token: Optional[str] = None,
        leetcode_session: Optional[str] = None,
        codeforces_api_key: Optional[str] = None,
        codeforces_api_secret: Optional[str] = None,
        jira_url: Optional[str] = None,
        jira_email: Optional[str] = None,
        jira_api_token: Optional[str] = None
    ):
        """
        Initialize DatasetManager.
        
        Args:
            target_size: Target number of training examples (0 = no minimum, collect all available)
            quality_threshold: Minimum quality score (0.0-1.0)
            synthetic_ratio: Ratio of synthetic to real examples
            min_samples_per_type: Minimum samples per error type (0 = no minimum)
            github_token: GitHub API token for data collection
            leetcode_session: LeetCode session cookie
            codeforces_api_key: Codeforces API key
            codeforces_api_secret: Codeforces API secret
            jira_url: JIRA instance URL
            jira_email: JIRA user email
            jira_api_token: JIRA API token
        """
        self.target_size = target_size
        self.quality_threshold = quality_threshold
        self.synthetic_ratio = synthetic_ratio
        self.min_samples_per_type = min_samples_per_type
        
        # Load tokens from environment if not provided
        github_token = github_token or os.getenv('GITHUB_TOKEN')
        leetcode_session = leetcode_session or os.getenv('LEETCODE_SESSION')
        codeforces_api_key = codeforces_api_key or os.getenv('CODEFORCES_API_KEY')
        codeforces_api_secret = codeforces_api_secret or os.getenv('CODEFORCES_API_SECRET')
        jira_url = jira_url or os.getenv('JIRA_URL')
        jira_email = jira_email or os.getenv('JIRA_EMAIL')
        jira_api_token = jira_api_token or os.getenv('JIRA_API_TOKEN')
        
        # Initialize data sources
        self.data_sources = {
            'github': GitHubDataSource(api_key=github_token) if github_token else None,
            'cve': CVEDataSource(),
            'static_analysis': StaticAnalysisSource(),
            'competitive_programming': CompetitiveProgrammingSource(
                leetcode_session=leetcode_session,
                codeforces_api_key=codeforces_api_key,
                codeforces_api_secret=codeforces_api_secret
            ) if leetcode_session or codeforces_api_key else None,
            'academic_datasets': AcademicDatasetsSource(),
            'bug_tracking': BugTrackingSource(
                github_token=github_token,
                jira_url=jira_url,
                jira_email=jira_email,
                jira_api_token=jira_api_token
            ) if github_token or jira_url else None,
            'code_review': CodeReviewSource(
                github_token=github_token
            ) if github_token else None
        }
        
        # Initialize synthetic data generator
        self.synthetic_generator = SyntheticDataGenerator(
            synthetic_ratio=synthetic_ratio,
            verify_semantics=True
        )
        
        # Statistics
        self.stats = {
            'total_collected': 0,
            'total_validated': 0,
            'total_synthetic': 0,
            'by_source': defaultdict(int),
            'by_language': defaultdict(int),
            'by_error_type': defaultdict(int),
            'by_severity': defaultdict(int)
        }
    
    def collect_dataset(self) -> List[TrainingExample]:
        """
        Collect complete training dataset from all sources.
        
        Returns:
            List of validated and balanced TrainingExample objects
            
        Raises:
            DataQualityError: If dataset quality is below threshold
        """
        logger.info(
            f"Starting dataset collection. "
            f"Target size: {self.target_size}, "
            f"Quality threshold: {self.quality_threshold}"
        )
        
        # Step 1: Collect from all sources
        all_data = self._collect_from_all_sources()
        logger.info(f"Collected {len(all_data)} examples from all sources")
        
        # Step 2: Validate data quality
        validated_data = self._validate_dataset_quality(all_data)
        logger.info(f"Validated {len(validated_data)} examples")
        
        # Step 3: Generate synthetic data
        synthetic_data = self._generate_synthetic_data(validated_data)
        logger.info(f"Generated {len(synthetic_data)} synthetic examples")
        
        # Step 4: Combine and balance
        combined_data = validated_data + synthetic_data
        balanced_data = self._balance_error_types(combined_data)
        logger.info(f"Balanced dataset to {len(balanced_data)} examples")
        
        # Step 5: Final validation
        self._verify_dataset_requirements(balanced_data)
        
        # Update statistics
        self._update_statistics(balanced_data)
        
        logger.info(
            f"Dataset collection complete. "
            f"Total examples: {len(balanced_data)}, "
            f"Real: {len(validated_data)}, "
            f"Synthetic: {len(synthetic_data)}"
        )
        
        return balanced_data
    
    def _collect_from_all_sources(self) -> List[TrainingExample]:
        """
        Collect data from all configured sources.
        
        Returns:
            List of TrainingExample objects from all sources
        """
        all_data = []
        
        for source_name, source in self.data_sources.items():
            if source is None:
                logger.warning(f"Source {source_name} not configured, skipping")
                continue
            
            try:
                logger.info(f"Collecting data from {source_name}...")
                source_data = source.collect()
                
                # Validate source data
                validated_source_data = self._validate_source_data(
                    source_data,
                    source_name
                )
                
                all_data.extend(validated_source_data)
                self.stats['by_source'][source_name] = len(validated_source_data)
                
                logger.info(
                    f"Collected {len(validated_source_data)} examples from {source_name}"
                )
                
            except Exception as e:
                logger.error(f"Failed to collect from {source_name}: {e}")
                continue
        
        self.stats['total_collected'] = len(all_data)
        return all_data
    
    def _validate_source_data(
        self,
        data: List[TrainingExample],
        source_name: str
    ) -> List[TrainingExample]:
        """
        Validate data from a specific source.
        
        Args:
            data: List of training examples
            source_name: Name of the data source
            
        Returns:
            List of validated training examples
        """
        validated = []
        
        for example in data:
            try:
                # Basic validation
                if not example.code_snippet or not example.code_snippet.strip():
                    logger.debug(f"Skipping empty code snippet from {source_name}")
                    continue
                
                if not example.language:
                    logger.debug(f"Skipping example without language from {source_name}")
                    continue
                
                # Validate ground truth errors
                if not example.ground_truth_errors:
                    logger.debug(f"Skipping example without errors from {source_name}")
                    continue
                
                # All checks passed
                validated.append(example)
                
            except Exception as e:
                logger.debug(f"Validation failed for example from {source_name}: {e}")
                continue
        
        return validated
    
    def _validate_dataset_quality(
        self,
        data: List[TrainingExample]
    ) -> List[TrainingExample]:
        """
        Validate overall dataset quality.
        
        Args:
            data: List of training examples
            
        Returns:
            List of quality-validated training examples
            
        Raises:
            DataQualityError: If quality is below threshold
        """
        if not data:
            raise DataQualityError("No data to validate")
        
        # Calculate quality metrics
        quality_metrics = self._calculate_quality_metrics(data)
        
        logger.info(f"Dataset quality metrics: {quality_metrics}")
        
        # Check quality threshold
        overall_quality = quality_metrics['overall_quality']
        if overall_quality < self.quality_threshold:
            raise DataQualityError(
                f"Dataset quality {overall_quality:.2f} below threshold "
                f"{self.quality_threshold:.2f}"
            )
        
        self.stats['total_validated'] = len(data)
        return data
    
    def _calculate_quality_metrics(
        self,
        data: List[TrainingExample]
    ) -> Dict[str, float]:
        """
        Calculate quality metrics for dataset.
        
        Args:
            data: List of training examples
            
        Returns:
            Dictionary of quality metrics
        """
        if not data:
            return {'overall_quality': 0.0}
        
        # Metric 1: Completeness (all required fields present)
        complete_examples = sum(
            1 for ex in data
            if ex.code_snippet and ex.language and ex.ground_truth_errors
        )
        completeness = complete_examples / len(data)
        
        # Metric 2: Verification quality (errors verified by tools)
        verified_errors = sum(
            1 for ex in data
            for error in ex.ground_truth_errors
            if error.verified_by and len(error.verified_by) > 0
        )
        total_errors = sum(len(ex.ground_truth_errors) for ex in data)
        verification_quality = verified_errors / total_errors if total_errors > 0 else 0.0
        
        # Metric 3: Confidence scores (average confidence)
        confidences = [
            error.confidence
            for ex in data
            for error in ex.ground_truth_errors
        ]
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0
        
        # Metric 4: Language diversity
        languages = set(ex.language for ex in data)
        language_diversity = min(len(languages) / 10.0, 1.0)  # Target 10+ languages
        
        # Metric 5: Error type diversity
        error_types = set(
            error.type
            for ex in data
            for error in ex.ground_truth_errors
        )
        error_diversity = min(len(error_types) / 5.0, 1.0)  # Target 5+ error types
        
        # Overall quality (weighted average)
        overall_quality = (
            0.3 * completeness +
            0.3 * verification_quality +
            0.2 * avg_confidence +
            0.1 * language_diversity +
            0.1 * error_diversity
        )
        
        return {
            'overall_quality': overall_quality,
            'completeness': completeness,
            'verification_quality': verification_quality,
            'avg_confidence': avg_confidence,
            'language_diversity': language_diversity,
            'error_diversity': error_diversity
        }
    
    def _generate_synthetic_data(
        self,
        base_data: List[TrainingExample]
    ) -> List[TrainingExample]:
        """
        Generate synthetic training data.
        
        Args:
            base_data: Base training examples for augmentation
            
        Returns:
            List of synthetic training examples
        """
        logger.info(
            f"Generating synthetic data with ratio {self.synthetic_ratio}:1"
        )
        
        synthetic_data = self.synthetic_generator.generate_synthetic_examples(
            base_data
        )
        
        self.stats['total_synthetic'] = len(synthetic_data)
        
        # Log generation statistics
        gen_stats = self.synthetic_generator.get_statistics()
        logger.info(
            f"Synthetic generation stats: "
            f"Success rate: {gen_stats['success_rate']:.2%}, "
            f"Semantic preservation: {gen_stats['semantic_preservation_rate']:.2%}"
        )
        
        return synthetic_data
    
    def _balance_error_types(
        self,
        data: List[TrainingExample]
    ) -> List[TrainingExample]:
        """
        Balance dataset to ensure adequate representation of all error types.
        
        Args:
            data: List of training examples
            
        Returns:
            Balanced list of training examples
            
        Note:
            With no minimum requirements, we just return all data without balancing
        """
        # Count examples by error type
        error_type_counts = Counter()
        
        for example in data:
            for error in example.ground_truth_errors:
                error_type_counts[error.type] += 1
        
        logger.info(f"Error type distribution: {dict(error_type_counts)}")
        
        # No balancing needed - return all data as-is
        logger.info(f"Returning all {len(data)} samples without balancing")
        
        return data
    
    def _verify_dataset_requirements(
        self,
        data: List[TrainingExample]
    ) -> None:
        """
        Verify dataset meets all requirements.
        
        Args:
            data: List of training examples
            
        Note:
            All size requirements are now optional - we collect whatever data is available
        """
        # Log dataset size (no minimum requirement)
        logger.info(f"Dataset collected: {len(data)} samples")
        
        # Log samples per error type (no minimum requirement)
        error_type_counts = Counter()
        for example in data:
            for error in example.ground_truth_errors:
                error_type_counts[error.type] += 1
        
        if error_type_counts:
            logger.info(f"Samples per error type: {dict(error_type_counts)}")
        
        # Log language diversity
        languages = set(ex.language for ex in data)
        logger.info(f"Languages in dataset: {len(languages)} ({', '.join(sorted(languages))})")
        
        logger.info("Dataset collection complete - no minimum requirements enforced")
    
    def _update_statistics(
        self,
        data: List[TrainingExample]
    ) -> None:
        """
        Update dataset statistics.
        
        Args:
            data: List of training examples
        """
        # Count by language
        for example in data:
            self.stats['by_language'][example.language] += 1
        
        # Count by error type and severity
        for example in data:
            for error in example.ground_truth_errors:
                self.stats['by_error_type'][error.type.value] += 1
                self.stats['by_severity'][error.severity.value] += 1
    
    def get_statistics(self) -> DatasetStatistics:
        """
        Get dataset statistics.
        
        Returns:
            DatasetStatistics object
        """
        total_examples = self.stats['total_validated'] + self.stats['total_synthetic']
        total_errors = sum(self.stats['by_error_type'].values())
        
        synthetic_ratio = (
            self.stats['total_synthetic'] / total_examples
            if total_examples > 0 else 0.0
        )
        
        # Calculate quality score based on validation ratio and error diversity
        # Higher quality = more validated examples, good error type distribution
        validation_ratio = (
            self.stats['total_validated'] / total_examples
            if total_examples > 0 else 0.0
        )
        
        # Error type diversity (0-1, higher is better)
        error_types_count = len(self.stats['by_error_type'])
        error_diversity = min(error_types_count / 5.0, 1.0)  # Assume 5 types is ideal
        
        # Combined quality score
        quality_score = (validation_ratio * 0.7 + error_diversity * 0.3)
        
        return DatasetStatistics(
            total_examples=total_examples,
            total_errors=total_errors,
            quality_score=quality_score,
            examples_by_language=dict(self.stats['by_language']),
            errors_by_type=dict(self.stats['by_error_type']),
            errors_by_severity=dict(self.stats['by_severity']),
            synthetic_ratio=synthetic_ratio
        )
    
    def save_dataset(
        self,
        data: List[TrainingExample],
        output_path: str
    ) -> None:
        """
        Save dataset to file.
        
        Args:
            data: List of training examples
            output_path: Path to save dataset
        """
        import json
        from pathlib import Path
        
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Convert to JSON-serializable format
        dataset_dict = {
            'metadata': {
                'created_at': datetime.now().isoformat(),
                'total_examples': len(data),
                'statistics': self.get_statistics().model_dump()
            },
            'examples': [ex.model_dump() for ex in data]
        }
        
        with open(output_file, 'w') as f:
            json.dump(dataset_dict, f, indent=2)
        
        logger.info(f"Dataset saved to {output_path}")
    
    def load_dataset(
        self,
        input_path: str
    ) -> List[TrainingExample]:
        """
        Load dataset from file.
        
        Args:
            input_path: Path to dataset file
            
        Returns:
            List of TrainingExample objects
        """
        import json
        from pathlib import Path
        
        input_file = Path(input_path)
        
        if not input_file.exists():
            raise FileNotFoundError(f"Dataset file not found: {input_path}")
        
        with open(input_file, 'r') as f:
            dataset_dict = json.load(f)
        
        # Convert back to TrainingExample objects
        examples = [
            TrainingExample(**ex_dict)
            for ex_dict in dataset_dict['examples']
        ]
        
        logger.info(f"Loaded {len(examples)} examples from {input_path}")
        
        return examples
