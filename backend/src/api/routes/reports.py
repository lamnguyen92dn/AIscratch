"""Report export API endpoints."""

import logging
import json
import tempfile
from typing import Optional
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException, Depends, Response
from fastapi.responses import JSONResponse, HTMLResponse, StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.storage.database import AnalysisResult, Project, get_db

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/reports", tags=["reports"])


def _build_report_dict(analysis: AnalysisResult, project: Optional[Project]) -> dict:
    """Build report dictionary from analysis and project."""
    return {
        "analysis_id": analysis.id,
        "project": {
            "id": project.id if project else None,
            "name": project.name if project else "Unknown",
        },
        "timestamp": analysis.completed_at.isoformat() if analysis.completed_at else None,
        "duration_seconds": analysis.duration_seconds,
        "summary": {
            "total_files": analysis.total_files_analyzed,
            "total_lines": analysis.total_lines_analyzed,
            "total_errors": analysis.total_errors_found,
            "critical": analysis.critical_count,
            "high": analysis.high_count,
            "medium": analysis.medium_count,
            "low": analysis.low_count,
        },
        "metrics": {
            "accuracy_estimate": analysis.accuracy_estimate,
            "false_positive_estimate": analysis.false_positive_estimate,
        },
        "errors": analysis.errors or [],
        "quality_metrics": analysis.quality_metrics or {},
    }


def _generate_html_report(report_data: dict) -> str:
    """Generate HTML report from report data."""
    html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Code Analysis Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; background-color: #f5f5f5; }}
        .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 30px; border-radius: 8px; }}
        h1 {{ color: #333; border-bottom: 3px solid #3b82f6; padding-bottom: 10px; }}
        h2 {{ color: #555; margin-top: 30px; }}
        .metadata {{ background: #f9fafb; padding: 15px; border-radius: 6px; margin-bottom: 20px; }}
        .stats {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 15px; margin: 20px 0; }}
        .stat-card {{ padding: 15px; border-radius: 6px; text-align: center; }}
        .critical {{ background: #fee2e2; border: 2px solid #ef4444; }}
        .high {{ background: #ffedd5; border: 2px solid #f97316; }}
        .medium {{ background: #fef3c7; border: 2px solid #eab308; }}
        .low {{ background: #dbeafe; border: 2px solid #3b82f6; }}
        .stat-value {{ font-size: 2em; font-weight: bold; }}
        .stat-label {{ color: #666; font-size: 0.9em; }}
        table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }}
        th {{ background: #f9fafb; font-weight: 600; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Code Analysis Report</h1>
        
        <div class="metadata">
            <p><strong>Project:</strong> {report_data['project']['name']}</p>
            <p><strong>Analysis ID:</strong> {report_data['analysis_id']}</p>
            <p><strong>Timestamp:</strong> {report_data['timestamp']}</p>
            <p><strong>Duration:</strong> {report_data['duration_seconds']}s</p>
        </div>
        
        <h2>Summary</h2>
        <div class="stats">
            <div class="stat-card critical">
                <div class="stat-value">{report_data['summary']['critical']}</div>
                <div class="stat-label">Critical</div>
            </div>
            <div class="stat-card high">
                <div class="stat-value">{report_data['summary']['high']}</div>
                <div class="stat-label">High</div>
            </div>
            <div class="stat-card medium">
                <div class="stat-value">{report_data['summary']['medium']}</div>
                <div class="stat-label">Medium</div>
            </div>
            <div class="stat-card low">
                <div class="stat-value">{report_data['summary']['low']}</div>
                <div class="stat-label">Low</div>
            </div>
        </div>
        
        <h2>Metrics</h2>
        <table>
            <tr><th>Metric</th><th>Value</th></tr>
            <tr><td>Total Files</td><td>{report_data['summary']['total_files']}</td></tr>
            <tr><td>Total Lines</td><td>{report_data['summary']['total_lines']}</td></tr>
            <tr><td>Total Errors</td><td>{report_data['summary']['total_errors']}</td></tr>
            <tr><td>Accuracy Estimate</td><td>{report_data['metrics']['accuracy_estimate']:.1%}</td></tr>
            <tr><td>False Positive Estimate</td><td>{report_data['metrics']['false_positive_estimate']:.1%}</td></tr>
        </table>
    </div>
</body>
</html>
    """
    return html


@router.get("/{analysis_id}/export/json")
async def export_report_json(
    analysis_id: str,
    db: AsyncSession = Depends(get_db),
) -> JSONResponse:
    """
    Export analysis report as JSON.
    
    Args:
        analysis_id: Analysis ID
        db: Database session
        
    Returns:
        JSON report
        
    Raises:
        HTTPException: If analysis not found or not completed
    """
    # Get analysis
    query = select(AnalysisResult).where(AnalysisResult.id == analysis_id)
    result = await db.execute(query)
    analysis = result.scalar_one_or_none()
    
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    if analysis.status != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Analysis is not completed (status: {analysis.status})",
        )
    
    # Get project info
    query = select(Project).where(Project.id == analysis.project_id)
    result = await db.execute(query)
    project = result.scalar_one_or_none()
    
    # Build report
    report = _build_report_dict(analysis, project)
    
    # Set filename
    filename = f"analysis_report_{analysis_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
    
    return JSONResponse(
        content=report,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        }
    )


@router.get("/{analysis_id}/export/html")
async def export_report_html(
    analysis_id: str,
    db: AsyncSession = Depends(get_db),
) -> HTMLResponse:
    """
    Export analysis report as HTML.
    
    Args:
        analysis_id: Analysis ID
        db: Database session
        
    Returns:
        HTML report
        
    Raises:
        HTTPException: If analysis not found or not completed
    """
    # Get analysis
    query = select(AnalysisResult).where(AnalysisResult.id == analysis_id)
    result = await db.execute(query)
    analysis = result.scalar_one_or_none()
    
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    if analysis.status != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Analysis is not completed (status: {analysis.status})",
        )
    
    # Get project info
    query = select(Project).where(Project.id == analysis.project_id)
    result = await db.execute(query)
    project = result.scalar_one_or_none()
    
    # Build report
    report_data = _build_report_dict(analysis, project)
    
    # Generate HTML
    html_content = _generate_html_report(report_data)
    
    # Set filename
    filename = f"analysis_report_{analysis_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.html"
    
    return HTMLResponse(
        content=html_content,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        }
    )


@router.get("/{analysis_id}/export/pdf")
async def export_report_pdf(
    analysis_id: str,
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """
    Export analysis report as PDF.
    
    Args:
        analysis_id: Analysis ID
        db: Database session
        
    Returns:
        PDF report
        
    Raises:
        HTTPException: If analysis not found or not completed
    """
    # Get analysis
    query = select(AnalysisResult).where(AnalysisResult.id == analysis_id)
    result = await db.execute(query)
    analysis = result.scalar_one_or_none()
    
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    if analysis.status != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Analysis is not completed (status: {analysis.status})",
        )
    
    # Get project info
    query = select(Project).where(Project.id == analysis.project_id)
    result = await db.execute(query)
    project = result.scalar_one_or_none()
    
    # Build report
    report_data = _build_report_dict(analysis, project)
    
    # Generate simple PDF (basic implementation)
    # For production, use reportlab or weasyprint
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import inch
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp:
            tmp_path = tmp.name
        
        # Create PDF
        doc = SimpleDocTemplate(tmp_path, pagesize=letter)
        story = []
        styles = getSampleStyleSheet()
        
        # Title
        story.append(Paragraph("Code Analysis Report", styles['Title']))
        story.append(Spacer(1, 0.3 * inch))
        
        # Project info
        story.append(Paragraph(f"Project: {report_data['project']['name']}", styles['Normal']))
        story.append(Paragraph(f"Analysis ID: {report_data['analysis_id']}", styles['Normal']))
        story.append(Spacer(1, 0.2 * inch))
        
        # Summary table
        summary_data = [
            ['Metric', 'Value'],
            ['Total Files', str(report_data['summary']['total_files'])],
            ['Total Lines', str(report_data['summary']['total_lines'])],
            ['Total Errors', str(report_data['summary']['total_errors'])],
            ['Critical', str(report_data['summary']['critical'])],
            ['High', str(report_data['summary']['high'])],
            ['Medium', str(report_data['summary']['medium'])],
            ['Low', str(report_data['summary']['low'])],
        ]
        
        table = Table(summary_data)
        story.append(table)
        
        doc.build(story)
        
        # Read PDF bytes
        with open(tmp_path, 'rb') as f:
            pdf_bytes = f.read()
        
        # Clean up
        Path(tmp_path).unlink()
        
    except ImportError:
        # Fallback: return HTML as PDF alternative
        raise HTTPException(
            status_code=501,
            detail="PDF export requires reportlab library. Install with: pip install reportlab"
        )
    
    # Set filename
    filename = f"analysis_report_{analysis_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.pdf"
    
    return StreamingResponse(
        iter([pdf_bytes]),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        }
    )
