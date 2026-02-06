"""Job queue system for managing training jobs with priority and concurrency control."""

import asyncio
import logging
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Set

logger = logging.getLogger(__name__)


class JobPriority(int, Enum):
    """Job priority levels."""
    
    LOW = 1
    NORMAL = 2
    HIGH = 3
    URGENT = 4


@dataclass
class QueuedJob:
    """Represents a job in the queue."""
    
    job_id: str
    priority: JobPriority = JobPriority.NORMAL
    queued_at: datetime = field(default_factory=datetime.utcnow)
    
    def __lt__(self, other):
        """Compare jobs for priority queue ordering."""
        # Higher priority first, then earlier queued_at
        if self.priority != other.priority:
            return self.priority > other.priority
        return self.queued_at < other.queued_at


class JobQueue:
    """
    Job queue system with priority handling and concurrency limits.
    
    Features:
    - Priority-based job ordering
    - Concurrent job limits
    - Job status tracking
    - Queue statistics
    """
    
    def __init__(self, max_concurrent_jobs: int = 1):
        """
        Initialize job queue.
        
        Args:
            max_concurrent_jobs: Maximum number of jobs that can run concurrently
        """
        self.max_concurrent_jobs = max_concurrent_jobs
        self._queue: deque[QueuedJob] = deque()
        self._active_jobs: Set[str] = set()
        self._job_priorities: Dict[str, JobPriority] = {}
        self._lock = asyncio.Lock()
        logger.info(f"JobQueue initialized with max_concurrent_jobs={max_concurrent_jobs}")
    
    async def enqueue(
        self,
        job_id: str,
        priority: JobPriority = JobPriority.NORMAL
    ) -> int:
        """
        Add a job to the queue.
        
        Args:
            job_id: Job identifier
            priority: Job priority level
            
        Returns:
            Position in queue (0-indexed)
        """
        async with self._lock:
            # Check if job is already in queue or active
            if self._is_job_in_queue(job_id):
                raise ValueError(f"Job {job_id} is already in queue")
            
            if job_id in self._active_jobs:
                raise ValueError(f"Job {job_id} is already running")
            
            # Create queued job
            queued_job = QueuedJob(
                job_id=job_id,
                priority=priority,
            )
            
            # Store priority
            self._job_priorities[job_id] = priority
            
            # Insert job based on priority
            position = self._insert_by_priority(queued_job)
            
            logger.info(
                f"Job {job_id} enqueued with priority {priority.name} at position {position}"
            )
            
            return position
    
    def _insert_by_priority(self, queued_job: QueuedJob) -> int:
        """
        Insert job into queue based on priority.
        
        Args:
            queued_job: Job to insert
            
        Returns:
            Position where job was inserted
        """
        # Find insertion position
        position = 0
        for i, existing_job in enumerate(self._queue):
            if queued_job < existing_job:
                self._queue.insert(i, queued_job)
                return i
            position = i + 1
        
        # Append at end if no higher priority job found
        self._queue.append(queued_job)
        return position
    
    def _is_job_in_queue(self, job_id: str) -> bool:
        """Check if job is in queue."""
        return any(job.job_id == job_id for job in self._queue)
    
    async def dequeue(self) -> Optional[str]:
        """
        Get the next job from the queue if concurrency limit allows.
        
        Returns:
            Job ID or None if queue is empty or concurrency limit reached
        """
        async with self._lock:
            # Check concurrency limit
            if len(self._active_jobs) >= self.max_concurrent_jobs:
                logger.debug(
                    f"Concurrency limit reached: {len(self._active_jobs)}/{self.max_concurrent_jobs}"
                )
                return None
            
            # Get next job from queue
            if not self._queue:
                return None
            
            queued_job = self._queue.popleft()
            job_id = queued_job.job_id
            
            # Mark as active
            self._active_jobs.add(job_id)
            
            logger.info(
                f"Job {job_id} dequeued (active: {len(self._active_jobs)}/{self.max_concurrent_jobs})"
            )
            
            return job_id
    
    async def remove(self, job_id: str) -> bool:
        """
        Remove a job from the queue.
        
        Args:
            job_id: Job identifier
            
        Returns:
            True if job was removed, False if not found
        """
        async with self._lock:
            # Try to find and remove from queue
            for i, queued_job in enumerate(self._queue):
                if queued_job.job_id == job_id:
                    del self._queue[i]
                    if job_id in self._job_priorities:
                        del self._job_priorities[job_id]
                    logger.info(f"Job {job_id} removed from queue")
                    return True
            
            return False
    
    async def mark_completed(self, job_id: str):
        """
        Mark a job as completed and remove from active jobs.
        
        Args:
            job_id: Job identifier
        """
        async with self._lock:
            if job_id in self._active_jobs:
                self._active_jobs.remove(job_id)
                logger.info(
                    f"Job {job_id} marked as completed (active: {len(self._active_jobs)}/{self.max_concurrent_jobs})"
                )
            
            if job_id in self._job_priorities:
                del self._job_priorities[job_id]
    
    async def update_priority(self, job_id: str, priority: JobPriority) -> bool:
        """
        Update the priority of a queued job.
        
        Args:
            job_id: Job identifier
            priority: New priority level
            
        Returns:
            True if priority was updated, False if job not in queue
        """
        async with self._lock:
            # Find job in queue
            for i, queued_job in enumerate(self._queue):
                if queued_job.job_id == job_id:
                    # Remove from current position
                    del self._queue[i]
                    
                    # Update priority
                    queued_job.priority = priority
                    self._job_priorities[job_id] = priority
                    
                    # Re-insert with new priority
                    self._insert_by_priority(queued_job)
                    
                    logger.info(f"Job {job_id} priority updated to {priority.name}")
                    return True
            
            return False
    
    async def get_position(self, job_id: str) -> Optional[int]:
        """
        Get the position of a job in the queue.
        
        Args:
            job_id: Job identifier
            
        Returns:
            Position (0-indexed) or None if not in queue
        """
        async with self._lock:
            for i, queued_job in enumerate(self._queue):
                if queued_job.job_id == job_id:
                    return i
            return None
    
    async def get_queue_size(self) -> int:
        """Get the number of jobs in the queue."""
        async with self._lock:
            return len(self._queue)
    
    async def get_active_count(self) -> int:
        """Get the number of active jobs."""
        async with self._lock:
            return len(self._active_jobs)
    
    async def get_active_jobs(self) -> List[str]:
        """Get list of active job IDs."""
        async with self._lock:
            return list(self._active_jobs)
    
    async def get_queued_jobs(self) -> List[Dict[str, any]]:
        """
        Get list of queued jobs with their details.
        
        Returns:
            List of job details
        """
        async with self._lock:
            return [
                {
                    "job_id": job.job_id,
                    "priority": job.priority.name,
                    "queued_at": job.queued_at.isoformat(),
                    "position": i,
                }
                for i, job in enumerate(self._queue)
            ]
    
    async def get_statistics(self) -> Dict[str, any]:
        """
        Get queue statistics.
        
        Returns:
            Dictionary with queue statistics
        """
        async with self._lock:
            return {
                "queue_size": len(self._queue),
                "active_jobs": len(self._active_jobs),
                "max_concurrent_jobs": self.max_concurrent_jobs,
                "available_slots": self.max_concurrent_jobs - len(self._active_jobs),
                "jobs_by_priority": self._count_by_priority(),
            }
    
    def _count_by_priority(self) -> Dict[str, int]:
        """Count jobs by priority level."""
        counts = {priority.name: 0 for priority in JobPriority}
        for job in self._queue:
            counts[job.priority.name] += 1
        return counts
    
    async def clear(self):
        """Clear all jobs from the queue (does not affect active jobs)."""
        async with self._lock:
            self._queue.clear()
            self._job_priorities.clear()
            logger.info("Job queue cleared")
    
    async def is_empty(self) -> bool:
        """Check if queue is empty."""
        async with self._lock:
            return len(self._queue) == 0
    
    async def can_accept_job(self) -> bool:
        """Check if queue can accept a new job (concurrency limit not reached)."""
        async with self._lock:
            return len(self._active_jobs) < self.max_concurrent_jobs
