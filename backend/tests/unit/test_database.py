"""Unit tests for database models and operations."""

import pytest
import uuid
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from src.storage.database import (
    Base,
    Project,
    AnalysisResult,
    ModelVersion,
    Feedback,
    AuditLog,
    DatabaseManager,
)


@pytest.fixture
def db_engine():
    """Create in-memory SQLite database for testing."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)


@pytest.fixture
def db_session(db_engine):
    """Create database session for testing."""
    session = Session(bind=db_engine)
    yield session
    session.close()


class TestProjectModel:
    """Test Project model."""

    def test_create_project(self, db_session):
        """Test creating a project."""
        project = Project(
            id=str(uuid.uuid4()),
            name="Test Project",
            description="A test project",
            size_mb=10.5,
            files_count=42,
            languages=["python", "javascript"],
            status="uploaded",
        )
        
        db_session.add(project)
        db_session.commit()
        
        # Verify project was created
        retrieved = db_session.query(Project).filter_by(id=project.id).first()
        assert retrieved is not None
        assert retrieved.name == "Test Project"
        assert retrieved.size_mb == 10.5
        assert retrieved.files_count == 42
        assert "python" in retrieved.languages
        assert retrieved.status == "uploaded"

    def test_project_default_values(self, db_session):
        """Test project default values."""
        project = Project(
            id=str(uuid.uuid4()),
            name="Test Project",
            size_mb=10.5,
            files_count=42,
            languages=["python"],
        )
        
        db_session.add(project)
        db_session.commit()
        
        retrieved = db_session.query(Project).filter_by(id=project.id).first()
        assert retrieved.status == "uploaded"
        assert retrieved.auto_delete is True
        assert retrieved.created_at is not None
        assert retrieved.updated_at is not None

    def test_project_soft_delete(self, db_session):
        """Test project soft delete."""
        project = Project(
            id=str(uuid.uuid4()),
            name="Test Project",
            size_mb=10.5,
            files_count=42,
            languages=["python"],
        )
        
        db_session.add(project)
        db_session.commit()
        
        # Soft delete
        project.deleted_at = datetime.utcnow()
        db_session.commit()
        
        retrieved = db_session.query(Project).filter_by(id=project.id).first()
        assert retrieved.deleted_at is not None


class TestAnalysisResultModel:
    """Test AnalysisResult model."""

    def test_create_analysis_result(self, db_session):
        """Test creating an analysis result."""
        # Create project first
        project = Project(
            id=str(uuid.uuid4()),
            name="Test Project",
            size_mb=10.5,
            files_count=42,
            languages=["python"],
        )
        db_session.add(project)
        db_session.commit()
        
        # Create analysis result
        analysis = AnalysisResult(
            id=str(uuid.uuid4()),
            project_id=project.id,
            status="completed",
            confidence_threshold=0.7,
            total_files_analyzed=42,
            total_errors_found=15,
            critical_count=2,
            high_count=5,
            medium_count=6,
            low_count=2,
        )
        
        db_session.add(analysis)
        db_session.commit()
        
        # Verify analysis was created
        retrieved = db_session.query(AnalysisResult).filter_by(id=analysis.id).first()
        assert retrieved is not None
        assert retrieved.project_id == project.id
        assert retrieved.status == "completed"
        assert retrieved.total_errors_found == 15
        assert retrieved.critical_count == 2

    def test_analysis_result_relationship(self, db_session):
        """Test analysis result relationship with project."""
        # Create project
        project = Project(
            id=str(uuid.uuid4()),
            name="Test Project",
            size_mb=10.5,
            files_count=42,
            languages=["python"],
        )
        db_session.add(project)
        db_session.commit()
        
        # Create analysis result
        analysis = AnalysisResult(
            id=str(uuid.uuid4()),
            project_id=project.id,
            status="completed",
        )
        db_session.add(analysis)
        db_session.commit()
        
        # Test relationship
        retrieved_project = db_session.query(Project).filter_by(id=project.id).first()
        assert len(retrieved_project.analyses) == 1
        assert retrieved_project.analyses[0].id == analysis.id

    def test_analysis_cascade_delete(self, db_session):
        """Test cascade delete when project is deleted."""
        # Create project and analysis
        project = Project(
            id=str(uuid.uuid4()),
            name="Test Project",
            size_mb=10.5,
            files_count=42,
            languages=["python"],
        )
        db_session.add(project)
        db_session.commit()
        
        analysis = AnalysisResult(
            id=str(uuid.uuid4()),
            project_id=project.id,
            status="completed",
        )
        db_session.add(analysis)
        db_session.commit()
        
        analysis_id = analysis.id
        
        # Delete project
        db_session.delete(project)
        db_session.commit()
        
        # Verify analysis was also deleted
        retrieved = db_session.query(AnalysisResult).filter_by(id=analysis_id).first()
        assert retrieved is None


class TestModelVersionModel:
    """Test ModelVersion model."""

    def test_create_model_version(self, db_session):
        """Test creating a model version."""
        model_version = ModelVersion(
            id=str(uuid.uuid4()),
            version="1.0.0",
            name="Initial Model",
            architecture="GNN+Transformer",
            accuracy=0.95,
            false_positive_rate=0.20,
            is_active=True,
        )
        
        db_session.add(model_version)
        db_session.commit()
        
        # Verify model version was created
        retrieved = db_session.query(ModelVersion).filter_by(id=model_version.id).first()
        assert retrieved is not None
        assert retrieved.version == "1.0.0"
        assert retrieved.accuracy == 0.95
        assert retrieved.is_active is True

    def test_model_version_unique_constraint(self, db_session):
        """Test unique constraint on version."""
        model1 = ModelVersion(
            id=str(uuid.uuid4()),
            version="1.0.0",
            name="Model 1",
        )
        db_session.add(model1)
        db_session.commit()
        
        # Try to create another model with same version
        model2 = ModelVersion(
            id=str(uuid.uuid4()),
            version="1.0.0",
            name="Model 2",
        )
        db_session.add(model2)
        
        with pytest.raises(Exception):  # Should raise integrity error
            db_session.commit()


class TestFeedbackModel:
    """Test Feedback model."""

    def test_create_feedback(self, db_session):
        """Test creating feedback."""
        # Create project and analysis
        project = Project(
            id=str(uuid.uuid4()),
            name="Test Project",
            size_mb=10.5,
            files_count=42,
            languages=["python"],
        )
        db_session.add(project)
        db_session.commit()
        
        analysis = AnalysisResult(
            id=str(uuid.uuid4()),
            project_id=project.id,
            status="completed",
        )
        db_session.add(analysis)
        db_session.commit()
        
        # Create feedback
        feedback = Feedback(
            id=str(uuid.uuid4()),
            analysis_id=analysis.id,
            error_id=str(uuid.uuid4()),
            error_type="syntax_error",
            rating=5,
            is_true_positive=True,
            comment="Correctly identified syntax error",
        )
        
        db_session.add(feedback)
        db_session.commit()
        
        # Verify feedback was created
        retrieved = db_session.query(Feedback).filter_by(id=feedback.id).first()
        assert retrieved is not None
        assert retrieved.rating == 5
        assert retrieved.is_true_positive is True
        assert retrieved.error_type == "syntax_error"

    def test_feedback_rating_range(self, db_session):
        """Test feedback rating is within valid range."""
        # Create project and analysis
        project = Project(
            id=str(uuid.uuid4()),
            name="Test Project",
            size_mb=10.5,
            files_count=42,
            languages=["python"],
        )
        db_session.add(project)
        db_session.commit()
        
        analysis = AnalysisResult(
            id=str(uuid.uuid4()),
            project_id=project.id,
            status="completed",
        )
        db_session.add(analysis)
        db_session.commit()
        
        # Test valid ratings
        for rating in [1, 2, 3, 4, 5]:
            feedback = Feedback(
                id=str(uuid.uuid4()),
                analysis_id=analysis.id,
                error_id=str(uuid.uuid4()),
                error_type="syntax_error",
                rating=rating,
            )
            db_session.add(feedback)
        
        db_session.commit()
        
        # Verify all feedbacks were created
        count = db_session.query(Feedback).filter_by(analysis_id=analysis.id).count()
        assert count == 5


class TestAuditLogModel:
    """Test AuditLog model."""

    def test_create_audit_log(self, db_session):
        """Test creating an audit log entry."""
        audit_log = AuditLog(
            id=str(uuid.uuid4()),
            operation="project_upload",
            resource_type="project",
            resource_id=str(uuid.uuid4()),
            user_id="user123",
            ip_address="192.168.1.1",
            method="POST",
            endpoint="/api/v1/projects/upload",
            status_code=201,
            duration_ms=150,
        )
        
        db_session.add(audit_log)
        db_session.commit()
        
        # Verify audit log was created
        retrieved = db_session.query(AuditLog).filter_by(id=audit_log.id).first()
        assert retrieved is not None
        assert retrieved.operation == "project_upload"
        assert retrieved.resource_type == "project"
        assert retrieved.status_code == 201
        assert retrieved.duration_ms == 150

    def test_audit_log_with_json_data(self, db_session):
        """Test audit log with JSON request/response data."""
        audit_log = AuditLog(
            id=str(uuid.uuid4()),
            operation="analysis_start",
            resource_type="analysis",
            request_data={"confidence_threshold": 0.7},
            response_data={"analysis_id": "abc123", "status": "queued"},
            extra_metadata={"source": "web_ui", "version": "1.0.0"},
        )
        
        db_session.add(audit_log)
        db_session.commit()
        
        # Verify JSON data was stored correctly
        retrieved = db_session.query(AuditLog).filter_by(id=audit_log.id).first()
        assert retrieved.request_data["confidence_threshold"] == 0.7
        assert retrieved.response_data["status"] == "queued"
        assert retrieved.extra_metadata["source"] == "web_ui"


class TestDatabaseManager:
    """Test DatabaseManager class."""

    def test_database_manager_initialization(self):
        """Test database manager initialization."""
        db_manager = DatabaseManager()
        assert db_manager.database_url is not None
        assert "postgresql://" in db_manager.database_url

    def test_get_async_database_url(self):
        """Test async database URL generation."""
        db_manager = DatabaseManager()
        async_url = db_manager.get_async_database_url()
        assert "postgresql+asyncpg://" in async_url

    def test_database_url_from_env(self, monkeypatch):
        """Test database URL construction from environment variables."""
        monkeypatch.setenv("DB_HOST", "testhost")
        monkeypatch.setenv("DB_PORT", "5433")
        monkeypatch.setenv("DB_NAME", "testdb")
        monkeypatch.setenv("DB_USER", "testuser")
        monkeypatch.setenv("DB_PASSWORD", "testpass")
        
        db_manager = DatabaseManager()
        expected_url = "postgresql://testuser:testpass@testhost:5433/testdb"
        assert db_manager.database_url == expected_url
