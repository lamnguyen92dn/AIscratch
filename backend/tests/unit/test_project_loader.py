"""
Unit tests for ProjectLoader module.

Tests cover:
- ZIP file loading
- Folder loading
- File filtering
- Size validation
- Error handling
"""

import os
import tempfile
import zipfile
from pathlib import Path
import pytest

from src.core.project_loader import (
    ProjectLoader,
    ProjectTooLargeError,
    CODE_EXTENSIONS,
)
from src.models.project import ProjectStructure, CodeFile


class TestProjectLoader:
    """Test suite for ProjectLoader class."""
    
    @pytest.fixture
    def loader(self):
        """Create a ProjectLoader instance."""
        return ProjectLoader()
    
    @pytest.fixture
    def temp_project_dir(self, tmp_path):
        """Create a temporary project directory with sample files."""
        # Create Python file
        python_file = tmp_path / "main.py"
        python_file.write_text("print('Hello, World!')")
        
        # Create JavaScript file
        js_file = tmp_path / "app.js"
        js_file.write_text("console.log('Hello');")
        
        # Create subdirectory with more files
        src_dir = tmp_path / "src"
        src_dir.mkdir()
        
        utils_file = src_dir / "utils.py"
        utils_file.write_text("def add(a, b):\n    return a + b")
        
        # Create non-code file (should be ignored)
        readme = tmp_path / "README.md"
        readme.write_text("# Project README")
        
        # Create excluded directory (should be ignored)
        node_modules = tmp_path / "node_modules"
        node_modules.mkdir()
        dep_file = node_modules / "dep.js"
        dep_file.write_text("// dependency")
        
        return tmp_path
    
    @pytest.fixture
    def temp_zip_file(self, temp_project_dir, tmp_path):
        """Create a temporary ZIP file from project directory."""
        zip_path = tmp_path / "project.zip"
        
        with zipfile.ZipFile(zip_path, 'w') as zipf:
            for root, dirs, files in os.walk(temp_project_dir):
                # Skip node_modules
                if 'node_modules' in root:
                    continue
                    
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, temp_project_dir)
                    zipf.write(file_path, arcname)
        
        return zip_path
    
    def test_load_folder_project_success(self, loader, temp_project_dir):
        """Test loading a valid project from folder."""
        project = loader.load_folder_project(str(temp_project_dir), "test-project")
        
        assert isinstance(project, ProjectStructure)
        assert project.name == "test-project"
        assert len(project.files) == 3  # main.py, app.js, utils.py
        assert project.languages == {'python', 'javascript'}
        assert project.size_mb > 0
        assert project.metadata['source_type'] == 'folder'
        assert project.metadata['total_files'] == 3
    
    def test_load_folder_project_default_name(self, loader, temp_project_dir):
        """Test loading project with default name from folder name."""
        project = loader.load_folder_project(str(temp_project_dir))
        
        assert project.name == temp_project_dir.name
    
    def test_load_folder_project_filters_non_code_files(self, loader, temp_project_dir):
        """Test that non-code files are filtered out."""
        project = loader.load_folder_project(str(temp_project_dir))
        
        # Should not include README.md
        file_paths = [f.path for f in project.files]
        assert not any('README' in path for path in file_paths)
    
    def test_load_folder_project_excludes_directories(self, loader, temp_project_dir):
        """Test that excluded directories are not scanned."""
        project = loader.load_folder_project(str(temp_project_dir))
        
        # Should not include files from node_modules
        file_paths = [f.path for f in project.files]
        assert not any('node_modules' in path for path in file_paths)
    
    def test_load_folder_project_nonexistent(self, loader):
        """Test loading from non-existent folder raises error."""
        with pytest.raises(FileNotFoundError):
            loader.load_folder_project("/nonexistent/path")
    
    def test_load_folder_project_not_directory(self, loader, tmp_path):
        """Test loading from file instead of directory raises error."""
        file_path = tmp_path / "file.txt"
        file_path.write_text("content")
        
        with pytest.raises(NotADirectoryError):
            loader.load_folder_project(str(file_path))
    
    def test_load_zip_project_success(self, loader, temp_zip_file):
        """Test loading a valid project from ZIP file."""
        project = loader.load_zip_project(str(temp_zip_file), "zip-project")
        
        assert isinstance(project, ProjectStructure)
        assert project.name == "zip-project"
        assert len(project.files) >= 3  # At least main.py, app.js, utils.py
        assert 'python' in project.languages
        assert 'javascript' in project.languages
    
    def test_load_zip_project_default_name(self, loader, temp_zip_file):
        """Test loading ZIP with default name from filename."""
        project = loader.load_zip_project(str(temp_zip_file))
        
        assert project.name == "project"  # From project.zip
    
    def test_load_zip_project_nonexistent(self, loader):
        """Test loading from non-existent ZIP raises error."""
        with pytest.raises(FileNotFoundError):
            loader.load_zip_project("/nonexistent/file.zip")
    
    def test_load_zip_project_invalid_zip(self, loader, tmp_path):
        """Test loading from invalid ZIP file raises error."""
        invalid_zip = tmp_path / "invalid.zip"
        invalid_zip.write_text("not a zip file")
        
        with pytest.raises(zipfile.BadZipFile):
            loader.load_zip_project(str(invalid_zip))
    
    def test_load_zip_project_cleanup(self, loader, temp_zip_file):
        """Test that temporary directories are cleaned up."""
        project = loader.load_zip_project(str(temp_zip_file))
        
        # Verify temp directory was created
        assert len(loader._temp_dirs) == 1
        temp_dir = loader._temp_dirs[0]
        assert os.path.exists(temp_dir)
        
        # Cleanup
        loader.cleanup()
        
        # Verify temp directory was removed
        assert not os.path.exists(temp_dir)
        assert len(loader._temp_dirs) == 0
    
    def test_context_manager_cleanup(self, temp_zip_file):
        """Test that context manager cleans up temporary directories."""
        with ProjectLoader() as loader:
            project = loader.load_zip_project(str(temp_zip_file))
            temp_dir = loader._temp_dirs[0]
            assert os.path.exists(temp_dir)
        
        # After context exit, temp dir should be cleaned up
        assert not os.path.exists(temp_dir)
    
    def test_is_code_file(self, loader):
        """Test code file detection."""
        assert loader._is_code_file("main.py") is True
        assert loader._is_code_file("app.js") is True
        assert loader._is_code_file("Component.tsx") is True
        assert loader._is_code_file("Main.java") is True
        assert loader._is_code_file("program.cpp") is True
        
        assert loader._is_code_file("README.md") is False
        assert loader._is_code_file("config.json") is False
        assert loader._is_code_file("data.txt") is False
        assert loader._is_code_file(".gitignore") is False
    
    def test_detect_language(self, loader):
        """Test language detection from file extension."""
        assert loader._detect_language("main.py") == "python"
        assert loader._detect_language("app.js") == "javascript"
        assert loader._detect_language("App.jsx") == "javascript"
        assert loader._detect_language("component.ts") == "typescript"
        assert loader._detect_language("Component.tsx") == "typescript"
        assert loader._detect_language("Main.java") == "java"
        assert loader._detect_language("program.cpp") == "cpp"
        assert loader._detect_language("code.c") == "c"
        assert loader._detect_language("App.cs") == "csharp"
        assert loader._detect_language("main.go") == "go"
        assert loader._detect_language("lib.rs") == "rust"
        assert loader._detect_language("index.php") == "php"
        assert loader._detect_language("script.rb") == "ruby"
        
        assert loader._detect_language("unknown.xyz") == "unknown"
    
    def test_filter_code_files(self, loader):
        """Test filtering code files from mixed list."""
        files = [
            "main.py",
            "app.js",
            "README.md",
            "config.json",
            "utils.ts",
            "data.txt",
            "Main.java"
        ]
        
        code_files = loader.filter_code_files(files)
        
        assert len(code_files) == 4
        assert "main.py" in code_files
        assert "app.js" in code_files
        assert "utils.ts" in code_files
        assert "Main.java" in code_files
        assert "README.md" not in code_files
        assert "config.json" not in code_files
    
    def test_validate_project_size_valid(self, loader):
        """Test size validation for valid project."""
        assert loader.validate_project_size(100.0) is True
        assert loader.validate_project_size(500.0) is True
    
    def test_validate_project_size_warning(self, loader, caplog):
        """Test size validation issues warning for large projects."""
        import logging
        caplog.set_level(logging.WARNING)
        
        # Size above warning threshold (1GB) but below max (10GB)
        assert loader.validate_project_size(2000.0) is True
        
        # Check warning was logged
        assert "exceeds warning threshold" in caplog.text
    
    def test_validate_project_size_too_large(self, loader):
        """Test size validation raises error for oversized projects."""
        # Size above maximum (10GB)
        with pytest.raises(ProjectTooLargeError) as exc_info:
            loader.validate_project_size(15000.0)
        
        assert "exceeds maximum limit" in str(exc_info.value)
    
    def test_validate_project_size_custom_limits(self):
        """Test size validation with custom limits."""
        loader = ProjectLoader(max_size_mb=100.0, warn_size_mb=50.0)
        
        # Below warning threshold
        assert loader.validate_project_size(30.0) is True
        
        # Above max threshold
        with pytest.raises(ProjectTooLargeError):
            loader.validate_project_size(150.0)
    
    def test_code_file_content_preserved(self, loader, temp_project_dir):
        """Test that file content is correctly read and preserved."""
        project = loader.load_folder_project(str(temp_project_dir))
        
        # Find main.py
        main_py = next(f for f in project.files if f.path == "main.py")
        assert main_py.content == "print('Hello, World!')"
        assert main_py.language == "python"
        
        # Find app.js
        app_js = next(f for f in project.files if f.path == "app.js")
        assert app_js.content == "console.log('Hello');"
        assert app_js.language == "javascript"
    
    def test_nested_directory_structure(self, loader, tmp_path):
        """Test loading project with nested directory structure."""
        # Create nested structure
        (tmp_path / "src" / "core").mkdir(parents=True)
        (tmp_path / "src" / "utils").mkdir(parents=True)
        (tmp_path / "tests").mkdir()
        
        (tmp_path / "src" / "main.py").write_text("# main")
        (tmp_path / "src" / "core" / "engine.py").write_text("# engine")
        (tmp_path / "src" / "utils" / "helpers.py").write_text("# helpers")
        (tmp_path / "tests" / "test_main.py").write_text("# test")
        
        project = loader.load_folder_project(str(tmp_path))
        
        assert len(project.files) == 4
        
        # Check relative paths are correct
        paths = {f.path for f in project.files}
        assert "src/main.py" in paths or "src\\main.py" in paths
        assert any("core" in p and "engine.py" in p for p in paths)
        assert any("utils" in p and "helpers.py" in p for p in paths)
        assert any("test_main.py" in p for p in paths)
    
    def test_empty_project(self, loader, tmp_path):
        """Test loading empty project (no code files)."""
        project = loader.load_folder_project(str(tmp_path), "empty-project")
        
        assert project.name == "empty-project"
        assert len(project.files) == 0
        assert len(project.languages) == 0
        assert project.size_mb == 0.0
    
    def test_multiple_languages(self, loader, tmp_path):
        """Test project with multiple programming languages."""
        (tmp_path / "main.py").write_text("# python")
        (tmp_path / "app.js").write_text("// javascript")
        (tmp_path / "Main.java").write_text("// java")
        (tmp_path / "program.cpp").write_text("// cpp")
        (tmp_path / "main.go").write_text("// go")
        (tmp_path / "lib.rs").write_text("// rust")
        
        project = loader.load_folder_project(str(tmp_path))
        
        assert len(project.files) == 6
        assert project.languages == {'python', 'javascript', 'java', 'cpp', 'go', 'rust'}
    
    def test_unicode_content(self, loader, tmp_path):
        """Test handling files with unicode content."""
        unicode_file = tmp_path / "unicode.py"
        unicode_file.write_text("# 你好世界 🌍\nprint('Hello')", encoding='utf-8')
        
        project = loader.load_folder_project(str(tmp_path))
        
        assert len(project.files) == 1
        assert "你好世界" in project.files[0].content
        assert "🌍" in project.files[0].content
    
    def test_file_read_error_handling(self, loader, tmp_path, monkeypatch):
        """Test graceful handling of file read errors."""
        (tmp_path / "good.py").write_text("# good file")
        (tmp_path / "bad.py").write_text("# this will fail to read")
        
        # Mock open to raise error for bad.py
        original_open = open
        
        def mock_open(file, *args, **kwargs):
            if 'bad.py' in str(file):
                raise PermissionError("Access denied")
            return original_open(file, *args, **kwargs)
        
        monkeypatch.setattr("builtins.open", mock_open)
        
        # Should still load good.py and skip bad.py
        project = loader.load_folder_project(str(tmp_path))
        
        assert len(project.files) == 1
        assert project.files[0].path == "good.py"
    
    def test_case_insensitive_extensions(self, loader):
        """Test that file extensions are case-insensitive."""
        assert loader._is_code_file("Main.PY") is True
        assert loader._is_code_file("App.JS") is True
        assert loader._is_code_file("Component.TSX") is True
        
        assert loader._detect_language("Main.PY") == "python"
        assert loader._detect_language("App.JS") == "javascript"
    
    def test_metadata_completeness(self, loader, temp_project_dir):
        """Test that metadata contains all expected fields."""
        project = loader.load_folder_project(str(temp_project_dir), "test")
        
        assert 'source_type' in project.metadata
        assert 'source_path' in project.metadata
        assert 'total_files' in project.metadata
        assert 'total_size_bytes' in project.metadata
        
        assert project.metadata['source_type'] == 'folder'
        assert project.metadata['total_files'] == len(project.files)
        assert project.metadata['total_size_bytes'] > 0


class TestCodeExtensions:
    """Test code extension mappings."""
    
    def test_all_extensions_lowercase(self):
        """Test that all extension keys are lowercase."""
        for ext in CODE_EXTENSIONS.keys():
            assert ext == ext.lower(), f"Extension {ext} should be lowercase"
    
    def test_all_extensions_start_with_dot(self):
        """Test that all extensions start with a dot."""
        for ext in CODE_EXTENSIONS.keys():
            assert ext.startswith('.'), f"Extension {ext} should start with '.'"
    
    def test_common_languages_supported(self):
        """Test that common programming languages are supported."""
        required_languages = {
            'python', 'javascript', 'typescript', 'java', 'cpp',
            'c', 'csharp', 'go', 'rust', 'php', 'ruby'
        }
        
        supported_languages = set(CODE_EXTENSIONS.values())
        
        for lang in required_languages:
            assert lang in supported_languages, f"Language {lang} should be supported"
