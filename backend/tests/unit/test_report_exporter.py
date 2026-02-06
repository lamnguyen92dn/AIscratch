"""
Unit tests for ReportExporter.

Tests the report export functionality for JSON, HTML, and PDF formats.
"""

import pytest
import json
import tempfile
from pathlib import Path
from datetime import datetime

from src.core.report_exporter import ReportExporter
from src.models.error import DetectedError, ErrorType, Severity, CodeLocation
from src.models.report import AnalysisReport, ReportSummary, QualityMetrics


def _is_reportlab_installed():
    """Check if reportlab is installed."""
    try:
        import reportlab
        return True
    except ImportError:
        return False


@pytest.fixture
def sample_report():
    """Create a sample report for testing."""
    errors = [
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
        )
    ]
    
    return AnalysisReport(
        project_id="test_project",
        analysis_id="analysis_123",
        timestamp=datetime(2024, 1, 15, 10, 30, 0),
        duration=42.5,
        summary=ReportSummary(
            total_files=10,
            total_lines=500,
            total_errors=2,
            critical_count=1,
            high_count=0,
            medium_count=1,
            low_count=0
        ),
        errors=errors,
        metrics=QualityMetrics(
            total_lines=500,
            total_files=10,
            error_density=4.0,
            complexity_score=8.5,
            maintainability_index=75.3
        ),
        false_positive_estimate=0.18,
        status="completed"
    )


class TestReportExporter:
    """Test ReportExporter functionality."""
    
    def test_export_to_json_success(self, sample_report):
        """Test successful JSON export."""
        exporter = ReportExporter()
        
        json_str = exporter.export_to_json(sample_report)
        
        # Should be valid JSON
        parsed = json.loads(json_str)
        
        # Should contain all fields
        assert parsed['project_id'] == "test_project"
        assert parsed['analysis_id'] == "analysis_123"
        assert parsed['duration'] == 42.5
        assert parsed['status'] == "completed"
        assert len(parsed['errors']) == 2
        assert parsed['summary']['total_errors'] == 2
        assert parsed['metrics']['error_density'] == 4.0
    
    def test_export_to_json_pretty(self, sample_report):
        """Test JSON export with pretty formatting."""
        exporter = ReportExporter()
        
        json_str = exporter.export_to_json(sample_report, pretty=True)
        
        # Pretty JSON should have indentation
        assert '\n' in json_str
        assert '  ' in json_str
    
    def test_export_to_json_compact(self, sample_report):
        """Test JSON export without pretty formatting."""
        exporter = ReportExporter()
        
        json_str = exporter.export_to_json(sample_report, pretty=False)
        
        # Compact JSON should not have extra whitespace
        parsed = json.loads(json_str)
        assert parsed['project_id'] == "test_project"
    
    def test_export_to_json_file(self, sample_report):
        """Test JSON export to file."""
        exporter = ReportExporter()
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            temp_path = f.name
        
        try:
            exporter.export_to_json(sample_report, temp_path)
            
            # File should exist
            assert Path(temp_path).exists()
            
            # File should contain valid JSON
            with open(temp_path, 'r') as f:
                content = f.read()
                parsed = json.loads(content)
                assert parsed['project_id'] == "test_project"
        finally:
            Path(temp_path).unlink(missing_ok=True)
    
    def test_export_to_json_invalid_report(self):
        """Test JSON export with invalid report."""
        exporter = ReportExporter()
        
        with pytest.raises(ValueError, match="Report cannot be None"):
            exporter.export_to_json(None)
    
    def test_export_to_html_success(self, sample_report):
        """Test successful HTML export."""
        exporter = ReportExporter()
        
        html = exporter.export_to_html(sample_report)
        
        # Should contain HTML structure
        assert '<!DOCTYPE html>' in html
        assert '<html' in html
        assert '</html>' in html
        assert '<head>' in html
        assert '<body>' in html
        
        # Should contain report data
        assert 'test_project' in html
        assert 'Syntax error' in html
        assert 'Code smell' in html
    
    def test_export_to_html_contains_metadata(self, sample_report):
        """Test HTML export contains metadata."""
        exporter = ReportExporter()
        
        html = exporter.export_to_html(sample_report)
        
        # Should contain project metadata
        assert sample_report.project_id in html
        assert sample_report.analysis_id in html
        assert str(sample_report.duration) in html
        
        # Should contain summary stats
        assert str(sample_report.summary.total_errors) in html
        assert str(sample_report.summary.critical_count) in html
    
    def test_export_to_html_highlights_high_confidence(self, sample_report):
        """Test HTML export highlights high confidence errors."""
        exporter = ReportExporter()
        
        html = exporter.export_to_html(sample_report)
        
        # High confidence errors should have special class
        assert 'high-confidence' in html
    
    def test_export_to_html_file(self, sample_report):
        """Test HTML export to file."""
        exporter = ReportExporter()
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False) as f:
            temp_path = f.name
        
        try:
            exporter.export_to_html(sample_report, temp_path)
            
            # File should exist
            assert Path(temp_path).exists()
            
            # File should contain HTML
            with open(temp_path, 'r') as f:
                content = f.read()
                assert '<!DOCTYPE html>' in content
                assert sample_report.project_id in content
        finally:
            Path(temp_path).unlink(missing_ok=True)
    
    def test_export_to_html_invalid_report(self):
        """Test HTML export with invalid report."""
        exporter = ReportExporter()
        
        with pytest.raises(ValueError, match="Report cannot be None"):
            exporter.export_to_html(None)
    
    @pytest.mark.skipif(
        not _is_reportlab_installed(),
        reason="reportlab not installed"
    )
    def test_export_to_pdf_success(self, sample_report):
        """Test successful PDF export."""
        exporter = ReportExporter()
        
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as f:
            temp_path = f.name
        
        try:
            pdf_bytes = exporter.export_to_pdf(sample_report, temp_path)
            
            # File should exist
            assert Path(temp_path).exists()
            
            # Should return bytes
            assert isinstance(pdf_bytes, bytes)
            assert len(pdf_bytes) > 0
            
            # PDF should start with PDF header
            assert pdf_bytes[:4] == b'%PDF'
        finally:
            Path(temp_path).unlink(missing_ok=True)
    
    def test_export_to_pdf_invalid_report(self):
        """Test PDF export with invalid report."""
        exporter = ReportExporter()
        
        with pytest.raises(ValueError, match="Report cannot be None"):
            exporter.export_to_pdf(None, "output.pdf")
    
    def test_export_to_pdf_no_output_path(self, sample_report):
        """Test PDF export without output path."""
        exporter = ReportExporter()
        
        with pytest.raises(ValueError, match="output_path is required"):
            exporter.export_to_pdf(sample_report, None)
    
    def test_export_to_pdf_without_reportlab(self, sample_report, monkeypatch):
        """Test PDF export when reportlab is not installed."""
        exporter = ReportExporter()
        
        # Mock import error
        import builtins
        original_import = builtins.__import__
        
        def mock_import(name, *args, **kwargs):
            if 'reportlab' in name:
                raise ImportError("No module named 'reportlab'")
            return original_import(name, *args, **kwargs)
        
        monkeypatch.setattr(builtins, '__import__', mock_import)
        
        with pytest.raises(ImportError, match="reportlab is required"):
            exporter.export_to_pdf(sample_report, "output.pdf")


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
