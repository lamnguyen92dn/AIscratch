"""
GitHub data source for mining bug fix commits.

This module provides functionality to mine GitHub repositories for code samples
with known issues by analyzing bug fix commits.
"""

import logging
import re
import time
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Set
from urllib.parse import quote

import httpx

from src.models.training import GroundTruthError, TrainingExample
from src.models.error import CodeLocation, ErrorType, Severity


logger = logging.getLogger(__name__)


class GitHubAPIError(Exception):
    """Exception raised for GitHub API errors."""
    pass


class RateLimitError(GitHubAPIError):
    """Exception raised when GitHub API rate limit is exceeded."""
    pass


class GitHubDataSource:
    """
    Mine GitHub repositories for code samples with known issues.
    
    This class uses the GitHub API to find commits that fix bugs or security
    issues, extracts the before/after code, and creates training examples.
    """
    
    # Keywords to identify bug fix commits
    BUG_FIX_KEYWORDS = [
        'fix', 'bug', 'issue', 'error', 'crash', 'fail',
        'patch', 'resolve', 'correct', 'repair'
    ]
    
    # Keywords to identify security fix commits
    SECURITY_KEYWORDS = [
        'security', 'vulnerability', 'cve', 'xss', 'injection',
        'exploit', 'malicious', 'unsafe', 'sanitize'
    ]
    
    # Supported file extensions for code files
    SUPPORTED_EXTENSIONS = {
        '.py': 'python',
        '.js': 'javascript',
        '.ts': 'typescript',
        '.java': 'java',
        '.cpp': 'cpp',
        '.c': 'c',
        '.cs': 'csharp',
        '.go': 'go',
        '.rs': 'rust',
        '.php': 'php',
        '.rb': 'ruby'
    }
    
    def __init__(
        self,
        api_key: str,
        repositories: List[str],
        update_frequency: str = 'daily',
        max_commits_per_repo: int = 100,
        min_confidence: float = 0.8
    ):
        """
        Initialize GitHubDataSource.
        
        Args:
            api_key: GitHub API token for authentication
            repositories: List of repository names (format: "owner/repo")
            update_frequency: How often to update (daily, weekly, monthly)
            max_commits_per_repo: Maximum number of commits to process per repo
            min_confidence: Minimum confidence score for including examples
        """
        self.api_key = api_key
        self.repositories = repositories
        self.update_frequency = update_frequency
        self.max_commits_per_repo = max_commits_per_repo
        self.min_confidence = min_confidence
        
        # GitHub API configuration
        self.api_base_url = "https://api.github.com"
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Accept": "application/vnd.github.v3+json",
            "X-GitHub-Api-Version": "2022-11-28"
        }
        
        # Rate limiting
        self.rate_limit_remaining = 5000
        self.rate_limit_reset_time = 0
        
        # Statistics
        self.stats = {
            'repos_processed': 0,
            'commits_analyzed': 0,
            'examples_created': 0,
            'api_calls': 0,
            'errors': 0
        }
    
    def collect(self) -> List[TrainingExample]:
        """
        Collect training examples from GitHub repositories.
        
        Returns:
            List of TrainingExample objects with bug fix code samples
            
        Raises:
            GitHubAPIError: If GitHub API requests fail
            RateLimitError: If rate limit is exceeded
        """
        logger.info(f"Starting GitHub data collection from {len(self.repositories)} repositories")
        all_examples = []
        
        for repo in self.repositories:
            try:
                logger.info(f"Processing repository: {repo}")
                repo_examples = self._collect_from_repository(repo)
                all_examples.extend(repo_examples)
                self.stats['repos_processed'] += 1
                
                # Respect rate limits
                self._check_rate_limit()
                
            except RateLimitError as e:
                logger.error(f"Rate limit exceeded: {e}")
                break
            except Exception as e:
                logger.error(f"Error processing repository {repo}: {e}")
                self.stats['errors'] += 1
                continue
        
        logger.info(
            f"GitHub collection complete. "
            f"Processed {self.stats['repos_processed']} repos, "
            f"analyzed {self.stats['commits_analyzed']} commits, "
            f"created {self.stats['examples_created']} examples"
        )
        
        return all_examples
    
    def _collect_from_repository(self, repo: str) -> List[TrainingExample]:
        """
        Collect training examples from a single repository.
        
        Args:
            repo: Repository name in format "owner/repo"
            
        Returns:
            List of TrainingExample objects
        """
        examples = []
        
        # Find bug fix commits
        bug_fix_commits = self.find_bug_fix_commits(repo)
        
        for commit_data in bug_fix_commits[:self.max_commits_per_repo]:
            try:
                # Extract training examples from commit
                commit_examples = self._extract_examples_from_commit(
                    repo, commit_data
                )
                examples.extend(commit_examples)
                self.stats['commits_analyzed'] += 1
                
            except Exception as e:
                logger.warning(
                    f"Failed to extract examples from commit "
                    f"{commit_data.get('sha', 'unknown')}: {e}"
                )
                continue
        
        return examples
    
    def find_bug_fix_commits(self, repo: str) -> List[Dict[str, Any]]:
        """
        Find commits that fix bugs or security issues.
        
        Args:
            repo: Repository name in format "owner/repo"
            
        Returns:
            List of commit data dictionaries
        """
        bug_fix_commits = []
        
        # Search for commits with bug fix keywords
        for keyword in self.BUG_FIX_KEYWORDS + self.SECURITY_KEYWORDS:
            try:
                commits = self._search_commits(repo, keyword)
                bug_fix_commits.extend(commits)
                
                # Avoid duplicate commits
                bug_fix_commits = self._deduplicate_commits(bug_fix_commits)
                
            except Exception as e:
                logger.warning(f"Failed to search commits for keyword '{keyword}': {e}")
                continue
        
        logger.info(f"Found {len(bug_fix_commits)} bug fix commits in {repo}")
        return bug_fix_commits
    
    def _search_commits(
        self,
        repo: str,
        keyword: str,
        max_results: int = 30
    ) -> List[Dict[str, Any]]:
        """
        Search for commits containing a keyword.
        
        Args:
            repo: Repository name
            keyword: Search keyword
            max_results: Maximum number of results to return
            
        Returns:
            List of commit data dictionaries
        """
        # Use GitHub search API
        query = f"repo:{repo} {keyword}"
        url = f"{self.api_base_url}/search/commits"
        params = {
            "q": query,
            "sort": "committer-date",
            "order": "desc",
            "per_page": min(max_results, 100)
        }
        
        response = self._make_api_request(url, params=params)
        
        if response and 'items' in response:
            return response['items']
        
        return []
    
    def _extract_examples_from_commit(
        self,
        repo: str,
        commit_data: Dict[str, Any]
    ) -> List[TrainingExample]:
        """
        Extract training examples from a commit.
        
        Args:
            repo: Repository name
            commit_data: Commit data from GitHub API
            
        Returns:
            List of TrainingExample objects
        """
        examples = []
        commit_sha = commit_data.get('sha')
        
        if not commit_sha:
            return examples
        
        # Get commit details with file changes
        commit_details = self._get_commit_details(repo, commit_sha)
        
        if not commit_details or 'files' not in commit_details:
            return examples
        
        # Process each changed file
        for file_data in commit_details['files']:
            try:
                file_examples = self._process_file_change(
                    repo, commit_sha, commit_data, file_data
                )
                examples.extend(file_examples)
                
            except Exception as e:
                logger.debug(f"Failed to process file {file_data.get('filename')}: {e}")
                continue
        
        self.stats['examples_created'] += len(examples)
        return examples
    
    def _process_file_change(
        self,
        repo: str,
        commit_sha: str,
        commit_data: Dict[str, Any],
        file_data: Dict[str, Any]
    ) -> List[TrainingExample]:
        """
        Process a single file change to extract training examples.
        
        Args:
            repo: Repository name
            commit_sha: Commit SHA
            commit_data: Full commit data
            file_data: File change data
            
        Returns:
            List of TrainingExample objects
        """
        examples = []
        filename = file_data.get('filename', '')
        
        # Check if file is a supported code file
        language = self._detect_language(filename)
        if not language:
            return examples
        
        # Skip if file was deleted or renamed without changes
        status = file_data.get('status', '')
        if status in ['removed', 'renamed'] and file_data.get('changes', 0) == 0:
            return examples
        
        # Get patch (diff)
        patch = file_data.get('patch', '')
        if not patch:
            return examples
        
        # Analyze diff to find error locations
        error_locations = self.diff_analysis(patch, filename)
        
        if not error_locations:
            return examples
        
        # Get before code (from parent commit)
        before_code = self._get_file_content_at_commit(
            repo, commit_sha, filename, parent=True
        )
        
        if not before_code:
            return examples
        
        # Determine error type and severity from commit message
        commit_message = commit_data.get('commit', {}).get('message', '')
        error_type, severity = self._classify_error_from_message(commit_message)
        
        # Create training example
        for error_loc in error_locations:
            example = TrainingExample(
                id=str(uuid.uuid4()),
                code_snippet=before_code,
                language=language,
                ast={},  # AST will be generated later in the pipeline
                ground_truth_errors=[
                    GroundTruthError(
                        type=error_type,
                        severity=severity,
                        location=error_loc,
                        verified_by=['github_commit'],
                        confidence=self._calculate_confidence(commit_data, file_data),
                        description=self._extract_error_description(
                            commit_message, patch
                        )
                    )
                ],
                metadata={
                    'source': 'github',
                    'repository': repo,
                    'commit': commit_sha,
                    'commit_message': commit_message,
                    'file': filename,
                    'timestamp': commit_data.get('commit', {}).get(
                        'committer', {}
                    ).get('date', datetime.now().isoformat())
                },
                is_synthetic=False
            )
            examples.append(example)
        
        return examples
    
    def diff_analysis(
        self,
        patch: str,
        filename: str
    ) -> List[CodeLocation]:
        """
        Analyze diff to identify error locations in the before code.
        
        Args:
            patch: Git diff patch string
            filename: Name of the file
            
        Returns:
            List of CodeLocation objects indicating where errors were fixed
        """
        error_locations = []
        
        # Parse patch to find removed/changed lines (these had errors)
        lines = patch.split('\n')
        current_line = 0
        
        for line in lines:
            # Parse hunk header to get line numbers
            if line.startswith('@@'):
                match = re.match(r'@@ -(\d+),?(\d*) \+(\d+),?(\d*) @@', line)
                if match:
                    current_line = int(match.group(1))
                continue
            
            # Lines starting with '-' were removed (had errors)
            if line.startswith('-') and not line.startswith('---'):
                error_locations.append(
                    CodeLocation(
                        file_path=filename,
                        line_start=current_line,
                        line_end=current_line,
                        column_start=0,
                        column_end=len(line) - 1
                    )
                )
                current_line += 1
            # Lines starting with ' ' are context (unchanged)
            elif line.startswith(' '):
                current_line += 1
            # Lines starting with '+' are additions (don't increment old line number)
        
        return error_locations
    
    def _detect_language(self, filename: str) -> Optional[str]:
        """
        Detect programming language from filename.
        
        Args:
            filename: Name of the file
            
        Returns:
            Language name or None if not supported
        """
        for ext, lang in self.SUPPORTED_EXTENSIONS.items():
            if filename.endswith(ext):
                return lang
        return None
    
    def _classify_error_from_message(
        self,
        commit_message: str
    ) -> tuple[ErrorType, Severity]:
        """
        Classify error type and severity from commit message.
        
        Args:
            commit_message: Commit message text
            
        Returns:
            Tuple of (ErrorType, Severity)
        """
        message_lower = commit_message.lower()
        
        # Check for security issues
        if any(kw in message_lower for kw in self.SECURITY_KEYWORDS):
            return ErrorType.SECURITY_VULNERABILITY, Severity.CRITICAL
        
        # Check for crash/critical issues
        if any(kw in message_lower for kw in ['crash', 'segfault', 'panic', 'fatal']):
            return ErrorType.NULL_POINTER, Severity.CRITICAL
        
        # Check for performance issues
        if any(kw in message_lower for kw in ['performance', 'slow', 'optimize', 'memory leak']):
            return ErrorType.PERFORMANCE_ISSUE, Severity.HIGH
        
        # Check for type errors
        if any(kw in message_lower for kw in ['type', 'typing', 'cast']):
            return ErrorType.TYPE_ERROR, Severity.MEDIUM
        
        # Default to semantic error with medium severity
        return ErrorType.SEMANTIC_ERROR, Severity.MEDIUM
    
    def _calculate_confidence(
        self,
        commit_data: Dict[str, Any],
        file_data: Dict[str, Any]
    ) -> float:
        """
        Calculate confidence score for a training example.
        
        Args:
            commit_data: Commit data
            file_data: File change data
            
        Returns:
            Confidence score between 0.0 and 1.0
        """
        confidence = 0.8  # Base confidence
        
        # Increase confidence if commit message is descriptive
        commit_message = commit_data.get('commit', {}).get('message', '')
        if len(commit_message) > 50:
            confidence += 0.05
        
        # Increase confidence if changes are small (more focused fix)
        changes = file_data.get('changes', 0)
        if changes < 10:
            confidence += 0.1
        elif changes > 100:
            confidence -= 0.1
        
        # Increase confidence if commit has been verified (merged to main)
        # This would require additional API calls, so we skip for now
        
        return min(1.0, max(0.0, confidence))
    
    def _extract_error_description(
        self,
        commit_message: str,
        patch: str
    ) -> str:
        """
        Extract error description from commit message and patch.
        
        Args:
            commit_message: Commit message
            patch: Git diff patch
            
        Returns:
            Error description string
        """
        # Use first line of commit message as description
        first_line = commit_message.split('\n')[0].strip()
        
        if not first_line:
            return "Bug fix identified from commit"
        
        return first_line[:200]  # Limit length
    
    def _get_commit_details(
        self,
        repo: str,
        commit_sha: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get detailed commit information including file changes.
        
        Args:
            repo: Repository name
            commit_sha: Commit SHA
            
        Returns:
            Commit details dictionary or None
        """
        url = f"{self.api_base_url}/repos/{repo}/commits/{commit_sha}"
        return self._make_api_request(url)
    
    def _get_file_content_at_commit(
        self,
        repo: str,
        commit_sha: str,
        filename: str,
        parent: bool = False
    ) -> Optional[str]:
        """
        Get file content at a specific commit.
        
        Args:
            repo: Repository name
            commit_sha: Commit SHA
            filename: File path
            parent: If True, get content from parent commit
            
        Returns:
            File content as string or None
        """
        try:
            # If parent is requested, get parent commit SHA first
            if parent:
                commit_details = self._get_commit_details(repo, commit_sha)
                if not commit_details or 'parents' not in commit_details:
                    return None
                
                parents = commit_details['parents']
                if not parents:
                    return None
                
                commit_sha = parents[0]['sha']
            
            # Get file content
            url = f"{self.api_base_url}/repos/{repo}/contents/{quote(filename)}"
            params = {'ref': commit_sha}
            
            response = self._make_api_request(url, params=params)
            
            if response and 'content' in response:
                import base64
                content = base64.b64decode(response['content']).decode('utf-8')
                return content
            
        except Exception as e:
            logger.debug(f"Failed to get file content: {e}")
        
        return None
    
    def _deduplicate_commits(
        self,
        commits: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Remove duplicate commits based on SHA.
        
        Args:
            commits: List of commit data dictionaries
            
        Returns:
            Deduplicated list of commits
        """
        seen_shas: Set[str] = set()
        unique_commits = []
        
        for commit in commits:
            sha = commit.get('sha')
            if sha and sha not in seen_shas:
                seen_shas.add(sha)
                unique_commits.append(commit)
        
        return unique_commits
    
    def _make_api_request(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Make a request to the GitHub API with error handling.
        
        Args:
            url: API endpoint URL
            params: Query parameters
            
        Returns:
            Response JSON or None
            
        Raises:
            RateLimitError: If rate limit is exceeded
            GitHubAPIError: If API request fails
        """
        self.stats['api_calls'] += 1
        
        try:
            with httpx.Client(timeout=30.0) as client:
                response = client.get(url, headers=self.headers, params=params)
                
                # Update rate limit info
                self.rate_limit_remaining = int(
                    response.headers.get('X-RateLimit-Remaining', 5000)
                )
                self.rate_limit_reset_time = int(
                    response.headers.get('X-RateLimit-Reset', 0)
                )
                
                # Handle rate limiting
                if response.status_code == 403 and self.rate_limit_remaining == 0:
                    raise RateLimitError(
                        f"Rate limit exceeded. Resets at {self.rate_limit_reset_time}"
                    )
                
                # Handle other errors
                if response.status_code >= 400:
                    logger.warning(
                        f"GitHub API request failed: {response.status_code} - {response.text}"
                    )
                    return None
                
                return response.json()
                
        except RateLimitError:
            # Re-raise rate limit errors
            raise
        except httpx.TimeoutException:
            logger.warning(f"Request timeout for {url}")
            return None
        except Exception as e:
            logger.error(f"API request failed: {e}")
            raise GitHubAPIError(f"Failed to make API request: {e}")
    
    def _check_rate_limit(self):
        """
        Check rate limit and sleep if necessary.
        
        Raises:
            RateLimitError: If rate limit is exceeded and reset time is far away
        """
        if self.rate_limit_remaining < 100:
            current_time = time.time()
            sleep_time = self.rate_limit_reset_time - current_time
            
            if sleep_time > 0:
                if sleep_time > 3600:  # More than 1 hour
                    raise RateLimitError(
                        f"Rate limit exceeded. Would need to wait {sleep_time/3600:.1f} hours"
                    )
                
                logger.info(f"Rate limit low. Sleeping for {sleep_time:.0f} seconds")
                time.sleep(sleep_time + 1)
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get collection statistics.
        
        Returns:
            Dictionary with statistics
        """
        return self.stats.copy()
