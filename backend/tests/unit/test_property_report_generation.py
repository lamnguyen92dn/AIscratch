"""
Property-based tests for report generation.

Tests the correctness properties of report generation, filtering, and export functionality.

**Validates: Requirements 5.1, 5.2, 5.4, 5.5, 5.6, 5.7**
"""

import pytest
from hypothesis import given, strategies as st, assume, settings
from datetime import datetime
import json
import tempfile
from pathlib import Path

from src.core.report_generator import ReportGenerator
from src.core.report_exporter import ReportExporter
from src.models.error import DetectedError, ErrorType, Severity, CodeLocation
from src.models.project import ProjectStructure, CodeFile
from src.models.report import AnalysisReport


# Strategies for generating test data
@st.composite
def code_location_strategy(draw):
    """Generate valid code locations."""
    line_start = draw(st.integers(min_value=1, max_value=1000))
    line_end = draw(st.integers(min_value=line_start, max_value=line_start + 100))
    column_start = draw(st.integers(min_value=0, max_value=100))
    
    # Ensure column_end >= column_start when on same line
    if line_start == line_end:
        column_end = draw(st.integers(min_value=column_start, max_value=column_start + 100))
    else:
        column_end = draw(st.integers(min_value=0, max_value=100))
    
    return CodeLocation(
        file_path=draw(st.text(min_size=1, max_size=50, alphabet=st.characters(
            whitelist_categories=('Lu', 'Ll', 'Nd'),
            whitelist_characters='._-/'
        ))),
        line_start=line_start,
        line_end=line_end,
        column_start=column_start,
        column_end=column_end
    )


@st.composite
def detected_error_strategy(draw):
    """Generate valid detected errors."""
    # Use printable ASCII characters excluding control characters and whitespace-only strings
    text_alphabet = st.characters(min_codepoint=33, max_codepoint=126)  # Printable ASCII
    
    return DetectedError(
        id=draw(st.text(min_size=1, max_size=50, alphabet=text_alphabet)),
        type=draw(st.sampled_from(list(ErrorType))),
        severity=draw(st.sampled_from(list(Severity))),
        confidence=draw(st.floats(min_value=0.0, max_value=1.0)),
        location=draw(code_location_strategy()),
        message=draw(st.text(min_size=1, max_size=200, alphabet=text_alphabet)),
        explanation=draw(st.text(
            min_size=5, 
            max_size=200,
            alphabet=st.characters(
                whitelist_categories=('Lu', 'Ll', 'Nd', 'P'),
                whitelist_characters=' '
            )
        )),
        suggestion=draw(st.one_of(st.none(), st.text(min_size=1, max_size=200, alphabet=text_alphabet)))
    )


@st.composite
def code_file_strategy(draw):
    """Generate valid code files."""
    # Use printable ASCII for paths
    path_alphabet = st.characters(min_codepoint=33, max_codepoint=126)  # Printable ASCII
    
    num_lines = draw(st.integers(min_value=1, max_value=100))  # Reduced from 1000
    content = '\n'.join([
        draw(st.text(min_size=0, max_size=80, alphabet=st.characters(min_codepoint=32, max_codepoint=126)))
        for _ in range(num_lines)
    ])
    
    return CodeFile(
        path=draw(st.text(min_size=1, max_size=50, alphabet=path_alphabet)),
        language=draw(st.sampled_from(['python', 'javascript', 'java', 'cpp'])),
        content=content,
        ast=None,
        features=None
    )


@st.composite
def project_structure_strategy(draw):
    """Generate valid project structures."""
    # Use printable ASCII for project names
    name_alphabet = st.characters(min_codepoint=33, max_codepoint=126)  # Printable ASCII
    
    num_files = draw(st.integers(min_value=1, max_value=10))  # Reduced from 50
    files = [draw(code_file_strategy()) for _ in range(num_files)]
    
    return ProjectStructure(
        name=draw(st.text(min_size=1, max_size=50, alphabet=name_alphabet)),
        files=files,
        languages=set(f.language for f in files),
        size_mb=draw(st.floats(min_value=0.1, max_value=100.0)),  # Reduced from 1000
        metadata={}
    )


class TestReportStructureCompleteness:
    """
    Property 9: Report Structure Completeness
    
    Tests that generated reports contain all required fields and maintain
    data consistency.
    
    **Validates: Requirements 5.1, 5.2, 5.5**
    """
    
    @given(
        project=project_structure_strategy(),
        errors=st.lists(detected_error_strategy(), min_size=0, max_size=100)
    )
    @settings(max_examples=100, deadline=None)
    def test_report_contains_all_required_fields(self, project, errors):
        """
        Property: Generated reports must contain all required fields.
        
        A valid report must have:
        - project_id
        - timestamp
        - summary with correct counts
        - errors list
        - metrics
        - false_positive_estimate
        """
        generator = ReportGenerator()
        
        report = generator.generate_report(
            project=project,
            errors=errors,
            project_id="test_project"
        )
        
        # Required fields must exist
        assert report.project_id is not None
        assert report.timestamp is not None
        assert report.summary is not None
        assert report.errors is not None
        assert report.metrics is not None
        assert report.false_positive_estimate is not None
        
        # Summary must have correct structure
        assert hasattr(report.summary, 'total_files')
        assert hasattr(report.summary, 'total_lines')
        assert hasattr(report.summary, 'total_errors')
        assert hasattr(report.summary, 'critical_count')
        assert hasattr(report.summary, 'high_count')
        assert hasattr(report.summary, 'medium_count')
        assert hasattr(report.summary, 'low_count')
        
        # Metrics must have correct structure
        assert hasattr(report.metrics, 'total_lines')
        assert hasattr(report.metrics, 'total_files')
        assert hasattr(report.metrics, 'error_density')
        assert hasattr(report.metrics, 'complexity_score')
        assert hasattr(report.metrics, 'maintainability_index')
    
    @given(
        project=project_structure_strategy(),
        errors=st.lists(detected_error_strategy(), min_size=0, max_size=100)
    )
    @settings(max_examples=100, deadline=None)
    def test_summary_counts_match_errors(self, project, errors):
        """
        Property: Summary error counts must match actual error list.
        
        The sum of severity counts must equal total_errors, and both must
        match the length of the errors list.
        """
        generator = ReportGenerator()
        
        report = generator.generate_report(
            project=project,
            errors=errors
        )
        
        # Total errors must match list length
        assert report.summary.total_errors == len(errors)
        
        # Sum of severity counts must equal total
        severity_sum = (
            report.summary.critical_count +
            report.summary.high_count +
            report.summary.medium_count +
            report.summary.low_count
        )
        assert severity_sum == report.summary.total_errors
        
        # Verify each severity count
        critical_count = sum(1 for e in errors if e.severity == Severity.CRITICAL)
        high_count = sum(1 for e in errors if e.severity == Severity.HIGH)
        medium_count = sum(1 for e in errors if e.severity == Severity.MEDIUM)
        low_count = sum(1 for e in errors if e.severity == Severity.LOW)
        
        assert report.summary.critical_count == critical_count
        assert report.summary.high_count == high_count
        assert report.summary.medium_count == medium_count
        assert report.summary.low_count == low_count
    
    @given(
        project=project_structure_strategy(),
        errors=st.lists(detected_error_strategy(), min_size=0, max_size=100)
    )
    @settings(max_examples=100, deadline=None)
    def test_metrics_are_valid(self, project, errors):
        """
        Property: Quality metrics must be within valid ranges.
        
        - error_density >= 0
        - complexity_score >= 0
        - maintainability_index in [0, 100]
        - false_positive_estimate in [0, 1]
        """
        generator = ReportGenerator()
        
        report = generator.generate_report(
            project=project,
            errors=errors
        )
        
        # Error density must be non-negative
        assert report.metrics.error_density >= 0
        
        # Complexity score must be non-negative
        assert report.metrics.complexity_score >= 0
        
        # Maintainability index must be in [0, 100]
        assert 0 <= report.metrics.maintainability_index <= 100
        
        # False positive estimate must be in [0, 1]
        assert 0 <= report.false_positive_estimate <= 1


class TestReportFilteringFunctionality:
    """
    Property 10: Report Filtering Functionality
    
    Tests that filtering operations work correctly and preserve data integrity.
    
    **Validates: Requirements 5.4, 5.6, 5.7**
    """
    
    @given(
        errors=st.lists(detected_error_strategy(), min_size=1, max_size=100),
        threshold=st.floats(min_value=0.0, max_value=1.0)
    )
    @settings(max_examples=100, deadline=None)
    def test_confidence_filtering_correctness(self, errors, threshold):
        """
        Property: Confidence filtering must only include errors above threshold.
        
        All filtered errors must have confidence >= threshold, and no errors
        with confidence >= threshold should be excluded.
        """
        generator = ReportGenerator()
        
        filtered = generator.filter_by_confidence(errors, threshold)
        
        # All filtered errors must meet threshold
        for error in filtered:
            assert error.confidence >= threshold
        
        # No qualifying errors should be excluded
        expected_count = sum(1 for e in errors if e.confidence >= threshold)
        assert len(filtered) == expected_count
    
    @given(
        errors=st.lists(detected_error_strategy(), min_size=1, max_size=100)
    )
    @settings(max_examples=100, deadline=None)
    def test_grouping_by_type_completeness(self, errors):
        """
        Property: Grouping by type must preserve all errors.
        
        The sum of errors in all groups must equal the original list size,
        and each error must appear in exactly one group.
        """
        generator = ReportGenerator()
        
        grouped = generator.group_errors_by_type(errors)
        
        # Count total errors in groups
        total_in_groups = sum(len(group) for group in grouped.values())
        assert total_in_groups == len(errors)
        
        # Each error type group must contain only that type
        for error_type, group_errors in grouped.items():
            for error in group_errors:
                assert error.type.value == error_type
    
    @given(
        errors=st.lists(detected_error_strategy(), min_size=1, max_size=100)
    )
    @settings(max_examples=100, deadline=None)
    def test_grouping_by_severity_completeness(self, errors):
        """
        Property: Grouping by severity must preserve all errors.
        
        The sum of errors in all severity groups must equal the original list size.
        """
        generator = ReportGenerator()
        
        grouped = generator.group_errors_by_severity(errors)
        
        # Count total errors in groups
        total_in_groups = sum(len(group) for group in grouped.values())
        assert total_in_groups == len(errors)
        
        # Each severity group must contain only that severity
        for severity, group_errors in grouped.items():
            for error in group_errors:
                assert error.severity == severity
    
    @given(
        errors=st.lists(detected_error_strategy(), min_size=1, max_size=100)
    )
    @settings(max_examples=100, deadline=None)
    def test_sorting_preserves_all_errors(self, errors):
        """
        Property: Sorting operations must preserve all errors.
        
        Sorted lists must contain the same errors as the original list.
        """
        generator = ReportGenerator()
        
        # Sort by confidence
        sorted_by_conf = generator.sort_errors_by_confidence(errors)
        assert len(sorted_by_conf) == len(errors)
        assert set(e.id for e in sorted_by_conf) == set(e.id for e in errors)
        
        # Verify descending order
        for i in range(len(sorted_by_conf) - 1):
            assert sorted_by_conf[i].confidence >= sorted_by_conf[i + 1].confidence
        
        # Sort by severity
        sorted_by_sev = generator.sort_errors_by_severity(errors)
        assert len(sorted_by_sev) == len(errors)
        assert set(e.id for e in sorted_by_sev) == set(e.id for e in errors)


class TestHighConfidenceHighlighting:
    """
    Property 11: High Confidence Highlighting
    
    Tests that high confidence errors are correctly identified and highlighted.
    
    **Validates: Requirements 5.6, 5.7**
    """
    
    @given(
        errors=st.lists(detected_error_strategy(), min_size=1, max_size=100),
        threshold=st.floats(min_value=0.5, max_value=0.95)
    )
    @settings(max_examples=100, deadline=None)
    def test_high_confidence_identification(self, errors, threshold):
        """
        Property: High confidence errors must be correctly identified.
        
        All errors returned by get_high_confidence_errors must have
        confidence >= threshold.
        """
        generator = ReportGenerator()
        
        high_conf_errors = generator.get_high_confidence_errors(errors, threshold)
        
        # All high confidence errors must meet threshold
        for error in high_conf_errors:
            assert error.confidence >= threshold
        
        # Count should match manual count
        expected_count = sum(1 for e in errors if e.confidence >= threshold)
        assert len(high_conf_errors) == expected_count
    
    @given(
        project=project_structure_strategy(),
        errors=st.lists(detected_error_strategy(), min_size=1, max_size=100)
    )
    @settings(max_examples=50, deadline=None)
    def test_html_export_highlights_high_confidence(self, project, errors):
        """
        Property: HTML export must highlight high confidence errors.
        
        High confidence errors (>= 0.8) should have special CSS class in HTML.
        """
        generator = ReportGenerator()
        exporter = ReportExporter()
        
        report = generator.generate_report(
            project=project,
            errors=errors
        )
        
        html = exporter.export_to_html(report)
        
        # Check that high confidence errors are marked
        high_conf_errors = [e for e in errors if e.confidence >= 0.8]
        
        if high_conf_errors:
            # HTML should contain high-confidence class
            assert 'high-confidence' in html
    
    @given(
        errors=st.lists(detected_error_strategy(), min_size=1, max_size=100)
    )
    @settings(max_examples=100, deadline=None)
    def test_confidence_threshold_boundary(self, errors):
        """
        Property: Confidence threshold filtering must handle boundary cases correctly.
        
        An error with confidence exactly equal to threshold should be included.
        """
        generator = ReportGenerator()
        
        # Test with various thresholds
        for threshold in [0.0, 0.5, 0.8, 1.0]:
            filtered = generator.filter_by_confidence(errors, threshold)
            
            # Check boundary cases
            for error in errors:
                if error.confidence >= threshold:
                    assert error in filtered
                else:
                    assert error not in filtered


class TestReportExportFormats:
    """
    Tests for report export functionality in different formats.
    
    **Validates: Requirement 5.3**
    """
    
    @given(
        project=project_structure_strategy(),
        errors=st.lists(detected_error_strategy(), min_size=0, max_size=20)
    )
    @settings(max_examples=50, deadline=None)
    def test_json_export_roundtrip(self, project, errors):
        """
        Property: JSON export must be valid and parseable.
        
        Exported JSON should be valid and contain all report data.
        """
        generator = ReportGenerator()
        exporter = ReportExporter()
        
        report = generator.generate_report(
            project=project,
            errors=errors
        )
        
        # Export to JSON
        json_str = exporter.export_to_json(report)
        
        # Should be valid JSON
        parsed = json.loads(json_str)
        
        # Should contain key fields
        assert 'project_id' in parsed
        assert 'summary' in parsed
        assert 'errors' in parsed
        assert 'metrics' in parsed
        assert 'false_positive_estimate' in parsed
        
        # Error count should match
        assert len(parsed['errors']) == len(errors)
    
    @given(
        project=project_structure_strategy(),
        errors=st.lists(detected_error_strategy(), min_size=0, max_size=20)
    )
    @settings(max_examples=50, deadline=None)
    def test_html_export_validity(self, project, errors):
        """
        Property: HTML export must produce valid HTML.
        
        Exported HTML should contain required HTML structure.
        """
        generator = ReportGenerator()
        exporter = ReportExporter()
        
        report = generator.generate_report(
            project=project,
            errors=errors
        )
        
        # Export to HTML
        html = exporter.export_to_html(report)
        
        # Should contain HTML structure
        assert '<!DOCTYPE html>' in html
        assert '<html' in html
        assert '</html>' in html
        assert '<head>' in html
        assert '<body>' in html
        
        # Should contain report data
        assert report.project_id in html
        assert str(report.summary.total_errors) in html
    
    @given(
        project=project_structure_strategy(),
        errors=st.lists(detected_error_strategy(), min_size=0, max_size=10)
    )
    @settings(max_examples=20, deadline=None)
    def test_json_export_to_file(self, project, errors):
        """
        Property: JSON export to file must create valid file.
        
        Exported JSON file should exist and be readable.
        """
        generator = ReportGenerator()
        exporter = ReportExporter()
        
        report = generator.generate_report(
            project=project,
            errors=errors
        )
        
        # Export to temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            temp_path = f.name
        
        try:
            exporter.export_to_json(report, temp_path)
            
            # File should exist
            assert Path(temp_path).exists()
            
            # File should be readable
            with open(temp_path, 'r') as f:
                content = f.read()
                parsed = json.loads(content)
                assert 'project_id' in parsed
        finally:
            # Cleanup
            Path(temp_path).unlink(missing_ok=True)


class TestFalsePositiveEstimation:
    """
    Tests for false positive rate estimation.
    
    **Validates: Requirement 5.5**
    """
    
    @given(
        errors=st.lists(detected_error_strategy(), min_size=1, max_size=100)
    )
    @settings(max_examples=100, deadline=None)
    def test_fpr_within_bounds(self, errors):
        """
        Property: False positive rate estimate must be in [0, 1].
        
        FPR estimate should always be a valid probability.
        """
        generator = ReportGenerator()
        
        fpr = generator._estimate_false_positive_rate(errors)
        
        assert 0 <= fpr <= 1
    
    @given(
        high_conf_count=st.integers(min_value=1, max_value=50),
        low_conf_count=st.integers(min_value=0, max_value=50)
    )
    @settings(max_examples=100, deadline=None)
    def test_fpr_decreases_with_confidence(self, high_conf_count, low_conf_count):
        """
        Property: FPR should be lower for higher confidence errors.
        
        A list with more high-confidence errors should have lower FPR than
        a list with more low-confidence errors.
        """
        generator = ReportGenerator()
        
        # Create high confidence errors
        high_conf_errors = [
            DetectedError(
                id=f"high_{i}",
                type=ErrorType.SYNTAX_ERROR,
                severity=Severity.CRITICAL,
                confidence=0.95,
                location=CodeLocation(
                    file_path="test.py",
                    line_start=i + 1,  # Start from 1, not 0
                    line_end=i + 1,
                    column_start=0,
                    column_end=10
                ),
                message="Test error",
                explanation="Test explanation",
                suggestion=None
            )
            for i in range(high_conf_count)
        ]
        
        # Create low confidence errors
        low_conf_errors = [
            DetectedError(
                id=f"low_{i}",
                type=ErrorType.CODE_SMELL,
                severity=Severity.LOW,
                confidence=0.55,
                location=CodeLocation(
                    file_path="test.py",
                    line_start=i + 101,  # Start from 101
                    line_end=i + 101,
                    column_start=0,
                    column_end=10
                ),
                message="Test error",
                explanation="Test explanation",
                suggestion=None
            )
            for i in range(low_conf_count)
        ]
        
        if high_conf_count > 0 and low_conf_count > 0:
            fpr_high = generator._estimate_false_positive_rate(high_conf_errors)
            fpr_low = generator._estimate_false_positive_rate(low_conf_errors)
            
            # High confidence errors should have lower FPR
            assert fpr_high < fpr_low


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
