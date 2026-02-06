"""Unit tests for training service."""

import pytest
import asyncio
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

from src.core.training_service import (
    TrainingService,
    JobStatus,
    TrainingJob,
    TrainingJobConfig,
    TrainingMetrics,
)


@pytest.fixture
def training_service():
    """Create a training service instance."""
    service = TrainingService()
    service._initialized = True  # Skip database loading for tests
    return service


@pytest.fixture
def sample_config():
    """Create a sample training configuration."""
    return {
        "name": "Test Training Job",
        "dataset_config": {
            "sources": ["github", "cve"],
            "target_size": 10000,
        },
        "model_config": {
            "embedding_dim": 256,
            "hidden_dim": 512,
        },
        "training_config": {
            "epochs": 10,
            "batch_size": 32,
            "learning_rate": 0.0001,
        },
    }


class TestTrainingService:
    """Test TrainingService functionality."""
    
    @pytest.mark.asyncio
    async def test_start_training_job(self, training_service, sample_config):
        """Test starting a training job."""
        # Mock database save
        with patch.object(training_service, '_save_job_to_db', new_callable=AsyncMock):
            job_id = await training_service.start_training_job(sample_config)
            
            # Verify job was created
            assert job_id.startswith("train_job_")
            assert job_id in training_service.jobs
            
            # Verify job properties
            job = training_service.jobs[job_id]
            assert job.name == "Test Training Job"
            assert job.status == JobStatus.QUEUED
            assert job.total_epochs == 10
            assert job.progress == 0
            assert job.current_epoch == 0
            
            # Verify job is in queue
            assert job_id in training_service.job_queue
    
    @pytest.mark.asyncio
    async def test_get_job(self, training_service, sample_config):
        """Test getting job details."""
        # Mock database save
        with patch.object(training_service, '_save_job_to_db', new_callable=AsyncMock):
            job_id = await training_service.start_training_job(sample_config)
            
            # Get job details
            job_dict = await training_service.get_job(job_id)
            
            # Verify job details
            assert job_dict["job_id"] == job_id
            assert job_dict["name"] == "Test Training Job"
            assert job_dict["status"] == "queued"
            assert job_dict["total_epochs"] == 10
    
    @pytest.mark.asyncio
    async def test_get_job_not_found(self, training_service):
        """Test getting non-existent job raises error."""
        with pytest.raises(ValueError, match="Job .* not found"):
            await training_service.get_job("nonexistent_job")
    
    @pytest.mark.asyncio
    async def test_list_jobs(self, training_service, sample_config):
        """Test listing all jobs."""
        # Mock database save
        with patch.object(training_service, '_save_job_to_db', new_callable=AsyncMock):
            # Create multiple jobs
            job_id1 = await training_service.start_training_job(sample_config)
            job_id2 = await training_service.start_training_job({**sample_config, "name": "Job 2"})
            
            # List all jobs
            jobs = await training_service.list_jobs()
            
            # Verify jobs are listed
            assert len(jobs) == 2
            job_ids = [job["job_id"] for job in jobs]
            assert job_id1 in job_ids
            assert job_id2 in job_ids
    
    @pytest.mark.asyncio
    async def test_list_jobs_with_status_filter(self, training_service, sample_config):
        """Test listing jobs with status filter."""
        # Mock database save
        with patch.object(training_service, '_save_job_to_db', new_callable=AsyncMock):
            # Create jobs
            job_id1 = await training_service.start_training_job(sample_config)
            job_id2 = await training_service.start_training_job({**sample_config, "name": "Job 2"})
            
            # Manually set one job to completed
            training_service.jobs[job_id2].status = JobStatus.COMPLETED
            
            # List queued jobs
            queued_jobs = await training_service.list_jobs(status="queued")
            assert len(queued_jobs) == 1
            assert queued_jobs[0]["job_id"] == job_id1
            
            # List completed jobs
            completed_jobs = await training_service.list_jobs(status="completed")
            assert len(completed_jobs) == 1
            assert completed_jobs[0]["job_id"] == job_id2
    
    @pytest.mark.asyncio
    async def test_cancel_queued_job(self, training_service, sample_config):
        """Test cancelling a queued job."""
        # Mock database save
        with patch.object(training_service, '_save_job_to_db', new_callable=AsyncMock):
            job_id = await training_service.start_training_job(sample_config)
            
            # Cancel the job
            await training_service.cancel_job(job_id)
            
            # Verify job was cancelled
            job = training_service.jobs[job_id]
            assert job.status == JobStatus.CANCELLED
            assert job.completed_at is not None
            
            # Verify job was removed from queue
            assert job_id not in training_service.job_queue
    
    @pytest.mark.asyncio
    async def test_cancel_running_job(self, training_service, sample_config):
        """Test cancelling a running job."""
        # Mock database save
        with patch.object(training_service, '_save_job_to_db', new_callable=AsyncMock):
            job_id = await training_service.start_training_job(sample_config)
            
            # Manually set job to running
            job = training_service.jobs[job_id]
            job.status = JobStatus.RUNNING
            
            # Cancel the job
            await training_service.cancel_job(job_id)
            
            # Verify cancel flag was set
            assert training_service._cancel_flags[job_id] is True
    
    @pytest.mark.asyncio
    async def test_cancel_completed_job_raises_error(self, training_service, sample_config):
        """Test cancelling a completed job raises error."""
        # Mock database save
        with patch.object(training_service, '_save_job_to_db', new_callable=AsyncMock):
            job_id = await training_service.start_training_job(sample_config)
            
            # Manually set job to completed
            training_service.jobs[job_id].status = JobStatus.COMPLETED
            
            # Try to cancel
            with pytest.raises(ValueError, match="already completed"):
                await training_service.cancel_job(job_id)
    
    @pytest.mark.asyncio
    async def test_get_logs(self, training_service, sample_config):
        """Test getting training logs."""
        # Mock database save
        with patch.object(training_service, '_save_job_to_db', new_callable=AsyncMock):
            job_id = await training_service.start_training_job(sample_config)
            
            # Add some logs
            job = training_service.jobs[job_id]
            job.logs = [
                "2024-01-15 10:00:00 - INFO - Starting training",
                "2024-01-15 10:00:05 - INFO - Epoch 1/10",
                "2024-01-15 10:00:10 - INFO - Epoch 2/10",
            ]
            
            # Get logs
            logs = await training_service.get_logs(job_id, lines=2)
            
            # Verify only last 2 lines returned
            assert len(logs) == 2
            assert "Epoch 2/10" in logs[-1]
    
    @pytest.mark.asyncio
    async def test_get_metrics_history(self, training_service, sample_config):
        """Test getting metrics history."""
        # Mock database save
        with patch.object(training_service, '_save_job_to_db', new_callable=AsyncMock):
            job_id = await training_service.start_training_job(sample_config)
            
            # Add some metrics
            job = training_service.jobs[job_id]
            job.metrics_history = [
                TrainingMetrics(
                    epoch=1,
                    train_loss=0.5,
                    train_accuracy=0.8,
                    val_loss=0.6,
                    val_accuracy=0.75,
                    learning_rate=0.0001,
                    time_elapsed=100,
                ),
                TrainingMetrics(
                    epoch=2,
                    train_loss=0.4,
                    train_accuracy=0.85,
                    val_loss=0.5,
                    val_accuracy=0.8,
                    learning_rate=0.0001,
                    time_elapsed=200,
                ),
            ]
            
            # Get metrics
            metrics = await training_service.get_metrics_history(job_id)
            
            # Verify metrics
            assert len(metrics) == 2
            assert metrics[0]["epoch"] == 1
            assert metrics[0]["train_loss"] == 0.5
            assert metrics[1]["epoch"] == 2
            assert metrics[1]["train_accuracy"] == 0.85
    
    @pytest.mark.asyncio
    async def test_stream_progress(self, training_service, sample_config):
        """Test streaming progress updates."""
        # Mock database save
        with patch.object(training_service, '_save_job_to_db', new_callable=AsyncMock):
            job_id = await training_service.start_training_job(sample_config)
            
            # Create async generator
            progress_stream = training_service.stream_progress(job_id)
            
            # Get initial status
            initial_update = await progress_stream.__anext__()
            assert initial_update["type"] == "status"
            assert initial_update["data"]["job_id"] == job_id
            
            # Simulate sending an update
            await training_service._broadcast_update(job_id, {
                "type": "progress",
                "data": {"epoch": 1, "progress": 10}
            })
            
            # Get progress update
            progress_update = await asyncio.wait_for(
                progress_stream.__anext__(),
                timeout=1.0
            )
            assert progress_update["type"] == "progress"
            assert progress_update["data"]["epoch"] == 1
    
    @pytest.mark.asyncio
    async def test_job_queue_processing(self, training_service, sample_config):
        """Test that jobs are processed from queue."""
        # Mock database save and training
        with patch.object(training_service, '_save_job_to_db', new_callable=AsyncMock):
            with patch.object(training_service, '_run_training', new_callable=AsyncMock):
                # Start a job
                job_id = await training_service.start_training_job(sample_config)
                
                # Wait for processing to start
                await asyncio.sleep(0.1)
                
                # Verify job is being processed
                job = training_service.jobs[job_id]
                # Job should either be running or completed (depending on timing)
                assert job.status in [JobStatus.RUNNING, JobStatus.COMPLETED]
    
    @pytest.mark.asyncio
    async def test_training_job_to_dict(self, training_service, sample_config):
        """Test converting training job to dictionary."""
        # Mock database save
        with patch.object(training_service, '_save_job_to_db', new_callable=AsyncMock):
            job_id = await training_service.start_training_job(sample_config)
            job = training_service.jobs[job_id]
            
            # Add some data
            job.started_at = datetime.utcnow()
            job.progress = 50
            job.current_epoch = 5
            
            # Convert to dict
            job_dict = job.to_dict()
            
            # Verify dict structure
            assert job_dict["job_id"] == job_id
            assert job_dict["name"] == "Test Training Job"
            assert job_dict["status"] == "queued"
            assert job_dict["progress"] == 50
            assert job_dict["current_epoch"] == 5
            assert job_dict["total_epochs"] == 10
            assert job_dict["started_at"] is not None
