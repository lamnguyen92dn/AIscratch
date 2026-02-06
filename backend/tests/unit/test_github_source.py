"""
Unit tests for GitHubDataSource.

Tests the GitHub data source for mining bug fix commits and extracting
training examples.
"""

import base64
import json
from unittest.mock import Mock, patch, MagicMock
import pytest

from src.ai.data_sources.github_source import (
    GitHubDataSource,
    GitHubAPIError,
    RateLimitError
)
from src.models.training import TrainingExample, GroundTruthError
from src.models.error import ErrorType, Severity, CodeLocation


class TestGitHubDataSource:
    """Test suite for GitHubDataSource."""
    
    @pytest.fixture
    def github_source(self):
        """Create a GitHubDataSource instance for testing."""
        return GitHubDataSource(
            api_key="test_token",
            repositories=["test/repo1", "test/repo2"],
            update_frequency="daily",
            max_commits_per_repo=10
        )
    
    @pytest.fixture
    def mock_commit_data(self):
        """Create mock commit data."""
        return {
            'sha': 'abc123',
            'commit': {
                'message': 'Fix bug in authentication',
                'committer': {
                    'date': '2024-01-15T10:30:00Z'
                }
            },
            'parents': [{'sha': 'parent123'}]
        }
    
    @pytest.fixture
    def mock_file_data(self):
        """Create mock file change data."""
        return {
            'filename': 'src/auth.py',
            'status': 'modified',
            'changes': 5,
            'patch': '''@@ -10,7 +10,7 @@ def authenticate(user):
     if user is None:
-        return False
+        return None
     return user.is_authenticated()
'''
        }
    
    def test_initialization(self, github_source):
        """Test GitHubDataSource initialization."""
        assert github_source.api_key == "test_token"
        assert len(github_source.repositories) == 2
        assert github_source.update_frequency == "daily"
        assert github_source.max_commits_per_repo == 10
        assert github_source.min_confidence == 0.8
        assert github_source.api_base_url == "https://api.github.com"
    
    def test_detect_language(self, github_source):
        """Test language detection from filename."""
        assert github_source._detect_language('test.py') == 'python'
        assert github_source._detect_language('test.js') == 'javascript'
        assert github_source._detect_language('test.ts') == 'typescript'
        assert github_source._detect_language('test.java') == 'java'
        assert github_source._detect_language('test.cpp') == 'cpp'
        assert github_source._detect_language('test.go') == 'go'
        assert github_source._detect_language('test.rs') == 'rust'
        assert github_source._detect_language('test.txt') is None
        assert github_source._detect_language('README.md') is None
    
    def test_classify_error_from_message_security(self, github_source):
        """Test error classification for security issues."""
        error_type, severity = github_source._classify_error_from_message(
            "Fix XSS vulnerability in user input"
        )
        assert error_type == ErrorType.SECURITY_VULNERABILITY
        assert severity == Severity.CRITICAL
    
    def test_classify_error_from_message_crash(self, github_source):
        """Test error classification for crash issues."""
        error_type, severity = github_source._classify_error_from_message(
            "Fix crash when parsing invalid JSON"
        )
        assert error_type == ErrorType.NULL_POINTER
        assert severity == Severity.CRITICAL
    
    def test_classify_error_from_message_performance(self, github_source):
        """Test error classification for performance issues."""
        error_type, severity = github_source._classify_error_from_message(
            "Optimize slow database query"
        )
        assert error_type == ErrorType.PERFORMANCE_ISSUE
        assert severity == Severity.HIGH
    
    def test_classify_error_from_message_type(self, github_source):
        """Test error classification for type errors."""
        error_type, severity = github_source._classify_error_from_message(
            "Fix type error in function signature"
        )
        assert error_type == ErrorType.TYPE_ERROR
        assert severity == Severity.MEDIUM
    
    def test_classify_error_from_message_default(self, github_source):
        """Test error classification for generic bug fixes."""
        error_type, severity = github_source._classify_error_from_message(
            "Fix issue with user login"
        )
        assert error_type == ErrorType.SEMANTIC_ERROR
        assert severity == Severity.MEDIUM
    
    def test_calculate_confidence_base(self, github_source, mock_commit_data, mock_file_data):
        """Test confidence calculation with base values."""
        confidence = github_source._calculate_confidence(mock_commit_data, mock_file_data)
        assert 0.0 <= confidence <= 1.0
        assert confidence >= 0.8  # Base confidence
    
    def test_calculate_confidence_descriptive_message(self, github_source, mock_file_data):
        """Test confidence boost for descriptive commit messages."""
        commit_data = {
            'commit': {
                'message': 'Fix critical bug in authentication that caused users to be logged out unexpectedly'
            }
        }
        confidence = github_source._calculate_confidence(commit_data, mock_file_data)
        assert confidence > 0.8  # Should be higher than base
    
    def test_calculate_confidence_small_changes(self, github_source, mock_commit_data):
        """Test confidence boost for small, focused changes."""
        file_data = {'changes': 5}
        confidence = github_source._calculate_confidence(mock_commit_data, file_data)
        assert confidence > 0.8  # Should be higher than base
    
    def test_calculate_confidence_large_changes(self, github_source, mock_commit_data):
        """Test confidence penalty for large changes."""
        file_data = {'changes': 150}
        confidence = github_source._calculate_confidence(mock_commit_data, file_data)
        assert confidence < 0.9  # Should be lower due to large changes
    
    def test_extract_error_description(self, github_source):
        """Test error description extraction."""
        commit_message = "Fix null pointer exception\n\nDetailed explanation here"
        patch = "@@ -10,7 +10,7 @@"
        
        description = github_source._extract_error_description(commit_message, patch)
        assert description == "Fix null pointer exception"
        assert len(description) <= 200
    
    def test_extract_error_description_empty(self, github_source):
        """Test error description with empty commit message."""
        description = github_source._extract_error_description("", "")
        assert description == "Bug fix identified from commit"
    
    def test_diff_analysis_simple(self, github_source):
        """Test diff analysis with simple patch."""
        patch = '''@@ -10,7 +10,7 @@ def authenticate(user):
     if user is None:
-        return False
+        return None
     return user.is_authenticated()
'''
        locations = github_source.diff_analysis(patch, 'auth.py')
        
        assert len(locations) == 1
        assert locations[0].file_path == 'auth.py'
        assert locations[0].line_start == 11  # Line after header
        assert locations[0].line_end == 11
    
    def test_diff_analysis_multiple_changes(self, github_source):
        """Test diff analysis with multiple removed lines."""
        patch = '''@@ -5,10 +5,8 @@ def process():
     x = 1
-    y = 2
-    z = 3
+    y = 3
     return x + y
'''
        locations = github_source.diff_analysis(patch, 'test.py')
        
        assert len(locations) == 2  # Two removed lines
        assert all(loc.file_path == 'test.py' for loc in locations)
    
    def test_diff_analysis_no_changes(self, github_source):
        """Test diff analysis with no removed lines."""
        patch = '''@@ -5,5 +5,6 @@ def process():
     x = 1
     y = 2
+    z = 3
     return x + y
'''
        locations = github_source.diff_analysis(patch, 'test.py')
        
        assert len(locations) == 0  # No removed lines
    
    def test_deduplicate_commits(self, github_source):
        """Test commit deduplication."""
        commits = [
            {'sha': 'abc123', 'message': 'Fix 1'},
            {'sha': 'def456', 'message': 'Fix 2'},
            {'sha': 'abc123', 'message': 'Fix 1 duplicate'},
            {'sha': 'ghi789', 'message': 'Fix 3'}
        ]
        
        unique = github_source._deduplicate_commits(commits)
        
        assert len(unique) == 3
        shas = [c['sha'] for c in unique]
        assert shas == ['abc123', 'def456', 'ghi789']
    
    @patch('src.ai.data_sources.github_source.httpx.Client')
    def test_make_api_request_success(self, mock_client, github_source):
        """Test successful API request."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.headers = {
            'X-RateLimit-Remaining': '4999',
            'X-RateLimit-Reset': '1234567890'
        }
        mock_response.json.return_value = {'data': 'test'}
        
        mock_client_instance = Mock()
        mock_client_instance.get.return_value = mock_response
        mock_client.return_value.__enter__.return_value = mock_client_instance
        
        result = github_source._make_api_request('https://api.github.com/test')
        
        assert result == {'data': 'test'}
        assert github_source.rate_limit_remaining == 4999
        assert github_source.stats['api_calls'] == 1
    
    @patch('src.ai.data_sources.github_source.httpx.Client')
    def test_make_api_request_rate_limit(self, mock_client, github_source):
        """Test API request with rate limit exceeded."""
        mock_response = Mock()
        mock_response.status_code = 403
        mock_response.headers = {
            'X-RateLimit-Remaining': '0',
            'X-RateLimit-Reset': '1234567890'
        }
        
        mock_client_instance = Mock()
        mock_client_instance.get.return_value = mock_response
        mock_client.return_value.__enter__.return_value = mock_client_instance
        
        with pytest.raises(RateLimitError):
            github_source._make_api_request('https://api.github.com/test')
    
    @patch('src.ai.data_sources.github_source.httpx.Client')
    def test_make_api_request_error(self, mock_client, github_source):
        """Test API request with error response."""
        mock_response = Mock()
        mock_response.status_code = 404
        mock_response.text = 'Not found'
        mock_response.headers = {
            'X-RateLimit-Remaining': '5000',
            'X-RateLimit-Reset': '1234567890'
        }
        
        mock_client_instance = Mock()
        mock_client_instance.get.return_value = mock_response
        mock_client.return_value.__enter__.return_value = mock_client_instance
        
        result = github_source._make_api_request('https://api.github.com/test')
        
        assert result is None
    
    @patch('src.ai.data_sources.github_source.httpx.Client')
    def test_make_api_request_timeout(self, mock_client, github_source):
        """Test API request with timeout."""
        import httpx
        
        mock_client_instance = Mock()
        mock_client_instance.get.side_effect = httpx.TimeoutException("Timeout")
        mock_client.return_value.__enter__.return_value = mock_client_instance
        
        result = github_source._make_api_request('https://api.github.com/test')
        
        assert result is None
    
    @patch.object(GitHubDataSource, '_make_api_request')
    def test_search_commits(self, mock_request, github_source):
        """Test commit search."""
        mock_request.return_value = {
            'items': [
                {'sha': 'abc123', 'commit': {'message': 'Fix bug'}},
                {'sha': 'def456', 'commit': {'message': 'Fix issue'}}
            ]
        }
        
        commits = github_source._search_commits('test/repo', 'fix')
        
        assert len(commits) == 2
        assert commits[0]['sha'] == 'abc123'
        mock_request.assert_called_once()
    
    @patch.object(GitHubDataSource, '_make_api_request')
    def test_get_commit_details(self, mock_request, github_source):
        """Test getting commit details."""
        mock_request.return_value = {
            'sha': 'abc123',
            'files': [{'filename': 'test.py'}]
        }
        
        details = github_source._get_commit_details('test/repo', 'abc123')
        
        assert details['sha'] == 'abc123'
        assert 'files' in details
    
    @patch.object(GitHubDataSource, '_make_api_request')
    def test_get_file_content_at_commit(self, mock_request, github_source):
        """Test getting file content at commit."""
        content = "def hello():\n    print('Hello')"
        encoded_content = base64.b64encode(content.encode('utf-8')).decode('utf-8')
        
        mock_request.return_value = {
            'content': encoded_content,
            'encoding': 'base64'
        }
        
        result = github_source._get_file_content_at_commit(
            'test/repo', 'abc123', 'test.py'
        )
        
        assert result == content
    
    @patch.object(GitHubDataSource, '_make_api_request')
    def test_get_file_content_parent_commit(self, mock_request, github_source):
        """Test getting file content from parent commit."""
        # First call returns commit details with parent
        mock_request.side_effect = [
            {
                'sha': 'abc123',
                'parents': [{'sha': 'parent123'}]
            },
            {
                'content': base64.b64encode(b"old content").decode('utf-8')
            }
        ]
        
        result = github_source._get_file_content_at_commit(
            'test/repo', 'abc123', 'test.py', parent=True
        )
        
        assert result == "old content"
        assert mock_request.call_count == 2
    
    @patch.object(GitHubDataSource, '_search_commits')
    def test_find_bug_fix_commits(self, mock_search, github_source):
        """Test finding bug fix commits."""
        mock_search.return_value = [
            {'sha': 'abc123', 'commit': {'message': 'Fix bug'}},
            {'sha': 'def456', 'commit': {'message': 'Fix issue'}}
        ]
        
        commits = github_source.find_bug_fix_commits('test/repo')
        
        assert len(commits) > 0
        # Should be called multiple times for different keywords
        assert mock_search.call_count > 1
    
    @patch.object(GitHubDataSource, '_get_commit_details')
    @patch.object(GitHubDataSource, '_get_file_content_at_commit')
    def test_process_file_change(
        self,
        mock_get_content,
        mock_get_details,
        github_source,
        mock_commit_data,
        mock_file_data
    ):
        """Test processing a file change."""
        mock_get_content.return_value = "def authenticate(user):\n    if user is None:\n        return False\n    return user.is_authenticated()"
        
        examples = github_source._process_file_change(
            'test/repo',
            'abc123',
            mock_commit_data,
            mock_file_data
        )
        
        assert len(examples) > 0
        example = examples[0]
        assert isinstance(example, TrainingExample)
        assert example.language == 'python'
        assert example.metadata['source'] == 'github'
        assert example.metadata['repository'] == 'test/repo'
        assert len(example.ground_truth_errors) > 0
    
    @patch.object(GitHubDataSource, '_get_commit_details')
    @patch.object(GitHubDataSource, '_get_file_content_at_commit')
    def test_process_file_change_unsupported_language(
        self,
        mock_get_content,
        mock_get_details,
        github_source,
        mock_commit_data
    ):
        """Test processing file with unsupported language."""
        file_data = {
            'filename': 'README.md',
            'status': 'modified',
            'changes': 5,
            'patch': '@@ -1,1 +1,1 @@\n-Old\n+New'
        }
        
        examples = github_source._process_file_change(
            'test/repo',
            'abc123',
            mock_commit_data,
            file_data
        )
        
        assert len(examples) == 0  # Should skip unsupported files
    
    @patch.object(GitHubDataSource, '_get_commit_details')
    @patch.object(GitHubDataSource, '_get_file_content_at_commit')
    def test_process_file_change_no_patch(
        self,
        mock_get_content,
        mock_get_details,
        github_source,
        mock_commit_data
    ):
        """Test processing file with no patch."""
        file_data = {
            'filename': 'test.py',
            'status': 'modified',
            'changes': 0,
            'patch': ''
        }
        
        examples = github_source._process_file_change(
            'test/repo',
            'abc123',
            mock_commit_data,
            file_data
        )
        
        assert len(examples) == 0  # Should skip files without patches
    
    @patch('time.sleep')
    def test_check_rate_limit_low(self, mock_sleep, github_source):
        """Test rate limit check when limit is low."""
        import time
        
        github_source.rate_limit_remaining = 50
        github_source.rate_limit_reset_time = time.time() + 10
        
        github_source._check_rate_limit()
        
        mock_sleep.assert_called_once()
    
    def test_check_rate_limit_ok(self, github_source):
        """Test rate limit check when limit is OK."""
        github_source.rate_limit_remaining = 1000
        
        # Should not raise or sleep
        github_source._check_rate_limit()
    
    def test_check_rate_limit_exceeded_long_wait(self, github_source):
        """Test rate limit check with long wait time."""
        import time
        
        github_source.rate_limit_remaining = 0
        github_source.rate_limit_reset_time = time.time() + 7200  # 2 hours
        
        with pytest.raises(RateLimitError):
            github_source._check_rate_limit()
    
    def test_get_statistics(self, github_source):
        """Test getting collection statistics."""
        github_source.stats['repos_processed'] = 5
        github_source.stats['commits_analyzed'] = 50
        github_source.stats['examples_created'] = 100
        
        stats = github_source.get_statistics()
        
        assert stats['repos_processed'] == 5
        assert stats['commits_analyzed'] == 50
        assert stats['examples_created'] == 100
        assert 'api_calls' in stats
        assert 'errors' in stats
    
    @patch.object(GitHubDataSource, '_collect_from_repository')
    @patch.object(GitHubDataSource, '_check_rate_limit')
    def test_collect_success(
        self,
        mock_check_rate,
        mock_collect_repo,
        github_source
    ):
        """Test successful data collection."""
        mock_example = TrainingExample(
            id='test1',
            code_snippet='def test(): pass',
            language='python',
            ground_truth_errors=[],
            metadata={'source': 'github'}
        )
        mock_collect_repo.return_value = [mock_example]
        
        examples = github_source.collect()
        
        assert len(examples) == 2  # 2 repos
        assert mock_collect_repo.call_count == 2
        assert github_source.stats['repos_processed'] == 2
    
    @patch.object(GitHubDataSource, '_collect_from_repository')
    @patch.object(GitHubDataSource, '_check_rate_limit')
    def test_collect_with_error(
        self,
        mock_check_rate,
        mock_collect_repo,
        github_source
    ):
        """Test data collection with repository error."""
        mock_example = TrainingExample(
            id='test1',
            code_snippet='def test(): pass',
            language='python',
            ground_truth_errors=[],
            metadata={'source': 'github'}
        )
        
        # First repo succeeds, second fails
        mock_collect_repo.side_effect = [[mock_example], Exception("API error")]
        
        examples = github_source.collect()
        
        assert len(examples) == 1  # Only first repo
        assert github_source.stats['repos_processed'] == 1
        assert github_source.stats['errors'] == 1
    
    @patch.object(GitHubDataSource, '_collect_from_repository')
    @patch.object(GitHubDataSource, '_check_rate_limit')
    def test_collect_rate_limit_exceeded(
        self,
        mock_check_rate,
        mock_collect_repo,
        github_source
    ):
        """Test data collection stops on rate limit."""
        mock_check_rate.side_effect = RateLimitError("Rate limit exceeded")
        
        examples = github_source.collect()
        
        # Should stop early
        assert len(examples) == 0


class TestGitHubDataSourceIntegration:
    """Integration tests for GitHubDataSource (require mocking full workflow)."""
    
    @patch.object(GitHubDataSource, 'find_bug_fix_commits')
    @patch.object(GitHubDataSource, '_extract_examples_from_commit')
    def test_collect_from_repository_full_workflow(
        self,
        mock_extract,
        mock_find_commits,
        github_source_fixture
    ):
        """Test full workflow of collecting from a repository."""
        # Setup mocks
        mock_commits = [
            {'sha': f'commit{i}', 'commit': {'message': f'Fix bug {i}'}}
            for i in range(5)
        ]
        mock_find_commits.return_value = mock_commits
        
        mock_example = TrainingExample(
            id='test1',
            code_snippet='def test(): pass',
            language='python',
            ground_truth_errors=[],
            metadata={'source': 'github'}
        )
        mock_extract.return_value = [mock_example]
        
        # Create source
        source = GitHubDataSource(
            api_key="test",
            repositories=["test/repo"],
            max_commits_per_repo=3
        )
        
        # Collect
        examples = source._collect_from_repository('test/repo')
        
        # Should process only max_commits_per_repo
        assert len(examples) == 3
        assert mock_extract.call_count == 3


@pytest.fixture
def github_source_fixture():
    """Fixture for creating GitHubDataSource instances."""
    return GitHubDataSource(
        api_key="test_token",
        repositories=["test/repo"],
        max_commits_per_repo=10
    )
