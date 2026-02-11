"""
Dataset management API endpoints.

This module provides REST API endpoints for managing training datasets:
- GET /api/datasets/stats - Get dataset statistics
- POST /api/datasets/collect - Start data collection
- GET /api/datasets/sources - List data sources
- GET /api/datasets/validate - Validate dataset quality

Validates: Requirements 8.1, 8.5
"""

import logging
from typing import Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from ...core.dataset_service import (
    DatasetService,
    DataSourceInfo,
    DataCollectionJob
)
from ...models.training import DatasetStatistics
from ...core.data_pipeline import DataValidationResult


logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api/v1/datasets", tags=["datasets"])

# Global dataset service instance
# In production, this should be dependency-injected
_dataset_service: Optional[DatasetService] = None


def get_dataset_service() -> DatasetService:
    """Get or create dataset service instance."""
    global _dataset_service
    if _dataset_service is None:
        _dataset_service = DatasetService()
    return _dataset_service


# Request/Response Models

class DatasetStatsAPIResponse(BaseModel):
    """API response for dataset statistics (matches frontend expectations)."""
    
    total_samples: int = Field(..., ge=0, description="Total number of samples")
    quality_score: float = Field(..., ge=0.0, le=1.0, description="Quality score")
    last_updated: str = Field(..., description="Last update timestamp")
    samples_by_type: Dict[str, int] = Field(
        default_factory=dict,
        description="Count of samples per error type"
    )
    samples_by_source: Dict[str, int] = Field(
        default_factory=dict,
        description="Count of samples per source"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "total_samples": 150000,
                "quality_score": 0.92,
                "last_updated": "2024-02-09T10:00:00Z",
                "samples_by_type": {
                    "syntax_error": 45000,
                    "semantic_error": 30000,
                    "security_vulnerability": 25000
                },
                "samples_by_source": {
                    "github": 80000,
                    "cve_database": 25000,
                    "static_analysis": 30000
                }
            }
        }


class DataCollectionRequest(BaseModel):
    """Request to start data collection."""
    
    sources: Optional[List[str]] = Field(
        None,
        description="List of data sources to collect from (None = all sources)"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "sources": ["github", "cve", "static_analysis"]
            }
        }


class DataCollectionResponse(BaseModel):
    """Response for data collection request."""
    
    job_id: str = Field(..., description="Collection job ID")
    status: str = Field(..., description="Job status")
    message: str = Field(..., description="Status message")
    
    class Config:
        json_schema_extra = {
            "example": {
                "job_id": "job_123abc",
                "status": "running",
                "message": "Data collection started successfully"
            }
        }


class DatasetStatsResponse(BaseModel):
    """Response for dataset statistics."""
    
    statistics: DatasetStatistics = Field(..., description="Dataset statistics")
    
    class Config:
        json_schema_extra = {
            "example": {
                "statistics": {
                    "total_examples": 50000,
                    "total_errors": 75000,
                    "examples_by_language": {
                        "python": 20000,
                        "javascript": 15000,
                        "java": 15000
                    },
                    "errors_by_type": {
                        "syntax_error": 25000,
                        "semantic_error": 25000,
                        "security_vulnerability": 25000
                    },
                    "errors_by_severity": {
                        "critical": 10000,
                        "high": 20000,
                        "medium": 30000,
                        "low": 15000
                    },
                    "synthetic_ratio": 0.75,
                    "quality_score": 0.92,
                    "last_updated": "2024-01-15T10:00:00Z"
                }
            }
        }


class DataSourcesResponse(BaseModel):
    """Response for data sources list."""
    
    sources: List[DataSourceInfo] = Field(..., description="List of data sources")
    total: int = Field(..., description="Total number of sources")
    
    class Config:
        json_schema_extra = {
            "example": {
                "sources": [
                    {
                        "name": "github",
                        "type": "repository_mining",
                        "status": "active",
                        "description": "Mine GitHub repositories for bug fix commits",
                        "samples_collected": 15000,
                        "error_rate": 0.05
                    }
                ],
                "total": 3
            }
        }


class ValidationResponse(BaseModel):
    """Response for dataset validation."""
    
    validation: DataValidationResult = Field(..., description="Validation result")
    
    class Config:
        json_schema_extra = {
            "example": {
                "validation": {
                    "is_valid": True,
                    "total_samples": 50000,
                    "samples_by_type": {
                        "syntax_error": 15000,
                        "semantic_error": 20000,
                        "security_vulnerability": 15000
                    },
                    "validation_errors": [],
                    "timestamp": "2024-01-15T10:00:00Z"
                }
            }
        }


# API Endpoints

@router.get(
    "/stats",
    response_model=DatasetStatsAPIResponse,
    summary="Get dataset statistics",
    description="Get comprehensive statistics about the training dataset"
)
async def get_dataset_stats() -> DatasetStatsAPIResponse:
    """
    Get dataset statistics.
    
    Returns comprehensive statistics including:
    - Total number of samples
    - Quality score
    - Distribution by error type and source
    
    Validates: Requirement 8.5
    
    Returns:
        DatasetStatsAPIResponse: Dataset statistics
    
    Example:
        ```
        GET /api/datasets/stats
        
        Response:
        {
            "total_samples": 150000,
            "quality_score": 0.92,
            "last_updated": "2024-02-09T10:00:00Z",
            "samples_by_type": {...},
            "samples_by_source": {...}
        }
        ```
    """
    try:
        logger.info("GET /api/datasets/stats - Getting dataset statistics")
        
        service = get_dataset_service()
        stats = service.get_statistics()
        
        logger.info(
            f"Dataset statistics retrieved: {stats.total_examples} examples"
        )
        
        # Transform internal stats to API response format
        from datetime import datetime
        
        # Map error types to samples_by_type
        samples_by_type = stats.errors_by_type
        
        # Get samples_by_source from dataset manager stats
        service = get_dataset_service()
        samples_by_source = dict(service.dataset_manager.stats['by_source'])
        
        response = DatasetStatsAPIResponse(
            total_samples=stats.total_examples,
            quality_score=stats.quality_score,
            last_updated=datetime.utcnow().isoformat() + "Z",
            samples_by_type=samples_by_type,
            samples_by_source=samples_by_source
        )
        
        logger.info(f"Response created successfully: {response}")
        return response
        
    except Exception as e:
        logger.error(f"Failed to get dataset statistics: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get dataset statistics: {str(e)}"
        )


@router.post(
    "/collect",
    response_model=DataCollectionResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Start data collection",
    description="Start a data collection job from specified sources"
)
async def start_data_collection(
    request: DataCollectionRequest
) -> DataCollectionResponse:
    """
    Start data collection job.
    
    Starts an asynchronous job to collect training data from specified sources.
    If no sources are specified, collects from all available sources.
    
    Validates: Requirement 8.1
    
    Args:
        request: Data collection request with optional source list
    
    Returns:
        DataCollectionResponse: Job information
    
    Example:
        ```
        POST /api/datasets/collect
        {
            "sources": ["github", "cve"]
        }
        
        Response:
        {
            "job_id": "job_123abc",
            "status": "running",
            "message": "Data collection started successfully"
        }
        ```
    """
    try:
        logger.info(
            f"POST /api/datasets/collect - Starting data collection "
            f"from sources: {request.sources}"
        )
        
        service = get_dataset_service()
        job = service.start_data_collection(sources=request.sources)
        
        logger.info(f"Data collection job started: {job.id}")
        
        return DataCollectionResponse(
            job_id=job.id,
            status=job.status,
            message="Data collection started successfully"
        )
        
    except Exception as e:
        logger.error(f"Failed to start data collection: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start data collection: {str(e)}"
        )


@router.get(
    "/sources",
    response_model=DataSourcesResponse,
    summary="List data sources",
    description="List all available data sources with their status"
)
async def list_data_sources() -> DataSourcesResponse:
    """
    List available data sources.
    
    Returns information about all configured data sources including:
    - Source name and type
    - Current status (active/inactive)
    - Number of samples collected
    - Error rate
    
    Validates: Requirement 8.1
    
    Returns:
        DataSourcesResponse: List of data sources
    
    Example:
        ```
        GET /api/datasets/sources
        
        Response:
        {
            "sources": [
                {
                    "name": "github",
                    "type": "repository_mining",
                    "status": "active",
                    "samples_collected": 15000
                }
            ],
            "total": 3
        }
        ```
    """
    try:
        logger.info("GET /api/datasets/sources - Listing data sources")
        
        service = get_dataset_service()
        sources = service.list_data_sources()
        
        logger.info(f"Found {len(sources)} data sources")
        
        return DataSourcesResponse(
            sources=sources,
            total=len(sources)
        )
        
    except Exception as e:
        logger.error(f"Failed to list data sources: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list data sources: {str(e)}"
        )


@router.get(
    "/validate",
    response_model=ValidationResponse,
    summary="Validate dataset quality",
    description="Validate the quality of the current training dataset"
)
async def validate_dataset() -> ValidationResponse:
    """
    Validate dataset quality.
    
    Performs comprehensive validation of the training dataset including:
    - Minimum samples per error type check
    - Data completeness validation
    - Quality metrics calculation
    
    Validates: Requirement 8.5
    
    Returns:
        ValidationResponse: Validation result with details
    
    Example:
        ```
        GET /api/datasets/validate
        
        Response:
        {
            "validation": {
                "is_valid": true,
                "total_samples": 50000,
                "samples_by_type": {
                    "syntax_error": 15000
                },
                "validation_errors": []
            }
        }
        ```
    """
    try:
        logger.info("GET /api/datasets/validate - Validating dataset")
        
        service = get_dataset_service()
        validation_result = service.validate_dataset()
        
        if validation_result.is_valid:
            logger.info("Dataset validation passed")
        else:
            logger.warning(
                f"Dataset validation failed: {validation_result.validation_errors}"
            )
        
        return ValidationResponse(validation=validation_result)
        
    except Exception as e:
        logger.error(f"Failed to validate dataset: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to validate dataset: {str(e)}"
        )


@router.get(
    "/jobs/{job_id}",
    response_model=DataCollectionJob,
    summary="Get collection job status",
    description="Get the status of a data collection job"
)
async def get_collection_job(job_id: str) -> DataCollectionJob:
    """
    Get data collection job status.
    
    Args:
        job_id: Collection job ID
    
    Returns:
        DataCollectionJob: Job information
    
    Raises:
        HTTPException: If job not found
    """
    try:
        logger.info(f"GET /api/datasets/jobs/{job_id} - Getting job status")
        
        service = get_dataset_service()
        job = service.get_collection_job(job_id)
        
        if job is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Collection job not found: {job_id}"
            )
        
        return job
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get collection job: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get collection job: {str(e)}"
        )


@router.get(
    "/jobs",
    response_model=List[DataCollectionJob],
    summary="List collection jobs",
    description="List all data collection jobs"
)
async def list_collection_jobs() -> List[DataCollectionJob]:
    """
    List all data collection jobs.
    
    Returns:
        List[DataCollectionJob]: List of all jobs
    """
    try:
        logger.info("GET /api/datasets/jobs - Listing collection jobs")
        
        service = get_dataset_service()
        jobs = service.list_collection_jobs()
        
        logger.info(f"Found {len(jobs)} collection jobs")
        
        return jobs
        
    except Exception as e:
        logger.error(f"Failed to list collection jobs: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list collection jobs: {str(e)}"
        )
