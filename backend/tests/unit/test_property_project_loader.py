"""
Property-based tests for ProjectLoader module using Hypothesis.

**Validates: Requirements 1.1, 1.2, 1.3, 1.4**

These tests verify universal properties that should hold for all valid inputs:
- Property 1: Project Loading Completeness - All code files are loaded
- All code files in a project are loaded (no files missed)
- Non-code files are correctly filtered out
- Excluded directories are properly skipped
- File content is preserved accurately
- Language detection is consistent
"""

import os
import tempfile
import zipfile
from pathlib import Path
from typing import List, Dict, Set
import pytest
from hypothesis import given, strategies as st, assume, settings, HealthCheck
from hypothesis.stateful import RuleBasedStateMachine, rule, precondition, invariant

from src.core.project_loader import (
    ProjectLoader,
    ProjectTooLargeError,
    CODE_EXTENSIONS,
    EXCLUDE_PATTERNS,
)
from src.models.project import ProjectStructure, CodeFile


# Strategy for generating valid file extensions
code_extensions = st.sampled_from(list(CODE_EXTENSIONS.keys()))
non_code_extensions = st.sampled_from(['.txt', '.md', '.json', '.xml', '.yaml', '.yml', '.ini', '.cfg'])

# Strategy for generating valid filenames
valid_filename_chars = st.text(
    alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='_-'
    ),
    min_size=1,
    max_size=20
)

@st.composite
def code_filename(draw):
    """Generate a valid code filename."""
    name = draw(valid_filename_chars)
    ext = draw(code_extensions)
    return f"{name}{ext}"

@st.composite
def non_code_filename(draw):
    """Generate a non-code filename."""
    name = draw(valid_filename_chars)
    ext = draw(non_code_extensions)
    return f"{name}{ext}"

@st.composite
def directory_name(draw):
    """Generate a valid directory name."""
    return draw(valid_filename_chars)

@st.composite
def excluded_directory_name(draw):
    """Generate an excluded directory name."""
    return draw(st.sampled_from(list(EXCLUDE_PATTERNS)))

# Strategy for file content (exclude \r to avoid line ending normalization issues)
file_content = st.text(
    alphabet=st.characters(
        blacklist_categories=('Cs',),  # Exclude surrogates
        blacklist_characters='\x00\r'  # Exclude null bytes and carriage returns
    ),
    min_size=0,
    max_size=1000
)

@st.composite
def project_structure(draw, max_files=20, max_depth=3):
    """
    Generate a random project structure.
    
    Returns a dict mapping relative paths to content.
    """
    files = {}
    num_code_files = draw(st.integers(min_value=1, max_value=max_files))
    num_non_code_files = draw(st.integers(min_value=0, max_value=5))
    
    # Generate code files with unique names
    generated_code_files = 0
    attempts = 0
    max_attempts = num_code_files * 10
    
    while generated_code_files < num_code_files and attempts < max_attempts:
        filename = draw(code_filename())
        content = draw(file_content)
        
        # Optionally put in subdirectory (use ASCII-only for compatibility)
        if draw(st.booleans()) and max_depth > 0:
            depth = draw(st.integers(min_value=1, max_value=max_depth))
            # Use simple ASCII directory names that are NOT in EXCLUDE_PATTERNS
            dirs = []
            for _ in range(depth):
                dir_name = draw(st.text(
                    alphabet='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_',
                    min_size=1,
                    max_size=8
                ))
                # Ensure directory name is not in EXCLUDE_PATTERNS
                while dir_name in EXCLUDE_PATTERNS or dir_name.startswith('.'):
                    dir_name = draw(st.text(
                        alphabet='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_',
                        min_size=1,
                        max_size=8
                    ))
                dirs.append(dir_name)
            path = os.path.join(*dirs, filename)
        else:
            path = filename
        
        # Ensure unique paths
        if path not in files:
            files[path] = content
            generated_code_files += 1
        
        attempts += 1
    
    # Generate non-code files
    for _ in range(num_non_code_files):
        filename = draw(non_code_filename())
        content = draw(file_content)
        
        if filename not in files:
            files[filename] = content
    
    return files


class TestProjectLoaderProperties:
    """Property-based tests for ProjectLoader."""
    
    @pytest.fixture
    def loader(self):
        """Create a ProjectLoader instance."""
        return ProjectLoader()
    
    def create_project_on_disk(self, tmp_path: Path, files: Dict[str, str]) -> Path:
        """
        Create a project structure on disk.
        
        Args:
            tmp_path: Temporary directory path
            files: Dict mapping relative paths to content
        
        Returns:
            Path to the created project directory
        """
        # Create unique project directory for each test case
        import uuid
        project_dir = tmp_path / f"test_project_{uuid.uuid4().hex[:8]}"
        project_dir.mkdir(exist_ok=True, parents=True)
        
        for rel_path, content in files.items():
            file_path = project_dir / rel_path
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(content, encoding='utf-8')
        
        return project_dir
    
    @given(files=project_structure(max_files=15, max_depth=2))
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_all_code_files_loaded(self, loader, tmp_path, files):
        """
        **Property 1: Project Loading Completeness**
        
        All code files in a project directory are loaded, and no code files are missed.
        
        **Validates: Requirements 1.1, 1.2, 1.3**
        """
        # Create project on disk
        project_dir = self.create_project_on_disk(tmp_path, files)
        
        # Load project
        project = loader.load_folder_project(str(project_dir))
        
        # Count expected code files
        expected_code_files = set()
        for rel_path in files.keys():
            filename = os.path.basename(rel_path)
            if loader._is_code_file(filename):
                expected_code_files.add(rel_path)
        
        # Get loaded file paths (normalize path separators)
        loaded_paths = set()
        for code_file in project.files:
            # Normalize path separators for comparison
            normalized_path = code_file.path.replace('\\', '/')
            loaded_paths.add(normalized_path)
        
        # Normalize expected paths too
        expected_normalized = {p.replace('\\', '/') for p in expected_code_files}
        
        # On case-insensitive filesystems (macOS, Windows), normalize case for comparison
        import platform
        if platform.system() in ['Darwin', 'Windows']:
            loaded_paths_lower = {p.lower() for p in loaded_paths}
            expected_normalized_lower = {p.lower() for p in expected_normalized}
            
            # Property: All code files should be loaded (case-insensitive)
            assert loaded_paths_lower == expected_normalized_lower, (
                f"Mismatch in loaded files.\n"
                f"Expected: {expected_normalized}\n"
                f"Loaded: {loaded_paths}\n"
                f"Missing: {expected_normalized_lower - loaded_paths_lower}\n"
                f"Extra: {loaded_paths_lower - expected_normalized_lower}"
            )
        else:
            # Property: All code files should be loaded (case-sensitive)
            assert loaded_paths == expected_normalized, (
                f"Mismatch in loaded files.\n"
                f"Expected: {expected_normalized}\n"
                f"Loaded: {loaded_paths}\n"
                f"Missing: {expected_normalized - loaded_paths}\n"
                f"Extra: {loaded_paths - expected_normalized}"
            )
    
    @given(files=project_structure(max_files=15, max_depth=2))
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_non_code_files_filtered(self, loader, tmp_path, files):
        """
        **Property 1: Project Loading Completeness**
        
        Non-code files are correctly filtered out and not included in the loaded project.
        
        **Validates: Requirements 1.4**
        """
        # Create project on disk
        project_dir = self.create_project_on_disk(tmp_path, files)
        
        # Load project
        project = loader.load_folder_project(str(project_dir))
        
        # Property: No non-code files should be loaded
        for code_file in project.files:
            filename = os.path.basename(code_file.path)
            assert loader._is_code_file(filename), (
                f"Non-code file was loaded: {code_file.path}"
            )
    
    @given(files=project_structure(max_files=15, max_depth=2))
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_content_preservation(self, loader, tmp_path, files):
        """
        **Property 1: Project Loading Completeness**
        
        File content is preserved accurately during loading.
        
        **Validates: Requirements 1.1, 1.2**
        """
        # Create project on disk
        project_dir = self.create_project_on_disk(tmp_path, files)
        
        # Load project
        project = loader.load_folder_project(str(project_dir))
        
        # Create a mapping of loaded files
        loaded_files = {
            code_file.path.replace('\\', '/'): code_file.content
            for code_file in project.files
        }
        
        # Property: Content should match for all code files
        for rel_path, expected_content in files.items():
            filename = os.path.basename(rel_path)
            if loader._is_code_file(filename):
                normalized_path = rel_path.replace('\\', '/')
                assert normalized_path in loaded_files, (
                    f"Code file not loaded: {normalized_path}"
                )
                actual_content = loaded_files[normalized_path]
                assert actual_content == expected_content, (
                    f"Content mismatch for {normalized_path}.\n"
                    f"Expected: {expected_content[:100]}...\n"
                    f"Actual: {actual_content[:100]}..."
                )
    
    @given(files=project_structure(max_files=15, max_depth=2))
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_language_detection_consistency(self, loader, tmp_path, files):
        """
        **Property 1: Project Loading Completeness**
        
        Language detection is consistent with file extensions.
        
        **Validates: Requirements 1.3**
        """
        # Create project on disk
        project_dir = self.create_project_on_disk(tmp_path, files)
        
        # Load project
        project = loader.load_folder_project(str(project_dir))
        
        # Property: Language should match extension for all files
        for code_file in project.files:
            filename = os.path.basename(code_file.path)
            ext = Path(filename).suffix.lower()
            expected_language = CODE_EXTENSIONS.get(ext, 'unknown')
            
            assert code_file.language == expected_language, (
                f"Language mismatch for {code_file.path}.\n"
                f"Extension: {ext}\n"
                f"Expected: {expected_language}\n"
                f"Actual: {code_file.language}"
            )
    
    @given(files=project_structure(max_files=15, max_depth=2))
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_languages_set_correctness(self, loader, tmp_path, files):
        """
        **Property 1: Project Loading Completeness**
        
        The languages set contains exactly the languages of all loaded files.
        
        **Validates: Requirements 1.3**
        """
        # Create project on disk
        project_dir = self.create_project_on_disk(tmp_path, files)
        
        # Load project
        project = loader.load_folder_project(str(project_dir))
        
        # Calculate expected languages
        expected_languages = {code_file.language for code_file in project.files}
        
        # Property: Languages set should match
        assert project.languages == expected_languages, (
            f"Languages set mismatch.\n"
            f"Expected: {expected_languages}\n"
            f"Actual: {project.languages}"
        )
    
    @given(
        files=project_structure(max_files=10, max_depth=2),
        excluded_dir=excluded_directory_name()
    )
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_excluded_directories_skipped(self, loader, tmp_path, files, excluded_dir):
        """
        **Property 1: Project Loading Completeness**
        
        Files in excluded directories (node_modules, .git, etc.) are not loaded.
        
        **Validates: Requirements 1.2, 1.4**
        """
        # Create project on disk
        project_dir = self.create_project_on_disk(tmp_path, files)
        
        # Add files in excluded directory
        excluded_path = project_dir / excluded_dir
        excluded_path.mkdir(exist_ok=True)
        excluded_file = excluded_path / "excluded.py"
        excluded_file.write_text("# This should be excluded")
        
        # Load project
        project = loader.load_folder_project(str(project_dir))
        
        # Property: No files from excluded directories should be loaded
        for code_file in project.files:
            path_parts = code_file.path.split(os.sep)
            assert excluded_dir not in path_parts, (
                f"File from excluded directory was loaded: {code_file.path}"
            )
    
    @given(files=project_structure(max_files=15, max_depth=2))
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_zip_folder_equivalence(self, loader, tmp_path, files):
        """
        **Property 1: Project Loading Completeness**
        
        Loading from ZIP should produce the same result as loading from folder.
        
        **Validates: Requirements 1.1, 1.2**
        """
        # Create project on disk
        project_dir = self.create_project_on_disk(tmp_path, files)
        
        # Load from folder
        folder_project = loader.load_folder_project(str(project_dir), "test")
        
        # Create ZIP file
        zip_path = tmp_path / "project.zip"
        with zipfile.ZipFile(zip_path, 'w') as zipf:
            for root, dirs, filenames in os.walk(project_dir):
                for filename in filenames:
                    file_path = os.path.join(root, filename)
                    arcname = os.path.relpath(file_path, project_dir)
                    zipf.write(file_path, arcname)
        
        # Load from ZIP
        zip_project = loader.load_zip_project(str(zip_path), "test")
        
        # Property: Both should have same files and content
        folder_files = {
            (f.path.replace('\\', '/'), f.content, f.language)
            for f in folder_project.files
        }
        zip_files = {
            (f.path.replace('\\', '/'), f.content, f.language)
            for f in zip_project.files
        }
        
        assert folder_files == zip_files, (
            f"ZIP and folder loading produced different results.\n"
            f"Folder files: {len(folder_files)}\n"
            f"ZIP files: {len(zip_files)}\n"
            f"Difference: {folder_files.symmetric_difference(zip_files)}"
        )
        
        # Cleanup temp directories from ZIP extraction
        loader.cleanup()
    
    @given(files=project_structure(max_files=15, max_depth=2))
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_size_calculation_accuracy(self, loader, tmp_path, files):
        """
        **Property 1: Project Loading Completeness**
        
        Project size calculation is accurate based on file contents.
        
        **Validates: Requirements 1.1, 1.2**
        """
        # Create project on disk
        project_dir = self.create_project_on_disk(tmp_path, files)
        
        # Load project
        project = loader.load_folder_project(str(project_dir))
        
        # Calculate expected size
        expected_size_bytes = sum(
            len(code_file.content.encode('utf-8'))
            for code_file in project.files
        )
        expected_size_mb = expected_size_bytes / (1024 * 1024)
        
        # Property: Size should match (within floating point tolerance)
        assert abs(project.size_mb - expected_size_mb) < 0.001, (
            f"Size calculation mismatch.\n"
            f"Expected: {expected_size_mb:.6f} MB\n"
            f"Actual: {project.size_mb:.6f} MB"
        )
        
        # Property: Metadata should also match
        assert project.metadata['total_size_bytes'] == expected_size_bytes, (
            f"Metadata size mismatch.\n"
            f"Expected: {expected_size_bytes} bytes\n"
            f"Actual: {project.metadata['total_size_bytes']} bytes"
        )
    
    @given(files=project_structure(max_files=15, max_depth=2))
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_metadata_completeness(self, loader, tmp_path, files):
        """
        **Property 1: Project Loading Completeness**
        
        Metadata contains all required fields with correct values.
        
        **Validates: Requirements 1.1, 1.2**
        """
        # Create project on disk
        project_dir = self.create_project_on_disk(tmp_path, files)
        
        # Load project
        project = loader.load_folder_project(str(project_dir))
        
        # Property: All required metadata fields should be present
        required_fields = {'source_type', 'source_path', 'total_files', 'total_size_bytes'}
        assert required_fields.issubset(project.metadata.keys()), (
            f"Missing metadata fields: {required_fields - project.metadata.keys()}"
        )
        
        # Property: Metadata values should be correct
        assert project.metadata['source_type'] == 'folder'
        assert project.metadata['total_files'] == len(project.files)
        assert project.metadata['total_size_bytes'] >= 0
    
    @given(
        filename=valid_filename_chars,
        ext=code_extensions
    )
    @settings(max_examples=100, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_code_file_detection_consistency(self, loader, filename, ext):
        """
        **Property 1: Project Loading Completeness**
        
        Code file detection is consistent regardless of case.
        
        **Validates: Requirements 1.3, 1.4**
        """
        # Test with original case
        file_lower = f"{filename}{ext}"
        file_upper = f"{filename}{ext.upper()}"
        
        # Property: Both should be detected as code files
        assert loader._is_code_file(file_lower) is True
        assert loader._is_code_file(file_upper) is True
        
        # Property: Language detection should be consistent
        lang_lower = loader._detect_language(file_lower)
        lang_upper = loader._detect_language(file_upper)
        assert lang_lower == lang_upper
    
    @given(
        filenames=st.lists(
            st.tuples(valid_filename_chars, st.one_of(code_extensions, non_code_extensions)),
            min_size=1,
            max_size=20,
            unique=True
        )
    )
    @settings(max_examples=100, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_filter_preserves_code_files(self, loader, filenames):
        """
        **Property 1: Project Loading Completeness**
        
        The filter_code_files method preserves all code files and removes all non-code files.
        
        **Validates: Requirements 1.4**
        """
        # Create file list
        files = [f"{name}{ext}" for name, ext in filenames]
        
        # Filter
        filtered = loader.filter_code_files(files)
        
        # Property: All filtered files should be code files
        for f in filtered:
            assert loader._is_code_file(f), f"Non-code file in filtered list: {f}"
        
        # Property: All code files should be in filtered list
        for f in files:
            if loader._is_code_file(f):
                assert f in filtered, f"Code file missing from filtered list: {f}"
        
        # Property: No non-code files should be in filtered list
        for f in files:
            if not loader._is_code_file(f):
                assert f not in filtered, f"Non-code file in filtered list: {f}"
    
    @given(
        size_mb=st.floats(min_value=0.0, max_value=20000.0, allow_nan=False, allow_infinity=False)
    )
    @settings(max_examples=100, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_size_validation_threshold(self, loader, size_mb):
        """
        **Property 1: Project Loading Completeness**
        
        Size validation correctly enforces thresholds.
        
        **Validates: Requirements 1.1, 1.2**
        """
        # Property: Sizes above max should raise error
        if size_mb > loader.max_size_mb:
            with pytest.raises(ProjectTooLargeError):
                loader.validate_project_size(size_mb)
        else:
            # Property: Sizes below max should return True
            assert loader.validate_project_size(size_mb) is True
    
    @given(files=project_structure(max_files=10, max_depth=2))
    @settings(max_examples=50, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_context_manager_cleanup(self, tmp_path, files):
        """
        **Property 1: Project Loading Completeness**
        
        Context manager properly cleans up temporary directories.
        
        **Validates: Requirements 1.1**
        """
        # Create project on disk
        project_dir = self.create_project_on_disk(tmp_path, files)
        
        # Create ZIP file
        zip_path = tmp_path / "project.zip"
        with zipfile.ZipFile(zip_path, 'w') as zipf:
            for root, dirs, filenames in os.walk(project_dir):
                for filename in filenames:
                    file_path = os.path.join(root, filename)
                    arcname = os.path.relpath(file_path, project_dir)
                    zipf.write(file_path, arcname)
        
        temp_dirs = []
        
        # Use context manager
        with ProjectLoader() as loader:
            project = loader.load_zip_project(str(zip_path))
            temp_dirs = loader._temp_dirs.copy()
            
            # Property: Temp directories should exist during context
            for temp_dir in temp_dirs:
                assert os.path.exists(temp_dir), (
                    f"Temp directory should exist during context: {temp_dir}"
                )
        
        # Property: Temp directories should be cleaned up after context
        for temp_dir in temp_dirs:
            assert not os.path.exists(temp_dir), (
                f"Temp directory should be cleaned up: {temp_dir}"
            )
    
    @given(files=project_structure(max_files=15, max_depth=2))
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_property_relative_paths(self, loader, tmp_path, files):
        """
        **Property 1: Project Loading Completeness**
        
        All file paths in loaded project are relative paths.
        
        **Validates: Requirements 1.1, 1.2**
        """
        # Create project on disk
        project_dir = self.create_project_on_disk(tmp_path, files)
        
        # Load project
        project = loader.load_folder_project(str(project_dir))
        
        # Property: All paths should be relative (not absolute)
        for code_file in project.files:
            assert not os.path.isabs(code_file.path), (
                f"Path should be relative, not absolute: {code_file.path}"
            )
            
            # Property: Paths should not start with separator
            assert not code_file.path.startswith(os.sep), (
                f"Relative path should not start with separator: {code_file.path}"
            )
            assert not code_file.path.startswith('/'), (
                f"Relative path should not start with '/': {code_file.path}"
            )


class TestProjectLoaderInvariants:
    """Test invariants that should always hold."""
    
    @pytest.fixture
    def loader(self):
        """Create a ProjectLoader instance."""
        return ProjectLoader()
    
    def test_invariant_empty_project_has_zero_size(self, loader, tmp_path):
        """
        Invariant: An empty project (no files) should have zero size.
        
        **Validates: Requirements 1.1, 1.2**
        """
        project = loader.load_folder_project(str(tmp_path))
        
        assert len(project.files) == 0
        assert project.size_mb == 0.0
        assert len(project.languages) == 0
    
    def test_invariant_project_name_preserved(self, loader, tmp_path):
        """
        Invariant: Project name should be preserved as specified.
        
        **Validates: Requirements 1.1, 1.2**
        """
        project = loader.load_folder_project(str(tmp_path), "custom-name")
        assert project.name == "custom-name"
    
    def test_invariant_file_count_matches_metadata(self, loader, tmp_path):
        """
        Invariant: File count in metadata should match actual file count.
        
        **Validates: Requirements 1.1, 1.2**
        """
        # Create some files
        (tmp_path / "file1.py").write_text("# file 1")
        (tmp_path / "file2.js").write_text("// file 2")
        
        project = loader.load_folder_project(str(tmp_path))
        
        assert project.metadata['total_files'] == len(project.files)
    
    def test_invariant_languages_subset_of_supported(self, loader, tmp_path):
        """
        Invariant: All detected languages should be in supported languages.
        
        **Validates: Requirements 1.3**
        """
        # Create files with various extensions
        (tmp_path / "file.py").write_text("# python")
        (tmp_path / "file.js").write_text("// js")
        (tmp_path / "file.java").write_text("// java")
        
        project = loader.load_folder_project(str(tmp_path))
        
        supported_languages = set(CODE_EXTENSIONS.values())
        assert project.languages.issubset(supported_languages | {'unknown'})
    
    def test_invariant_no_duplicate_paths(self, loader, tmp_path):
        """
        Invariant: No duplicate file paths in loaded project.
        
        **Validates: Requirements 1.1, 1.2**
        """
        # Create files
        (tmp_path / "file1.py").write_text("# file 1")
        (tmp_path / "file2.py").write_text("# file 2")
        subdir = tmp_path / "subdir"
        subdir.mkdir()
        (subdir / "file3.py").write_text("# file 3")
        
        project = loader.load_folder_project(str(tmp_path))
        
        paths = [f.path for f in project.files]
        assert len(paths) == len(set(paths)), "Duplicate paths found in project"
