"""Integration tests for training worker and job queue system."""

import asyncio
import pytest
from datetime import datetime

from src.core.training_service import TrainingService, JobStatus
from src.core.training_worker import TrainingWorker
from src.core.job_queue import JobPriority


class TestTrainingWorkerIntegration:
    """Integration tests for training worker."""
    
    @pytest.fixture
    async def training_service(self):
        """Create training service instance."""
        service = TrainingService(max_concurrent_jobs=2)
        await service.initialize()
        return service
    
    @pytest.fixture
    async def training_worker(self, training_service):
        """Create and start training worker."""
        worker = TrainingWorker(training_service)
        await worker.start()
        yield worker
        await worker.stop()
    
    @pytest.mark.asyncio
    async def test_end_to_end_training_flow(self, training_service, training_worker):
        """Test complete training flow from job creation to completion."""
        # Create a training job
        config = {
            "name": "Test Training Job",
            "dataset_config": {"source": "test"},
            "model_config": {"architecture": "test"},
            "training_config": {"epochs": 5, "batch_size": 32},
        }
        
        job_id = await training_service.start_training_job(config)
        
        # Verify job was created
        assert job_id in training_service.jobs
        job = training_service.jobs[job_id]
        assert job.status == JobStatus.QUEUED
        assert job.total_epochs == 5
        
        # Wait for job to start
        await asyncio.sleep(1)
        
        # Job should be running
        job = training_service.jobs[job_id]
        assert job.status == JobStatus.RUNNING
        assert job.started_at is not None
        
        # Wait for job to complete (5 epochs * 0.5s = 2.5s + overhead)
        await asyncio.sleep(4)
        
        # Job should be completed
        job = training_service.jobs[job_id]
        assert job.status == JobStatus.COMPLETED
        assert job.completed_at is not None
        assert job.progress == 100
        assert job.current_epoch == 5
        assert len(job.metrics_history) == 5
        assert job.final_model_path is not None
        
        # Verify metrics
        for i, metrics in enumerate(job.metrics_history, 1):
            assert metrics.epoch == i
            assert 0 <= metrics.train_loss <= 1
            assert 0 <= metrics.train_accuracy <= 1
            assert 0 <= metrics.val_loss <= 1
            assert 0 <= metrics.val_accuracy <= 1
    
    @pytest.mark.asyncio
    async def test_concurrent_training_jobs(self, training_service, training_worker):
        """Test multiple training jobs running concurrently."""
        # Create two training jobs
        config1 = {
            "name": "Job 1",
            "training_config": {"epochs": 3},
        }
        config2 = {
            "name": "Job 2",
            "training_config": {"epochs": 3},
        }
        
        job_id1 = await training_service.start_training_job(config1)
        job_id2 = await training_service.start_training_job(config2)
        
        # Both jobs should be queued initially
        assert training_service.jobs[job_id1].status == JobStatus.QUEUED
        assert training_service.jobs[job_id2].status == JobStatus.QUEUED
        
        # Wait for jobs to start (with max_concurrent_jobs=2, both should start)
        await asyncio.sleep(2)
        
        # Check that at least one job is running or completed
        # (Due to timing, jobs may complete quickly)
        job1_status = training_service.jobs[job_id1].status
        job2_status = training_service.jobs[job_id2].status
        
        # At least one should have started
        assert job1_status in [JobStatus.RUNNING, JobStatus.COMPLETED] or \
               job2_status in [JobStatus.RUNNING, JobStatus.COMPLETED]
        
        # Wait for jobs to complete
        await asyncio.sleep(3)
        
        # Both jobs should be completed
        assert training_service.jobs[job_id1].status == JobStatus.COMPLETED
        assert training_service.jobs[job_id2].status == JobStatus.COMPLETED
    
    @pytest.mark.asyncio
    async def test_job_cancellation_queued(self, training_service, training_worker):
        """Test cancelling a queued job."""
        # Create a job
        config = {
            "name": "Test Job",
            "training_config": {"epochs": 10},
        }
        
        job_id = await training_service.start_training_job(config)
        
        # Verify job is queued
        assert training_service.jobs[job_id].status == JobStatus.QUEUED
        
        # Cancel the job immediately
        await training_service.cancel_job(job_id)
        
        # Job should be cancelled
        job = training_service.jobs[job_id]
        assert job.status == JobStatus.CANCELLED
        assert job.completed_at is not None
        
        # Job should not be in queue
        queue_size = await training_service.job_queue.get_queue_size()
        assert queue_size == 0
    
    @pytest.mark.asyncio
    async def test_job_cancellation_running(self, training_service, training_worker):
        """Test cancelling a running job."""
        # Create a job with many epochs
        config = {
            "name": "Long Job",
            "training_config": {"epochs": 20},
        }
        
        job_id = await training_service.start_training_job(config)
        
        # Wait for job to start
        await asyncio.sleep(1)
        
        # Verify job is running
        assert training_service.jobs[job_id].status == JobStatus.RUNNING
        
        # Cancel the job
        await training_service.cancel_job(job_id)
        
        # Wait for cancellation to take effect
        await asyncio.sleep(1)
        
        # Job should be cancelled
        job = training_service.jobs[job_id]
        assert job.status == JobStatus.CANCELLED
        assert job.completed_at is not None
        assert job.current_epoch < 20  # Should not complete all epochs
    
    @pytest.mark.asyncio
    async def test_priority_queue_ordering(self, training_service, training_worker):
        """Test that jobs are processed in priority order."""
        # Stop worker temporarily to queue multiple jobs
        await training_worker.stop()
        
        # Create jobs with different priorities
        config_low = {
            "name": "Low Priority Job",
            "training_config": {"epochs": 2},
        }
        config_normal = {
            "name": "Normal Priority Job",
            "training_config": {"epochs": 2},
        }
        config_high = {
            "name": "High Priority Job",
            "training_config": {"epochs": 2},
        }
        
        job_id_low = await training_service.start_training_job(config_low, JobPriority.LOW)
        job_id_normal = await training_service.start_training_job(config_normal, JobPriority.NORMAL)
        job_id_high = await training_service.start_training_job(config_high, JobPriority.HIGH)
        
        # Verify queue order (high priority should be first)
        queued_jobs = await training_service.job_queue.get_queued_jobs()
        assert len(queued_jobs) == 3
        assert queued_jobs[0]["job_id"] == job_id_high
        assert queued_jobs[1]["job_id"] == job_id_normal
        assert queued_jobs[2]["job_id"] == job_id_low
        
        # Restart worker
        await training_worker.start()
        
        # Wait for all jobs to complete
        await asyncio.sleep(5)
        
        # All jobs should be completed
        assert training_service.jobs[job_id_low].status == JobStatus.COMPLETED
        assert training_service.jobs[job_id_normal].status == JobStatus.COMPLETED
        assert training_service.jobs[job_id_high].status == JobStatus.COMPLETED
        
        # High priority job should have started first
        assert training_service.jobs[job_id_high].started_at < training_service.jobs[job_id_normal].started_at
    
    @pytest.mark.asyncio
    async def test_queue_statistics(self, training_service, training_worker):
        """Test queue statistics reporting."""
        # Create multiple jobs
        for i in range(3):
            config = {
                "name": f"Job {i}",
                "training_config": {"epochs": 5},
            }
            await training_service.start_training_job(config)
        
        # Get queue statistics
        stats = await training_service.get_queue_statistics()
        
        # Verify statistics
        assert "queue_size" in stats
        assert "active_jobs" in stats
        assert "max_concurrent_jobs" in stats
        assert "available_slots" in stats
        assert "jobs_by_priority" in stats
        assert "queued_jobs" in stats
        assert "active_job_ids" in stats
        
        # Should have jobs in queue or active
        total_jobs = stats["queue_size"] + stats["active_jobs"]
        assert total_jobs > 0
    
    @pytest.mark.asyncio
    async def test_priority_update(self, training_service, training_worker):
        """Test updating job priority."""
        # Stop worker to keep jobs queued
        await training_worker.stop()
        
        # Create jobs
        config1 = {
            "name": "Job 1",
            "training_config": {"epochs": 2},
        }
        config2 = {
            "name": "Job 2",
            "training_config": {"epochs": 2},
        }
        
        job_id1 = await training_service.start_training_job(config1, JobPriority.LOW)
        job_id2 = await training_service.start_training_job(config2, JobPriority.NORMAL)
        
        # Job 2 should be first (higher priority)
        queued_jobs = await training_service.job_queue.get_queued_jobs()
        assert queued_jobs[0]["job_id"] == job_id2
        assert queued_jobs[1]["job_id"] == job_id1
        
        # Update job 1 to high priority
        updated = await training_service.update_job_priority(job_id1, JobPriority.HIGH)
        assert updated is True
        
        # Job 1 should now be first
        queued_jobs = await training_service.job_queue.get_queued_jobs()
        assert queued_jobs[0]["job_id"] == job_id1
        assert queued_jobs[1]["job_id"] == job_id2
    
    @pytest.mark.asyncio
    async def test_error_handling(self, training_service, training_worker):
        """Test error handling in training worker."""
        # Create a job that will fail (we'll simulate this by having 0 epochs)
        config = {
            "name": "Failing Job",
            "training_config": {"epochs": 0},  # This should cause issues
        }
        
        job_id = await training_service.start_training_job(config)
        
        # Wait for job to process
        await asyncio.sleep(2)
        
        # Job should either complete immediately or fail
        job = training_service.jobs[job_id]
        assert job.status in [JobStatus.COMPLETED, JobStatus.FAILED]
    
    @pytest.mark.asyncio
    async def test_metrics_collection(self, training_service, training_worker):
        """Test that metrics are collected during training."""
        # Create a job
        config = {
            "name": "Metrics Test Job",
            "training_config": {"epochs": 5},
        }
        
        job_id = await training_service.start_training_job(config)
        
        # Wait for job to complete
        await asyncio.sleep(4)
        
        # Get metrics history
        metrics_history = await training_service.get_metrics_history(job_id)
        
        # Verify metrics
        assert len(metrics_history) == 5
        
        for i, metrics in enumerate(metrics_history, 1):
            assert metrics["epoch"] == i
            assert "train_loss" in metrics
            assert "train_accuracy" in metrics
            assert "val_loss" in metrics
            assert "val_accuracy" in metrics
            assert "learning_rate" in metrics
            assert "timestamp" in metrics
    
    @pytest.mark.asyncio
    async def test_logs_collection(self, training_service, training_worker):
        """Test that logs are collected during training."""
        # Create a job
        config = {
            "name": "Logs Test Job",
            "training_config": {"epochs": 3},
        }
        
        job_id = await training_service.start_training_job(config)
        
        # Wait for job to complete
        await asyncio.sleep(3)
        
        # Get logs
        logs = await training_service.get_logs(job_id)
        
        # Verify logs
        assert len(logs) > 0
        
        # Should have start log
        assert any("Starting training job" in log for log in logs)
        
        # Should have epoch logs
        assert any("Epoch" in log for log in logs)
        
        # Should have completion log
        assert any("Training completed" in log for log in logs)
    
    @pytest.mark.asyncio
    async def test_checkpoint_saving(self, training_service, training_worker):
        """Test that checkpoints are saved during training."""
        # Create a job with enough epochs to trigger checkpoint saving
        config = {
            "name": "Checkpoint Test Job",
            "training_config": {"epochs": 10},
        }
        
        job_id = await training_service.start_training_job(config)
        
        # Wait for job to complete
        await asyncio.sleep(7)
        
        # Get job
        job = training_service.jobs[job_id]
        
        # Verify checkpoint was saved
        assert job.checkpoint_path is not None
        assert "checkpoint" in job.checkpoint_path
        
        # Verify final model was saved
        assert job.final_model_path is not None
        assert "final" in job.final_model_path
