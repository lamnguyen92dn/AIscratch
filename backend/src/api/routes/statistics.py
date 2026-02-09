"""Statistics API endpoints."""

import logging
from datetime import datetime, timedelta
from typing import List, Dict

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.schemas import (
    DashboardStats,
    TrendsResponse,
    TrendData,
    AnalysisStatus,
)
from src.storage.database import Project, AnalysisResult, get_db

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/stats", tags=["statistics"])


@router.get("/dashboard", response_model=DashboardStats)
async def get_dashboard_stats(
    db: AsyncSession = Depends(get_db),
) -> DashboardStats:
    """
    Get dashboard statistics.
    
    Args:
        db: Database session
        
    Returns:
        Dashboard statistics including totals and recent analyses
    """
    # Get total projects
    query = select(func.count()).select_from(Project).where(
        Project.deleted_at.is_(None)
    )
    result = await db.execute(query)
    total_projects = result.scalar_one()
    
    # Get total analyses
    query = select(func.count()).select_from(AnalysisResult)
    result = await db.execute(query)
    total_analyses = result.scalar_one()
    
    # Get total errors found
    query = select(func.sum(AnalysisResult.total_errors_found)).where(
        AnalysisResult.status == "completed"
    )
    result = await db.execute(query)
    total_errors = result.scalar_one() or 0
    
    # Get average accuracy
    query = select(func.avg(AnalysisResult.accuracy_estimate)).where(
        AnalysisResult.status == "completed",
        AnalysisResult.accuracy_estimate.isnot(None),
    )
    result = await db.execute(query)
    avg_accuracy = result.scalar_one() or 0.0
    
    # Get average false positive rate
    query = select(func.avg(AnalysisResult.false_positive_estimate)).where(
        AnalysisResult.status == "completed",
        AnalysisResult.false_positive_estimate.isnot(None),
    )
    result = await db.execute(query)
    avg_fpr = result.scalar_one() or 0.0
    
    # Get recent analyses (last 10)
    query = (
        select(AnalysisResult)
        .order_by(AnalysisResult.created_at.desc())
        .limit(10)
    )
    result = await db.execute(query)
    recent_analyses = result.scalars().all()
    
    return DashboardStats(
        total_projects=total_projects,
        total_analyses=total_analyses,
        total_errors_found=int(total_errors),
        avg_accuracy=float(avg_accuracy),
        avg_false_positive_rate=float(avg_fpr),
        recent_analyses=[
            AnalysisStatus.model_validate(a) for a in recent_analyses
        ],
    )


@router.get("/trends", response_model=TrendsResponse)
async def get_trends(
    days: int = Query(default=30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
) -> TrendsResponse:
    """
    Get trend data for charts.
    
    Args:
        days: Number of days to include in trends
        db: Database session
        
    Returns:
        Trend data for errors, accuracy, and language distribution
    """
    # Calculate date range
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)
    
    # Get error trends (errors per day)
    query = select(
        func.date(AnalysisResult.completed_at).label("date"),
        func.sum(AnalysisResult.total_errors_found).label("errors"),
    ).where(
        AnalysisResult.status == "completed",
        AnalysisResult.completed_at >= start_date,
        AnalysisResult.completed_at <= end_date,
    ).group_by(
        func.date(AnalysisResult.completed_at)
    ).order_by(
        func.date(AnalysisResult.completed_at)
    )
    
    result = await db.execute(query)
    error_data = result.all()
    
    error_trends = [
        TrendData(
            date=str(row.date),
            value=float(row.errors or 0)
        )
        for row in error_data
    ]
    
    # Get accuracy trends (average accuracy per day)
    query = select(
        func.date(AnalysisResult.completed_at).label("date"),
        func.avg(AnalysisResult.accuracy_estimate).label("accuracy"),
    ).where(
        AnalysisResult.status == "completed",
        AnalysisResult.completed_at >= start_date,
        AnalysisResult.completed_at <= end_date,
        AnalysisResult.accuracy_estimate.isnot(None),
    ).group_by(
        func.date(AnalysisResult.completed_at)
    ).order_by(
        func.date(AnalysisResult.completed_at)
    )
    
    result = await db.execute(query)
    accuracy_data = result.all()
    
    accuracy_trends = [
        TrendData(
            date=str(row.date),
            value=float(row.accuracy or 0)
        )
        for row in accuracy_data
    ]
    
    # Get language distribution (from all projects)
    query = select(Project.languages).where(
        Project.deleted_at.is_(None)
    )
    result = await db.execute(query)
    all_languages = result.scalars().all()
    
    # Count languages
    language_counts: Dict[str, int] = {}
    for lang_list in all_languages:
        for lang in lang_list:
            language_counts[lang] = language_counts.get(lang, 0) + 1
    
    return TrendsResponse(
        error_trends=error_trends,
        accuracy_trends=accuracy_trends,
        language_distribution=language_counts,
    )
