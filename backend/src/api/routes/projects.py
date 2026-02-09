"""Project management API endpoints."""

import logging
import uuid
import zipfile
import tempfile
import shutil
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.schemas import (
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
    ProjectListResponse,
)
from src.storage.database import Project, get_db
from src.core.project_loader import ProjectLoader

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/projects", tags=["projects"])


@router.post(
    "/upload",
    response_model=ProjectResponse,
    status_code=201,
    summary="Upload Project ZIP",
    description="Upload a project as a ZIP file for code analysis",
    responses={
        201: {
            "description": "Project uploaded successfully",
            "content": {
                "application/json": {
                    "example": {
                        "id": "proj_a1b2c3d4",
                        "name": "my-project",
                        "description": "Uploaded from project.zip",
                        "size_mb": 15.2,
                        "files_count": 42,
                        "languages": ["python", "javascript"],
                        "status": "uploaded",
                        "auto_delete": True,
                        "created_at": "2024-01-15T10:30:00Z",
                        "updated_at": "2024-01-15T10:30:00Z"
                    }
                }
            }
        },
        400: {"description": "Invalid file type or project too large"},
        500: {"description": "Server error during upload"}
    }
)
async def upload_project(
    file: UploadFile = File(..., description="ZIP file containing the project code"),
    auto_delete: bool = Query(
        default=True,
        description="Automatically delete project data after analysis completes"
    ),
    db: AsyncSession = Depends(get_db),
) -> ProjectResponse:
    """
    Upload a project ZIP file for analysis.
    
    This endpoint accepts a ZIP file containing your project code and creates a new
    project record in the system. The project will be ready for analysis after upload.
    
    **Supported Languages:** Python, JavaScript, TypeScript, Java, C++, C#, Go, Rust, PHP, Ruby
    
    **Size Limits:** Projects larger than 1GB will trigger a warning
    
    **File Requirements:**
    - Must be a valid ZIP archive
    - Should contain source code files
    - Non-code files will be automatically filtered out
    
    Args:
        file: ZIP file containing the project
        auto_delete: Whether to auto-delete project after analysis
        db: Database session
        
    Returns:
        Created project information including ID, size, file count, and detected languages
        
    Raises:
        HTTPException: If file is not a ZIP or project is too large
    """
    # Validate file type
    if not file.filename.endswith(".zip"):
        raise HTTPException(status_code=400, detail="File must be a ZIP archive")
    
    # Create temporary directory
    temp_dir = tempfile.mkdtemp()
    zip_path = Path(temp_dir) / file.filename
    
    try:
        # Save uploaded file
        with open(zip_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Load and validate project
        loader = ProjectLoader()
        try:
            project_structure = loader.load_zip_project(str(zip_path))
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        
        # Create project record
        project_id = str(uuid.uuid4())
        project = Project(
            id=project_id,
            name=project_structure.name,
            description=f"Uploaded from {file.filename}",
            size_mb=project_structure.size_mb,
            files_count=len(project_structure.files),
            languages=list(project_structure.languages),
            status="uploaded",
            auto_delete=auto_delete,
            extra_metadata={
                "original_filename": file.filename,
                "upload_method": "zip",
            },
        )
        
        db.add(project)
        await db.commit()
        await db.refresh(project)
        
        logger.info(f"Project {project_id} uploaded successfully: {file.filename}")
        
        return ProjectResponse.model_validate(project)
        
    finally:
        # Cleanup temporary directory
        shutil.rmtree(temp_dir, ignore_errors=True)


@router.post("/folder", response_model=ProjectResponse, status_code=201)
async def load_folder_project(
    folder_path: str,
    project_data: ProjectCreate,
    db: AsyncSession = Depends(get_db),
) -> ProjectResponse:
    """
    Load a project from a local folder.
    
    Args:
        folder_path: Path to the project folder
        project_data: Project metadata
        db: Database session
        
    Returns:
        Created project information
        
    Raises:
        HTTPException: If folder doesn't exist or project is too large
    """
    # Validate folder exists
    folder = Path(folder_path)
    if not folder.exists() or not folder.is_dir():
        raise HTTPException(status_code=400, detail="Folder does not exist")
    
    # Load and validate project
    loader = ProjectLoader()
    try:
        project_structure = loader.load_folder_project(folder_path)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    # Create project record
    project_id = str(uuid.uuid4())
    project = Project(
        id=project_id,
        name=project_data.name,
        description=project_data.description,
        size_mb=project_structure.size_mb,
        files_count=len(project_structure.files),
        languages=list(project_structure.languages),
        status="uploaded",
        auto_delete=project_data.auto_delete,
        extra_metadata={
            "folder_path": folder_path,
            "upload_method": "folder",
        },
    )
    
    db.add(project)
    await db.commit()
    await db.refresh(project)
    
    logger.info(f"Project {project_id} loaded from folder: {folder_path}")
    
    return ProjectResponse.model_validate(project)


@router.get(
    "",
    response_model=ProjectListResponse,
    summary="List Projects",
    description="List all projects with pagination and filtering options",
    responses={
        200: {
            "description": "List of projects retrieved successfully",
            "content": {
                "application/json": {
                    "example": {
                        "data": [
                            {
                                "id": "proj_a1b2c3d4",
                                "name": "my-project",
                                "description": "Project description",
                                "size_mb": 15.2,
                                "files_count": 42,
                                "languages": ["python", "javascript"],
                                "status": "completed",
                                "auto_delete": True,
                                "created_at": "2024-01-15T10:30:00Z",
                                "updated_at": "2024-01-15T11:00:00Z"
                            }
                        ],
                        "total": 150,
                        "skip": 0,
                        "limit": 20
                    }
                }
            }
        }
    }
)
async def list_projects(
    skip: int = Query(
        default=0,
        ge=0,
        description="Number of records to skip for pagination"
    ),
    limit: int = Query(
        default=100,
        ge=1,
        le=1000,
        description="Maximum number of records to return (max: 1000)"
    ),
    language: Optional[str] = Query(
        default=None,
        description="Filter by programming language (e.g., 'python', 'javascript')"
    ),
    status: Optional[str] = Query(
        default=None,
        description="Filter by project status (uploaded, analyzing, completed, failed)"
    ),
    db: AsyncSession = Depends(get_db),
) -> ProjectListResponse:
    """
    List all projects with pagination and filtering.
    
    Retrieve a paginated list of all projects in the system. Results can be filtered
    by programming language and project status.
    
    **Pagination:** Use `skip` and `limit` parameters to paginate through results.
    
    **Filtering:**
    - `language`: Filter projects by programming language
    - `status`: Filter projects by current status
    
    **Sorting:** Results are sorted by creation date (newest first)
    
    Args:
        skip: Number of records to skip
        limit: Maximum number of records to return
        language: Filter by programming language
        status: Filter by project status
        db: Database session
        
    Returns:
        List of projects with pagination info (total count, skip, limit)
    """
    # Build query
    query = select(Project).where(Project.deleted_at.is_(None))
    
    # Apply filters
    if language:
        query = query.where(Project.languages.contains([language]))
    if status:
        query = query.where(Project.status == status)
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()
    
    # Apply pagination and ordering
    query = query.order_by(Project.created_at.desc()).offset(skip).limit(limit)
    
    # Execute query
    result = await db.execute(query)
    projects = result.scalars().all()
    
    return ProjectListResponse(
        data=[ProjectResponse.model_validate(p) for p in projects],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: str,
    db: AsyncSession = Depends(get_db),
) -> ProjectResponse:
    """
    Get a specific project by ID.
    
    Args:
        project_id: Project ID
        db: Database session
        
    Returns:
        Project information
        
    Raises:
        HTTPException: If project not found
    """
    query = select(Project).where(
        Project.id == project_id,
        Project.deleted_at.is_(None),
    )
    result = await db.execute(query)
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    return ProjectResponse.model_validate(project)


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: str,
    project_data: ProjectUpdate,
    db: AsyncSession = Depends(get_db),
) -> ProjectResponse:
    """
    Update a project.
    
    Args:
        project_id: Project ID
        project_data: Updated project data
        db: Database session
        
    Returns:
        Updated project information
        
    Raises:
        HTTPException: If project not found
    """
    query = select(Project).where(
        Project.id == project_id,
        Project.deleted_at.is_(None),
    )
    result = await db.execute(query)
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Update fields
    update_data = project_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(project, field, value)
    
    await db.commit()
    await db.refresh(project)
    
    logger.info(f"Project {project_id} updated")
    
    return ProjectResponse.model_validate(project)


@router.delete("/{project_id}", status_code=204)
async def delete_project(
    project_id: str,
    db: AsyncSession = Depends(get_db),
) -> None:
    """
    Delete a project (soft delete).
    
    Args:
        project_id: Project ID
        db: Database session
        
    Raises:
        HTTPException: If project not found
    """
    from datetime import datetime
    
    query = select(Project).where(
        Project.id == project_id,
        Project.deleted_at.is_(None),
    )
    result = await db.execute(query)
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Soft delete
    project.deleted_at = datetime.utcnow()
    await db.commit()
    
    logger.info(f"Project {project_id} deleted")
