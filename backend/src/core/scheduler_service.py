"""
Scheduler service for automated data collection and updates.

This module provides background scheduling functionality for continuous
dataset updates using APScheduler.
"""

import logging
from datetime import datetime
from typing import Dict, List, Optional

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.jobstores.memory import MemoryJobStore
from apscheduler.executors.pool import ThreadPoolExecutor
from pydantic import BaseModel, Field

from .dataset_service import DatasetService


logger = logging.getLogger(__name__)


class ScheduleConfig(BaseModel):
    """Configuration for a scheduled job."""
    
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
                "job_id": "github_daily_update",
                "name": "GitHub Daily Update",
                "enabled": True,
                "cron_expression": "0 2 * * *",  # 2 AM daily
                "sources": ["github"]
            }
        }


class JobStatus(BaseModel):
    """Status of a scheduled job."""
    
    job_id: str = Field(..., description="Job identifier")
    name: str = Field(..., description="Job name")
    enabled: bool = Field(..., description="Whether job is enabled")
    next_run_time: Optional[str] = Field(None, description="Next scheduled run time")
    last_run_time: Optional[str] = Field(None, description="Last run time")
    last_run_status: Optional[str] = Field(None, description="Last run status")
    
    class Config:
        json_schema_extra = {
            "example": {
                "job_id": "github_daily_update",
                "name": "GitHub Daily Update",
                "enabled": True,
                "next_run_time": "2024-02-10T02:00:00Z",
                "last_run_time": "2024-02-09T02:00:00Z",
                "last_run_status": "success"
            }
        }


class SchedulerService:
    """
    Service for managing scheduled data collection jobs.
    
    Uses APScheduler to run background jobs for continuous dataset updates.
    """
    
    def __init__(self, dataset_service: DatasetService):
        """
        Initialize scheduler service.
        
        Args:
            dataset_service: DatasetService instance for data collection
        """
        self.dataset_service = dataset_service
        
        # Configure scheduler
        jobstores = {
            'default': MemoryJobStore()
        }
        executors = {
            'default': ThreadPoolExecutor(max_workers=3)
        }
        job_defaults = {
            'coalesce': True,  # Combine missed runs
            'max_instances': 1,  # Only one instance per job
            'misfire_grace_time': 3600  # 1 hour grace period
        }
        
        self.scheduler = BackgroundScheduler(
            jobstores=jobstores,
            executors=executors,
            job_defaults=job_defaults,
            timezone='UTC'
        )
        
        # Track job execution history
        self.job_history: Dict[str, Dict] = {}
        
        # Default schedules
        self.default_schedules = [
            ScheduleConfig(
                job_id="github_daily_update",
                name="GitHub Daily Update",
                enabled=True,
                cron_expression="0 2 * * *",  # 2 AM daily
                sources=["github"]
            ),
            ScheduleConfig(
                job_id="cve_daily_update",
                name="CVE Daily Update",
                enabled=True,
                cron_expression="0 3 * * *",  # 3 AM daily
                sources=["cve"]
            ),
            ScheduleConfig(
                job_id="static_analysis_weekly",
                name="Static Analysis Weekly Scan",
                enabled=True,
                cron_expression="0 4 * * 0",  # 4 AM every Sunday
                sources=["static_analysis"]
            ),
            ScheduleConfig(
                job_id="full_collection_monthly",
                name="Full Dataset Collection Monthly",
                enabled=False,  # Disabled by default (resource intensive)
                cron_expression="0 5 1 * *",  # 5 AM on 1st of month
                sources=None  # All sources
            )
        ]
    
    def start(self) -> None:
        """
        Start the scheduler and setup default jobs.
        
        This should be called when the application starts.
        """
        if not self.scheduler.running:
            # Add default jobs
            for schedule in self.default_schedules:
                if schedule.enabled:
                    self._add_job(schedule)
            
            # Start scheduler
            self.scheduler.start()
            logger.info("Scheduler service started with default jobs")
        else:
            logger.warning("Scheduler is already running")
    
    def shutdown(self, wait: bool = True) -> None:
        """
        Shutdown the scheduler.
        
        Args:
            wait: Whether to wait for running jobs to complete
        """
        if self.scheduler.running:
            self.scheduler.shutdown(wait=wait)
            logger.info("Scheduler service shut down")
    
    def _add_job(self, schedule: ScheduleConfig) -> None:
        """
        Add a job to the scheduler.
        
        Args:
            schedule: Schedule configuration
        """
        try:
            # Parse cron expression
            trigger = CronTrigger.from_crontab(schedule.cron_expression, timezone='UTC')
            
            # Add job
            self.scheduler.add_job(
                func=self._execute_data_collection,
                trigger=trigger,
                id=schedule.job_id,
                name=schedule.name,
                args=[schedule.job_id, schedule.sources],
                replace_existing=True
            )
            
            logger.info(
                f"Added scheduled job: {schedule.name} "
                f"(cron: {schedule.cron_expression})"
            )
            
        except Exception as e:
            logger.error(f"Failed to add job {schedule.job_id}: {e}")
            raise
    
    def _execute_data_collection(
        self,
        job_id: str,
        sources: Optional[List[str]] = None
    ) -> None:
        """
        Execute data collection job.
        
        This is the function that gets called by the scheduler.
        
        Args:
            job_id: Job identifier
            sources: Data sources to collect from
        """
        start_time = datetime.utcnow()
        
        try:
            logger.info(f"Starting scheduled data collection: {job_id}")
            
            # Start data collection
            job = self.dataset_service.start_data_collection(sources=sources)
            
            # Record success
            self.job_history[job_id] = {
                'last_run_time': start_time.isoformat() + 'Z',
                'last_run_status': 'success',
                'collection_job_id': job.id,
                'sources': sources
            }
            
            logger.info(
                f"Scheduled data collection completed: {job_id} "
                f"(collection job: {job.id})"
            )
            
        except Exception as e:
            # Record failure
            self.job_history[job_id] = {
                'last_run_time': start_time.isoformat() + 'Z',
                'last_run_status': 'failed',
                'error': str(e),
                'sources': sources
            }
            
            logger.error(f"Scheduled data collection failed: {job_id} - {e}")
    
    def add_schedule(self, schedule: ScheduleConfig) -> None:
        """
        Add a new schedule or update existing one.
        
        Args:
            schedule: Schedule configuration
        """
        if schedule.enabled:
            self._add_job(schedule)
        else:
            # Remove job if it exists
            self.remove_schedule(schedule.job_id)
    
    def remove_schedule(self, job_id: str) -> None:
        """
        Remove a schedule.
        
        Args:
            job_id: Job identifier to remove
        """
        try:
            self.scheduler.remove_job(job_id)
            logger.info(f"Removed scheduled job: {job_id}")
        except Exception as e:
            logger.warning(f"Failed to remove job {job_id}: {e}")
    
    def pause_schedule(self, job_id: str) -> None:
        """
        Pause a schedule.
        
        Args:
            job_id: Job identifier to pause
        """
        try:
            self.scheduler.pause_job(job_id)
            logger.info(f"Paused scheduled job: {job_id}")
        except Exception as e:
            logger.error(f"Failed to pause job {job_id}: {e}")
            raise
    
    def resume_schedule(self, job_id: str) -> None:
        """
        Resume a paused schedule.
        
        Args:
            job_id: Job identifier to resume
        """
        try:
            self.scheduler.resume_job(job_id)
            logger.info(f"Resumed scheduled job: {job_id}")
        except Exception as e:
            logger.error(f"Failed to resume job {job_id}: {e}")
            raise
    
    def get_schedule_status(self, job_id: str) -> Optional[JobStatus]:
        """
        Get status of a scheduled job.
        
        Args:
            job_id: Job identifier
            
        Returns:
            JobStatus if job exists, None otherwise
        """
        try:
            job = self.scheduler.get_job(job_id)
            
            if job is None:
                return None
            
            # Get history
            history = self.job_history.get(job_id, {})
            
            return JobStatus(
                job_id=job_id,
                name=job.name,
                enabled=True,  # If job exists, it's enabled
                next_run_time=job.next_run_time.isoformat() + 'Z' if job.next_run_time else None,
                last_run_time=history.get('last_run_time'),
                last_run_status=history.get('last_run_status')
            )
            
        except Exception as e:
            logger.error(f"Failed to get job status {job_id}: {e}")
            return None
    
    def list_schedules(self) -> List[JobStatus]:
        """
        List all scheduled jobs.
        
        Returns:
            List of JobStatus objects
        """
        statuses = []
        
        for job in self.scheduler.get_jobs():
            history = self.job_history.get(job.id, {})
            
            statuses.append(JobStatus(
                job_id=job.id,
                name=job.name,
                enabled=True,
                next_run_time=job.next_run_time.isoformat() + 'Z' if job.next_run_time else None,
                last_run_time=history.get('last_run_time'),
                last_run_status=history.get('last_run_status')
            ))
        
        return statuses
    
    def trigger_job_now(self, job_id: str) -> None:
        """
        Trigger a job to run immediately (outside of schedule).
        
        Args:
            job_id: Job identifier to trigger
        """
        try:
            job = self.scheduler.get_job(job_id)
            
            if job is None:
                raise ValueError(f"Job not found: {job_id}")
            
            # Modify job to run now
            job.modify(next_run_time=datetime.utcnow())
            
            logger.info(f"Triggered job to run now: {job_id}")
            
        except Exception as e:
            logger.error(f"Failed to trigger job {job_id}: {e}")
            raise
