"""
Demo script for ReportGenerator and ReportExporter.

This script demonstrates how to use the report generation and export functionality.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.report_generator import ReportGenerator
from src.core.report_exporter import ReportExporter
from src.models.error import DetectedError, ErrorType, Severity, CodeLocation
from src.models.project import ProjectStructure, CodeFile


def create_sample_project():
    """Create a sample project for demonstration."""
    return ProjectStructure(
        name="demo-project",
        files=[
            CodeFile(
                path="src/main.py",
                language="python",
                content="""def calculate_sum(a, b):
    return a + b

def main():
    result = calculate_sum(10, 20)
    print(f"Result: {result}")

if __name__ == "__main__":
    main()
""",
                ast=None,
                features=None
            ),
            CodeFile(
                path="src/utils.js",
                language="javascript",
                content="""function validateEmail(email) {
    // Missing validation logic
    return true;
}

function processData(data) {
    for (let i = 0; i < data.length; i++) {
        for (let j = 0; j < data.length; j++) {
            // O(n^2) complexity
            console.log(data[i], data[j]);
        }
    }
}
""",
                ast=None,
                features=None
            ),
            CodeFile(
                path="src/config.py",
                language="python",
                content="""# Configuration file
API_KEY = "hardcoded_secret_key_12345"
DATABASE_URL = "postgresql://user:password@localhost/db"
""",
                ast=None,
                features=None
            )
        ],
        languages={"python", "javascript"},
        size_mb=0.05,
        metadata={"version": "1.0.0"}
    )


def create_sample_errors():
    """Create sample detected errors for demonstration."""
    return [
        DetectedError(
            id="error_001",
            type=ErrorType.SECURITY_VULNERABILITY,
            severity=Severity.CRITICAL,
            confidence=0.98,
            location=CodeLocation(
                file_path="src/config.py",
                line_start=2,
                line_end=2,
                column_start=10,
                column_end=45
            ),
            message="Hardcoded API key detected",
            explanation="API keys should never be hardcoded in source code. This poses a serious security risk as the key can be exposed in version control.",
            suggestion="Move the API key to environment variables or a secure configuration file that is not committed to version control."
        ),
        DetectedError(
            id="error_002",
            type=ErrorType.SECURITY_VULNERABILITY,
            severity=Severity.HIGH,
            confidence=0.95,
            location=CodeLocation(
                file_path="src/config.py",
                line_start=3,
                line_end=3,
                column_start=15,
                column_end=60
            ),
            message="Hardcoded database credentials",
            explanation="Database credentials should not be stored in source code. This is a security vulnerability.",
            suggestion="Use environment variables or a secure secrets management system."
        ),
        DetectedError(
            id="error_003",
            type=ErrorType.PERFORMANCE_ISSUE,
            severity=Severity.HIGH,
            confidence=0.88,
            location=CodeLocation(
                file_path="src/utils.js",
                line_start=6,
                line_end=12,
                column_start=0,
                column_end=5
            ),
            message="Nested loops with O(n²) complexity",
            explanation="The nested loops iterate over the same data array, resulting in quadratic time complexity. This can cause performance issues with large datasets.",
            suggestion="Consider using a more efficient algorithm or data structure to reduce complexity."
        ),
        DetectedError(
            id="error_004",
            type=ErrorType.CODE_SMELL,
            severity=Severity.MEDIUM,
            confidence=0.72,
            location=CodeLocation(
                file_path="src/utils.js",
                line_start=1,
                line_end=4,
                column_start=0,
                column_end=1
            ),
            message="Incomplete validation logic",
            explanation="The email validation function always returns true without performing any actual validation.",
            suggestion="Implement proper email validation using regex or a validation library."
        ),
        DetectedError(
            id="error_005",
            type=ErrorType.NAMING_CONVENTION,
            severity=Severity.LOW,
            confidence=0.85,
            location=CodeLocation(
                file_path="src/main.py",
                line_start=1,
                line_end=1,
                column_start=4,
                column_end=17
            ),
            message="Function name could be more descriptive",
            explanation="The function name 'calculate_sum' is clear but could follow Python naming conventions more closely.",
            suggestion="Consider using a more Pythonic name like 'add_numbers' or keeping the current name if it fits the domain."
        )
    ]


def main():
    """Run the demo."""
    print("=" * 80)
    print("Report Generator Demo")
    print("=" * 80)
    print()
    
    # Create sample data
    print("Creating sample project and errors...")
    project = create_sample_project()
    errors = create_sample_errors()
    print(f"✓ Created project with {len(project.files)} files")
    print(f"✓ Created {len(errors)} sample errors")
    print()
    
    # Generate report
    print("Generating analysis report...")
    generator = ReportGenerator()
    report = generator.generate_report(
        project=project,
        errors=errors,
        analysis_duration=5.2,
        project_id="demo_project_001",
        analysis_id="analysis_001"
    )
    print("✓ Report generated successfully")
    print()
    
    # Display summary
    print("-" * 80)
    print("REPORT SUMMARY")
    print("-" * 80)
    print(f"Project ID: {report.project_id}")
    print(f"Analysis ID: {report.analysis_id}")
    print(f"Duration: {report.duration:.2f}s")
    print(f"Status: {report.status}")
    print()
    print(f"Total Files: {report.summary.total_files}")
    print(f"Total Lines: {report.summary.total_lines}")
    print(f"Total Errors: {report.summary.total_errors}")
    print()
    print("Errors by Severity:")
    print(f"  Critical: {report.summary.critical_count}")
    print(f"  High:     {report.summary.high_count}")
    print(f"  Medium:   {report.summary.medium_count}")
    print(f"  Low:      {report.summary.low_count}")
    print()
    print("Quality Metrics:")
    print(f"  Error Density: {report.metrics.error_density:.2f} per 1000 lines")
    print(f"  Complexity Score: {report.metrics.complexity_score:.2f}")
    print(f"  Maintainability Index: {report.metrics.maintainability_index:.2f}/100")
    print(f"  False Positive Estimate: {report.false_positive_estimate:.1%}")
    print()
    
    # Demonstrate filtering
    print("-" * 80)
    print("FILTERING EXAMPLES")
    print("-" * 80)
    
    high_conf = generator.get_high_confidence_errors(errors, threshold=0.8)
    print(f"High confidence errors (>= 0.8): {len(high_conf)}")
    for error in high_conf:
        print(f"  - {error.type.value}: {error.message} (confidence: {error.confidence:.2%})")
    print()
    
    # Demonstrate grouping
    print("-" * 80)
    print("GROUPING EXAMPLES")
    print("-" * 80)
    
    by_severity = generator.group_errors_by_severity(errors)
    print("Errors grouped by severity:")
    for severity, group_errors in sorted(by_severity.items(), key=lambda x: x[0].value):
        print(f"  {severity.value.title()}: {len(group_errors)} errors")
    print()
    
    by_type = generator.group_errors_by_type(errors)
    print("Errors grouped by type:")
    for error_type, group_errors in by_type.items():
        print(f"  {error_type}: {len(group_errors)} errors")
    print()
    
    # Export to different formats
    print("-" * 80)
    print("EXPORT EXAMPLES")
    print("-" * 80)
    
    exporter = ReportExporter()
    
    # JSON export
    print("Exporting to JSON...")
    json_output = "demo_report.json"
    exporter.export_to_json(report, json_output, pretty=True)
    print(f"✓ JSON report saved to: {json_output}")
    
    # HTML export
    print("Exporting to HTML...")
    html_output = "demo_report.html"
    exporter.export_to_html(report, html_output)
    print(f"✓ HTML report saved to: {html_output}")
    
    # PDF export (if reportlab is available)
    try:
        print("Exporting to PDF...")
        pdf_output = "demo_report.pdf"
        exporter.export_to_pdf(report, pdf_output)
        print(f"✓ PDF report saved to: {pdf_output}")
    except ImportError:
        print("⚠ PDF export skipped (reportlab not installed)")
        print("  Install with: pip install reportlab")
    
    print()
    print("=" * 80)
    print("Demo completed successfully!")
    print("=" * 80)


if __name__ == "__main__":
    main()
