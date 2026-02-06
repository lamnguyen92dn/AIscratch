"""Data cleanup service for automatic deletion of project data after analysis."""

import os
import shutil
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from pathlib import Path
import logging

from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from .database import Project, AnalysisResult, db_manager

logger = logging.getLogger(__name__)


class CleanupConfig:
    """Configuration for data cleanup service."""

    def __init__(
        self,
        auto_delete_enabled: bool = True,
        retention_hours: int = 24,
        cleanup_interval_hours: int = 1,
        delete_on_completion: bool = True,
        keep_analysis_results: bool = True,
        storage_path: Optional[str] = None,
    ):
        """Initialize cleanup configuration.
        
        Args:
            auto_delete_enabled: Whether auto-delete is enabled globally.
            retention_hours: Hours to retain data after analysis completion.
            cleanup_interval_hours: Hours between cleanup runs.
            delete_on_completion: Delete immediately after analysis completion.
            keep_analysis_results: Keep analysis results in database (only delete files).
            storage_path: Path to project storage directory.
        """
        self.auto_delete_enabled = auto_delete_enabled
        self.retention_hours = retention_hours
        self.cleanup_interval_hours = cleanup_interval_hours
        self.delete_on_completion = delete_on_completion
        self.keep_analysis_results = keep_analysis_results
        self.storage_path = storage_path or self._get_storage_path()

    def _get_storage_path(self) -> str:
        """Get storage path from environment or use default."""
        return os.getenv("PROJECT_STORAGE_PATH", "./data/projects")


class DataCleanupService:
    """Service for cleaning up project data after analysis."""

    def __init__(self, config: Optional[CleanupConfig] = None):
        """Initialize cleanup service.
        
        Args:
            config: Cleanup configuration. If None, uses default config.
        """
        self.config = config or CleanupConfig()
        self._ensure_storage_path()

    def _ensure_storage_path(self):
        """Ensure storage path exists."""
        Path(self.config.storage_path).mkdir(parents=True, exist_ok=True)

    def get_project_path(self, project_id: str) -> Path:
        """Get path to project directory.
        
        Args:
            project_id: Project identifier.
            
        Returns:
            Path to project directory.
        """
        return Path(self.config.storage_path) / project_id

    async def cleanup_project_files(self, project_id: str) -> bool:
        """Delete project files from disk.
        
        Args:
            project_id: Project identifier.
            
        Returns:
            True if successful, False otherwise.
        """
        try:
            project_path = self.get_project_path(project_id)
            
            if project_path.exists():
                shutil.rmtree(project_path)
                logger.info(f"Deleted project files for {project_id}")
                return True
            else:
                logger.warning(f"Project path not found: {project_path}")
                return False
                
        except Exception as e:
            logger.error(f"Error deleting project files for {project_id}: {e}")
            return False

    async def cleanup_project_data(
        self,
        project_id: str,
        session: AsyncSession,
        delete_database_records: bool = False,
    ) -> Dict[str, bool]:
        """Clean up all project data.
        
        Args:
            project_id: Project identifier.
            session: Database session.
            delete_database_records: Whether to delete database records.
            
        Returns:
            Dictionary with cleanup results.
        """
        results = {
            "files_deleted": False,
            "database_deleted": False,
            "cache_cleared": False,
        }
        
        # Delete files
        results["files_deleted"] = await self.cleanup_project_files(project_id)
        
        # Delete database records if requested
        if delete_database_records:
            try:
                # Soft delete project
                stmt = select(Project).where(Project.id == project_id)
                result = await session.execute(stmt)
                project = result.scalar_one_or_none()
                
                if project:
                    project.deleted_at = datetime.utcnow()
                    await session.commit()
                    results["database_deleted"] = True
                    logger.info(f"Soft deleted project {project_id} from database")
                    
            except Exception as e:
                logger.error(f"Error deleting project from database: {e}")
                await session.rollback()
        
        # Clear cache (import here to avoid circular dependency)
        try:
            from .cache import cache_manager, CacheKeyBuilder
            
            # Delete all cache keys for this project
            pattern = f"*{project_id}*"
            deleted_count = await cache_manager.delete_pattern(pattern)
            results["cache_cleared"] = deleted_count > 0
            logger.info(f"Cleared {deleted_count} cache entries for project {project_id}")
            
        except Exception as e:
            logger.error(f"Error clearing cache for project {project_id}: {e}")
        
        return results

    async def cleanup_completed_analysis(
        self,
        analysis_id: str,
        session: AsyncSession,
    ) -> bool:
        """Clean up data after analysis completion.
        
        Args:
            analysis_id: Analysis identifier.
            session: Database session.
            
        Returns:
            True if successful, False otherwise.
        """
        try:
            # Get analysis and project
            stmt = select(AnalysisResult).where(AnalysisResult.id == analysis_id)
            result = await session.execute(stmt)
            analysis = result.scalar_one_or_none()
            
            if not analysis:
                logger.warning(f"Analysis not found: {analysis_id}")
                return False
            
            # Get project
            stmt = select(Project).where(Project.id == analysis.project_id)
            result = await session.execute(stmt)
            project = result.scalar_one_or_none()
            
            if not project:
                logger.warning(f"Project not found: {analysis.project_id}")
                return False
            
            # Check if auto-delete is enabled for this project
            if not project.auto_delete:
                logger.info(f"Auto-delete disabled for project {project.id}")
                return False
            
            # Check if we should delete immediately
            if self.config.delete_on_completion:
                logger.info(f"Deleting project {project.id} after analysis completion")
                results = await self.cleanup_project_data(
                    project.id,
                    session,
                    delete_database_records=not self.config.keep_analysis_results,
                )
                return results["files_deleted"]
            
            return True
            
        except Exception as e:
            logger.error(f"Error cleaning up after analysis {analysis_id}: {e}")
            return False

    async def cleanup_expired_projects(self, session: AsyncSession) -> int:
        """Clean up projects that have exceeded retention period.
        
        Args:
            session: Database session.
            
        Returns:
            Number of projects cleaned up.
        """
        if not self.config.auto_delete_enabled:
            logger.info("Auto-delete is disabled")
            return 0
        
        try:
            # Calculate expiration time
            expiration_time = datetime.utcnow() - timedelta(
                hours=self.config.retention_hours
            )
            
            # Find expired projects with completed analyses
            stmt = (
                select(Project)
                .join(AnalysisResult)
                .where(
                    and_(
                        Project.auto_delete == True,
                        Project.deleted_at.is_(None),
                        AnalysisResult.status == "completed",
                        AnalysisResult.completed_at < expiration_time,
                    )
                )
            )
            
            result = await session.execute(stmt)
            expired_projects = result.scalars().all()
            
            cleaned_count = 0
            for project in expired_projects:
                logger.info(
                    f"Cleaning up expired project {project.id} "
                    f"(completed at {project.analyses[0].completed_at})"
                )
                
                results = await self.cleanup_project_data(
                    project.id,
                    session,
                    delete_database_records=not self.config.keep_analysis_results,
                )
                
                if results["files_deleted"]:
                    cleaned_count += 1
            
            logger.info(f"Cleaned up {cleaned_count} expired projects")
            return cleaned_count
            
        except Exception as e:
            logger.error(f"Error cleaning up expired projects: {e}")
            return 0

    async def cleanup_failed_projects(
        self,
        session: AsyncSession,
        max_age_hours: int = 24,
    ) -> int:
        """Clean up projects with failed analyses.
        
        Args:
            session: Database session.
            max_age_hours: Maximum age in hours for failed projects.
            
        Returns:
            Number of projects cleaned up.
        """
        try:
            # Calculate cutoff time
            cutoff_time = datetime.utcnow() - timedelta(hours=max_age_hours)
            
            # Find failed projects
            stmt = (
                select(Project)
                .join(AnalysisResult)
                .where(
                    and_(
                        Project.deleted_at.is_(None),
                        AnalysisResult.status == "failed",
                        AnalysisResult.created_at < cutoff_time,
                    )
                )
            )
            
            result = await session.execute(stmt)
            failed_projects = result.scalars().all()
            
            cleaned_count = 0
            for project in failed_projects:
                logger.info(f"Cleaning up failed project {project.id}")
                
                results = await self.cleanup_project_data(
                    project.id,
                    session,
                    delete_database_records=False,  # Keep records for debugging
                )
                
                if results["files_deleted"]:
                    cleaned_count += 1
            
            logger.info(f"Cleaned up {cleaned_count} failed projects")
            return cleaned_count
            
        except Exception as e:
            logger.error(f"Error cleaning up failed projects: {e}")
            return 0

    async def get_cleanup_stats(self, session: AsyncSession) -> Dict[str, Any]:
        """Get statistics about cleanup operations.
        
        Args:
            session: Database session.
            
        Returns:
            Dictionary with cleanup statistics.
        """
        try:
            # Count projects by status
            stmt = select(Project).where(Project.deleted_at.is_(None))
            result = await session.execute(stmt)
            active_projects = len(result.scalars().all())
            
            stmt = select(Project).where(Project.deleted_at.is_not(None))
            result = await session.execute(stmt)
            deleted_projects = len(result.scalars().all())
            
            # Count projects eligible for cleanup
            expiration_time = datetime.utcnow() - timedelta(
                hours=self.config.retention_hours
            )
            
            stmt = (
                select(Project)
                .join(AnalysisResult)
                .where(
                    and_(
                        Project.auto_delete == True,
                        Project.deleted_at.is_(None),
                        AnalysisResult.status == "completed",
                        AnalysisResult.completed_at < expiration_time,
                    )
                )
            )
            
            result = await session.execute(stmt)
            eligible_for_cleanup = len(result.scalars().all())
            
            # Calculate storage usage
            storage_path = Path(self.config.storage_path)
            total_size_mb = 0
            if storage_path.exists():
                for item in storage_path.rglob("*"):
                    if item.is_file():
                        total_size_mb += item.stat().st_size / (1024 * 1024)
            
            return {
                "active_projects": active_projects,
                "deleted_projects": deleted_projects,
                "eligible_for_cleanup": eligible_for_cleanup,
                "storage_size_mb": round(total_size_mb, 2),
                "retention_hours": self.config.retention_hours,
                "auto_delete_enabled": self.config.auto_delete_enabled,
            }
            
        except Exception as e:
            logger.error(f"Error getting cleanup stats: {e}")
            return {}


# Global cleanup service instance
cleanup_service = DataCleanupService()


def get_cleanup_service() -> DataCleanupService:
    """Get global cleanup service instance."""
    return cleanup_service
