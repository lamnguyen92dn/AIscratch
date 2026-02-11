"""
Property-based tests for data models.

**Feature: ai-code-analyzer, Property 1: Round trip consistency**
**Validates: Requirements 2.5, 5.1, 5.2**

This module tests that all data models maintain consistency through
serialization and deserialization cycles (round trip).
"""

import pytest
from datetime import datetime
from hypothesis import given, strategies as st, settings
from hypothesis.strategies import composite

from src.models.project import CodeFile, ProjectStructure
from src.models.error import (
    CodeLocation, DetectedError, ErrorType, Severity, DetectionMethod
)
from src.models.report import (
    ReportSummary, QualityMetrics, AnalysisReport
)
from src.models.training import (
    GroundTruthError, TrainingExample, DatasetStatistics, ModelFeedback
)


# ============================================================================
# Strategy Helpers
# ============================================================================

@composite
def code_location_strategy(draw):
    """Generate valid CodeLocation instances."""
    file_path = draw(st.text(min_size=1, max_size=100).filter(lambda x: x.strip()))
    line_start = draw(st.integers(min_value=1, max_value=10000))
    line_end = draw(st.integers(min_value=line_start, max_value=line_start + 100))
    
    # Handle column constraints for same-line locations
    if line_start == line_end:
        column_start = draw(st.integers(min_value=0, max_value=500))
        column_end = draw(st.integers(min_value=column_start, max_value=column_start + 100))
    else:
        column_start = draw(st.integers(min_value=0, max_value=500))
        column_end = draw(st.integers(min_value=0, max_value=500))
    
    return CodeLocation(
        file_path=file_path,
        line_start=line_start,
        line_end=line_end,
        column_start=column_start,
        column_end=column_end
    )


@composite
def code_file_strategy(draw):
    """Generate valid CodeFile instances."""
    path = draw(st.text(min_size=1, max_size=200).filter(lambda x: x.strip()))
    language = draw(st.sampled_from([
        'python', 'javascript', 'typescript', 'java', 'cpp', 
        'csharp', 'go', 'rust', 'php', 'ruby'
    ]))
    content = draw(st.text(min_size=0, max_size=1000))
    
    # Optional AST and features
    ast = draw(st.none() | st.dictionaries(
        st.text(min_size=1, max_size=20),
        st.one_of(st.text(), st.integers(), st.floats(allow_nan=False, allow_infinity=False)),
        max_size=10
    ))
    features = draw(st.none() | st.dictionaries(
        st.text(min_size=1, max_size=20),
        st.floats(allow_nan=False, allow_infinity=False),
        max_size=10
    ))
    
    return CodeFile(
        path=path,
        language=language,
        content=content,
        ast=ast,
        features=features
    )


@composite
def project_structure_strategy(draw):
    """Generate valid ProjectStructure instances."""
    name = draw(st.text(min_size=1, max_size=100).filter(lambda x: x.strip()))
    files = draw(st.lists(code_file_strategy(), min_size=0, max_size=10))
    
    # Extract languages from files
    languages = set()
    for file in files:
        languages.add(file.language)
    
    size_mb = draw(st.floats(min_value=0.0, max_value=10240.0, allow_nan=False, allow_infinity=False))
    metadata = draw(st.dictionaries(
        st.text(min_size=1, max_size=20),
        st.one_of(st.text(), st.integers(), st.floats(allow_nan=False, allow_infinity=False)),
        max_size=10
    ))
    
    return ProjectStructure(
        name=name,
        files=files,
        languages=languages,
        size_mb=size_mb,
        metadata=metadata
    )


@composite
def detected_error_strategy(draw):
    """Generate valid DetectedError instances."""
    id_str = draw(st.text(min_size=1, max_size=50).filter(lambda x: x.strip()))
    error_type = draw(st.sampled_from(list(ErrorType)))
    severity = draw(st.sampled_from(list(Severity)))
    confidence = draw(st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False))
    location = draw(code_location_strategy())
    message = draw(st.text(min_size=1, max_size=200).filter(lambda x: x.strip()))
    explanation = draw(st.text(min_size=1, max_size=500).filter(lambda x: x.strip()))
    suggestion = draw(st.none() | st.text(min_size=1, max_size=200))
    detection_method = draw(st.none() | st.sampled_from(list(DetectionMethod)))
    cyclomatic_complexity = draw(st.none() | st.integers(min_value=1, max_value=100))
    function_length = draw(st.none() | st.integers(min_value=0, max_value=1000))
    
    return DetectedError(
        id=id_str,
        type=error_type,
        severity=severity,
        confidence=confidence,
        location=location,
        message=message,
        explanation=explanation,
        suggestion=suggestion,
        detection_method=detection_method,
        cyclomatic_complexity=cyclomatic_complexity,
        function_length=function_length
    )


@composite
def report_summary_strategy(draw):
    """Generate valid ReportSummary instances."""
    total_files = draw(st.integers(min_value=0, max_value=1000))
    total_lines = draw(st.integers(min_value=0, max_value=100000))
    
    # Generate severity counts that sum to total_errors
    critical_count = draw(st.integers(min_value=0, max_value=100))
    high_count = draw(st.integers(min_value=0, max_value=100))
    medium_count = draw(st.integers(min_value=0, max_value=100))
    low_count = draw(st.integers(min_value=0, max_value=100))
    total_errors = critical_count + high_count + medium_count + low_count
    
    return ReportSummary(
        total_files=total_files,
        total_lines=total_lines,
        total_errors=total_errors,
        critical_count=critical_count,
        high_count=high_count,
        medium_count=medium_count,
        low_count=low_count
    )


@composite
def quality_metrics_strategy(draw):
    """Generate valid QualityMetrics instances."""
    total_lines = draw(st.integers(min_value=0, max_value=100000))
    total_files = draw(st.integers(min_value=0, max_value=1000))
    error_density = draw(st.floats(min_value=0.0, max_value=100.0, allow_nan=False, allow_infinity=False))
    complexity_score = draw(st.floats(min_value=0.0, max_value=50.0, allow_nan=False, allow_infinity=False))
    maintainability_index = draw(st.floats(min_value=0.0, max_value=100.0, allow_nan=False, allow_infinity=False))
    
    return QualityMetrics(
        total_lines=total_lines,
        total_files=total_files,
        error_density=error_density,
        complexity_score=complexity_score,
        maintainability_index=maintainability_index
    )


@composite
def analysis_report_strategy(draw):
    """Generate valid AnalysisReport instances."""
    project_id = draw(st.text(min_size=1, max_size=50).filter(lambda x: x.strip()))
    analysis_id = draw(st.none() | st.text(min_size=1, max_size=50))
    # Use a fixed timestamp to avoid serialization issues
    timestamp = datetime(2024, 1, 15, 10, 30, 0)
    duration = draw(st.none() | st.floats(min_value=0.0, max_value=3600.0, allow_nan=False, allow_infinity=False))
    summary = draw(report_summary_strategy())
    errors = draw(st.lists(detected_error_strategy(), min_size=0, max_size=summary.total_errors))
    metrics = draw(quality_metrics_strategy())
    false_positive_estimate = draw(st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False))
    status = draw(st.sampled_from(['queued', 'analyzing', 'completed', 'failed', 'cancelled']))
    
    return AnalysisReport(
        project_id=project_id,
        analysis_id=analysis_id,
        timestamp=timestamp,
        duration=duration,
        summary=summary,
        errors=errors,
        metrics=metrics,
        false_positive_estimate=false_positive_estimate,
        status=status
    )


@composite
def ground_truth_error_strategy(draw):
    """Generate valid GroundTruthError instances."""
    error_type = draw(st.sampled_from(list(ErrorType)))
    severity = draw(st.sampled_from(list(Severity)))
    location = draw(code_location_strategy())
    verified_by = draw(st.lists(
        st.text(min_size=1, max_size=50).filter(lambda x: x.strip()),
        min_size=1,
        max_size=5
    ))
    confidence = draw(st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False))
    description = draw(st.text(min_size=1, max_size=200).filter(lambda x: x.strip()))
    
    return GroundTruthError(
        type=error_type,
        severity=severity,
        location=location,
        verified_by=verified_by,
        confidence=confidence,
        description=description
    )


@composite
def training_example_strategy(draw):
    """Generate valid TrainingExample instances."""
    id_str = draw(st.text(min_size=1, max_size=50).filter(lambda x: x.strip()))
    code_snippet = draw(st.text(min_size=1, max_size=1000).filter(lambda x: x.strip()))
    language = draw(st.sampled_from([
        'python', 'javascript', 'typescript', 'java', 'cpp',
        'csharp', 'go', 'rust', 'php', 'ruby'
    ]))
    ast = draw(st.dictionaries(
        st.text(min_size=1, max_size=20),
        st.one_of(st.text(), st.integers(), st.floats(allow_nan=False, allow_infinity=False)),
        max_size=10
    ))
    ground_truth_errors = draw(st.lists(ground_truth_error_strategy(), min_size=0, max_size=5))
    metadata = draw(st.dictionaries(
        st.text(min_size=1, max_size=20),
        st.one_of(st.text(), st.integers(), st.floats(allow_nan=False, allow_infinity=False)),
        max_size=10
    ))
    is_synthetic = draw(st.booleans())
    
    return TrainingExample(
        id=id_str,
        code_snippet=code_snippet,
        language=language,
        ast=ast,
        ground_truth_errors=ground_truth_errors,
        metadata=metadata,
        is_synthetic=is_synthetic
    )


@composite
def dataset_statistics_strategy(draw):
    """Generate valid DatasetStatistics instances."""
    total_examples = draw(st.integers(min_value=0, max_value=1000000))
    total_errors = draw(st.integers(min_value=0, max_value=2000000))
    quality_score = draw(st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False))
    
    examples_by_language = draw(st.dictionaries(
        st.sampled_from(['python', 'javascript', 'java', 'typescript', 'cpp']),
        st.integers(min_value=0, max_value=100000),
        max_size=5
    ))
    
    errors_by_type = draw(st.dictionaries(
        st.sampled_from(['syntax_error', 'type_error', 'security_vulnerability', 'code_smell']),
        st.integers(min_value=0, max_value=100000),
        max_size=10
    ))
    
    errors_by_severity = draw(st.dictionaries(
        st.sampled_from(['critical', 'high', 'medium', 'low']),
        st.integers(min_value=0, max_value=100000),
        max_size=4
    ))
    
    synthetic_ratio = draw(st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False))
    
    return DatasetStatistics(
        total_examples=total_examples,
        total_errors=total_errors,
        quality_score=quality_score,
        examples_by_language=examples_by_language,
        errors_by_type=errors_by_type,
        errors_by_severity=errors_by_severity,
        synthetic_ratio=synthetic_ratio
    )


@composite
def model_feedback_strategy(draw):
    """Generate valid ModelFeedback instances."""
    error_id = draw(st.text(min_size=1, max_size=50).filter(lambda x: x.strip()))
    project_id = draw(st.text(min_size=1, max_size=50).filter(lambda x: x.strip()))
    rating = draw(st.integers(min_value=1, max_value=5))
    is_true_positive = draw(st.booleans())
    comment = draw(st.text(min_size=0, max_size=500))
    timestamp = "2024-01-15T10:45:00Z"
    
    return ModelFeedback(
        error_id=error_id,
        project_id=project_id,
        rating=rating,
        is_true_positive=is_true_positive,
        comment=comment,
        timestamp=timestamp
    )


# ============================================================================
# Property Tests - Round Trip Consistency
# ============================================================================

@settings(max_examples=100)
@given(code_location_strategy())
def test_code_location_round_trip(location: CodeLocation):
    """
    Property 1: Round trip consistency - CodeLocation
    
    Test that CodeLocation can be serialized and deserialized without data loss.
    **Validates: Requirements 2.5, 5.1, 5.2**
    """
    # Serialize to dict
    serialized = location.model_dump()
    
    # Deserialize back to object
    deserialized = CodeLocation.model_validate(serialized)
    
    # Assert all fields are preserved
    assert deserialized.file_path == location.file_path
    assert deserialized.line_start == location.line_start
    assert deserialized.line_end == location.line_end
    assert deserialized.column_start == location.column_start
    assert deserialized.column_end == location.column_end
    
    # Assert complete equality
    assert deserialized == location


@settings(max_examples=100)
@given(code_file_strategy())
def test_code_file_round_trip(code_file: CodeFile):
    """
    Property 1: Round trip consistency - CodeFile
    
    Test that CodeFile can be serialized and deserialized without data loss.
    **Validates: Requirements 2.5, 5.1, 5.2**
    """
    # Serialize to dict
    serialized = code_file.model_dump()
    
    # Deserialize back to object
    deserialized = CodeFile.model_validate(serialized)
    
    # Assert all fields are preserved
    assert deserialized.path == code_file.path
    assert deserialized.language == code_file.language
    assert deserialized.content == code_file.content
    assert deserialized.ast == code_file.ast
    assert deserialized.features == code_file.features
    
    # Assert complete equality
    assert deserialized == code_file


@settings(max_examples=100)
@given(project_structure_strategy())
def test_project_structure_round_trip(project: ProjectStructure):
    """
    Property 1: Round trip consistency - ProjectStructure
    
    Test that ProjectStructure can be serialized and deserialized without data loss.
    **Validates: Requirements 2.5, 5.1, 5.2**
    """
    # Serialize to dict
    serialized = project.model_dump()
    
    # Deserialize back to object
    deserialized = ProjectStructure.model_validate(serialized)
    
    # Assert all fields are preserved
    assert deserialized.name == project.name
    assert len(deserialized.files) == len(project.files)
    assert deserialized.languages == project.languages
    assert deserialized.size_mb == project.size_mb
    assert deserialized.metadata == project.metadata
    
    # Assert complete equality
    assert deserialized == project


@settings(max_examples=100)
@given(detected_error_strategy())
def test_detected_error_round_trip(error: DetectedError):
    """
    Property 1: Round trip consistency - DetectedError
    
    Test that DetectedError can be serialized and deserialized without data loss.
    **Validates: Requirements 2.5, 5.1, 5.2**
    """
    # Serialize to dict
    serialized = error.model_dump()
    
    # Deserialize back to object
    deserialized = DetectedError.model_validate(serialized)
    
    # Assert all fields are preserved
    assert deserialized.id == error.id
    assert deserialized.type == error.type
    assert deserialized.severity == error.severity
    assert deserialized.confidence == error.confidence
    assert deserialized.location == error.location
    assert deserialized.message == error.message
    assert deserialized.explanation == error.explanation
    assert deserialized.suggestion == error.suggestion
    assert deserialized.detection_method == error.detection_method
    assert deserialized.cyclomatic_complexity == error.cyclomatic_complexity
    assert deserialized.function_length == error.function_length
    
    # Assert complete equality
    assert deserialized == error


@settings(max_examples=100)
@given(report_summary_strategy())
def test_report_summary_round_trip(summary: ReportSummary):
    """
    Property 1: Round trip consistency - ReportSummary
    
    Test that ReportSummary can be serialized and deserialized without data loss.
    **Validates: Requirements 2.5, 5.1, 5.2**
    """
    # Serialize to dict
    serialized = summary.model_dump()
    
    # Deserialize back to object
    deserialized = ReportSummary.model_validate(serialized)
    
    # Assert all fields are preserved
    assert deserialized.total_files == summary.total_files
    assert deserialized.total_lines == summary.total_lines
    assert deserialized.total_errors == summary.total_errors
    assert deserialized.critical_count == summary.critical_count
    assert deserialized.high_count == summary.high_count
    assert deserialized.medium_count == summary.medium_count
    assert deserialized.low_count == summary.low_count
    
    # Assert complete equality
    assert deserialized == summary


@settings(max_examples=100)
@given(quality_metrics_strategy())
def test_quality_metrics_round_trip(metrics: QualityMetrics):
    """
    Property 1: Round trip consistency - QualityMetrics
    
    Test that QualityMetrics can be serialized and deserialized without data loss.
    **Validates: Requirements 2.5, 5.1, 5.2**
    """
    # Serialize to dict
    serialized = metrics.model_dump()
    
    # Deserialize back to object
    deserialized = QualityMetrics.model_validate(serialized)
    
    # Assert all fields are preserved
    assert deserialized.total_lines == metrics.total_lines
    assert deserialized.total_files == metrics.total_files
    assert deserialized.error_density == metrics.error_density
    assert deserialized.complexity_score == metrics.complexity_score
    assert deserialized.maintainability_index == metrics.maintainability_index
    
    # Assert complete equality
    assert deserialized == metrics


@settings(max_examples=100)
@given(analysis_report_strategy())
def test_analysis_report_round_trip(report: AnalysisReport):
    """
    Property 1: Round trip consistency - AnalysisReport
    
    Test that AnalysisReport can be serialized and deserialized without data loss.
    **Validates: Requirements 2.5, 5.1, 5.2**
    """
    # Serialize to dict
    serialized = report.model_dump()
    
    # Deserialize back to object
    deserialized = AnalysisReport.model_validate(serialized)
    
    # Assert all fields are preserved
    assert deserialized.project_id == report.project_id
    assert deserialized.analysis_id == report.analysis_id
    assert deserialized.timestamp == report.timestamp
    assert deserialized.duration == report.duration
    assert deserialized.summary == report.summary
    assert len(deserialized.errors) == len(report.errors)
    assert deserialized.metrics == report.metrics
    assert deserialized.false_positive_estimate == report.false_positive_estimate
    assert deserialized.status == report.status
    
    # Assert complete equality
    assert deserialized == report


@settings(max_examples=100)
@given(ground_truth_error_strategy())
def test_ground_truth_error_round_trip(error: GroundTruthError):
    """
    Property 1: Round trip consistency - GroundTruthError
    
    Test that GroundTruthError can be serialized and deserialized without data loss.
    **Validates: Requirements 2.5, 5.1, 5.2**
    """
    # Serialize to dict
    serialized = error.model_dump()
    
    # Deserialize back to object
    deserialized = GroundTruthError.model_validate(serialized)
    
    # Assert all fields are preserved
    assert deserialized.type == error.type
    assert deserialized.severity == error.severity
    assert deserialized.location == error.location
    assert deserialized.verified_by == error.verified_by
    assert deserialized.confidence == error.confidence
    assert deserialized.description == error.description
    
    # Assert complete equality
    assert deserialized == error


@settings(max_examples=100)
@given(training_example_strategy())
def test_training_example_round_trip(example: TrainingExample):
    """
    Property 1: Round trip consistency - TrainingExample
    
    Test that TrainingExample can be serialized and deserialized without data loss.
    **Validates: Requirements 2.5, 5.1, 5.2**
    """
    # Serialize to dict
    serialized = example.model_dump()
    
    # Deserialize back to object
    deserialized = TrainingExample.model_validate(serialized)
    
    # Assert all fields are preserved
    assert deserialized.id == example.id
    assert deserialized.code_snippet == example.code_snippet
    assert deserialized.language == example.language
    assert deserialized.ast == example.ast
    assert len(deserialized.ground_truth_errors) == len(example.ground_truth_errors)
    assert deserialized.metadata == example.metadata
    assert deserialized.is_synthetic == example.is_synthetic
    
    # Assert complete equality
    assert deserialized == example


@settings(max_examples=100)
@given(dataset_statistics_strategy())
def test_dataset_statistics_round_trip(stats: DatasetStatistics):
    """
    Property 1: Round trip consistency - DatasetStatistics
    
    Test that DatasetStatistics can be serialized and deserialized without data loss.
    **Validates: Requirements 2.5, 5.1, 5.2**
    """
    # Serialize to dict
    serialized = stats.model_dump()
    
    # Deserialize back to object
    deserialized = DatasetStatistics.model_validate(serialized)
    
    # Assert all fields are preserved
    assert deserialized.total_examples == stats.total_examples
    assert deserialized.total_errors == stats.total_errors
    assert deserialized.examples_by_language == stats.examples_by_language
    assert deserialized.errors_by_type == stats.errors_by_type
    assert deserialized.errors_by_severity == stats.errors_by_severity
    assert deserialized.synthetic_ratio == stats.synthetic_ratio
    
    # Assert complete equality
    assert deserialized == stats


@settings(max_examples=100)
@given(model_feedback_strategy())
def test_model_feedback_round_trip(feedback: ModelFeedback):
    """
    Property 1: Round trip consistency - ModelFeedback
    
    Test that ModelFeedback can be serialized and deserialized without data loss.
    **Validates: Requirements 2.5, 5.1, 5.2**
    """
    # Serialize to dict
    serialized = feedback.model_dump()
    
    # Deserialize back to object
    deserialized = ModelFeedback.model_validate(serialized)
    
    # Assert all fields are preserved
    assert deserialized.error_id == feedback.error_id
    assert deserialized.project_id == feedback.project_id
    assert deserialized.rating == feedback.rating
    assert deserialized.is_true_positive == feedback.is_true_positive
    assert deserialized.comment == feedback.comment
    assert deserialized.timestamp == feedback.timestamp
    
    # Assert complete equality
    assert deserialized == feedback
