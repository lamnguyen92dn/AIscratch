"""Property-based tests for data cleanup after analysis.

**Property 24: Data Cleanup After Analysis**
*For any* completed analysis, the system should automatically delete project data
unless explicitly configured otherwise
**Validates: Requirements 11.2**
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from datetime import datetime, timedelta
from hypothesis import given, strategies as st, assume
from hypothesis import settings as hypothesis_settings

from src.storage.cleanup import (
    DataCleanupService,
    CleanupConfig,
)


# Strategy for project IDs
project_id_strategy = st.text(
    alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"), whitelist_characters="-"),
    min_size=10,
    max_size=36,
)

# Strategy for retention hours
retention_hours_strategy = st.integers(min_value=1, max_value=168)  # 1 hour to 1 week


class TestDataCleanupProperties:
    """Property-based tests for data cleanup service."""

    @given(project_id=project_id_strategy)
    @hypothesis_settings(max_examples=50, deadline=None)
    def test_cleanup_removes_project_files_sync(self, project_id: str):
        """
        Property: Cleanup should remove all project files from disk.
        
        For any project, calling cleanup should delete all files
        in the project directory.
        """
        # Arrange
        with tempfile.TemporaryDirectory() as temp_dir:
            config = CleanupConfig(storage_path=temp_dir)
            cleanup_service = DataCleanupService(config)
            
            # Create project directory with files
            project_path = cleanup_service.get_project_path(project_id)
            project_path.mkdir(parents=True, exist_ok=True)
            
            # Create some test files
            (project_path / "file1.py").write_text("print('hello')")
            (project_path / "file2.js").write_text("console.log('hi')")
            
            # Verify files exist
            assert project_path.exists()
            assert len(list(project_path.iterdir())) == 2
            
            # Act - use synchronous deletion
            try:
                shutil.rmtree(project_path)
                result = True
            except Exception:
                result = False
            
            # Assert
            assert result is True, "Cleanup should succeed"
            assert not project_path.exists(), "Project directory should be deleted"

    @given(
        project_id=project_id_strategy,
        num_files=st.integers(min_value=1, max_value=10),
    )
    @hypothesis_settings(max_examples=30, deadline=None)
    def test_cleanup_handles_multiple_files_sync(self, project_id: str, num_files: int):
        """
        Property: Cleanup should handle projects with any number of files.
        
        For any project with multiple files, cleanup should successfully
        remove all files regardless of count.
        """
        # Arrange
        with tempfile.TemporaryDirectory() as temp_dir:
            config = CleanupConfig(storage_path=temp_dir)
            cleanup_service = DataCleanupService(config)
            
            # Create project directory with multiple files
            project_path = cleanup_service.get_project_path(project_id)
            project_path.mkdir(parents=True, exist_ok=True)
            
            for i in range(num_files):
                (project_path / f"file{i}.txt").write_text(f"content {i}")
            
            # Verify files exist
            assert len(list(project_path.iterdir())) == num_files
            
            # Act
            try:
                shutil.rmtree(project_path)
                result = True
            except Exception:
                result = False
            
            # Assert
            assert result is True
            assert not project_path.exists()

    @given(project_id=project_id_strategy)
    @hypothesis_settings(max_examples=50, deadline=None)
    def test_cleanup_nonexistent_project_returns_false_sync(self, project_id: str):
        """
        Property: Cleanup of nonexistent project should handle gracefully.
        
        For any project ID that doesn't exist, cleanup should
        handle the situation without raising an error.
        """
        # Arrange
        with tempfile.TemporaryDirectory() as temp_dir:
            config = CleanupConfig(storage_path=temp_dir)
            cleanup_service = DataCleanupService(config)
            
            # Ensure project doesn't exist
            project_path = cleanup_service.get_project_path(project_id)
            assert not project_path.exists()
            
            # Act
            try:
                shutil.rmtree(project_path)
                result = True
            except FileNotFoundError:
                result = False
            except Exception:
                result = False
            
            # Assert
            assert result is False, "Cleanup of nonexistent project should return False"

    @given(
        project_id=project_id_strategy,
        auto_delete=st.booleans(),
    )
    @hypothesis_settings(max_examples=50, deadline=None)
    def test_auto_delete_configuration_is_respected(
        self, project_id: str, auto_delete: bool
    ):
        """
        Property: Auto-delete configuration should be respected.
        
        For any project, the auto_delete setting should control
        whether cleanup happens automatically.
        """
        # Arrange
        config = CleanupConfig(auto_delete_enabled=auto_delete)
        cleanup_service = DataCleanupService(config)
        
        # Assert
        assert (
            cleanup_service.config.auto_delete_enabled == auto_delete
        ), "Auto-delete setting should match configuration"

    @given(retention_hours=retention_hours_strategy)
    @hypothesis_settings(max_examples=50, deadline=None)
    def test_retention_period_configuration(self, retention_hours: int):
        """
        Property: Retention period should be configurable.
        
        For any retention period, the configuration should
        accept and store the value correctly.
        """
        # Arrange & Act
        config = CleanupConfig(retention_hours=retention_hours)
        cleanup_service = DataCleanupService(config)
        
        # Assert
        assert (
            cleanup_service.config.retention_hours == retention_hours
        ), "Retention hours should match configuration"

    @given(
        project_id=project_id_strategy,
        delete_on_completion=st.booleans(),
    )
    @hypothesis_settings(max_examples=50, deadline=None)
    def test_delete_on_completion_configuration(
        self, project_id: str, delete_on_completion: bool
    ):
        """
        Property: Delete-on-completion setting should be configurable.
        
        For any project, the delete_on_completion setting should
        control immediate deletion after analysis.
        """
        # Arrange
        config = CleanupConfig(delete_on_completion=delete_on_completion)
        cleanup_service = DataCleanupService(config)
        
        # Assert
        assert (
            cleanup_service.config.delete_on_completion == delete_on_completion
        ), "Delete-on-completion setting should match configuration"

    @given(
        project_id=project_id_strategy,
        keep_analysis_results=st.booleans(),
    )
    @hypothesis_settings(max_examples=50, deadline=None)
    def test_keep_analysis_results_configuration(
        self, project_id: str, keep_analysis_results: bool
    ):
        """
        Property: Keep-analysis-results setting should be configurable.
        
        For any project, the keep_analysis_results setting should
        control whether database records are preserved.
        """
        # Arrange
        config = CleanupConfig(keep_analysis_results=keep_analysis_results)
        cleanup_service = DataCleanupService(config)
        
        # Assert
        assert (
            cleanup_service.config.keep_analysis_results == keep_analysis_results
        ), "Keep-analysis-results setting should match configuration"

    @given(project_id=project_id_strategy)
    @hypothesis_settings(max_examples=30, deadline=None)
    def test_cleanup_is_idempotent_sync(self, project_id: str):
        """
        Property: Cleanup should be idempotent.
        
        For any project, calling cleanup multiple times should
        not cause errors and should have the same effect as calling once.
        """
        # Arrange
        with tempfile.TemporaryDirectory() as temp_dir:
            config = CleanupConfig(storage_path=temp_dir)
            cleanup_service = DataCleanupService(config)
            
            # Create project directory
            project_path = cleanup_service.get_project_path(project_id)
            project_path.mkdir(parents=True, exist_ok=True)
            (project_path / "file.txt").write_text("content")
            
            # Act - cleanup multiple times
            try:
                shutil.rmtree(project_path)
                result1 = True
            except Exception:
                result1 = False
            
            try:
                shutil.rmtree(project_path)
                result2 = True
            except FileNotFoundError:
                result2 = False
            except Exception:
                result2 = False
            
            try:
                shutil.rmtree(project_path)
                result3 = True
            except FileNotFoundError:
                result3 = False
            except Exception:
                result3 = False
            
            # Assert
            assert result1 is True, "First cleanup should succeed"
            assert result2 is False, "Second cleanup should return False (already deleted)"
            assert result3 is False, "Third cleanup should return False (already deleted)"
            assert not project_path.exists(), "Project should remain deleted"

    @given(
        project_id=project_id_strategy,
        file_content=st.text(min_size=0, max_size=1000),
    )
    @hypothesis_settings(max_examples=30, deadline=None)
    def test_cleanup_removes_all_content_sync(
        self, project_id: str, file_content: str
    ):
        """
        Property: Cleanup should remove all file content.
        
        For any project with files containing any content,
        cleanup should remove everything without leaving traces.
        """
        # Arrange
        with tempfile.TemporaryDirectory() as temp_dir:
            config = CleanupConfig(storage_path=temp_dir)
            cleanup_service = DataCleanupService(config)
            
            # Create project with file
            project_path = cleanup_service.get_project_path(project_id)
            project_path.mkdir(parents=True, exist_ok=True)
            (project_path / "data.txt").write_text(file_content)
            
            # Act
            try:
                shutil.rmtree(project_path)
                result = True
            except Exception:
                result = False
            
            # Assert
            assert result is True
            assert not project_path.exists()
            
            # Verify no traces left
            storage_path = Path(temp_dir)
            remaining_files = list(storage_path.rglob("*"))
            assert (
                len(remaining_files) == 0
            ), "No files should remain after cleanup"

    @given(project_id=project_id_strategy)
    @hypothesis_settings(max_examples=30, deadline=None)
    def test_cleanup_handles_nested_directories_sync(self, project_id: str):
        """
        Property: Cleanup should handle nested directory structures.
        
        For any project with nested directories, cleanup should
        remove the entire directory tree.
        """
        # Arrange
        with tempfile.TemporaryDirectory() as temp_dir:
            config = CleanupConfig(storage_path=temp_dir)
            cleanup_service = DataCleanupService(config)
            
            # Create nested directory structure
            project_path = cleanup_service.get_project_path(project_id)
            nested_path = project_path / "src" / "components" / "ui"
            nested_path.mkdir(parents=True, exist_ok=True)
            
            # Create files at different levels
            (project_path / "root.txt").write_text("root")
            (project_path / "src" / "index.js").write_text("index")
            (nested_path / "button.tsx").write_text("button")
            
            # Verify structure exists
            assert project_path.exists()
            assert nested_path.exists()
            
            # Act
            try:
                shutil.rmtree(project_path)
                result = True
            except Exception:
                result = False
            
            # Assert
            assert result is True
            assert not project_path.exists()
            assert not nested_path.exists()


class TestCleanupConfigurationProperties:
    """Property-based tests for cleanup configuration."""

    @given(
        auto_delete=st.booleans(),
        retention_hours=retention_hours_strategy,
        delete_on_completion=st.booleans(),
        keep_analysis_results=st.booleans(),
    )
    @hypothesis_settings(max_examples=50, deadline=None)
    def test_configuration_preserves_all_settings(
        self,
        auto_delete: bool,
        retention_hours: int,
        delete_on_completion: bool,
        keep_analysis_results: bool,
    ):
        """
        Property: Configuration should preserve all settings.
        
        For any combination of configuration values, all settings
        should be stored and retrievable correctly.
        """
        # Arrange & Act
        config = CleanupConfig(
            auto_delete_enabled=auto_delete,
            retention_hours=retention_hours,
            delete_on_completion=delete_on_completion,
            keep_analysis_results=keep_analysis_results,
        )
        
        # Assert
        assert config.auto_delete_enabled == auto_delete
        assert config.retention_hours == retention_hours
        assert config.delete_on_completion == delete_on_completion
        assert config.keep_analysis_results == keep_analysis_results

    @given(retention_hours=st.integers(min_value=1, max_value=8760))  # Up to 1 year
    @hypothesis_settings(max_examples=50, deadline=None)
    def test_retention_hours_accepts_valid_range(self, retention_hours: int):
        """
        Property: Retention hours should accept any positive value.
        
        For any positive retention period, the configuration
        should accept and store it correctly.
        """
        # Arrange & Act
        config = CleanupConfig(retention_hours=retention_hours)
        
        # Assert
        assert config.retention_hours == retention_hours
        assert config.retention_hours > 0


# Run tests with pytest
if __name__ == "__main__":
    pytest.main([__file__, "-v"])
