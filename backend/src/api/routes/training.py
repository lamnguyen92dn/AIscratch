"""Training job management API routes."""

import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, status

from src.api.schemas import (
    TrainingJobConfig,
    TrainingJobResponse,
    TrainingJobListResponse,
    TrainingLogsResponse,
    TrainingMetricsResponse,
)
from src.core.training_service import get_training_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/training", tags=["training"])


@router.post("/start", status_code=status.HTTP_202_ACCEPTED)
async def start_training(config: TrainingJobConfig) -> dict:
    """
    Start a new training job.
    
    Args:
        config: Training job configuration
        
    Returns:
        Job ID and status
        
    Example request:
    ```json
    {
        "name": "Training Run 1",
        "dataset_config": {
            "sources": ["github", "cve", "static_analysis"],
            "target_size": 100000,
            "synthetic_ratio": 3.0
        },
        "model_config": {
            "embedding_dim": 256,
            "hidden_dim": 512,
            "num_gnn_layers": 4,
            "num_transformer_layers": 6
        },
        "training_config": {
            "epochs": 50,
            "batch_size": 32,
            "learning_rate": 0.0001,
            "early_stopping_patience": 10
        }
    }
    ```
    
    Example response:
    ```json
    {
        "job_id": "train_job_123abc",
        "status": "queued"
    }
    ```
    """
    try:
        training_service = get_training_service()
        job_id = await training_service.start_training_job(config.model_dump())
        
        logger.info(f"Training job {job_id} started")
        
        return {
            "job_id": job_id,
            "status": "queued"
        }
    
    except Exception as e:
        logger.error(f"Error starting training job: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start training job: {str(e)}"
        )


@router.get("/jobs", response_model=TrainingJobListResponse)
async def list_training_jobs(status_filter: Optional[str] = None) -> TrainingJobListResponse:
    """
    List all training jobs with optional status filter.
    
    Args:
        status_filter: Optional status filter (queued, running, completed, failed, cancelled)
        
    Returns:
        List of training jobs
        
    Example response:
    ```json
    {
        "jobs": [
            {
                "job_id": "train_job_123abc",
                "name": "Training Run 1",
                "status": "running",
                "progress": 45,
                "current_epoch": 23,
                "total_epochs": 50,
                "started_at": "2024-01-15T10:00:00Z",
                "estimated_completion": "2024-01-15T12:00:00Z",
                "metrics": {
                    "train_loss": 0.234,
                    "train_accuracy": 0.892,
                    "val_loss": 0.267,
                    "val_accuracy": 0.876
                }
            }
        ]
    }
    ```
    """
    try:
        training_service = get_training_service()
        jobs = await training_service.list_jobs(status_filter)
        
        return TrainingJobListResponse(jobs=jobs)
    
    except Exception as e:
        logger.error(f"Error listing training jobs: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list training jobs: {str(e)}"
        )


@router.get("/jobs/{job_id}", response_model=TrainingJobResponse)
async def get_training_job(job_id: str) -> TrainingJobResponse:
    """
    Get detailed information about a training job.
    
    Args:
        job_id: Training job ID
        
    Returns:
        Training job details
        
    Example response:
    ```json
    {
        "job_id": "train_job_123abc",
        "name": "Training Run 1",
        "status": "running",
        "progress": 45,
        "current_epoch": 23,
        "total_epochs": 50,
        "started_at": "2024-01-15T10:00:00Z",
        "completed_at": null,
        "estimated_completion": "2024-01-15T12:00:00Z",
        "error_message": null,
        "metrics": {
            "train_loss": 0.234,
            "train_accuracy": 0.892,
            "val_loss": 0.267,
            "val_accuracy": 0.876
        },
        "checkpoint_path": "checkpoints/train_job_123abc_epoch_20.pt",
        "final_model_path": null
    }
    ```
    """
    try:
        training_service = get_training_service()
        job = await training_service.get_job(job_id)
        
        return TrainingJobResponse(**job)
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error getting training job {job_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get training job: {str(e)}"
        )


@router.post("/jobs/{job_id}/cancel")
async def cancel_training_job(job_id: str) -> dict:
    """
    Cancel a running training job.
    
    Args:
        job_id: Training job ID
        
    Returns:
        Cancellation status
        
    Example response:
    ```json
    {
        "status": "cancelled"
    }
    ```
    """
    try:
        training_service = get_training_service()
        await training_service.cancel_job(job_id)
        
        logger.info(f"Training job {job_id} cancelled")
        
        return {"status": "cancelled"}
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error cancelling training job {job_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to cancel training job: {str(e)}"
        )


@router.get("/jobs/{job_id}/logs", response_model=TrainingLogsResponse)
async def get_training_logs(job_id: str, lines: int = 100) -> TrainingLogsResponse:
    """
    Get training logs for a job.
    
    Args:
        job_id: Training job ID
        lines: Number of log lines to return (default: 100)
        
    Returns:
        Training logs
        
    Example response:
    ```json
    {
        "logs": [
            "2024-01-15 10:00:00 - INFO - Starting training...",
            "2024-01-15 10:00:05 - INFO - Epoch 1/50 - Loss: 0.456"
        ]
    }
    ```
    """
    try:
        training_service = get_training_service()
        logs = await training_service.get_logs(job_id, lines)
        
        return TrainingLogsResponse(logs=logs)
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error getting training logs for {job_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get training logs: {str(e)}"
        )


@router.get("/jobs/{job_id}/metrics", response_model=TrainingMetricsResponse)
async def get_training_metrics(job_id: str) -> TrainingMetricsResponse:
    """
    Get all metrics history for a training job.
    
    Args:
        job_id: Training job ID
        
    Returns:
        Training metrics history
        
    Example response:
    ```json
    {
        "metrics": [
            {
                "epoch": 1,
                "train_loss": 0.456,
                "train_accuracy": 0.823,
                "val_loss": 0.489,
                "val_accuracy": 0.812,
                "learning_rate": 0.0001,
                "timestamp": "2024-01-15T10:05:00Z"
            }
        ]
    }
    ```
    """
    try:
        training_service = get_training_service()
        metrics = await training_service.get_metrics_history(job_id)
        
        return TrainingMetricsResponse(metrics=metrics)
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error getting training metrics for {job_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get training metrics: {str(e)}"
        )
