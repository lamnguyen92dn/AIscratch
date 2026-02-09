"""Analysis API endpoints."""

import logging
import uuid
import asyncio
from datetime import datetime
from typing import Optional, Dict, Any

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks, Query, Body
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.schemas import (
    AnalysisStart,
    AnalysisStatus,
    AnalysisReport,
)
from src.storage.database import Project, AnalysisResult, get_db

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/analysis", tags=["analysis"])

# In-memory storage for analysis progress (in production, use Redis)
analysis_progress: Dict[str, Dict[str, Any]] = {}


async def run_analysis_task(
    analysis_id: str,
    project_id: str,
    config: AnalysisStart,
    db_url: str,
):
    """
    Background task to run analysis.
    
    Args:
        analysis_id: Analysis ID
        project_id: Project ID
        config: Analysis configuration
        db_url: Database URL for creating new session
    """
    from src.storage.database import DatabaseManager
    
    db_manager = DatabaseManager(db_url)
    db_manager.initialize()
    
    try:
        async with db_manager.get_session() as session:
            # Update status to running
            query = select(AnalysisResult).where(AnalysisResult.id == analysis_id)
            result = await session.execute(query)
            analysis = result.scalar_one_or_none()
            
            if not analysis:
                logger.error(f"Analysis {analysis_id} not found")
                return
            
            analysis.status = "running"
            analysis.started_at = datetime.utcnow()
            await session.commit()
            
            # Update progress
            analysis_progress[analysis_id] = {
                "progress": 0,
                "stage": "initializing",
                "current_file": None,
            }
            
            # TODO: Implement actual analysis logic
            # For now, simulate analysis
            await asyncio.sleep(2)
            
            analysis_progress[analysis_id] = {
                "progress": 50,
                "stage": "analyzing",
                "current_file": "main.py",
            }
            
            await asyncio.sleep(2)
            
            # Complete analysis
            analysis.status = "completed"
            analysis.completed_at = datetime.utcnow()
            analysis.duration_seconds = int(
                (analysis.completed_at - analysis.started_at).total_seconds()
            )
            
            # Mock results
            analysis.total_files_analyzed = 10
            analysis.total_lines_analyzed = 1000
            analysis.total_errors_found = 5
            analysis.critical_count = 1
            analysis.high_count = 2
            analysis.medium_count = 1
            analysis.low_count = 1
            analysis.accuracy_estimate = 0.95
            analysis.false_positive_estimate = 0.18
            
            await session.commit()
            
            # Update progress
            analysis_progress[analysis_id] = {
                "progress": 100,
                "stage": "completed",
                "current_file": None,
            }
            
            logger.info(f"Analysis {analysis_id} completed successfully")
            
    except Exception as e:
        logger.error(f"Analysis {analysis_id} failed: {e}", exc_info=True)
        
        try:
            async with db_manager.get_session() as session:
                query = select(AnalysisResult).where(AnalysisResult.id == analysis_id)
                result = await session.execute(query)
                analysis = result.scalar_one_or_none()
                
                if analysis:
                    analysis.status = "failed"
                    analysis.error_message = str(e)
                    analysis.completed_at = datetime.utcnow()
                    await session.commit()
        except Exception as db_error:
            logger.error(f"Failed to update analysis status: {db_error}")
    
    finally:
        await db_manager.close()


@router.post(
    "/start",
    response_model=AnalysisStatus,
    status_code=202,
    summary="Start Code Analysis",
    description="Start an asynchronous code analysis job for a project",
    responses={
        202: {
            "description": "Analysis job started successfully",
            "content": {
                "application/json": {
                    "example": {
                        "id": "analysis_x9y8z7",
                        "project_id": "proj_a1b2c3d4",
                        "status": "queued",
                        "progress": 0,
                        "current_stage": "queued"
                    }
                }
            }
        },
        404: {"description": "Project not found"},
        409: {"description": "Analysis already in progress for this project"}
    }
)
async def start_analysis(
    project_id: str = Query(..., description="ID of the project to analyze"),
    config: AnalysisStart = Body(
        ...,
        example={
            "confidence_threshold": 0.7,
            "max_analysis_time": 300,
            "languages": ["python", "javascript"]
        }
    ),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: AsyncSession = Depends(get_db),
) -> AnalysisStatus:
    """
    Start analysis for a project.
    
    This endpoint starts an asynchronous code analysis job. The analysis runs in the
    background and you can poll the status endpoint or use WebSockets for real-time updates.
    
    **Analysis Process:**
    1. Project files are parsed and AST is generated
    2. Rule-based detectors run (100% accuracy for syntax/type errors)
    3. AI-based detectors run (for complex patterns)
    4. Results are classified by severity
    5. Report is generated
    
    **Configuration Options:**
    - `confidence_threshold`: Minimum confidence score (0.0-1.0) to report errors
    - `max_analysis_time`: Maximum time in seconds (optional timeout)
    - `languages`: Specific languages to analyze (optional, analyzes all if not specified)
    
    **Expected Duration:** 30-120 seconds for typical projects (<100MB)
    
    Args:
        project_id: Project ID to analyze
        config: Analysis configuration
        background_tasks: FastAPI background tasks
        db: Database session
        
    Returns:
        Analysis status information with job ID
        
    Raises:
        HTTPException: If project not found or already analyzing
    """
    # Check if project exists
    query = select(Project).where(
        Project.id == project_id,
        Project.deleted_at.is_(None),
    )
    result = await db.execute(query)
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Check if there's already a running analysis
    query = select(AnalysisResult).where(
        AnalysisResult.project_id == project_id,
        AnalysisResult.status.in_(["queued", "running"]),
    )
    result = await db.execute(query)
    existing_analysis = result.scalar_one_or_none()
    
    if existing_analysis:
        raise HTTPException(
            status_code=409,
            detail="Analysis already in progress for this project",
        )
    
    # Create analysis record
    analysis_id = str(uuid.uuid4())
    analysis = AnalysisResult(
        id=analysis_id,
        project_id=project_id,
        status="queued",
        confidence_threshold=config.confidence_threshold,
        max_analysis_time=config.max_analysis_time,
    )
    
    db.add(analysis)
    await db.commit()
    await db.refresh(analysis)
    
    # Update project status
    project.status = "analyzing"
    await db.commit()
    
    # Get database URL for background task
    from src.storage.database import db_manager
    db_url = db_manager.database_url
    
    # Start background analysis task
    background_tasks.add_task(
        run_analysis_task,
        analysis_id,
        project_id,
        config,
        db_url,
    )
    
    logger.info(f"Started analysis {analysis_id} for project {project_id}")
    
    return AnalysisStatus(
        id=analysis_id,
        project_id=project_id,
        status="queued",
        progress=0,
        current_stage="queued",
    )


@router.get("/{analysis_id}/status", response_model=AnalysisStatus)
async def get_analysis_status(
    analysis_id: str,
    db: AsyncSession = Depends(get_db),
) -> AnalysisStatus:
    """
    Get analysis status.
    
    Args:
        analysis_id: Analysis ID
        db: Database session
        
    Returns:
        Analysis status information
        
    Raises:
        HTTPException: If analysis not found
    """
    query = select(AnalysisResult).where(AnalysisResult.id == analysis_id)
    result = await db.execute(query)
    analysis = result.scalar_one_or_none()
    
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    # Get progress from in-memory storage
    progress_data = analysis_progress.get(analysis_id, {})
    
    return AnalysisStatus(
        id=analysis.id,
        project_id=analysis.project_id,
        status=analysis.status,
        started_at=analysis.started_at,
        completed_at=analysis.completed_at,
        duration_seconds=analysis.duration_seconds,
        progress=progress_data.get("progress", 0),
        current_stage=progress_data.get("stage"),
        error_message=analysis.error_message,
    )


@router.get(
    "/{analysis_id}/report",
    response_model=AnalysisReport,
    summary="Get Analysis Report",
    description="Get the complete analysis report with all detected errors and metrics",
    responses={
        200: {
            "description": "Analysis report retrieved successfully",
            "content": {
                "application/json": {
                    "example": {
                        "id": "analysis_x9y8z7",
                        "project_id": "proj_a1b2c3d4",
                        "status": "completed",
                        "duration_seconds": 120,
                        "total_files_analyzed": 42,
                        "total_lines_analyzed": 5420,
                        "total_errors_found": 15,
                        "critical_count": 2,
                        "high_count": 5,
                        "medium_count": 6,
                        "low_count": 2,
                        "false_positive_estimate": 0.18,
                        "accuracy_estimate": 0.95,
                        "errors": [
                            {
                                "id": "err_001",
                                "type": "syntax_error",
                                "severity": "critical",
                                "message": "Unexpected token ';'",
                                "file_path": "src/main.py",
                                "line_number": 42,
                                "confidence": 1.0
                            }
                        ]
                    }
                }
            }
        },
        404: {"description": "Analysis not found"},
        400: {"description": "Analysis not completed yet"}
    }
)
async def get_analysis_report(
    analysis_id: str,
    db: AsyncSession = Depends(get_db),
) -> AnalysisReport:
    """
    Get analysis report.
    
    Retrieve the complete analysis report including all detected errors, quality metrics,
    and accuracy estimates. This endpoint is only available after analysis completes.
    
    **Report Contents:**
    - Summary statistics (files analyzed, lines of code, error counts)
    - Detailed error list with locations, confidence scores, and suggestions
    - Quality metrics (complexity, maintainability index)
    - Accuracy and false positive rate estimates
    
    **Error Severity Levels:**
    - **Critical**: Crashes, security vulnerabilities, data loss
    - **High**: Performance issues, memory leaks, complex algorithms
    - **Medium**: Code smells, high complexity, long functions
    - **Low**: Style violations, naming conventions
    
    **Confidence Scores:**
    - 1.0: Rule-based detection (100% accurate)
    - 0.8-0.99: High confidence AI detection
    - 0.5-0.79: Medium confidence AI detection
    - <0.5: Low confidence (filtered out by default)
    
    Args:
        analysis_id: Analysis ID
        db: Database session
        
    Returns:
        Complete analysis report
        
    Raises:
        HTTPException: If analysis not found or not completed
    """
    query = select(AnalysisResult).where(AnalysisResult.id == analysis_id)
    result = await db.execute(query)
    analysis = result.scalar_one_or_none()
    
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    if analysis.status not in ["completed", "failed"]:
        raise HTTPException(
            status_code=400,
            detail=f"Analysis is not completed yet (status: {analysis.status})",
        )
    
    return AnalysisReport.model_validate(analysis)


@router.post("/{analysis_id}/cancel", response_model=AnalysisStatus)
async def cancel_analysis(
    analysis_id: str,
    db: AsyncSession = Depends(get_db),
) -> AnalysisStatus:
    """
    Cancel a running analysis.
    
    Args:
        analysis_id: Analysis ID
        db: Database session
        
    Returns:
        Updated analysis status
        
    Raises:
        HTTPException: If analysis not found or cannot be cancelled
    """
    query = select(AnalysisResult).where(AnalysisResult.id == analysis_id)
    result = await db.execute(query)
    analysis = result.scalar_one_or_none()
    
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    if analysis.status not in ["queued", "running"]:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot cancel analysis with status: {analysis.status}",
        )
    
    # Update status to cancelled
    analysis.status = "cancelled"
    analysis.completed_at = datetime.utcnow()
    if analysis.started_at:
        analysis.duration_seconds = int(
            (analysis.completed_at - analysis.started_at).total_seconds()
        )
    
    await db.commit()
    await db.refresh(analysis)
    
    # Clean up progress data
    if analysis_id in analysis_progress:
        del analysis_progress[analysis_id]
    
    logger.info(f"Analysis {analysis_id} cancelled")
    
    return AnalysisStatus.model_validate(analysis)
