"""Background training worker for processing training jobs."""

import asyncio
import logging
import traceback
from datetime import datetime
from typing import Optional

from src.core.training_service import (
    TrainingService,
    JobStatus,
    TrainingMetrics,
)

logger = logging.getLogger(__name__)


class TrainingWorker:
    """Background worker for processing training jobs."""
    
    def __init__(self, training_service: TrainingService):
        """
        Initialize training worker.
        
        Args:
            training_service: Training service instance
        """
        self.training_service = training_service
        self._running = False
        self._worker_task: Optional[asyncio.Task] = None
        logger.info("TrainingWorker initialized")
    
    async def start(self):
        """Start the background worker."""
        if self._running:
            logger.warning("TrainingWorker is already running")
            return
        
        self._running = True
        self._worker_task = asyncio.create_task(self._worker_loop())
        logger.info("TrainingWorker started")
    
    async def stop(self):
        """Stop the background worker."""
        if not self._running:
            logger.warning("TrainingWorker is not running")
            return
        
        self._running = False
        
        if self._worker_task:
            self._worker_task.cancel()
            try:
                await self._worker_task
            except asyncio.CancelledError:
                pass
        
        logger.info("TrainingWorker stopped")
    
    async def _worker_loop(self):
        """Main worker loop that processes jobs from the queue."""
        logger.info("TrainingWorker loop started")
        
        while self._running:
            try:
                # Check if we can process a job (concurrency limit)
                can_accept = await self.training_service.job_queue.can_accept_job()
                if not can_accept:
                    # Concurrency limit reached, wait
                    await asyncio.sleep(1)
                    continue
                
                # Check if there are jobs in the queue
                is_empty = await self.training_service.job_queue.is_empty()
                if is_empty:
                    # No jobs, wait a bit before checking again
                    await asyncio.sleep(1)
                    continue
                
                # Process the next job
                await self._process_next_job()
                
            except asyncio.CancelledError:
                logger.info("TrainingWorker loop cancelled")
                break
            except Exception as e:
                logger.error(f"Error in worker loop: {e}", exc_info=True)
                # Continue processing despite errors
                await asyncio.sleep(5)
        
        logger.info("TrainingWorker loop stopped")
    
    async def _process_next_job(self):
        """Process the next job in the queue."""
        # Get next job from queue
        job_id = await self.training_service.job_queue.dequeue()
        
        if not job_id:
            # No job available (shouldn't happen due to checks in worker loop)
            return
        
        job = self.training_service.jobs.get(job_id)
        
        if not job:
            logger.error(f"Job {job_id} not found in jobs dict")
            await self.training_service.job_queue.mark_completed(job_id)
            return
        
        # Update job status
        job.status = JobStatus.RUNNING
        job.started_at = datetime.utcnow()
        
        # Save to database
        await self.training_service._save_job_to_db(job)
        
        logger.info(f"Processing training job {job_id}")
        
        try:
            # Execute the training
            await self._execute_training(job_id)
            
            # Mark as completed
            job.status = JobStatus.COMPLETED
            job.completed_at = datetime.utcnow()
            job.progress = 100
            
            # Save to database
            await self.training_service._save_job_to_db(job)
            
            logger.info(f"Training job {job_id} completed successfully")
            
            # Send completion notification
            await self.training_service._broadcast_update(job_id, {
                "type": "training_complete",
                "data": {
                    "job_id": job_id,
                    "final_metrics": job.metrics_history[-1].__dict__ if job.metrics_history else None,
                    "model_path": job.final_model_path,
                    "duration": (job.completed_at - job.started_at).total_seconds() if job.started_at and job.completed_at else 0,
                }
            })
            
        except asyncio.CancelledError:
            job.status = JobStatus.CANCELLED
            job.completed_at = datetime.utcnow()
            
            # Save to database
            await self.training_service._save_job_to_db(job)
            
            logger.info(f"Training job {job_id} was cancelled")
            
            await self.training_service._broadcast_update(job_id, {
                "type": "training_cancelled",
                "data": {"job_id": job_id}
            })
            
        except Exception as e:
            job.status = JobStatus.FAILED
            job.completed_at = datetime.utcnow()
            job.error_message = str(e)
            
            # Capture full traceback
            error_traceback = traceback.format_exc()
            job.logs.append(f"{datetime.utcnow().isoformat()} - ERROR - {error_traceback}")
            
            # Save to database
            await self.training_service._save_job_to_db(job)
            
            logger.error(f"Training job {job_id} failed: {e}", exc_info=True)
            
            await self.training_service._broadcast_update(job_id, {
                "type": "error",
                "data": {
                    "job_id": job_id,
                    "message": str(e),
                    "error_type": type(e).__name__,
                }
            })
        
        finally:
            # Mark job as completed in queue
            await self.training_service.job_queue.mark_completed(job_id)
    
    async def _execute_training(self, job_id: str):
        """
        Execute the actual training process.
        
        Args:
            job_id: Job ID to execute
        """
        job = self.training_service.jobs.get(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")
        
        total_epochs = job.total_epochs
        
        # Add initial log
        job.logs.append(f"{datetime.utcnow().isoformat()} - INFO - Starting training job {job_id}")
        job.logs.append(f"{datetime.utcnow().isoformat()} - INFO - Total epochs: {total_epochs}")
        job.logs.append(f"{datetime.utcnow().isoformat()} - INFO - Dataset config: {job.config.dataset_config}")
        job.logs.append(f"{datetime.utcnow().isoformat()} - INFO - Model config: {job.config.model_config}")
        job.logs.append(f"{datetime.utcnow().isoformat()} - INFO - Training config: {job.config.training_config}")
        
        # Simulate training epochs
        for epoch in range(1, total_epochs + 1):
            # Check for cancellation
            if self.training_service._cancel_flags.get(job_id, False):
                job.logs.append(f"{datetime.utcnow().isoformat()} - INFO - Training cancelled by user")
                raise asyncio.CancelledError()
            
            # Update current epoch
            job.current_epoch = epoch
            job.progress = int((epoch / total_epochs) * 100)
            
            # Simulate training metrics (in real implementation, this would come from actual training)
            # For now, we'll simulate decreasing loss and increasing accuracy
            train_loss = 0.5 * (1 - epoch / total_epochs) + 0.1
            train_accuracy = 0.5 + 0.4 * (epoch / total_epochs)
            val_loss = train_loss * 1.1
            val_accuracy = train_accuracy * 0.95
            learning_rate = 0.0001 * (0.95 ** (epoch // 10))
            
            # Calculate time estimates
            time_elapsed = (datetime.utcnow() - job.started_at).total_seconds() if job.started_at else 0
            time_per_epoch = time_elapsed / epoch if epoch > 0 else 0
            time_remaining = int(time_per_epoch * (total_epochs - epoch))
            
            # Create metrics
            metrics = TrainingMetrics(
                epoch=epoch,
                train_loss=train_loss,
                train_accuracy=train_accuracy,
                val_loss=val_loss,
                val_accuracy=val_accuracy,
                learning_rate=learning_rate,
                time_elapsed=int(time_elapsed),
                time_remaining=time_remaining,
            )
            
            # Store metrics
            job.metrics_history.append(metrics)
            
            # Add log entry
            log_entry = (
                f"{datetime.utcnow().isoformat()} - INFO - "
                f"Epoch {epoch}/{total_epochs} - "
                f"Train Loss: {train_loss:.4f}, Train Acc: {train_accuracy:.4f}, "
                f"Val Loss: {val_loss:.4f}, Val Acc: {val_accuracy:.4f}"
            )
            job.logs.append(log_entry)
            
            # Broadcast progress update
            await self.training_service._broadcast_update(job_id, {
                "type": "progress",
                "data": {
                    "epoch": epoch,
                    "total_epochs": total_epochs,
                    "progress": job.progress,
                    "train_loss": train_loss,
                    "train_accuracy": train_accuracy,
                    "val_loss": val_loss,
                    "val_accuracy": val_accuracy,
                    "learning_rate": learning_rate,
                    "time_elapsed": int(time_elapsed),
                    "time_remaining": time_remaining,
                }
            })
            
            # Broadcast epoch complete
            if epoch % 5 == 0:  # Save checkpoint every 5 epochs
                checkpoint_path = f"checkpoints/train_job_{job_id}_epoch_{epoch}.pt"
                job.checkpoint_path = checkpoint_path
                
                # Save to database
                await self.training_service._save_job_to_db(job)
                
                await self.training_service._broadcast_update(job_id, {
                    "type": "epoch_complete",
                    "data": {
                        "epoch": epoch,
                        "metrics": metrics.__dict__,
                        "checkpoint_saved": True,
                        "checkpoint_path": checkpoint_path,
                    }
                })
                
                job.logs.append(f"{datetime.utcnow().isoformat()} - INFO - Checkpoint saved: {checkpoint_path}")
            
            # Save progress every 10 epochs
            if epoch % 10 == 0:
                await self.training_service._save_job_to_db(job)
            
            # Simulate epoch duration
            await asyncio.sleep(0.5)  # In real implementation, this would be actual training time
        
        # Save final model
        job.final_model_path = f"checkpoints/train_job_{job_id}_final.pt"
        job.logs.append(f"{datetime.utcnow().isoformat()} - INFO - Training completed. Final model saved: {job.final_model_path}")


# Global worker instance
_training_worker: Optional[TrainingWorker] = None


def get_training_worker(training_service: TrainingService) -> TrainingWorker:
    """
    Get the global training worker instance.
    
    Args:
        training_service: Training service instance
        
    Returns:
        Training worker instance
    """
    global _training_worker
    if _training_worker is None:
        _training_worker = TrainingWorker(training_service)
    return _training_worker
