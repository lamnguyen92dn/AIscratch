"""Training job management service."""

import asyncio
import logging
import uuid
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any, AsyncIterator
from dataclasses import dataclass, field

from sqlalchemy import select, update
from src.storage.database import TrainingJob as DBTrainingJob, db_manager
from src.core.job_queue import JobQueue, JobPriority

logger = logging.getLogger(__name__)


class JobStatus(str, Enum):
    """Training job status."""
    
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class TrainingMetrics:
    """Training metrics for a single epoch."""
    
    epoch: int
    train_loss: float
    train_accuracy: float
    val_loss: float
    val_accuracy: float
    learning_rate: float
    time_elapsed: int  # seconds
    time_remaining: Optional[int] = None  # seconds
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class TrainingJobConfig:
    """Configuration for a training job."""
    
    name: str
    dataset_config: Dict[str, Any]
    model_config: Dict[str, Any]
    training_config: Dict[str, Any]


@dataclass
class TrainingJob:
    """Training job information."""
    
    job_id: str
    name: str
    config: TrainingJobConfig
    status: JobStatus
    progress: int = 0  # 0-100
    current_epoch: int = 0
    total_epochs: int = 0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    estimated_completion: Optional[datetime] = None
    error_message: Optional[str] = None
    metrics_history: List[TrainingMetrics] = field(default_factory=list)
    logs: List[str] = field(default_factory=list)
    checkpoint_path: Optional[str] = None
    final_model_path: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert job to dictionary."""
        return {
            "job_id": self.job_id,
            "name": self.name,
            "status": self.status.value,
            "progress": self.progress,
            "current_epoch": self.current_epoch,
            "total_epochs": self.total_epochs,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "estimated_completion": self.estimated_completion.isoformat() if self.estimated_completion else None,
            "error_message": self.error_message,
            "metrics": self.metrics_history[-1].__dict__ if self.metrics_history else None,
            "checkpoint_path": self.checkpoint_path,
            "final_model_path": self.final_model_path,
        }


class TrainingService:
    """Service for managing training jobs."""
    
    def __init__(self, max_concurrent_jobs: int = 1):
        """
        Initialize training service.
        
        Args:
            max_concurrent_jobs: Maximum number of concurrent training jobs
        """
        self.jobs: Dict[str, TrainingJob] = {}
        self.job_queue = JobQueue(max_concurrent_jobs=max_concurrent_jobs)
        self.max_concurrent_jobs: int = max_concurrent_jobs
        self._cancel_flags: Dict[str, bool] = {}
        self._progress_subscribers: Dict[str, List[asyncio.Queue]] = {}
        self._initialized = False
        logger.info(f"TrainingService initialized with max_concurrent_jobs={max_concurrent_jobs}")
    
    async def initialize(self):
        """Initialize service and load jobs from database."""
        if not self._initialized:
            await self._load_jobs_from_db()
            self._initialized = True
            logger.info("TrainingService fully initialized with database jobs")
    
    async def start_training_job(
        self,
        config: Dict[str, Any],
        priority: JobPriority = JobPriority.NORMAL
    ) -> str:
        """
        Start a new training job.
        
        Args:
            config: Training job configuration
            priority: Job priority level
            
        Returns:
            Job ID
        """
        # Generate job ID
        job_id = f"train_job_{uuid.uuid4().hex[:12]}"
        
        # Parse configuration
        training_config_obj = TrainingJobConfig(
            name=config.get("name", f"Training Job {datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"),
            dataset_config=config.get("dataset_config", {}),
            model_config=config.get("model_config", {}),
            training_config=config.get("training_config", {}),
        )
        
        # Create job
        job = TrainingJob(
            job_id=job_id,
            name=training_config_obj.name,
            config=training_config_obj,
            status=JobStatus.QUEUED,
            total_epochs=training_config_obj.training_config.get("epochs", 50),
        )
        
        # Store job in memory
        self.jobs[job_id] = job
        self._cancel_flags[job_id] = False
        
        # Persist to database
        await self._save_job_to_db(job)
        
        # Add to queue with priority
        position = await self.job_queue.enqueue(job_id, priority)
        
        logger.info(f"Training job {job_id} created and queued at position {position} with priority {priority.name}")
        
        return job_id
    
    async def _save_job_to_db(self, job: TrainingJob):
        """
        Save training job to database.
        
        Args:
            job: Training job to save
        """
        try:
            async with db_manager.get_session() as session:
                # Check if job exists
                query = select(DBTrainingJob).where(DBTrainingJob.id == job.job_id)
                result = await session.execute(query)
                db_job = result.scalar_one_or_none()
                
                # Serialize metrics history
                metrics_history_json = [
                    {
                        "epoch": m.epoch,
                        "train_loss": m.train_loss,
                        "train_accuracy": m.train_accuracy,
                        "val_loss": m.val_loss,
                        "val_accuracy": m.val_accuracy,
                        "learning_rate": m.learning_rate,
                        "time_elapsed": m.time_elapsed,
                        "time_remaining": m.time_remaining,
                        "timestamp": m.timestamp.isoformat(),
                    }
                    for m in job.metrics_history
                ]
                
                if db_job:
                    # Update existing job
                    await session.execute(
                        update(DBTrainingJob)
                        .where(DBTrainingJob.id == job.job_id)
                        .values(
                            name=job.name,
                            status=job.status.value,
                            progress=job.progress,
                            current_epoch=job.current_epoch,
                            total_epochs=job.total_epochs,
                            started_at=job.started_at,
                            completed_at=job.completed_at,
                            estimated_completion=job.estimated_completion,
                            error_message=job.error_message,
                            checkpoint_path=job.checkpoint_path,
                            final_model_path=job.final_model_path,
                            metrics_history=metrics_history_json,
                            logs=job.logs,
                            updated_at=datetime.utcnow(),
                        )
                    )
                else:
                    # Create new job
                    db_job = DBTrainingJob(
                        id=job.job_id,
                        name=job.name,
                        dataset_config=job.config.dataset_config,
                        model_config=job.config.model_config,
                        training_config=job.config.training_config,
                        status=job.status.value,
                        progress=job.progress,
                        current_epoch=job.current_epoch,
                        total_epochs=job.total_epochs,
                        started_at=job.started_at,
                        completed_at=job.completed_at,
                        estimated_completion=job.estimated_completion,
                        error_message=job.error_message,
                        checkpoint_path=job.checkpoint_path,
                        final_model_path=job.final_model_path,
                        metrics_history=metrics_history_json,
                        logs=job.logs,
                    )
                    session.add(db_job)
                
                await session.commit()
                logger.debug(f"Training job {job.job_id} saved to database")
        
        except Exception as e:
            logger.error(f"Error saving training job to database: {e}", exc_info=True)
    
    async def _load_jobs_from_db(self):
        """Load training jobs from database on startup."""
        try:
            async with db_manager.get_session() as session:
                query = select(DBTrainingJob).where(
                    DBTrainingJob.status.in_(["queued", "running"])
                )
                result = await session.execute(query)
                db_jobs = result.scalars().all()
                
                for db_job in db_jobs:
                    # Reconstruct job object
                    training_config_obj = TrainingJobConfig(
                        name=db_job.name,
                        dataset_config=db_job.dataset_config,
                        model_config=db_job.model_config,
                        training_config=db_job.training_config,
                    )
                    
                    # Parse metrics history
                    metrics_history = []
                    if db_job.metrics_history:
                        for m in db_job.metrics_history:
                            metrics_history.append(
                                TrainingMetrics(
                                    epoch=m["epoch"],
                                    train_loss=m["train_loss"],
                                    train_accuracy=m["train_accuracy"],
                                    val_loss=m["val_loss"],
                                    val_accuracy=m["val_accuracy"],
                                    learning_rate=m["learning_rate"],
                                    time_elapsed=m["time_elapsed"],
                                    time_remaining=m.get("time_remaining"),
                                    timestamp=datetime.fromisoformat(m["timestamp"]),
                                )
                            )
                    
                    job = TrainingJob(
                        job_id=db_job.id,
                        name=db_job.name,
                        config=training_config_obj,
                        status=JobStatus(db_job.status),
                        progress=db_job.progress,
                        current_epoch=db_job.current_epoch,
                        total_epochs=db_job.total_epochs,
                        started_at=db_job.started_at,
                        completed_at=db_job.completed_at,
                        estimated_completion=db_job.estimated_completion,
                        error_message=db_job.error_message,
                        metrics_history=metrics_history,
                        logs=db_job.logs or [],
                        checkpoint_path=db_job.checkpoint_path,
                        final_model_path=db_job.final_model_path,
                    )
                    
                    self.jobs[db_job.id] = job
                    self._cancel_flags[db_job.id] = False
                    
                    # Re-queue if queued
                    if job.status == JobStatus.QUEUED:
                        await self.job_queue.enqueue(db_job.id, JobPriority.NORMAL)
                    # Mark running jobs as failed (they were interrupted)
                    elif job.status == JobStatus.RUNNING:
                        job.status = JobStatus.FAILED
                        job.error_message = "Training interrupted by system restart"
                        job.completed_at = datetime.utcnow()
                        await self._save_job_to_db(job)
                
                logger.info(f"Loaded {len(db_jobs)} training jobs from database")
        
        except Exception as e:
            logger.error(f"Error loading training jobs from database: {e}", exc_info=True)
    
    async def cancel_job(self, job_id: str):
        """
        Cancel a training job.
        
        Args:
            job_id: Job ID to cancel
        """
        job = self.jobs.get(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")
        
        if job.status == JobStatus.COMPLETED:
            raise ValueError(f"Job {job_id} is already completed")
        
        if job.status == JobStatus.FAILED:
            raise ValueError(f"Job {job_id} has already failed")
        
        if job.status == JobStatus.CANCELLED:
            raise ValueError(f"Job {job_id} is already cancelled")
        
        # Set cancel flag
        self._cancel_flags[job_id] = True
        
        # If job is queued, remove from queue and mark as cancelled
        if job.status == JobStatus.QUEUED:
            removed = await self.job_queue.remove(job_id)
            if removed:
                job.status = JobStatus.CANCELLED
                job.completed_at = datetime.utcnow()
                await self._save_job_to_db(job)
                logger.info(f"Queued job {job_id} cancelled")
        else:
            logger.info(f"Cancellation requested for running job {job_id}")
    
    async def get_job(self, job_id: str) -> Dict[str, Any]:
        """
        Get job details.
        
        Args:
            job_id: Job ID
            
        Returns:
            Job details
        """
        job = self.jobs.get(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")
        
        return job.to_dict()
    
    async def list_jobs(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        List all jobs with optional status filter.
        
        Args:
            status: Optional status filter
            
        Returns:
            List of jobs
        """
        jobs = []
        for job in self.jobs.values():
            if status is None or job.status.value == status:
                jobs.append(job.to_dict())
        
        # Sort by started_at (most recent first)
        jobs.sort(key=lambda x: x.get("started_at") or "", reverse=True)
        
        return jobs
    
    async def get_logs(self, job_id: str, lines: int = 100) -> List[str]:
        """
        Get training logs for a job.
        
        Args:
            job_id: Job ID
            lines: Number of lines to return
            
        Returns:
            List of log lines
        """
        job = self.jobs.get(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")
        
        # Return last N lines
        return job.logs[-lines:] if len(job.logs) > lines else job.logs
    
    async def get_metrics_history(self, job_id: str) -> List[Dict[str, Any]]:
        """
        Get metrics history for a job.
        
        Args:
            job_id: Job ID
            
        Returns:
            List of metrics
        """
        job = self.jobs.get(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")
        
        return [
            {
                "epoch": m.epoch,
                "train_loss": m.train_loss,
                "train_accuracy": m.train_accuracy,
                "val_loss": m.val_loss,
                "val_accuracy": m.val_accuracy,
                "learning_rate": m.learning_rate,
                "timestamp": m.timestamp.isoformat(),
            }
            for m in job.metrics_history
        ]
    
    async def get_queue_statistics(self) -> Dict[str, Any]:
        """
        Get queue statistics.
        
        Returns:
            Queue statistics
        """
        stats = await self.job_queue.get_statistics()
        queued_jobs = await self.job_queue.get_queued_jobs()
        active_jobs = await self.job_queue.get_active_jobs()
        
        return {
            **stats,
            "queued_jobs": queued_jobs,
            "active_job_ids": active_jobs,
        }
    
    async def update_job_priority(self, job_id: str, priority: JobPriority) -> bool:
        """
        Update the priority of a queued job.
        
        Args:
            job_id: Job ID
            priority: New priority level
            
        Returns:
            True if priority was updated, False if job not in queue
        """
        job = self.jobs.get(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")
        
        if job.status != JobStatus.QUEUED:
            raise ValueError(f"Job {job_id} is not queued (status: {job.status.value})")
        
        return await self.job_queue.update_priority(job_id, priority)
    
    async def stream_progress(self, job_id: str) -> AsyncIterator[Dict[str, Any]]:
        """
        Stream progress updates for a job.
        
        Args:
            job_id: Job ID
            
        Yields:
            Progress updates
        """
        job = self.jobs.get(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")
        
        # Create queue for this subscriber
        queue: asyncio.Queue = asyncio.Queue()
        
        # Register subscriber
        if job_id not in self._progress_subscribers:
            self._progress_subscribers[job_id] = []
        self._progress_subscribers[job_id].append(queue)
        
        try:
            # Send initial status
            yield {
                "type": "status",
                "data": job.to_dict()
            }
            
            # Stream updates
            while True:
                update = await queue.get()
                yield update
                
                # Stop streaming if job is complete
                if update.get("type") in ["training_complete", "training_cancelled", "error"]:
                    break
        
        finally:
            # Unregister subscriber
            if job_id in self._progress_subscribers:
                if queue in self._progress_subscribers[job_id]:
                    self._progress_subscribers[job_id].remove(queue)
    
    async def _broadcast_update(self, job_id: str, update: Dict[str, Any]):
        """
        Broadcast update to all subscribers.
        
        Args:
            job_id: Job ID
            update: Update to broadcast
        """
        if job_id not in self._progress_subscribers:
            return
        
        # Send to all subscribers
        for queue in self._progress_subscribers[job_id]:
            try:
                await queue.put(update)
            except Exception as e:
                logger.error(f"Error broadcasting update: {e}")


# Global training service instance
_training_service: Optional[TrainingService] = None


def get_training_service() -> TrainingService:
    """Get the global training service instance."""
    global _training_service
    if _training_service is None:
        _training_service = TrainingService()
        # Initialize in background
        asyncio.create_task(_training_service.initialize())
    return _training_service
