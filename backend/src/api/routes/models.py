"""Model management API endpoints."""

import logging
from typing import List
from datetime import datetime

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.schemas import (
    ModelVersionResponse,
    ModelUpdateRequest,
    ModelRollbackRequest,
)
from src.storage.database import ModelVersion, get_db

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/models", tags=["models"])


@router.get("/current", response_model=ModelVersionResponse)
async def get_current_model(
    db: AsyncSession = Depends(get_db),
) -> ModelVersionResponse:
    """
    Get current active model version.
    
    Args:
        db: Database session
        
    Returns:
        Current model version information
        
    Raises:
        HTTPException: If no active model found
    """
    query = select(ModelVersion).where(
        ModelVersion.is_active == True
    ).order_by(ModelVersion.created_at.desc())
    
    result = await db.execute(query)
    model = result.scalar_one_or_none()
    
    if not model:
        raise HTTPException(status_code=404, detail="No active model found")
    
    return ModelVersionResponse.model_validate(model)


@router.get("/versions", response_model=List[ModelVersionResponse])
async def list_model_versions(
    db: AsyncSession = Depends(get_db),
) -> List[ModelVersionResponse]:
    """
    List all model versions.
    
    Args:
        db: Database session
        
    Returns:
        List of all model versions
    """
    query = select(ModelVersion).order_by(ModelVersion.created_at.desc())
    result = await db.execute(query)
    models = result.scalars().all()
    
    return [ModelVersionResponse.model_validate(m) for m in models]


@router.post("/update", response_model=ModelVersionResponse)
async def update_model(
    request: ModelUpdateRequest,
    db: AsyncSession = Depends(get_db),
) -> ModelVersionResponse:
    """
    Update active model to a specific version.
    
    Args:
        request: Model update request with version ID
        db: Database session
        
    Returns:
        Updated model version information
        
    Raises:
        HTTPException: If model version not found
    """
    # Get the target model version
    query = select(ModelVersion).where(ModelVersion.id == request.version_id)
    result = await db.execute(query)
    target_model = result.scalar_one_or_none()
    
    if not target_model:
        raise HTTPException(status_code=404, detail="Model version not found")
    
    # Deactivate all other models
    query = select(ModelVersion).where(ModelVersion.is_active == True)
    result = await db.execute(query)
    active_models = result.scalars().all()
    
    for model in active_models:
        model.is_active = False
    
    # Activate target model
    target_model.is_active = True
    
    await db.commit()
    await db.refresh(target_model)
    
    logger.info(f"Model updated to version {target_model.version}")
    
    return ModelVersionResponse.model_validate(target_model)


@router.post("/rollback", response_model=ModelVersionResponse)
async def rollback_model(
    request: ModelRollbackRequest,
    db: AsyncSession = Depends(get_db),
) -> ModelVersionResponse:
    """
    Rollback to a previous model version.
    
    Args:
        request: Model rollback request with version ID
        db: Database session
        
    Returns:
        Rolled back model version information
        
    Raises:
        HTTPException: If model version not found
    """
    # Get the target model version
    query = select(ModelVersion).where(ModelVersion.id == request.version_id)
    result = await db.execute(query)
    target_model = result.scalar_one_or_none()
    
    if not target_model:
        raise HTTPException(status_code=404, detail="Model version not found")
    
    # Get current active model
    query = select(ModelVersion).where(ModelVersion.is_active == True)
    result = await db.execute(query)
    current_model = result.scalar_one_or_none()
    
    if current_model and current_model.id == target_model.id:
        raise HTTPException(
            status_code=400,
            detail="Cannot rollback to currently active model"
        )
    
    # Deactivate all models
    query = select(ModelVersion).where(ModelVersion.is_active == True)
    result = await db.execute(query)
    active_models = result.scalars().all()
    
    for model in active_models:
        model.is_active = False
    
    # Activate target model
    target_model.is_active = True
    
    await db.commit()
    await db.refresh(target_model)
    
    logger.info(f"Model rolled back to version {target_model.version}")
    
    return ModelVersionResponse.model_validate(target_model)
