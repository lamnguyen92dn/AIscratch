"""Database models and connection management for PostgreSQL."""

import os
from datetime import datetime
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager

from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    DateTime,
    Text,
    JSON,
    Boolean,
    ForeignKey,
    Index,
    create_engine,
)
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base, relationship, Session
from sqlalchemy.pool import NullPool

# Base class for all models
Base = declarative_base()


class Project(Base):
    """Project metadata table."""

    __tablename__ = "projects"

    id = Column(String(36), primary_key=True)  # UUID
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    size_mb = Column(Float, nullable=False)
    files_count = Column(Integer, nullable=False)
    languages = Column(JSON, nullable=False)  # List of languages
    status = Column(
        String(50), nullable=False, default="uploaded"
    )  # uploaded, analyzing, completed, failed
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(
        DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    deleted_at = Column(DateTime, nullable=True)  # Soft delete
    auto_delete = Column(Boolean, nullable=False, default=True)
    extra_metadata = Column(JSON, nullable=True)  # Additional metadata

    # Relationships
    analyses = relationship("AnalysisResult", back_populates="project", cascade="all, delete-orphan")

    # Indexes
    __table_args__ = (
        Index("idx_project_status", "status"),
        Index("idx_project_created_at", "created_at"),
        Index("idx_project_deleted_at", "deleted_at"),
    )

    def __repr__(self):
        return f"<Project(id={self.id}, name={self.name}, status={self.status})>"


class AnalysisResult(Base):
    """Analysis results table."""

    __tablename__ = "analysis_results"

    id = Column(String(36), primary_key=True)  # UUID
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    model_version_id = Column(String(36), ForeignKey("model_versions.id"), nullable=True)
    
    status = Column(
        String(50), nullable=False, default="queued"
    )  # queued, running, completed, failed, cancelled
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    duration_seconds = Column(Integer, nullable=True)
    
    # Analysis configuration
    confidence_threshold = Column(Float, nullable=False, default=0.5)
    max_analysis_time = Column(Integer, nullable=True)  # seconds
    
    # Results summary
    total_files_analyzed = Column(Integer, nullable=True)
    total_lines_analyzed = Column(Integer, nullable=True)
    total_errors_found = Column(Integer, nullable=True)
    critical_count = Column(Integer, nullable=True, default=0)
    high_count = Column(Integer, nullable=True, default=0)
    medium_count = Column(Integer, nullable=True, default=0)
    low_count = Column(Integer, nullable=True, default=0)
    
    # Performance metrics
    false_positive_estimate = Column(Float, nullable=True)
    accuracy_estimate = Column(Float, nullable=True)
    
    # Detailed results (stored as JSON)
    errors = Column(JSON, nullable=True)  # List of detected errors
    quality_metrics = Column(JSON, nullable=True)  # Quality metrics
    file_analysis = Column(JSON, nullable=True)  # Per-file analysis
    
    # Error information
    error_message = Column(Text, nullable=True)
    error_traceback = Column(Text, nullable=True)
    
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(
        DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    project = relationship("Project", back_populates="analyses")
    model_version = relationship("ModelVersion", back_populates="analyses")
    feedbacks = relationship("Feedback", back_populates="analysis", cascade="all, delete-orphan")

    # Indexes
    __table_args__ = (
        Index("idx_analysis_project_id", "project_id"),
        Index("idx_analysis_status", "status"),
        Index("idx_analysis_created_at", "created_at"),
        Index("idx_analysis_model_version", "model_version_id"),
    )

    def __repr__(self):
        return f"<AnalysisResult(id={self.id}, project_id={self.project_id}, status={self.status})>"


class ModelVersion(Base):
    """Model versions table for tracking ML model history."""

    __tablename__ = "model_versions"

    id = Column(String(36), primary_key=True)  # UUID
    version = Column(String(50), nullable=False, unique=True)  # e.g., "1.0.0", "1.1.0"
    name = Column(String(255), nullable=True)
    description = Column(Text, nullable=True)
    
    # Model metadata
    architecture = Column(String(100), nullable=True)  # e.g., "GNN+Transformer"
    parameters_count = Column(Integer, nullable=True)
    model_size_mb = Column(Float, nullable=True)
    
    # Training information
    training_dataset_size = Column(Integer, nullable=True)
    training_duration_hours = Column(Float, nullable=True)
    training_config = Column(JSON, nullable=True)
    
    # Performance metrics
    accuracy = Column(Float, nullable=True)
    precision = Column(Float, nullable=True)
    recall = Column(Float, nullable=True)
    f1_score = Column(Float, nullable=True)
    false_positive_rate = Column(Float, nullable=True)
    
    # Resource usage metrics
    vram_usage_gb = Column(Float, nullable=True)
    inference_time_ms = Column(Float, nullable=True)
    
    # Per-error-type metrics
    syntax_error_accuracy = Column(Float, nullable=True)
    semantic_error_accuracy = Column(Float, nullable=True)
    security_vulnerability_accuracy = Column(Float, nullable=True)
    performance_issue_accuracy = Column(Float, nullable=True)
    
    # Status
    is_active = Column(Boolean, nullable=False, default=False)
    is_production = Column(Boolean, nullable=False, default=False)
    
    # File paths
    model_path = Column(String(500), nullable=True)
    checkpoint_path = Column(String(500), nullable=True)
    
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    created_by = Column(String(255), nullable=True)
    
    # Relationships
    analyses = relationship("AnalysisResult", back_populates="model_version")

    # Indexes
    __table_args__ = (
        Index("idx_model_version", "version"),
        Index("idx_model_is_active", "is_active"),
        Index("idx_model_is_production", "is_production"),
        Index("idx_model_created_at", "created_at"),
    )

    def __repr__(self):
        return f"<ModelVersion(id={self.id}, version={self.version}, is_active={self.is_active})>"


class Feedback(Base):
    """User feedback table for continuous learning."""

    __tablename__ = "feedback"

    id = Column(String(36), primary_key=True)  # UUID
    analysis_id = Column(
        String(36), ForeignKey("analysis_results.id", ondelete="CASCADE"), nullable=False
    )
    
    # Error identification
    error_id = Column(String(36), nullable=False)  # ID of the specific error
    error_type = Column(String(100), nullable=False)
    
    # Feedback details
    rating = Column(Integer, nullable=False)  # 1-5 scale
    is_true_positive = Column(Boolean, nullable=True)  # True if error is real
    is_false_positive = Column(Boolean, nullable=True)  # True if error is false alarm
    
    # Additional feedback
    comment = Column(Text, nullable=True)
    suggested_fix = Column(Text, nullable=True)
    
    # User information (optional, for tracking)
    user_id = Column(String(255), nullable=True)
    user_email = Column(String(255), nullable=True)
    
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationships
    analysis = relationship("AnalysisResult", back_populates="feedbacks")

    # Indexes
    __table_args__ = (
        Index("idx_feedback_analysis_id", "analysis_id"),
        Index("idx_feedback_error_type", "error_type"),
        Index("idx_feedback_rating", "rating"),
        Index("idx_feedback_created_at", "created_at"),
    )

    def __repr__(self):
        return f"<Feedback(id={self.id}, error_id={self.error_id}, rating={self.rating})>"


class AuditLog(Base):
    """Audit log table for tracking all data access operations."""

    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True)  # UUID
    
    # Operation details
    operation = Column(String(100), nullable=False)  # e.g., "project_upload", "analysis_start"
    resource_type = Column(String(100), nullable=False)  # e.g., "project", "analysis"
    resource_id = Column(String(36), nullable=True)
    
    # User information
    user_id = Column(String(255), nullable=True)
    user_email = Column(String(255), nullable=True)
    ip_address = Column(String(45), nullable=True)  # IPv6 compatible
    
    # Request details
    method = Column(String(10), nullable=True)  # HTTP method
    endpoint = Column(String(500), nullable=True)
    request_data = Column(JSON, nullable=True)
    
    # Response details
    status_code = Column(Integer, nullable=True)
    response_data = Column(JSON, nullable=True)
    
    # Timing
    duration_ms = Column(Integer, nullable=True)
    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Additional metadata
    extra_metadata = Column(JSON, nullable=True)

    # Indexes
    __table_args__ = (
        Index("idx_audit_operation", "operation"),
        Index("idx_audit_resource_type", "resource_type"),
        Index("idx_audit_resource_id", "resource_id"),
        Index("idx_audit_user_id", "user_id"),
        Index("idx_audit_timestamp", "timestamp"),
    )

    def __repr__(self):
        return f"<AuditLog(id={self.id}, operation={self.operation}, timestamp={self.timestamp})>"


class TrainingJob(Base):
    """Training job table for tracking model training jobs."""

    __tablename__ = "training_jobs"

    id = Column(String(36), primary_key=True)  # Job ID
    name = Column(String(255), nullable=False)
    
    # Configuration (stored as JSON)
    dataset_config = Column(JSON, nullable=False)
    model_config = Column(JSON, nullable=False)
    training_config = Column(JSON, nullable=False)
    
    # Status
    status = Column(
        String(50), nullable=False, default="queued"
    )  # queued, running, completed, failed, cancelled
    progress = Column(Integer, nullable=False, default=0)  # 0-100
    current_epoch = Column(Integer, nullable=False, default=0)
    total_epochs = Column(Integer, nullable=False)
    
    # Timing
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    estimated_completion = Column(DateTime, nullable=True)
    
    # Error information
    error_message = Column(Text, nullable=True)
    error_traceback = Column(Text, nullable=True)
    
    # Paths
    checkpoint_path = Column(String(500), nullable=True)
    final_model_path = Column(String(500), nullable=True)
    
    # Metrics history (stored as JSON array)
    metrics_history = Column(JSON, nullable=True)
    
    # Logs (stored as JSON array)
    logs = Column(JSON, nullable=True)
    
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(
        DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Indexes
    __table_args__ = (
        Index("idx_training_job_status", "status"),
        Index("idx_training_job_created_at", "created_at"),
        Index("idx_training_job_started_at", "started_at"),
    )

    def __repr__(self):
        return f"<TrainingJob(id={self.id}, name={self.name}, status={self.status})>"


# Database connection management
class DatabaseManager:
    """Manages database connections and sessions."""

    def __init__(self, database_url: Optional[str] = None):
        """Initialize database manager.
        
        Args:
            database_url: Database connection URL. If None, reads from environment.
        """
        self.database_url = database_url or self._get_database_url()
        self.engine = None
        self.async_engine = None
        self.session_factory = None
        self.async_session_factory = None

    def _get_database_url(self) -> str:
        """Get database URL from environment variables."""
        # First try DATABASE_URL (used in Docker)
        database_url = os.getenv("DATABASE_URL")
        if database_url:
            return database_url
        
        # Fallback to individual environment variables
        db_host = os.getenv("DB_HOST", "localhost")
        db_port = os.getenv("DB_PORT", "5432")
        db_name = os.getenv("DB_NAME", "ai_code_analyzer")
        db_user = os.getenv("DB_USER", "analyzer")
        db_password = os.getenv("DB_PASSWORD", "analyzer_password")
        
        return f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"

    def get_async_database_url(self) -> str:
        """Get async database URL (using asyncpg driver)."""
        return self.database_url.replace("postgresql://", "postgresql+asyncpg://")

    def initialize(self):
        """Initialize database engines and session factories."""
        # Synchronous engine for migrations
        self.engine = create_engine(
            self.database_url,
            pool_pre_ping=True,
            echo=False,
        )
        
        # Async engine for application
        self.async_engine = create_async_engine(
            self.get_async_database_url(),
            pool_pre_ping=True,
            echo=False,
        )
        
        # Session factories
        self.session_factory = Session(bind=self.engine)
        self.async_session_factory = async_sessionmaker(
            self.async_engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )

    def create_tables(self):
        """Create all tables (for development/testing only)."""
        if self.engine is None:
            self.initialize()
        Base.metadata.create_all(bind=self.engine)

    def drop_tables(self):
        """Drop all tables (for development/testing only)."""
        if self.engine is None:
            self.initialize()
        Base.metadata.drop_all(bind=self.engine)

    @asynccontextmanager
    async def get_session(self):
        """Get async database session context manager."""
        if self.async_session_factory is None:
            self.initialize()
        
        async with self.async_session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()

    async def close(self):
        """Close database connections."""
        if self.async_engine:
            await self.async_engine.dispose()
        if self.engine:
            self.engine.dispose()


# Global database manager instance
db_manager = DatabaseManager()


# Dependency for FastAPI
async def get_db() -> AsyncSession:
    """FastAPI dependency for getting database session."""
    async with db_manager.get_session() as session:
        yield session
