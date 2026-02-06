"""
Unit tests for report data models.

Tests the AnalysisReport, QualityMetrics, and ReportSummary Pydantic models.
"""

from datetime import datetime

import pytest
from pydantic import ValidationError

from src.models.error import CodeLocation, DetectedError, ErrorType, Severity
from src.models.report import AnalysisReport, QualityMetrics, ReportSummary


class TestReportSummary:
    """Test ReportSummary model."""
    
    def test_create_valid_summary(self):
        """Test creating a valid ReportSummary."""
        summary = ReportSummary(
            total_files=42,
            total_lines=5420,
            total_errors=15,
            critical_count=2,
            high_count=5,
            medium_count=6,
            low_count=2
        )
        
        assert summary.total_files == 42
        assert summary.total_lines == 5420
        assert summary.total_errors == 15
        assert summary.critical_count == 2
        assert summary.high_count == 5
        assert summary.medium_count == 6
        assert summary.low_count == 2
    
    def test_summary_total_errors_validation(self):
        """Test that total_errors must equal sum of severity counts."""
        with pytest.raises(ValidationError) as exc_info:
            ReportSummary(
                total_files=10,
                total_lines=1000,
                total_errors=20,  # Should be 13
                critical_count=2,
                high_count=5,
                medium_count=4,
                low_count=2
            )
        
        assert "must equal sum of severity counts" in str(exc_info.value)
    
    def test_summary_with_zero_errors(self):
        """Test summary with no errors."""
        summary = ReportSummary(
            total_files=10,
            total_lines=500,
            total_errors=0,
            critical_count=0,
            high_count=0,
            medium_count=0,
            low_count=0
        )
        
        assert summary.total_errors == 0
    
    def test_summary_default_severity_counts(self):
        """Test that severity counts default to 0."""
        summary = ReportSummary(
            total_files=5,
            total_lines=100,
            total_errors=0
        )
        
        assert summary.critical_count == 0
        assert summary.high_count == 0
        assert summary.medium_count == 0
        assert summary.low_count == 0


class TestQualityMetrics:
    """Test QualityMetrics model."""
    
    def test_create_valid_metrics(self):
        """Test creating valid QualityMetrics."""
        metrics = QualityMetrics(
            total_lines=5420,
            total_files=42,
            error_density=2.77,
            complexity_score=8.5,
            maintainability_index=75.3
        )
        
        assert metrics.total_lines == 5420
        assert metrics.total_files == 42
        assert metrics.error_density == 2.77
        assert metrics.complexity_score == 8.5
        assert metrics.maintainability_index == 75.3
    
    def test_metrics_maintainability_index_range(self):
        """Test maintainability index must be between 0 and 100."""
        with pytest.raises(ValidationError) as exc_info:
            QualityMetrics(
                total_lines=1000,
                total_files=10,
                error_density=1.0,
                complexity_score=5.0,
                maintainability_index=150.0  # Invalid
            )
        
        # Pydantic v2 generates different error messages
        assert "less than or equal to 100" in str(exc_info.value)
    
    def test_metrics_negative_values_fail(self):
        """Test that negative values raise validation errors."""
        with pytest.raises(ValidationError):
            QualityMetrics(
                total_lines=-100,
                total_files=10,
                error_density=1.0,
                complexity_score=5.0,
                maintainability_index=50.0
            )
    
    def test_metrics_zero_values(self):
        """Test metrics with zero values."""
        metrics = QualityMetrics(
            total_lines=0,
            total_files=0,
            error_density=0.0,
            complexity_score=0.0,
            maintainability_index=0.0
        )
        
        assert metrics.total_lines == 0
        assert metrics.error_density == 0.0


class TestAnalysisReport:
    """Test AnalysisReport model."""
    
    def test_create_valid_report(self):
        """Test creating a valid AnalysisReport."""
        report = AnalysisReport(
            project_id="proj_123",
            analysis_id="analysis_456",
            summary=ReportSummary(
                total_files=10,
                total_lines=1000,
                total_errors=5,
                critical_count=1,
                high_count=2,
                medium_count=1,
                low_count=1
            ),
            metrics=QualityMetrics(
                total_lines=1000,
                total_files=10,
                error_density=5.0,
                complexity_score=6.5,
                maintainability_index=70.0
            ),
            false_positive_estimate=0.18
        )
        
        assert report.project_id == "proj_123"
        assert report.analysis_id == "analysis_456"
        assert report.summary.total_errors == 5
        assert report.false_positive_estimate == 0.18
        assert report.status == "completed"
    
    def test_report_with_errors(self):
        """Test report with detected errors."""
        errors = [
            DetectedError(
                id="err_1",
                type=ErrorType.SYNTAX_ERROR,
                severity=Severity.CRITICAL,
                confidence=1.0,
                location=CodeLocation(
                    file_path="main.py",
                    line_start=10,
                    line_end=10,
                    column_start=0,
                    column_end=10
                ),
                message="Syntax error",
                explanation="Invalid syntax detected"
            ),
            DetectedError(
                id="err_2",
                type=ErrorType.CODE_SMELL,
                severity=Severity.LOW,
                confidence=0.6,
                location=CodeLocation(
                    file_path="utils.py",
                    line_start=20,
                    line_end=20,
                    column_start=0,
                    column_end=5
                ),
                message="Code smell",
                explanation="Poor naming convention"
            )
        ]
        
        report = AnalysisReport(
            project_id="proj_123",
            summary=ReportSummary(
                total_files=2,
                total_lines=100,
                total_errors=2,
                critical_count=1,
                high_count=0,
                medium_count=0,
                low_count=1
            ),
            errors=errors,
            metrics=QualityMetrics(
                total_lines=100,
                total_files=2,
                error_density=20.0,
                complexity_score=5.0,
                maintainability_index=60.0
            ),
            false_positive_estimate=0.15
        )
        
        assert len(report.errors) == 2
        assert report.errors[0].severity == Severity.CRITICAL
        assert report.errors[1].severity == Severity.LOW
    
    def test_report_get_errors_by_severity(self):
        """Test filtering errors by severity."""
        errors = [
            DetectedError(
                id=f"err_{i}",
                type=ErrorType.SYNTAX_ERROR,
                severity=Severity.CRITICAL if i < 2 else Severity.LOW,
                confidence=1.0,
                location=CodeLocation(
                    file_path="test.py",
                    line_start=i+1,  # Line numbers start at 1
                    line_end=i+1,
                    column_start=0,
                    column_end=10
                ),
                message=f"Error {i}",
                explanation=f"Explanation {i}"
            )
            for i in range(5)
        ]
        
        report = AnalysisReport(
            project_id="proj_123",
            summary=ReportSummary(
                total_files=1,
                total_lines=100,
                total_errors=5,
                critical_count=2,
                high_count=0,
                medium_count=0,
                low_count=3
            ),
            errors=errors,
            metrics=QualityMetrics(
                total_lines=100,
                total_files=1,
                error_density=50.0,
                complexity_score=5.0,
                maintainability_index=50.0
            ),
            false_positive_estimate=0.2
        )
        
        critical_errors = report.get_errors_by_severity(Severity.CRITICAL)
        low_errors = report.get_errors_by_severity(Severity.LOW)
        
        assert len(critical_errors) == 2
        assert len(low_errors) == 3
    
    def test_report_get_high_confidence_errors(self):
        """Test filtering errors by confidence threshold."""
        errors = [
            DetectedError(
                id="err_1",
                type=ErrorType.SYNTAX_ERROR,
                severity=Severity.CRITICAL,
                confidence=1.0,
                location=CodeLocation(
                    file_path="test.py",
                    line_start=1,
                    line_end=1,
                    column_start=0,
                    column_end=10
                ),
                message="High confidence error",
                explanation="Definitely an error"
            ),
            DetectedError(
                id="err_2",
                type=ErrorType.CODE_SMELL,
                severity=Severity.LOW,
                confidence=0.5,
                location=CodeLocation(
                    file_path="test.py",
                    line_start=2,
                    line_end=2,
                    column_start=0,
                    column_end=10
                ),
                message="Low confidence error",
                explanation="Maybe an error"
            )
        ]
        
        report = AnalysisReport(
            project_id="proj_123",
            summary=ReportSummary(
                total_files=1,
                total_lines=100,
                total_errors=2,
                critical_count=1,
                high_count=0,
                medium_count=0,
                low_count=1
            ),
            errors=errors,
            metrics=QualityMetrics(
                total_lines=100,
                total_files=1,
                error_density=20.0,
                complexity_score=5.0,
                maintainability_index=70.0
            ),
            false_positive_estimate=0.1
        )
        
        high_conf_errors = report.get_high_confidence_errors(threshold=0.8)
        
        assert len(high_conf_errors) == 1
        assert high_conf_errors[0].confidence == 1.0
    
    def test_report_fpr_out_of_range_fails(self):
        """Test that FPR outside [0, 1] raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            AnalysisReport(
                project_id="proj_123",
                summary=ReportSummary(
                    total_files=1,
                    total_lines=100,
                    total_errors=0
                ),
                metrics=QualityMetrics(
                    total_lines=100,
                    total_files=1,
                    error_density=0.0,
                    complexity_score=5.0,
                    maintainability_index=80.0
                ),
                false_positive_estimate=1.5  # Invalid
            )
        
        # Pydantic v2 generates different error messages
        assert "less than or equal to 1" in str(exc_info.value)
    
    def test_report_invalid_status_fails(self):
        """Test that invalid status raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            AnalysisReport(
                project_id="proj_123",
                summary=ReportSummary(
                    total_files=1,
                    total_lines=100,
                    total_errors=0
                ),
                metrics=QualityMetrics(
                    total_lines=100,
                    total_files=1,
                    error_density=0.0,
                    complexity_score=5.0,
                    maintainability_index=80.0
                ),
                false_positive_estimate=0.1,
                status="invalid_status"
            )
        
        assert "Status must be one of" in str(exc_info.value)
    
    def test_report_with_duration(self):
        """Test report with analysis duration."""
        report = AnalysisReport(
            project_id="proj_123",
            duration=42.5,
            summary=ReportSummary(
                total_files=10,
                total_lines=1000,
                total_errors=0
            ),
            metrics=QualityMetrics(
                total_lines=1000,
                total_files=10,
                error_density=0.0,
                complexity_score=5.0,
                maintainability_index=85.0
            ),
            false_positive_estimate=0.0
        )
        
        assert report.duration == 42.5
    
    def test_report_timestamp_default(self):
        """Test that timestamp defaults to current time."""
        report = AnalysisReport(
            project_id="proj_123",
            summary=ReportSummary(
                total_files=1,
                total_lines=100,
                total_errors=0
            ),
            metrics=QualityMetrics(
                total_lines=100,
                total_files=1,
                error_density=0.0,
                complexity_score=5.0,
                maintainability_index=80.0
            ),
            false_positive_estimate=0.1
        )
        
        assert isinstance(report.timestamp, datetime)
