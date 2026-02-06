"""
Unit tests for project data models.

Tests the ProjectStructure and CodeFile Pydantic models.
"""

import pytest
from pydantic import ValidationError

from src.models.project import CodeFile, ProjectStructure


class TestCodeFile:
    """Test CodeFile model."""
    
    def test_create_valid_code_file(self):
        """Test creating a valid CodeFile."""
        code_file = CodeFile(
            path="src/main.py",
            language="python",
            content="print('Hello, World!')"
        )
        
        assert code_file.path == "src/main.py"
        assert code_file.language == "python"
        assert code_file.content == "print('Hello, World!')"
        assert code_file.ast is None
        assert code_file.features is None
    
    def test_code_file_with_ast_and_features(self):
        """Test CodeFile with AST and features."""
        code_file = CodeFile(
            path="src/utils.js",
            language="javascript",
            content="console.log('test');",
            ast={"type": "Program", "body": []},
            features={"complexity": 1, "loc": 1}
        )
        
        assert code_file.ast == {"type": "Program", "body": []}
        assert code_file.features == {"complexity": 1, "loc": 1}
    
    def test_code_file_language_normalized(self):
        """Test that language is normalized to lowercase."""
        code_file = CodeFile(
            path="Main.java",
            language="JAVA",
            content="public class Main {}"
        )
        
        assert code_file.language == "java"
    
    def test_code_file_empty_path_fails(self):
        """Test that empty path raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            CodeFile(
                path="",
                language="python",
                content="print('test')"
            )
        
        assert "Path must not be empty" in str(exc_info.value)
    
    def test_code_file_empty_language_fails(self):
        """Test that empty language raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            CodeFile(
                path="test.py",
                language="",
                content="print('test')"
            )
        
        assert "Language must not be empty" in str(exc_info.value)
    
    def test_code_file_serialization(self):
        """Test CodeFile JSON serialization."""
        code_file = CodeFile(
            path="src/main.py",
            language="python",
            content="print('Hello')"
        )
        
        json_data = code_file.model_dump()
        
        assert json_data["path"] == "src/main.py"
        assert json_data["language"] == "python"
        assert json_data["content"] == "print('Hello')"
        assert json_data["ast"] is None
        assert json_data["features"] is None
    
    def test_code_file_deserialization(self):
        """Test CodeFile JSON deserialization."""
        json_data = {
            "path": "src/test.py",
            "language": "python",
            "content": "def test(): pass"
        }
        
        code_file = CodeFile(**json_data)
        
        assert code_file.path == "src/test.py"
        assert code_file.language == "python"
        assert code_file.content == "def test(): pass"


class TestProjectStructure:
    """Test ProjectStructure model."""
    
    def test_create_valid_project(self):
        """Test creating a valid ProjectStructure."""
        project = ProjectStructure(
            name="my-project",
            files=[
                CodeFile(
                    path="src/main.py",
                    language="python",
                    content="print('Hello')"
                )
            ],
            languages={"python"},
            size_mb=0.5,
            metadata={"description": "Test project"}
        )
        
        assert project.name == "my-project"
        assert len(project.files) == 1
        assert project.languages == {"python"}
        assert project.size_mb == 0.5
        assert project.metadata["description"] == "Test project"
    
    def test_project_with_multiple_languages(self):
        """Test project with multiple programming languages."""
        project = ProjectStructure(
            name="multi-lang-project",
            files=[
                CodeFile(path="main.py", language="python", content="print('test')"),
                CodeFile(path="app.js", language="javascript", content="console.log('test')"),
                CodeFile(path="Main.java", language="java", content="public class Main {}")
            ],
            languages={"python", "javascript", "java"},
            size_mb=2.5
        )
        
        assert len(project.files) == 3
        assert project.languages == {"python", "javascript", "java"}
    
    def test_project_empty_name_fails(self):
        """Test that empty project name raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            ProjectStructure(
                name="",
                files=[],
                languages=set(),
                size_mb=0.0
            )
        
        assert "Project name must not be empty" in str(exc_info.value)
    
    def test_project_negative_size_fails(self):
        """Test that negative size raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            ProjectStructure(
                name="test-project",
                files=[],
                languages=set(),
                size_mb=-1.0
            )
        
        # Pydantic v2 generates different error messages
        assert "greater than or equal to 0" in str(exc_info.value)
    
    def test_project_size_exceeds_limit_fails(self):
        """Test that size exceeding limit raises validation error."""
        with pytest.raises(ValidationError) as exc_info:
            ProjectStructure(
                name="huge-project",
                files=[],
                languages=set(),
                size_mb=15000.0  # 15GB, exceeds 10GB limit
            )
        
        assert "exceeds maximum limit" in str(exc_info.value)
    
    def test_project_default_values(self):
        """Test ProjectStructure with default values."""
        project = ProjectStructure(
            name="minimal-project",
            size_mb=0.1
        )
        
        assert project.files == []
        assert project.languages == set()
        assert project.metadata == {}
    
    def test_project_serialization(self):
        """Test ProjectStructure JSON serialization."""
        project = ProjectStructure(
            name="test-project",
            files=[
                CodeFile(path="main.py", language="python", content="print('test')")
            ],
            languages={"python"},
            size_mb=0.5,
            metadata={"version": "1.0"}
        )
        
        json_data = project.model_dump()
        
        assert json_data["name"] == "test-project"
        assert len(json_data["files"]) == 1
        assert "python" in json_data["languages"]
        assert json_data["size_mb"] == 0.5
        assert json_data["metadata"]["version"] == "1.0"
    
    def test_project_deserialization(self):
        """Test ProjectStructure JSON deserialization."""
        json_data = {
            "name": "deserialized-project",
            "files": [
                {
                    "path": "src/app.js",
                    "language": "javascript",
                    "content": "console.log('test');"
                }
            ],
            "languages": ["javascript"],
            "size_mb": 1.2,
            "metadata": {"author": "test"}
        }
        
        project = ProjectStructure(**json_data)
        
        assert project.name == "deserialized-project"
        assert len(project.files) == 1
        assert project.files[0].language == "javascript"
        assert "javascript" in project.languages
        assert project.size_mb == 1.2
        assert project.metadata["author"] == "test"
    
    def test_project_with_empty_files_list(self):
        """Test project with no files."""
        project = ProjectStructure(
            name="empty-project",
            files=[],
            languages=set(),
            size_mb=0.0
        )
        
        assert len(project.files) == 0
        assert len(project.languages) == 0
