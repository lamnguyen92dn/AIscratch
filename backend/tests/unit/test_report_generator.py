"""
Unit tests for ReportGenerator.

Tests the report generation functionality including summary generation,
quality metrics calculation, and error filtering/grouping.
"""

import pytest
from datetime import datetime

from src.core.report_generator import ReportGenerator
from src.models.error import DetectedError, ErrorType, Severity, CodeLocation
from src.models.project import ProjectStructure, CodeFile
from src.models.report import AnalysisReport


@pytest.fixture
def sample_project():
    """Create a sample project for testing."""
    return ProjectStructure(
        name="test-project",
        files=[
            CodeFile(
                path="main.py",
                language="python",
                content="def hello():\n    print('Hello')\n    return True",
                ast=None,
                features=None
            ),
            CodeFile(
                path="utils.js",
                language="javascript",
                content="function test() {\n  console.log('test');\n}",
                ast=None,
                features=None
            )
        ],
        languages={"python", "javascript"},
        size_mb=0.1,
        metadata={}
    )


@pytest.fixture
def sample_errors():
    """Create sample errors for testing."""
    return [
        DetectedError(
            id="error1",
            type=ErrorType.SYNTAX_ERROR,
            severity=Severity.CRITICAL,
            confidence=0.95,
            location=CodeLocation(
                file_path="main.py",
                line_start=1,
                line_end=1,
                column_start=0,
                column_end=10
            ),
            message="Syntax error",
            explanation="Invalid syntax",
            suggestion="Fix the syntax"
        ),
        DetectedError(
            id="error2",
            type=ErrorType.TYPE_ERROR,
            severity=Severity.HIGH,
            confidence=0.85,
            location=CodeLocation(
                file_path="main.py",
                line_start=2,
                line_end=2,
                column_start=0,
                column_end=10
            ),
            message="Type error",
            explanation="Type mismatch",
            suggestion=None
        ),
        DetectedError(
            id="error3",
            type=ErrorType.CODE_SMELL,
            severity=Severity.MEDIUM,
            confidence=0.65,
            location=CodeLocation(
                file_path="utils.js",
                line_start=1,
                line_end=1,
                column_start=0,
                column_end=10
            ),
            message="Code smell",
            explanation="Poor code quality",
            suggestion="Refactor"
        ),
        DetectedError(
            id="error4",
            type=ErrorType.NAMING_CONVENTION,
            severity=Severity.LOW,
            confidence=0.90,
            location=CodeLocation(
                file_path="utils.js",
                line_start=2,
                line_end=2,
                column_start=0,
                column_end=10
            ),
            message="Naming convention",
            explanation="Variable name doesn't follow convention",
            suggestion="Rename variable"
        )
    ]


class TestReportGenerator:
    """Test ReportGenerator functionality."""
    
    def test_generate_report_success(self, sample_project, sample_errors):
        """Test successful report generation."""
        generator = ReportGenerator()
        
        report = generator.generate_report(
            project=sample_project,
            errors=sample_errors,
            analysis_duration=10.5,
            project_id="proj_123",
            analysis_id="analysis_456"
        )
        
        assert isinstance(report, AnalysisReport)
        assert report.project_id == "proj_123"
        assert report.analysis_id == "analysis_456"
        assert report.duration == 10.5
        assert report.status == "completed"
        assert len(report.errors) == 4
    
    def test_generate_report_with_no_errors(self, sample_project):
        """Test report generation with no errors."""
        generator = ReportGenerator()
        
        report = generator.generate_report(
            project=sample_project,
            errors=[]
        )
        
        assert report.summary.total_errors == 0
        assert report.summary.critical_count == 0
        assert report.summary.high_count == 0
        assert report.summary.medium_count == 0
        assert report.summary.low_count == 0
        assert len(report.errors) == 0
    
    def test_generate_report_invalid_project(self):
        """Test report generation with invalid project."""
        generator = ReportGenerator()
        
        with pytest.raises(ValueError, match="Project cannot be None"):
            generator.generate_report(project=None, errors=[])
    
    def test_summary_generation(self, sample_project, sample_errors):
        """Test summary statistics generation."""
        generator = ReportGenerator()
        
        summary = generator._generate_summary(sample_project, sample_errors)
        
        assert summary.total_files == 2
        assert summary.total_lines == 6  # 3 lines in main.py + 3 in utils.js
        assert summary.total_errors == 4
        assert summary.critical_count == 1
        assert summary.high_count == 1
        assert summary.medium_count == 1
        assert summary.low_count == 1
    
    def test_quality_metrics_calculation(self, sample_project, sample_errors):
        """Test quality metrics calculation."""
        generator = ReportGenerator()
        
        metrics = generator._calculate_quality_metrics(sample_project, sample_errors)
        
        assert metrics.total_files == 2
        assert metrics.total_lines == 6
        assert metrics.error_density > 0  # 4 errors / 6 lines * 1000
        assert 0 <= metrics.complexity_score <= 100
        assert 0 <= metrics.maintainability_index <= 100
    
    def test_false_positive_rate_estimation(self, sample_errors):
        """Test FPR estimation."""
        generator = ReportGenerator()
        
        fpr = generator._estimate_false_positive_rate(sample_errors)
        
        assert 0 <= fpr <= 1
        # With mixed confidence levels, FPR should be moderate
        assert 0.05 < fpr < 0.35
    
    def test_false_positive_rate_empty_errors(self):
        """Test FPR estimation with no errors."""
        generator = ReportGenerator()
        
        fpr = generator._estimate_false_positive_rate([])
        
        assert fpr == 0.0
    
    def test_filter_by_confidence(self, sample_errors):
        """Test filtering errors by confidence threshold."""
        generator = ReportGenerator()
        
        # Filter with threshold 0.8
        filtered = generator.filter_by_confidence(sample_errors, 0.8)
        
        assert len(filtered) == 3  # 0.95, 0.85, 0.90
        for error in filtered:
            assert error.confidence >= 0.8
    
    def test_filter_by_confidence_invalid_threshold(self, sample_errors):
        """Test filtering with invalid threshold."""
        generator = ReportGenerator()
        
        with pytest.raises(ValueError, match="min_confidence must be between 0 and 1"):
            generator.filter_by_confidence(sample_errors, 1.5)
        
        with pytest.raises(ValueError, match="min_confidence must be between 0 and 1"):
            generator.filter_by_confidence(sample_errors, -0.1)
    
    def test_get_high_confidence_errors(self, sample_errors):
        """Test getting high confidence errors."""
        generator = ReportGenerator()
        
        high_conf = generator.get_high_confidence_errors(sample_errors, threshold=0.8)
        
        assert len(high_conf) == 3
        for error in high_conf:
            assert error.confidence >= 0.8
    
    def test_group_errors_by_type(self, sample_errors):
        """Test grouping errors by type."""
        generator = ReportGenerator()
        
        grouped = generator.group_errors_by_type(sample_errors)
        
        assert len(grouped) == 4  # 4 different error types
        assert ErrorType.SYNTAX_ERROR.value in grouped
        assert ErrorType.TYPE_ERROR.value in grouped
        assert ErrorType.CODE_SMELL.value in grouped
        assert ErrorType.NAMING_CONVENTION.value in grouped
        
        # Each group should have correct errors
        assert len(grouped[ErrorType.SYNTAX_ERROR.value]) == 1
        assert len(grouped[ErrorType.TYPE_ERROR.value]) == 1
    
    def test_group_errors_by_severity(self, sample_errors):
        """Test grouping errors by severity."""
        generator = ReportGenerator()
        
        grouped = generator.group_errors_by_severity(sample_errors)
        
        assert len(grouped) == 4  # 4 severity levels
        assert Severity.CRITICAL in grouped
        assert Severity.HIGH in grouped
        assert Severity.MEDIUM in grouped
        assert Severity.LOW in grouped
        
        # Each group should have correct count
        assert len(grouped[Severity.CRITICAL]) == 1
        assert len(grouped[Severity.HIGH]) == 1
        assert len(grouped[Severity.MEDIUM]) == 1
        assert len(grouped[Severity.LOW]) == 1
    
    def test_group_errors_by_file(self, sample_errors):
        """Test grouping errors by file."""
        generator = ReportGenerator()
        
        grouped = generator.group_errors_by_file(sample_errors)
        
        assert len(grouped) == 2  # 2 files
        assert "main.py" in grouped
        assert "utils.js" in grouped
        
        # Each group should have correct errors
        assert len(grouped["main.py"]) == 2
        assert len(grouped["utils.js"]) == 2
    
    def test_sort_errors_by_confidence_descending(self, sample_errors):
        """Test sorting errors by confidence (descending)."""
        generator = ReportGenerator()
        
        sorted_errors = generator.sort_errors_by_confidence(sample_errors, descending=True)
        
        assert len(sorted_errors) == 4
        # Should be in descending order: 0.95, 0.90, 0.85, 0.65
        assert sorted_errors[0].confidence == 0.95
        assert sorted_errors[1].confidence == 0.90
        assert sorted_errors[2].confidence == 0.85
        assert sorted_errors[3].confidence == 0.65
    
    def test_sort_errors_by_confidence_ascending(self, sample_errors):
        """Test sorting errors by confidence (ascending)."""
        generator = ReportGenerator()
        
        sorted_errors = generator.sort_errors_by_confidence(sample_errors, descending=False)
        
        assert len(sorted_errors) == 4
        # Should be in ascending order: 0.65, 0.85, 0.90, 0.95
        assert sorted_errors[0].confidence == 0.65
        assert sorted_errors[1].confidence == 0.85
        assert sorted_errors[2].confidence == 0.90
        assert sorted_errors[3].confidence == 0.95
    
    def test_sort_errors_by_severity(self, sample_errors):
        """Test sorting errors by severity."""
        generator = ReportGenerator()
        
        sorted_errors = generator.sort_errors_by_severity(sample_errors)
        
        assert len(sorted_errors) == 4
        # Should be in order: Critical, High, Medium, Low
        assert sorted_errors[0].severity == Severity.CRITICAL
        assert sorted_errors[1].severity == Severity.HIGH
        assert sorted_errors[2].severity == Severity.MEDIUM
        assert sorted_errors[3].severity == Severity.LOW


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
