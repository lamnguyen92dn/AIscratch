"""
Report Exporter for AI Code Analyzer.

This module provides export functionality for analysis reports in multiple formats:
JSON, HTML, and PDF.
"""

import json
import logging
from pathlib import Path
from typing import Optional
from datetime import datetime, timezone

from ..models.report import AnalysisReport
from ..models.error import Severity

logger = logging.getLogger(__name__)


class ReportExporter:
    """
    Export analysis reports to various formats.
    
    Supports JSON, HTML, and PDF export formats for analysis reports.
    
    Requirements:
        - 5.3: Support export to JSON, HTML, and PDF formats
    """
    
    def __init__(self):
        """Initialize the report exporter."""
        self.logger = logging.getLogger(__name__)
    
    def export_to_json(
        self,
        report: AnalysisReport,
        output_path: Optional[str] = None,
        pretty: bool = True
    ) -> str:
        """
        Export report to JSON format.
        
        Args:
            report: The analysis report to export
            output_path: Optional file path to save the JSON
            pretty: If True, format JSON with indentation
            
        Returns:
            JSON string representation of the report
            
        Raises:
            ValueError: If report is None
            IOError: If file cannot be written
        """
        if report is None:
            raise ValueError("Report cannot be None")
        
        self.logger.info("Exporting report to JSON")
        
        # Convert report to JSON
        json_data = report.model_dump(mode='json')
        
        # Format JSON
        if pretty:
            json_str = json.dumps(json_data, indent=2, default=str)
        else:
            json_str = json.dumps(json_data, default=str)
        
        # Save to file if path provided
        if output_path:
            try:
                Path(output_path).parent.mkdir(parents=True, exist_ok=True)
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(json_str)
                self.logger.info(f"JSON report saved to {output_path}")
            except IOError as e:
                self.logger.error(f"Failed to write JSON file: {e}")
                raise
        
        return json_str
    
    def export_to_html(
        self,
        report: AnalysisReport,
        output_path: Optional[str] = None
    ) -> str:
        """
        Export report to HTML format.
        
        Args:
            report: The analysis report to export
            output_path: Optional file path to save the HTML
            
        Returns:
            HTML string representation of the report
            
        Raises:
            ValueError: If report is None
            IOError: If file cannot be written
        """
        if report is None:
            raise ValueError("Report cannot be None")
        
        self.logger.info("Exporting report to HTML")
        
        # Generate HTML content
        html_content = self._generate_html(report)
        
        # Save to file if path provided
        if output_path:
            try:
                Path(output_path).parent.mkdir(parents=True, exist_ok=True)
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(html_content)
                self.logger.info(f"HTML report saved to {output_path}")
            except IOError as e:
                self.logger.error(f"Failed to write HTML file: {e}")
                raise
        
        return html_content
    
    def export_to_pdf(
        self,
        report: AnalysisReport,
        output_path: str
    ) -> bytes:
        """
        Export report to PDF format.
        
        Args:
            report: The analysis report to export
            output_path: File path to save the PDF
            
        Returns:
            PDF bytes
            
        Raises:
            ValueError: If report is None or output_path is None
            IOError: If file cannot be written
            ImportError: If reportlab is not installed
        """
        if report is None:
            raise ValueError("Report cannot be None")
        
        if not output_path:
            raise ValueError("output_path is required for PDF export")
        
        self.logger.info("Exporting report to PDF")
        
        try:
            from reportlab.lib.pagesizes import letter, A4
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import inch
            from reportlab.lib import colors
            from reportlab.platypus import (
                SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                PageBreak
            )
            from reportlab.lib.enums import TA_CENTER, TA_LEFT
        except ImportError as e:
            self.logger.error("reportlab not installed. Install with: pip install reportlab")
            raise ImportError(
                "reportlab is required for PDF export. "
                "Install with: pip install reportlab"
            ) from e
        
        # Create PDF document
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        doc = SimpleDocTemplate(
            output_path,
            pagesize=letter,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=18
        )
        
        # Build PDF content
        story = []
        styles = getSampleStyleSheet()
        
        # Title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1f2937'),
            spaceAfter=30,
            alignment=TA_CENTER
        )
        story.append(Paragraph("Code Analysis Report", title_style))
        story.append(Spacer(1, 0.2 * inch))
        
        # Project Information
        story.append(Paragraph("Project Information", styles['Heading2']))
        project_info = [
            ['Project ID:', report.project_id],
            ['Analysis ID:', report.analysis_id or 'N/A'],
            ['Timestamp:', report.timestamp.strftime('%Y-%m-%d %H:%M:%S UTC')],
            ['Duration:', f"{report.duration:.2f}s" if report.duration else 'N/A'],
            ['Status:', report.status]
        ]
        project_table = Table(project_info, colWidths=[2 * inch, 4 * inch])
        project_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f3f4f6')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey)
        ]))
        story.append(project_table)
        story.append(Spacer(1, 0.3 * inch))
        
        # Summary Statistics
        story.append(Paragraph("Summary Statistics", styles['Heading2']))
        summary_data = [
            ['Metric', 'Value'],
            ['Total Files', str(report.summary.total_files)],
            ['Total Lines', str(report.summary.total_lines)],
            ['Total Errors', str(report.summary.total_errors)],
            ['Critical Errors', str(report.summary.critical_count)],
            ['High Severity', str(report.summary.high_count)],
            ['Medium Severity', str(report.summary.medium_count)],
            ['Low Severity', str(report.summary.low_count)],
        ]
        summary_table = Table(summary_data, colWidths=[3 * inch, 3 * inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3b82f6')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        story.append(summary_table)
        story.append(Spacer(1, 0.3 * inch))
        
        # Quality Metrics
        story.append(Paragraph("Quality Metrics", styles['Heading2']))
        metrics_data = [
            ['Metric', 'Value'],
            ['Error Density', f"{report.metrics.error_density:.2f} per 1000 lines"],
            ['Complexity Score', f"{report.metrics.complexity_score:.2f}"],
            ['Maintainability Index', f"{report.metrics.maintainability_index:.2f}/100"],
            ['False Positive Estimate', f"{report.false_positive_estimate:.1%}"]
        ]
        metrics_table = Table(metrics_data, colWidths=[3 * inch, 3 * inch])
        metrics_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#10b981')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        story.append(metrics_table)
        story.append(Spacer(1, 0.3 * inch))
        
        # Errors by Severity
        if report.errors:
            story.append(PageBreak())
            story.append(Paragraph("Detected Errors", styles['Heading2']))
            
            # Group errors by severity
            for severity in [Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW]:
                severity_errors = [e for e in report.errors if e.severity == severity]
                
                if severity_errors:
                    severity_title = f"{severity.value.title()} Severity Errors ({len(severity_errors)})"
                    story.append(Paragraph(severity_title, styles['Heading3']))
                    
                    for idx, error in enumerate(severity_errors[:10], 1):  # Limit to 10 per severity
                        error_text = f"""
                        <b>{idx}. {error.type.value}</b><br/>
                        <i>Location:</i> {error.location.file_path}:{error.location.line_start}<br/>
                        <i>Confidence:</i> {error.confidence:.2%}<br/>
                        <i>Message:</i> {error.message}<br/>
                        """
                        story.append(Paragraph(error_text, styles['Normal']))
                        story.append(Spacer(1, 0.1 * inch))
                    
                    if len(severity_errors) > 10:
                        story.append(Paragraph(
                            f"<i>... and {len(severity_errors) - 10} more {severity.value} errors</i>",
                            styles['Normal']
                        ))
                    
                    story.append(Spacer(1, 0.2 * inch))
        
        # Build PDF
        doc.build(story)
        
        # Read and return PDF bytes
        with open(output_path, 'rb') as f:
            pdf_bytes = f.read()
        
        self.logger.info(f"PDF report saved to {output_path}")
        return pdf_bytes
    
    def _generate_html(self, report: AnalysisReport) -> str:
        """
        Generate HTML content for the report.
        
        Args:
            report: The analysis report
            
        Returns:
            HTML string
        """
        # Severity colors
        severity_colors = {
            Severity.CRITICAL: '#ef4444',
            Severity.HIGH: '#f97316',
            Severity.MEDIUM: '#eab308',
            Severity.LOW: '#3b82f6'
        }
        
        # Generate errors HTML
        errors_html = ""
        for severity in [Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW]:
            severity_errors = [e for e in report.errors if e.severity == severity]
            
            if severity_errors:
                color = severity_colors[severity]
                errors_html += f"""
                <div class="severity-section">
                    <h3 style="color: {color};">
                        {severity.value.title()} Severity ({len(severity_errors)} errors)
                    </h3>
                """
                
                for error in severity_errors:
                    confidence_class = "high-confidence" if error.confidence >= 0.8 else ""
                    errors_html += f"""
                    <div class="error-card {confidence_class}">
                        <div class="error-header">
                            <span class="error-type">{error.type.value}</span>
                            <span class="confidence">Confidence: {error.confidence:.1%}</span>
                        </div>
                        <div class="error-location">
                            📁 {error.location.file_path}:{error.location.line_start}
                        </div>
                        <div class="error-message">{error.message}</div>
                        {f'<div class="error-explanation">{error.explanation}</div>' if error.explanation else ''}
                        {f'<div class="error-suggestion">💡 {error.suggestion}</div>' if error.suggestion else ''}
                    </div>
                    """
                
                errors_html += "</div>"
        
        # Generate complete HTML
        html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Code Analysis Report - {report.project_id}</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            line-height: 1.6;
            color: #1f2937;
            background-color: #f9fafb;
            padding: 2rem;
        }}
        
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background-color: white;
            border-radius: 8px;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
            padding: 2rem;
        }}
        
        h1 {{
            color: #111827;
            font-size: 2rem;
            margin-bottom: 1rem;
            border-bottom: 3px solid #3b82f6;
            padding-bottom: 0.5rem;
        }}
        
        h2 {{
            color: #374151;
            font-size: 1.5rem;
            margin-top: 2rem;
            margin-bottom: 1rem;
        }}
        
        h3 {{
            font-size: 1.25rem;
            margin-top: 1.5rem;
            margin-bottom: 0.75rem;
        }}
        
        .metadata {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1rem;
            margin-bottom: 2rem;
            padding: 1rem;
            background-color: #f3f4f6;
            border-radius: 6px;
        }}
        
        .metadata-item {{
            display: flex;
            flex-direction: column;
        }}
        
        .metadata-label {{
            font-size: 0.875rem;
            color: #6b7280;
            font-weight: 600;
        }}
        
        .metadata-value {{
            font-size: 1rem;
            color: #111827;
            margin-top: 0.25rem;
        }}
        
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 1rem;
            margin-bottom: 2rem;
        }}
        
        .stat-card {{
            padding: 1rem;
            border-radius: 6px;
            text-align: center;
        }}
        
        .stat-card.critical {{
            background-color: #fee2e2;
            border: 2px solid #ef4444;
        }}
        
        .stat-card.high {{
            background-color: #ffedd5;
            border: 2px solid #f97316;
        }}
        
        .stat-card.medium {{
            background-color: #fef3c7;
            border: 2px solid #eab308;
        }}
        
        .stat-card.low {{
            background-color: #dbeafe;
            border: 2px solid #3b82f6;
        }}
        
        .stat-value {{
            font-size: 2rem;
            font-weight: bold;
            margin-bottom: 0.25rem;
        }}
        
        .stat-label {{
            font-size: 0.875rem;
            color: #6b7280;
        }}
        
        .metrics-table {{
            width: 100%;
            border-collapse: collapse;
            margin-bottom: 2rem;
        }}
        
        .metrics-table th,
        .metrics-table td {{
            padding: 0.75rem;
            text-align: left;
            border-bottom: 1px solid #e5e7eb;
        }}
        
        .metrics-table th {{
            background-color: #f9fafb;
            font-weight: 600;
            color: #374151;
        }}
        
        .severity-section {{
            margin-bottom: 2rem;
        }}
        
        .error-card {{
            background-color: #f9fafb;
            border-left: 4px solid #d1d5db;
            padding: 1rem;
            margin-bottom: 1rem;
            border-radius: 4px;
        }}
        
        .error-card.high-confidence {{
            background-color: #fef3c7;
            border-left-color: #eab308;
        }}
        
        .error-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 0.5rem;
        }}
        
        .error-type {{
            font-weight: 600;
            color: #111827;
            font-size: 1.1rem;
        }}
        
        .confidence {{
            font-size: 0.875rem;
            color: #6b7280;
            background-color: white;
            padding: 0.25rem 0.5rem;
            border-radius: 4px;
        }}
        
        .error-location {{
            font-size: 0.875rem;
            color: #6b7280;
            margin-bottom: 0.5rem;
        }}
        
        .error-message {{
            color: #374151;
            margin-bottom: 0.5rem;
        }}
        
        .error-explanation {{
            font-size: 0.875rem;
            color: #6b7280;
            font-style: italic;
            margin-bottom: 0.5rem;
        }}
        
        .error-suggestion {{
            font-size: 0.875rem;
            color: #059669;
            background-color: #d1fae5;
            padding: 0.5rem;
            border-radius: 4px;
            margin-top: 0.5rem;
        }}
        
        .footer {{
            margin-top: 3rem;
            padding-top: 1rem;
            border-top: 1px solid #e5e7eb;
            text-align: center;
            color: #6b7280;
            font-size: 0.875rem;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Code Analysis Report</h1>
        
        <div class="metadata">
            <div class="metadata-item">
                <span class="metadata-label">Project ID</span>
                <span class="metadata-value">{report.project_id}</span>
            </div>
            <div class="metadata-item">
                <span class="metadata-label">Analysis ID</span>
                <span class="metadata-value">{report.analysis_id or 'N/A'}</span>
            </div>
            <div class="metadata-item">
                <span class="metadata-label">Timestamp</span>
                <span class="metadata-value">{report.timestamp.strftime('%Y-%m-%d %H:%M:%S UTC')}</span>
            </div>
            <div class="metadata-item">
                <span class="metadata-label">Duration</span>
                <span class="metadata-value">{f"{report.duration:.2f}s" if report.duration else 'N/A'}</span>
            </div>
            <div class="metadata-item">
                <span class="metadata-label">Status</span>
                <span class="metadata-value">{report.status}</span>
            </div>
        </div>
        
        <h2>Summary Statistics</h2>
        <div class="stats-grid">
            <div class="stat-card critical">
                <div class="stat-value">{report.summary.critical_count}</div>
                <div class="stat-label">Critical</div>
            </div>
            <div class="stat-card high">
                <div class="stat-value">{report.summary.high_count}</div>
                <div class="stat-label">High</div>
            </div>
            <div class="stat-card medium">
                <div class="stat-value">{report.summary.medium_count}</div>
                <div class="stat-label">Medium</div>
            </div>
            <div class="stat-card low">
                <div class="stat-value">{report.summary.low_count}</div>
                <div class="stat-label">Low</div>
            </div>
        </div>
        
        <table class="metrics-table">
            <tr>
                <th>Metric</th>
                <th>Value</th>
            </tr>
            <tr>
                <td>Total Files</td>
                <td>{report.summary.total_files}</td>
            </tr>
            <tr>
                <td>Total Lines</td>
                <td>{report.summary.total_lines:,}</td>
            </tr>
            <tr>
                <td>Total Errors</td>
                <td>{report.summary.total_errors}</td>
            </tr>
            <tr>
                <td>Error Density</td>
                <td>{report.metrics.error_density:.2f} per 1000 lines</td>
            </tr>
            <tr>
                <td>Complexity Score</td>
                <td>{report.metrics.complexity_score:.2f}</td>
            </tr>
            <tr>
                <td>Maintainability Index</td>
                <td>{report.metrics.maintainability_index:.2f}/100</td>
            </tr>
            <tr>
                <td>False Positive Estimate</td>
                <td>{report.false_positive_estimate:.1%}</td>
            </tr>
        </table>
        
        <h2>Detected Errors</h2>
        {errors_html if errors_html else '<p>No errors detected.</p>'}
        
        <div class="footer">
            Generated by AI Code Analyzer on {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}
        </div>
    </div>
</body>
</html>
        """
        
        return html
