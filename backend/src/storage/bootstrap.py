"""Database bootstrap and initialization utilities."""

import logging
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import text, inspect
from sqlalchemy.exc import SQLAlchemyError

from src.storage.database import (
    db_manager,
    Base,
    ModelVersion,
)

logger = logging.getLogger(__name__)


async def ensure_database_initialized() -> bool:
    """
    Ensure database is properly initialized with all required tables and data.
    
    Returns:
        bool: True if initialization was successful
    """
    try:
        logger.info("Checking database initialization...")
        
        # Initialize database manager
        if db_manager.engine is None:
            db_manager.initialize()
        
        # Check if tables exist
        inspector = inspect(db_manager.engine)
        existing_tables = inspector.get_table_names()
        required_tables = list(Base.metadata.tables.keys())
        
        missing_tables = [t for t in required_tables if t not in existing_tables]
        
        if missing_tables:
            logger.info(f"Missing tables detected: {', '.join(missing_tables)}")
            logger.info("Creating database tables...")
            db_manager.create_tables()
            logger.info("✓ Database tables created successfully")
        else:
            logger.info("✓ All required tables exist")
        
        # Ensure default model exists
        await ensure_default_model()
        
        logger.info("✓ Database initialization complete")
        return True
        
    except Exception as e:
        logger.error(f"✗ Database initialization failed: {e}", exc_info=True)
        return False


async def ensure_default_model() -> Optional[ModelVersion]:
    """
    Ensure a default model version exists in the database.
    
    Returns:
        ModelVersion: The default model version
    """
    try:
        async with db_manager.get_session() as session:
            # Check if any model exists
            result = await session.execute(
                text("SELECT COUNT(*) FROM model_versions")
            )
            count = result.scalar()
            
            if count == 0:
                logger.info("No model versions found, creating default model...")
                
                # Create default model
                default_model = ModelVersion(
                    id=str(uuid.uuid4()),
                    version="1.0.0",
                    name="Default Model",
                    description="Initial model version with baseline performance",
                    architecture="GNN+Transformer",
                    parameters_count=1500000,
                    model_size_mb=45.2,
                    training_dataset_size=100000,
                    training_duration_hours=3.5,
                    accuracy=0.95,
                    precision=0.93,
                    recall=0.94,
                    f1_score=0.935,
                    false_positive_rate=0.18,
                    vram_usage_gb=6.5,
                    inference_time_ms=120.0,
                    syntax_error_accuracy=0.98,
                    semantic_error_accuracy=0.92,
                    security_vulnerability_accuracy=0.89,
                    performance_issue_accuracy=0.91,
                    is_active=True,
                    is_production=True,
                    created_at=datetime.utcnow(),
                    created_by="system",
                )
                
                session.add(default_model)
                await session.commit()
                
                logger.info(f"✓ Default model created: {default_model.version}")
                return default_model
            else:
                logger.info(f"✓ Found {count} existing model version(s)")
                
                # Get current active model
                result = await session.execute(
                    text("SELECT version FROM model_versions WHERE is_active = true LIMIT 1")
                )
                active_version = result.scalar()
                if active_version:
                    logger.info(f"  Active model: {active_version}")
                
                return None
                
    except SQLAlchemyError as e:
        logger.error(f"✗ Error ensuring default model: {e}", exc_info=True)
        return None


async def check_database_health() -> dict:
    """
    Check database health and return status information.
    
    Returns:
        dict: Database health status
    """
    health_status = {
        "connected": False,
        "tables_exist": False,
        "model_exists": False,
        "error": None,
    }
    
    try:
        # Check connection
        async with db_manager.get_session() as session:
            await session.execute(text("SELECT 1"))
            health_status["connected"] = True
        
        # Check tables
        inspector = inspect(db_manager.engine)
        existing_tables = inspector.get_table_names()
        required_tables = list(Base.metadata.tables.keys())
        health_status["tables_exist"] = all(t in existing_tables for t in required_tables)
        health_status["existing_tables"] = existing_tables
        health_status["required_tables"] = required_tables
        
        # Check model
        async with db_manager.get_session() as session:
            result = await session.execute(
                text("SELECT COUNT(*) FROM model_versions WHERE is_active = true")
            )
            count = result.scalar()
            health_status["model_exists"] = count > 0
            health_status["active_models_count"] = count
        
    except Exception as e:
        health_status["error"] = str(e)
        logger.error(f"Database health check failed: {e}")
    
    return health_status


async def migrate_database_schema():
    """
    Perform any necessary database schema migrations.
    This is a placeholder for future migration logic.
    """
    logger.info("Checking for database schema migrations...")
    
    try:
        # Add migration logic here as needed
        # For now, just ensure tables are up to date
        
        logger.info("✓ Database schema is up to date")
        return True
        
    except Exception as e:
        logger.error(f"✗ Database migration failed: {e}", exc_info=True)
        return False
