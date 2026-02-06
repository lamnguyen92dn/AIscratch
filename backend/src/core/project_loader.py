"""
Project Loader module for loading and processing code projects.

This module provides functionality to load projects from ZIP files or folders,
filter code files, and validate project size.
"""

import logging
import os
import zipfile
from pathlib import Path
from typing import List, Set, Optional
import tempfile
import shutil

from src.models.project import ProjectStructure, CodeFile


logger = logging.getLogger(__name__)


# Supported code file extensions by language
CODE_EXTENSIONS = {
    '.py': 'python',
    '.js': 'javascript',
    '.jsx': 'javascript',
    '.ts': 'typescript',
    '.tsx': 'typescript',
    '.java': 'java',
    '.cpp': 'cpp',
    '.cc': 'cpp',
    '.cxx': 'cpp',
    '.c': 'c',
    '.h': 'c',
    '.hpp': 'cpp',
    '.cs': 'csharp',
    '.go': 'go',
    '.rs': 'rust',
    '.php': 'php',
    '.rb': 'ruby',
    '.swift': 'swift',
    '.kt': 'kotlin',
    '.scala': 'scala',
    '.m': 'objective-c',
    '.mm': 'objective-c',
}


# Files and directories to exclude
EXCLUDE_PATTERNS = {
    # Version control
    '.git', '.svn', '.hg', '.bzr',
    # Dependencies
    'node_modules', 'vendor', 'venv', 'env', '.venv',
    'virtualenv', '__pycache__', '.pytest_cache',
    # Build outputs
    'dist', 'build', 'target', 'out', 'bin', 'obj',
    # IDE
    '.idea', '.vscode', '.vs', '.eclipse',
    # OS
    '.DS_Store', 'Thumbs.db',
    # Package managers
    '.npm', '.yarn', '.gradle', '.m2',
}


class ProjectTooLargeError(Exception):
    """Raised when project exceeds size limit."""
    pass


class ProjectLoader:
    """
    Loads and processes code projects from ZIP files or folders.
    
    This class handles:
    - ZIP file extraction
    - Folder scanning
    - File filtering (code files only)
    - Project size validation
    """
    
    def __init__(self, max_size_mb: float = 10240.0, warn_size_mb: float = 1024.0):
        """
        Initialize ProjectLoader.
        
        Args:
            max_size_mb: Maximum allowed project size in MB (default: 10GB)
            warn_size_mb: Size threshold for warnings in MB (default: 1GB)
        """
        self.max_size_mb = max_size_mb
        self.warn_size_mb = warn_size_mb
        self._temp_dirs: List[str] = []
    
    def load_zip_project(self, zip_path: str, project_name: Optional[str] = None) -> ProjectStructure:
        """
        Load a project from a ZIP file.
        
        Args:
            zip_path: Path to the ZIP file
            project_name: Optional project name (defaults to ZIP filename)
        
        Returns:
            ProjectStructure object containing the project data
        
        Raises:
            FileNotFoundError: If ZIP file doesn't exist
            zipfile.BadZipFile: If file is not a valid ZIP
            ProjectTooLargeError: If project exceeds maximum size
        """
        if not os.path.exists(zip_path):
            raise FileNotFoundError(f"ZIP file not found: {zip_path}")
        
        if not zipfile.is_zipfile(zip_path):
            raise zipfile.BadZipFile(f"Not a valid ZIP file: {zip_path}")
        
        # Determine project name
        if project_name is None:
            project_name = Path(zip_path).stem
        
        logger.info(f"Loading project from ZIP: {zip_path}")
        
        # Create temporary directory for extraction
        temp_dir = tempfile.mkdtemp(prefix='ai_code_analyzer_')
        self._temp_dirs.append(temp_dir)
        
        try:
            # Extract ZIP file
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(temp_dir)
            
            logger.info(f"Extracted ZIP to: {temp_dir}")
            
            # Load from extracted folder
            return self.load_folder_project(temp_dir, project_name)
        
        except Exception as e:
            logger.error(f"Failed to load ZIP project: {e}")
            raise
    
    def load_folder_project(self, folder_path: str, project_name: Optional[str] = None) -> ProjectStructure:
        """
        Load a project from a folder.
        
        Args:
            folder_path: Path to the project folder
            project_name: Optional project name (defaults to folder name)
        
        Returns:
            ProjectStructure object containing the project data
        
        Raises:
            FileNotFoundError: If folder doesn't exist
            NotADirectoryError: If path is not a directory
            ProjectTooLargeError: If project exceeds maximum size
        """
        if not os.path.exists(folder_path):
            raise FileNotFoundError(f"Folder not found: {folder_path}")
        
        if not os.path.isdir(folder_path):
            raise NotADirectoryError(f"Not a directory: {folder_path}")
        
        # Determine project name
        if project_name is None:
            project_name = Path(folder_path).name
        
        logger.info(f"Loading project from folder: {folder_path}")
        
        # Scan for code files
        code_files = self._scan_folder(folder_path)
        
        # Calculate total size
        total_size_bytes = sum(len(f.content.encode('utf-8')) for f in code_files)
        size_mb = total_size_bytes / (1024 * 1024)
        
        # Validate size
        self.validate_project_size(size_mb)
        
        # Extract unique languages
        languages = {f.language for f in code_files}
        
        # Create metadata
        metadata = {
            'source_type': 'folder',
            'source_path': folder_path,
            'total_files': len(code_files),
            'total_size_bytes': total_size_bytes,
        }
        
        logger.info(
            f"Loaded project '{project_name}': "
            f"{len(code_files)} files, "
            f"{len(languages)} languages, "
            f"{size_mb:.2f} MB"
        )
        
        return ProjectStructure(
            name=project_name,
            files=code_files,
            languages=languages,
            size_mb=size_mb,
            metadata=metadata
        )
    
    def _scan_folder(self, folder_path: str) -> List[CodeFile]:
        """
        Recursively scan folder for code files.
        
        Args:
            folder_path: Path to scan
        
        Returns:
            List of CodeFile objects
        """
        code_files = []
        folder_path = os.path.abspath(folder_path)
        
        for root, dirs, files in os.walk(folder_path):
            # Filter out excluded directories
            dirs[:] = [d for d in dirs if d not in EXCLUDE_PATTERNS]
            
            for file in files:
                file_path = os.path.join(root, file)
                
                # Check if it's a code file
                if self._is_code_file(file):
                    try:
                        # Read file content
                        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                            content = f.read()
                        
                        # Get relative path
                        rel_path = os.path.relpath(file_path, folder_path)
                        
                        # Determine language
                        language = self._detect_language(file)
                        
                        code_files.append(CodeFile(
                            path=rel_path,
                            language=language,
                            content=content
                        ))
                        
                    except Exception as e:
                        logger.warning(f"Failed to read file {file_path}: {e}")
                        continue
        
        return code_files
    
    def _is_code_file(self, filename: str) -> bool:
        """
        Check if a file is a code file based on extension.
        
        Args:
            filename: Name of the file
        
        Returns:
            True if file is a code file, False otherwise
        """
        ext = Path(filename).suffix.lower()
        return ext in CODE_EXTENSIONS
    
    def _detect_language(self, filename: str) -> str:
        """
        Detect programming language from file extension.
        
        Args:
            filename: Name of the file
        
        Returns:
            Language identifier string
        """
        ext = Path(filename).suffix.lower()
        return CODE_EXTENSIONS.get(ext, 'unknown')
    
    def filter_code_files(self, files: List[str]) -> List[str]:
        """
        Filter a list of file paths to include only code files.
        
        Args:
            files: List of file paths
        
        Returns:
            List of code file paths
        """
        return [f for f in files if self._is_code_file(f)]
    
    def validate_project_size(self, size_mb: float) -> bool:
        """
        Validate project size and issue warnings if needed.
        
        Args:
            size_mb: Project size in megabytes
        
        Returns:
            True if size is valid
        
        Raises:
            ProjectTooLargeError: If project exceeds maximum size
        """
        if size_mb > self.max_size_mb:
            raise ProjectTooLargeError(
                f"Project size ({size_mb:.2f} MB) exceeds maximum limit "
                f"of {self.max_size_mb:.2f} MB"
            )
        
        if size_mb > self.warn_size_mb:
            logger.warning(
                f"Project size ({size_mb:.2f} MB) exceeds warning threshold "
                f"of {self.warn_size_mb:.2f} MB. Analysis may take longer."
            )
        
        return True
    
    def cleanup(self):
        """Clean up temporary directories created during ZIP extraction."""
        for temp_dir in self._temp_dirs:
            try:
                if os.path.exists(temp_dir):
                    shutil.rmtree(temp_dir)
                    logger.debug(f"Cleaned up temporary directory: {temp_dir}")
            except Exception as e:
                logger.warning(f"Failed to clean up {temp_dir}: {e}")
        
        self._temp_dirs.clear()
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - cleanup temporary directories."""
        self.cleanup()
        return False
