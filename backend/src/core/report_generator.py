"""
Report Generator for AI Code Analyzer.

This module generates comprehensive analysis reports with summary statistics,
detailed error information, and quality metrics.
"""

import logging
from datetime import datetime, timezone
from typing import Dict, List, Optional
from collections import defaultdict

from ..models.error import DetectedError, Severity
from ..models.report import AnalysisReport, ReportSummary, QualityMetrics
from ..models.project import ProjectStructure

logger = logging.getLogger(__name__)


class ReportGenerator:
    """
    Generate comprehensive analysis reports.
    
    Generates summary reports, detailed error reports, and includes confidence scores
    for all detected errors. Supports filtering and grouping of errors.
    
    Requirements:
        - 5.1: Generate summary report with error counts by type
        - 5.2: Generate detailed report for each error with description, location, confidence
        - 5.5: Provide statistics about overall code quality
    """
    
    def __init__(self):
        """Initialize the report generator."""
        self.logger = logging.getLogger(__name__)
    
    def generate_report(
        self,
        project: ProjectStructure,
        errors: List[DetectedError],
        analysis_duration: Optional[float] = None,
        project_id: Optional[str] = None,
        analysis_id: Optional[str] = None
    ) -> AnalysisReport:
        """
        Generate a complete analysis report.
        
        Args:
            project: The analyzed project structure
            errors: List of detected errors
            analysis_duration: Time taken for analysis in seconds
            project_id: Unique identifier for the project
            analysis_id: Unique identifier for this analysis
            
        Returns:
            Complete analysis report with summary, errors, and metrics
            
        Raises:
            ValueError: If project or errors are invalid
        """
        if project is None:
            raise ValueError("Project cannot be None")
        
        if errors is None:
            errors = []
        
        self.logger.info(
            f"Generating report for project with {len(errors)} errors"
        )
        
        # Generate summary statistics
        summary = self._generate_summary(project, errors)
        
        # Calculate quality metrics
        metrics = self._calculate_quality_metrics(project, errors)
        
        # Estimate false positive rate
        fpr_estimate = self._estimate_false_positive_rate(errors)
        
        # Create the report
        report = AnalysisReport(
            project_id=project_id or project.name,
            analysis_id=analysis_id,
            timestamp=datetime.now(timezone.utc),
            duration=analysis_duration,
            summary=summary,
            errors=errors,
            metrics=metrics,
            false_positive_estimate=fpr_estimate,
            status="completed"
        )
        
        self.logger.info(
            f"Report generated: {summary.total_errors} errors, "
            f"FPR estimate: {fpr_estimate:.2%}"
        )
        
        return report
    
    def _generate_summary(
        self,
        project: ProjectStructure,
        errors: List[DetectedError]
    ) -> ReportSummary:
        """
        Generate summary statistics for the report.
        
        Args:
            project: The analyzed project
            errors: List of detected errors
            
        Returns:
            Summary with file counts, line counts, and error counts by severity
        """
        # Count errors by severity
        severity_counts = {
            Severity.CRITICAL: 0,
            Severity.HIGH: 0,
            Severity.MEDIUM: 0,
            Severity.LOW: 0
        }
        
        for error in errors:
            severity_counts[error.severity] += 1
        
        # Calculate total lines of code
        total_lines = sum(
            len(file.content.splitlines()) 
            for file in project.files 
            if file.content
        )
        
        summary = ReportSummary(
            total_files=len(project.files),
            total_lines=total_lines,
            total_errors=len(errors),
            critical_count=severity_counts[Severity.CRITICAL],
            high_count=severity_counts[Severity.HIGH],
            medium_count=severity_counts[Severity.MEDIUM],
            low_count=severity_counts[Severity.LOW]
        )
        
        return summary
    
    def _calculate_quality_metrics(
        self,
        project: ProjectStructure,
        errors: List[DetectedError]
    ) -> QualityMetrics:
        """
        Calculate quality metrics for the analyzed code.
        
        Args:
            project: The analyzed project
            errors: List of detected errors
            
        Returns:
            Quality metrics including error density, complexity, and maintainability
        """
        total_files = len(project.files)
        total_lines = sum(
            len(file.content.splitlines()) 
            for file in project.files 
            if file.content
        )
        
        # Calculate error density (errors per 1000 lines)
        error_density = (len(errors) / total_lines * 1000) if total_lines > 0 else 0.0
        
        # Calculate average complexity score
        complexity_score = self._calculate_complexity_score(project, errors)
        
        # Calculate maintainability index
        maintainability_index = self._calculate_maintainability_index(
            total_lines,
            error_density,
            complexity_score
        )
        
        metrics = QualityMetrics(
            total_lines=total_lines,
            total_files=total_files,
            error_density=round(error_density, 2),
            complexity_score=round(complexity_score, 2),
            maintainability_index=round(maintainability_index, 2)
        )
        
        return metrics
    
    def _calculate_complexity_score(
        self,
        project: ProjectStructure,
        errors: List[DetectedError]
    ) -> float:
        """
        Calculate average complexity score based on errors and project structure.
        
        Args:
            project: The analyzed project
            errors: List of detected errors
            
        Returns:
            Average complexity score (0-100, lower is better)
        """
        # Base complexity from project size
        base_complexity = min(len(project.files) / 10, 10.0)
        
        # Add complexity from high-complexity errors
        complexity_errors = [
            e for e in errors 
            if 'complexity' in e.message.lower() or 'nested' in e.message.lower()
        ]
        complexity_penalty = len(complexity_errors) * 0.5
        
        # Calculate final score
        complexity_score = base_complexity + complexity_penalty
        
        return min(complexity_score, 100.0)
    
    def _calculate_maintainability_index(
        self,
        total_lines: int,
        error_density: float,
        complexity_score: float
    ) -> float:
        """
        Calculate maintainability index (0-100, higher is better).
        
        Based on industry-standard maintainability index formula:
        MI = max(0, (171 - 5.2 * ln(V) - 0.23 * G - 16.2 * ln(L)) * 100 / 171)
        
        Simplified version using available metrics:
        - V (volume): approximated by total_lines
        - G (complexity): complexity_score
        - L (lines): total_lines
        
        Args:
            total_lines: Total lines of code
            error_density: Errors per 1000 lines
            complexity_score: Average complexity score
            
        Returns:
            Maintainability index (0-100)
        """
        import math
        
        # Start with perfect score
        mi = 100.0
        
        # Penalize for size (logarithmic)
        if total_lines > 0:
            size_penalty = 5 * math.log(total_lines / 100 + 1)
            mi -= size_penalty
        
        # Penalize for complexity
        complexity_penalty = complexity_score * 0.5
        mi -= complexity_penalty
        
        # Penalize for error density
        error_penalty = error_density * 2
        mi -= error_penalty
        
        # Ensure within bounds
        return max(0.0, min(100.0, mi))
    
    def _estimate_false_positive_rate(
        self,
        errors: List[DetectedError]
    ) -> float:
        """
        Estimate the false positive rate based on error confidence scores.
        
        Uses a weighted average where:
        - High confidence errors (>0.9) contribute 5% FPR
        - Medium confidence errors (0.7-0.9) contribute 15% FPR
        - Low confidence errors (<0.7) contribute 35% FPR
        
        Args:
            errors: List of detected errors
            
        Returns:
            Estimated false positive rate (0.0 to 1.0)
        """
        if not errors:
            return 0.0
        
        # Categorize errors by confidence
        high_confidence = [e for e in errors if e.confidence > 0.9]
        medium_confidence = [e for e in errors if 0.7 <= e.confidence <= 0.9]
        low_confidence = [e for e in errors if e.confidence < 0.7]
        
        total = len(errors)
        
        # Calculate weighted FPR
        fpr = (
            (len(high_confidence) / total * 0.05) +
            (len(medium_confidence) / total * 0.15) +
            (len(low_confidence) / total * 0.35)
        )
        
        return min(fpr, 1.0)
    
    def group_errors_by_type(
        self,
        errors: List[DetectedError]
    ) -> Dict[str, List[DetectedError]]:
        """
        Group errors by their type.
        
        Args:
            errors: List of detected errors
            
        Returns:
            Dictionary mapping error types to lists of errors
        """
        grouped = defaultdict(list)
        
        for error in errors:
            grouped[error.type.value].append(error)
        
        return dict(grouped)
    
    def group_errors_by_severity(
        self,
        errors: List[DetectedError]
    ) -> Dict[Severity, List[DetectedError]]:
        """
        Group errors by their severity level.
        
        Args:
            errors: List of detected errors
            
        Returns:
            Dictionary mapping severity levels to lists of errors
        """
        grouped = defaultdict(list)
        
        for error in errors:
            grouped[error.severity].append(error)
        
        return dict(grouped)
    
    def group_errors_by_file(
        self,
        errors: List[DetectedError]
    ) -> Dict[str, List[DetectedError]]:
        """
        Group errors by the file they occur in.
        
        Args:
            errors: List of detected errors
            
        Returns:
            Dictionary mapping file paths to lists of errors
        """
        grouped = defaultdict(list)
        
        for error in errors:
            grouped[error.location.file_path].append(error)
        
        return dict(grouped)
    
    def filter_by_confidence(
        self,
        errors: List[DetectedError],
        min_confidence: float = 0.5
    ) -> List[DetectedError]:
        """
        Filter errors by minimum confidence threshold.
        
        Args:
            errors: List of detected errors
            min_confidence: Minimum confidence threshold (0.0 to 1.0)
            
        Returns:
            Filtered list of errors
            
        Raises:
            ValueError: If min_confidence is not between 0 and 1
        """
        if not 0 <= min_confidence <= 1:
            raise ValueError("min_confidence must be between 0 and 1")
        
        return [e for e in errors if e.confidence >= min_confidence]
    
    def get_high_confidence_errors(
        self,
        errors: List[DetectedError],
        threshold: float = 0.8
    ) -> List[DetectedError]:
        """
        Get errors with high confidence scores.
        
        Args:
            errors: List of detected errors
            threshold: Confidence threshold for "high confidence" (default: 0.8)
            
        Returns:
            List of high confidence errors
        """
        return self.filter_by_confidence(errors, threshold)
    
    def sort_errors_by_confidence(
        self,
        errors: List[DetectedError],
        descending: bool = True
    ) -> List[DetectedError]:
        """
        Sort errors by confidence score.
        
        Args:
            errors: List of detected errors
            descending: If True, sort from highest to lowest confidence
            
        Returns:
            Sorted list of errors
        """
        return sorted(
            errors,
            key=lambda e: e.confidence,
            reverse=descending
        )
    
    def sort_errors_by_severity(
        self,
        errors: List[DetectedError]
    ) -> List[DetectedError]:
        """
        Sort errors by severity (Critical > High > Medium > Low).
        
        Args:
            errors: List of detected errors
            
        Returns:
            Sorted list of errors
        """
        severity_order = {
            Severity.CRITICAL: 0,
            Severity.HIGH: 1,
            Severity.MEDIUM: 2,
            Severity.LOW: 3
        }
        
        return sorted(
            errors,
            key=lambda e: severity_order[e.severity]
        )
