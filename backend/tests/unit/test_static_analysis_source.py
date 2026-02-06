"""
Unit tests for StaticAnalysisSource.

Tests the static analysis data source that integrates multiple tools
(ESLint, Pylint, Bandit) and uses ensemble voting for high-quality labels.
"""

import json
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

import pytest

from src.ai.data_sources.static_analysis_source import (
    StaticAnalysisSource,
    StaticAnalysisError,
    ToolNotFoundError
)
from src.models.error import ErrorType, Severity


class TestStaticAnalysisSource:
    """Test StaticAnalysisSource class."""
    
    @pytest.fixture
    def source(self):
        """Create StaticAnalysisSource instance with mocked tool checks."""
        with patch.object(
            StaticAnalysisSource,
            '_check_available_tools',
            return_value=['eslint', 'pylint', 'bandit']
        ):
            return StaticAnalysisSource(
                tools=['eslint', 'pylint', 'bandit'],
                min_confidence=0.9,
                agreement_threshold=0.9
            )
    
    @pytest.fixture
    def source_no_tools(self):
        """Create StaticAnalysisSource with no available tools."""
        with patch.object(
            StaticAnalysisSource,
            '_check_available_tools',
            return_value=[]
        ):
            return StaticAnalysisSource()
    
    def test_initialization(self, source):
        """Test StaticAnalysisSource initialization."""
        assert source.min_confidence == 0.9
        assert source.agreement_threshold == 0.9
        assert 'eslint' in source.available_tools
        assert 'pylint' in source.available_tools
        assert 'bandit' in source.available_tools

    
    def test_check_available_tools_all_available(self):
        """Test checking available tools when all are installed."""
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            
            source = StaticAnalysisSource.__new__(StaticAnalysisSource)
            available = source._check_available_tools(['eslint', 'pylint', 'bandit'])
            
            assert len(available) == 3
            assert 'eslint' in available
            assert 'pylint' in available
            assert 'bandit' in available
    
    def test_check_available_tools_some_missing(self):
        """Test checking available tools when some are missing."""
        def mock_run_side_effect(cmd, **kwargs):
            if 'eslint' in cmd:
                return Mock(returncode=0)
            else:
                raise FileNotFoundError()
        
        with patch('subprocess.run', side_effect=mock_run_side_effect):
            source = StaticAnalysisSource.__new__(StaticAnalysisSource)
            available = source._check_available_tools(['eslint', 'pylint', 'bandit'])
            
            assert len(available) == 1
            assert 'eslint' in available
    
    def test_check_available_tools_timeout(self):
        """Test handling of tool check timeout."""
        with patch('subprocess.run', side_effect=subprocess.TimeoutExpired('cmd', 5)):
            source = StaticAnalysisSource.__new__(StaticAnalysisSource)
            available = source._check_available_tools(['eslint'])
            
            assert len(available) == 0
    
    def test_collect_no_tools(self, source_no_tools):
        """Test collect when no tools are available."""
        examples = source_no_tools.collect()
        
        assert examples == []
    
    def test_detect_language_python(self, source):
        """Test language detection for Python files."""
        assert source._detect_language(Path('test.py')) == 'python'
    
    def test_detect_language_javascript(self, source):
        """Test language detection for JavaScript files."""
        assert source._detect_language(Path('test.js')) == 'javascript'
        assert source._detect_language(Path('test.jsx')) == 'javascript'
    
    def test_detect_language_typescript(self, source):
        """Test language detection for TypeScript files."""
        assert source._detect_language(Path('test.ts')) == 'typescript'
        assert source._detect_language(Path('test.tsx')) == 'typescript'
    
    def test_detect_language_unsupported(self, source):
        """Test language detection for unsupported files."""
        assert source._detect_language(Path('test.txt')) is None
        assert source._detect_language(Path('test.md')) is None
