"""Pydantic schemas for API request/response models."""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


# Project schemas
class ProjectBase(BaseModel):
    """Base project schema."""

    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    auto_delete: bool = True


class ProjectCreate(ProjectBase):
    """Schema for creating a project."""

    pass


class ProjectUpdate(BaseModel):
    """Schema for updating a project."""

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    auto_delete: Optional[bool] = None


class ProjectResponse(ProjectBase):
    """Schema for project response."""

    id: str
    size_mb: float
    files_count: int
    languages: List[str]
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProjectListResponse(BaseModel):
    """Schema for project list response."""

    data: List[ProjectResponse]
    total: int
    skip: int
    limit: int


# Analysis schemas
class AnalysisConfig(BaseModel):
    """Schema for analysis configuration."""

    confidence_threshold: float = Field(default=0.5, ge=0.0, le=1.0)
    max_analysis_time: Optional[int] = Field(default=None, ge=1)
    languages: Optional[List[str]] = None


class AnalysisStart(AnalysisConfig):
    """Schema for starting analysis."""

    pass


class AnalysisStatus(BaseModel):
    """Schema for analysis status."""

    id: str
    project_id: str
    status: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[int] = None
    progress: Optional[int] = Field(default=0, ge=0, le=100)
    current_stage: Optional[str] = None
    error_message: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class DetectedError(BaseModel):
    """Schema for detected error."""

    id: str
    type: str
    severity: str
    message: str
    file_path: str
    line_number: int
    column_number: Optional[int] = None
    confidence: float
    explanation: Optional[str] = None
    suggested_fix: Optional[str] = None
    code_snippet: Optional[str] = None


class QualityMetrics(BaseModel):
    """Schema for quality metrics."""

    total_lines: int
    total_files: int
    code_complexity_avg: float
    maintainability_index: float
    test_coverage: Optional[float] = None


class AnalysisReport(BaseModel):
    """Schema for analysis report."""

    id: str
    project_id: str
    status: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[int] = None
    
    # Summary
    total_files_analyzed: Optional[int] = None
    total_lines_analyzed: Optional[int] = None
    total_errors_found: Optional[int] = None
    critical_count: int = 0
    high_count: int = 0
    medium_count: int = 0
    low_count: int = 0
    
    # Metrics
    false_positive_estimate: Optional[float] = None
    accuracy_estimate: Optional[float] = None
    
    # Detailed results
    errors: Optional[List[DetectedError]] = None
    quality_metrics: Optional[QualityMetrics] = None
    
    model_config = ConfigDict(from_attributes=True)


# Settings schemas
class SettingsResponse(BaseModel):
    """Schema for settings response."""

    general: Dict[str, Any]
    analysis: Dict[str, Any]
    performance: Dict[str, Any]
    privacy: Dict[str, Any]


class SettingsUpdate(BaseModel):
    """Schema for settings update."""

    general: Optional[Dict[str, Any]] = None
    analysis: Optional[Dict[str, Any]] = None
    performance: Optional[Dict[str, Any]] = None
    privacy: Optional[Dict[str, Any]] = None


# Model management schemas
class ModelVersionResponse(BaseModel):
    """Schema for model version response."""

    id: str
    version: str
    name: Optional[str] = None
    description: Optional[str] = None
    architecture: Optional[str] = None
    parameters_count: Optional[int] = None
    model_size_mb: Optional[float] = None
    accuracy: Optional[float] = None
    precision: Optional[float] = None
    recall: Optional[float] = None
    f1_score: Optional[float] = None
    false_positive_rate: Optional[float] = None
    vram_usage_gb: Optional[float] = None
    inference_time_ms: Optional[float] = None
    is_active: bool
    is_production: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ModelUpdateRequest(BaseModel):
    """Schema for model update request."""

    version_id: str


class ModelRollbackRequest(BaseModel):
    """Schema for model rollback request."""

    version_id: str


# Statistics schemas
class DashboardStats(BaseModel):
    """Schema for dashboard statistics."""

    total_projects: int
    total_analyses: int
    total_errors_found: int
    avg_accuracy: float
    avg_false_positive_rate: float
    recent_analyses: List[AnalysisStatus]


class TrendData(BaseModel):
    """Schema for trend data."""

    date: str
    value: float


class TrendsResponse(BaseModel):
    """Schema for trends response."""

    error_trends: List[TrendData]
    accuracy_trends: List[TrendData]
    language_distribution: Dict[str, int]


# Training job schemas
class TrainingJobConfig(BaseModel):
    """Schema for training job configuration."""

    name: Optional[str] = None
    dataset_config: Dict[str, Any] = Field(default_factory=dict)
    model_configuration: Dict[str, Any] = Field(default_factory=dict)
    training_config: Dict[str, Any] = Field(default_factory=dict)


class TrainingJobResponse(BaseModel):
    """Schema for training job response."""

    job_id: str
    name: str
    status: str
    progress: int = Field(ge=0, le=100)
    current_epoch: int
    total_epochs: int
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    estimated_completion: Optional[datetime] = None
    error_message: Optional[str] = None
    metrics: Optional[Dict[str, Any]] = None
    checkpoint_path: Optional[str] = None
    final_model_path: Optional[str] = None


class TrainingJobListResponse(BaseModel):
    """Schema for training job list response."""

    jobs: List[TrainingJobResponse]


class TrainingLogsResponse(BaseModel):
    """Schema for training logs response."""

    logs: List[str]


class TrainingMetricsResponse(BaseModel):
    """Schema for training metrics response."""

    metrics: List[Dict[str, Any]]


# Error response schemas
class ErrorDetail(BaseModel):
    """Schema for error detail."""

    field: str
    message: str


class ErrorResponse(BaseModel):
    """Schema for error response."""

    error: Dict[str, Any]
