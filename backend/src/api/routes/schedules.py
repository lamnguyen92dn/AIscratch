"""
Schedule management API endpoints.

This module provides REST API endpoints for managing automated data collection schedules.
"""

import logging
from typing import List, Optional

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from ...core.scheduler_service import (
    SchedulerService,
    ScheduleConfig,
    JobStatus
)


logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api/v1/schedules", tags=["schedules"])

# Global scheduler service instance
_scheduler_service: Optional[SchedulerService] = None


def set_scheduler_service(service: SchedulerService) -> None:
    """Set the global scheduler service instance."""
    global _scheduler_service
    _scheduler_service = service


def get_scheduler_service() -> SchedulerService:
    """Get scheduler service instance."""
    if _scheduler_service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Scheduler service not initialized"
        )
    return _scheduler_service


# Request/Response Models

class ScheduleCreateRequest(BaseModel):
    """Request to create a new schedule."""
    
    job_id: str = Field(..., description="Unique job identifier")
    name: str = Field(..., description="Human-readable job name")
    enabled: bool = Field(default=True, description="Whether job is enabled")
    cron_expression: str = Field(..., description="Cron expression for schedule")
    sources: Optional[List[str]] = Field(
        None,
        description="Data sources to update (None = all sources)"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "job_id": "custom_update",
                "name": "Custom Update Job",
                "enabled": True,
                "cron_expression": "0 6 * * *",
                "sources": ["github", "cve"]
            }
        }


class ScheduleUpdateRequest(BaseModel):
    """Request to update a schedule."""
    
    name: Optional[str] = Field(None, description="Job name")
    enabled: Optional[bool] = Field(None, description="Whether job is enabled")
    cron_expression: Optional[str] = Field(None, description="Cron expression")
    sources: Optional[List[str]] = Field(None, description="Data sources")
    
    class Config:
        json_schema_extra = {
            "example": {
                "enabled": False,
                "cron_expression": "0 8 * * *"
            }
        }


class TriggerJobResponse(BaseModel):
    """Response for triggering a job."""
    
    job_id: str = Field(..., description="Job identifier")
    message: str = Field(..., description="Status message")
    
    class Config:
        json_schema_extra = {
            "example": {
                "job_id": "github_daily_update",
                "message": "Job triggered successfully"
            }
        }


# API Endpoints

@router.get(
    "",
    response_model=List[JobStatus],
    summary="List all schedules",
    description="Get list of all scheduled data collection jobs"
)
async def list_schedules() -> List[JobStatus]:
    """
    List all scheduled jobs.
    
    Returns comprehensive information about all scheduled jobs including:
    - Job ID and name
    - Enabled status
    - Next run time
    - Last run time and status
    
    Returns:
        List[JobStatus]: List of all scheduled jobs
    
    Example:
        ```
        GET /api/v1/schedules
        
        Response:
        [
            {
                "job_id": "github_daily_update",
                "name": "GitHub Daily Update",
                "enabled": true,
                "next_run_time": "2024-02-10T02:00:00Z",
                "last_run_time": "2024-02-09T02:00:00Z",
                "last_run_status": "success"
            }
        ]
        ```
    """
    try:
        logger.info("GET /api/v1/schedules - Listing all schedules")
        
        service = get_scheduler_service()
        schedules = service.list_schedules()
        
        logger.info(f"Found {len(schedules)} scheduled jobs")
        
        return schedules
        
    except Exception as e:
        logger.error(f"Failed to list schedules: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list schedules: {str(e)}"
        )


@router.get(
    "/{job_id}",
    response_model=JobStatus,
    summary="Get schedule status",
    description="Get status of a specific scheduled job"
)
async def get_schedule_status(job_id: str) -> JobStatus:
    """
    Get status of a scheduled job.
    
    Args:
        job_id: Job identifier
    
    Returns:
        JobStatus: Job status information
    
    Raises:
        HTTPException: If job not found
    
    Example:
        ```
        GET /api/v1/schedules/github_daily_update
        
        Response:
        {
            "job_id": "github_daily_update",
            "name": "GitHub Daily Update",
            "enabled": true,
            "next_run_time": "2024-02-10T02:00:00Z",
            "last_run_time": "2024-02-09T02:00:00Z",
            "last_run_status": "success"
        }
        ```
    """
    try:
        logger.info(f"GET /api/v1/schedules/{job_id} - Getting schedule status")
        
        service = get_scheduler_service()
        job_status = service.get_schedule_status(job_id)
        
        if job_status is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Schedule not found: {job_id}"
            )
        
        return job_status
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get schedule status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get schedule status: {str(e)}"
        )


@router.post(
    "",
    response_model=JobStatus,
    status_code=status.HTTP_201_CREATED,
    summary="Create schedule",
    description="Create a new scheduled data collection job"
)
async def create_schedule(request: ScheduleCreateRequest) -> JobStatus:
    """
    Create a new scheduled job.
    
    Args:
        request: Schedule configuration
    
    Returns:
        JobStatus: Created job status
    
    Example:
        ```
        POST /api/v1/schedules
        {
            "job_id": "custom_update",
            "name": "Custom Update Job",
            "enabled": true,
            "cron_expression": "0 6 * * *",
            "sources": ["github"]
        }
        
        Response:
        {
            "job_id": "custom_update",
            "name": "Custom Update Job",
            "enabled": true,
            "next_run_time": "2024-02-10T06:00:00Z",
            "last_run_time": null,
            "last_run_status": null
        }
        ```
    """
    try:
        logger.info(f"POST /api/v1/schedules - Creating schedule: {request.job_id}")
        
        service = get_scheduler_service()
        
        # Create schedule config
        schedule = ScheduleConfig(
            job_id=request.job_id,
            name=request.name,
            enabled=request.enabled,
            cron_expression=request.cron_expression,
            sources=request.sources
        )
        
        # Add schedule
        service.add_schedule(schedule)
        
        # Get status
        job_status = service.get_schedule_status(request.job_id)
        
        if job_status is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create schedule"
            )
        
        logger.info(f"Schedule created: {request.job_id}")
        
        return job_status
        
    except Exception as e:
        logger.error(f"Failed to create schedule: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create schedule: {str(e)}"
        )


@router.delete(
    "/{job_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete schedule",
    description="Delete a scheduled job"
)
async def delete_schedule(job_id: str) -> None:
    """
    Delete a scheduled job.
    
    Args:
        job_id: Job identifier to delete
    
    Example:
        ```
        DELETE /api/v1/schedules/custom_update
        
        Response: 204 No Content
        ```
    """
    try:
        logger.info(f"DELETE /api/v1/schedules/{job_id} - Deleting schedule")
        
        service = get_scheduler_service()
        service.remove_schedule(job_id)
        
        logger.info(f"Schedule deleted: {job_id}")
        
    except Exception as e:
        logger.error(f"Failed to delete schedule: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete schedule: {str(e)}"
        )


@router.post(
    "/{job_id}/pause",
    response_model=JobStatus,
    summary="Pause schedule",
    description="Pause a scheduled job"
)
async def pause_schedule(job_id: str) -> JobStatus:
    """
    Pause a scheduled job.
    
    Args:
        job_id: Job identifier to pause
    
    Returns:
        JobStatus: Updated job status
    
    Example:
        ```
        POST /api/v1/schedules/github_daily_update/pause
        
        Response:
        {
            "job_id": "github_daily_update",
            "name": "GitHub Daily Update",
            "enabled": false,
            "next_run_time": null,
            ...
        }
        ```
    """
    try:
        logger.info(f"POST /api/v1/schedules/{job_id}/pause - Pausing schedule")
        
        service = get_scheduler_service()
        service.pause_schedule(job_id)
        
        job_status = service.get_schedule_status(job_id)
        
        if job_status is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Schedule not found: {job_id}"
            )
        
        logger.info(f"Schedule paused: {job_id}")
        
        return job_status
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to pause schedule: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to pause schedule: {str(e)}"
        )


@router.post(
    "/{job_id}/resume",
    response_model=JobStatus,
    summary="Resume schedule",
    description="Resume a paused scheduled job"
)
async def resume_schedule(job_id: str) -> JobStatus:
    """
    Resume a paused scheduled job.
    
    Args:
        job_id: Job identifier to resume
    
    Returns:
        JobStatus: Updated job status
    
    Example:
        ```
        POST /api/v1/schedules/github_daily_update/resume
        
        Response:
        {
            "job_id": "github_daily_update",
            "name": "GitHub Daily Update",
            "enabled": true,
            "next_run_time": "2024-02-10T02:00:00Z",
            ...
        }
        ```
    """
    try:
        logger.info(f"POST /api/v1/schedules/{job_id}/resume - Resuming schedule")
        
        service = get_scheduler_service()
        service.resume_schedule(job_id)
        
        job_status = service.get_schedule_status(job_id)
        
        if job_status is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Schedule not found: {job_id}"
            )
        
        logger.info(f"Schedule resumed: {job_id}")
        
        return job_status
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to resume schedule: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to resume schedule: {str(e)}"
        )


@router.post(
    "/{job_id}/trigger",
    response_model=TriggerJobResponse,
    summary="Trigger job now",
    description="Trigger a scheduled job to run immediately"
)
async def trigger_job_now(job_id: str) -> TriggerJobResponse:
    """
    Trigger a job to run immediately (outside of schedule).
    
    Args:
        job_id: Job identifier to trigger
    
    Returns:
        TriggerJobResponse: Trigger confirmation
    
    Example:
        ```
        POST /api/v1/schedules/github_daily_update/trigger
        
        Response:
        {
            "job_id": "github_daily_update",
            "message": "Job triggered successfully"
        }
        ```
    """
    try:
        logger.info(f"POST /api/v1/schedules/{job_id}/trigger - Triggering job")
        
        service = get_scheduler_service()
        service.trigger_job_now(job_id)
        
        logger.info(f"Job triggered: {job_id}")
        
        return TriggerJobResponse(
            job_id=job_id,
            message="Job triggered successfully"
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Failed to trigger job: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to trigger job: {str(e)}"
        )
