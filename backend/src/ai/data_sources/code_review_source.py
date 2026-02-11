"""
Code review comments data source for collecting expert feedback.

This module collects training data from code review platforms like
GitHub Pull Requests, Gerrit, and Phabricator.
"""

import logging
import re
from typing import List, Optional, Dict, Any
import requests
from datetime import datetime

from src.models.training import TrainingExample, GroundTruthError
from src.models.error import ErrorType, Severity


logger = logging.getLogger(__name__)


class CodeReviewSource:
    """
    Collect training data from code review platforms.
    
    Focuses on:
    - Code review comments
    - Requested changes
    - Rejected code patterns
    - Expert feedback
    """
    
    def __init__(
        self,
        github_token: Optional[str] = None,
        max_samples: int = 5000
    ):
        """
        Initialize code review data source.
        
        Args:
            github_token: GitHub API token
            max_samples: Maximum samples to collect
        """
        self.github_token = github_token
        self.max_samples = max_samples
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'AI-Code-Analyzer/1.0'
        })
    
    def collect(self) -> List[TrainingExample]:
        """
        Collect training examples from all code review platforms.
        
        Returns:
            List of TrainingExample objects
        """
        examples = []
        
        # Collect from GitHub Pull Requests
        if self.github_token:
            try:
                github_examples = self._collect_from_github_prs()
                examples.extend(github_examples)
                logger.info(f"Collected {len(github_examples)} examples from GitHub PRs")
            except Exception as e:
                logger.error(f"Failed to collect from GitHub PRs: {e}")
        
        logger.info(f"Total collected from code reviews: {len(examples)}")
        return examples[:self.max_samples]
    
    def _collect_from_github_prs(self) -> List[TrainingExample]:
        """
        Collect code review comments from GitHub Pull Requests.
        
        Returns:
            List of TrainingExample objects
        """
        examples = []
        
        # Set authorization header
        self.session.headers.update({
            'Authorization': f'token {self.github_token}',
            'Accept': 'application/vnd.github.v3+json'
        })
        
        # Popular repositories with active code reviews
        popular_repos = [
            'facebook/react',
            'microsoft/vscode',
            'nodejs/node',
            'python/cpython',
            'golang/go',
            'rust-lang/rust',
            'tensorflow/tensorflow',
            'kubernetes/kubernetes'
        ]
        
        for repo in popular_repos:
            try:
                # Get recent merged PRs with review comments
                url = f"https://api.github.com/repos/{repo}/pulls"
                
                response = self.session.get(
                    url,
                    params={
                        'state': 'closed',
                        'sort': 'updated',
                        'direction': 'desc',
                        'per_page': 10
                    },
                    timeout=30
                )
                
                if response.status_code != 200:
                    logger.warning(f"GitHub API returned status {response.status_code}")
                    continue
                
                pulls = response.json()
                
                for pr in pulls:
                    if not pr.get('merged_at'):
                        continue
                    
                    # Get review comments for this PR
                    comments_url = pr['review_comments_url']
                    
                    comments_response = self.session.get(
                        comments_url,
                        timeout=30
                    )
                    
                    if comments_response.status_code != 200:
                        continue
                    
                    comments = comments_response.json()
                    
                    for comment in comments:
                        # Extract code snippet and review feedback
                        diff_hunk = comment.get('diff_hunk', '')
                        body = comment.get('body', '')
                        path = comment.get('path', '')
                        
                        if not diff_hunk or not body:
                            continue
                        
                        # Extract code from diff
                        code = self._extract_code_from_diff(diff_hunk)
                        if not code:
                            continue
                        
                        # Determine language from file path
                        language = self._detect_language_from_path(path)
                        
                        # Create error from review comment
                        error = self._create_error_from_review(body, comment)
                        
                        example = TrainingExample(
                            id=f"github_pr_{pr['number']}_{comment['id']}",
                            code_snippet=code,
                            language=language,
                            ground_truth_errors=[error],
                            metadata={
                                'source': 'github_pr_review',
                                'repo': repo,
                                'pr_number': pr['number'],
                                'pr_title': pr['title'],
                                'file_path': path,
                                'reviewer': comment.get('user', {}).get('login'),
                                'comment': body,
                                'created_at': comment.get('created_at')
                            }
                        )
                        
                        examples.append(example)
                
                # Rate limiting
                import time
                time.sleep(2)
                
            except Exception as e:
                logger.error(f"Error collecting from {repo}: {e}")
                continue
        
        return examples
    
    def _extract_code_from_diff(self, diff_hunk: str) -> str:
        """
        Extract code from diff hunk.
        
        Args:
            diff_hunk: Git diff hunk
            
        Returns:
            Extracted code
        """
        lines = []
        
        for line in diff_hunk.split('\n'):
            # Skip diff metadata
            if line.startswith('@@'):
                continue
            
            # Extract code lines (remove +/- prefix)
            if line.startswith('+') or line.startswith('-'):
                lines.append(line[1:])
            elif line.startswith(' '):
                lines.append(line[1:])
        
        return '\n'.join(lines).strip()
    
    def _detect_language_from_path(self, path: str) -> str:
        """
        Detect programming language from file path.
        
        Args:
            path: File path
            
        Returns:
            Language name
        """
        extension_map = {
            '.py': 'python',
            '.js': 'javascript',
            '.ts': 'typescript',
            '.jsx': 'javascript',
            '.tsx': 'typescript',
            '.java': 'java',
            '.cpp': 'cpp',
            '.cc': 'cpp',
            '.c': 'c',
            '.h': 'c',
            '.cs': 'csharp',
            '.go': 'go',
            '.rs': 'rust',
            '.rb': 'ruby',
            '.php': 'php',
            '.swift': 'swift',
            '.kt': 'kotlin',
            '.scala': 'scala'
        }
        
        for ext, lang in extension_map.items():
            if path.endswith(ext):
                return lang
        
        return 'unknown'
    
    def _create_error_from_review(
        self,
        comment_body: str,
        comment: Dict[str, Any]
    ) -> GroundTruthError:
        """
        Create error object from review comment.
        
        Args:
            comment_body: Review comment text
            comment: Full comment data
            
        Returns:
            GroundTruthError object
        """
        # Analyze comment to determine error type and severity
        comment_lower = comment_body.lower()
        
        error_type = ErrorType.CODE_SMELL
        severity = Severity.LOW
        
        # Security-related comments
        if any(word in comment_lower for word in [
            'security', 'vulnerability', 'exploit', 'injection', 'xss', 'csrf'
        ]):
            error_type = ErrorType.SECURITY_VULNERABILITY
            severity = Severity.CRITICAL
        
        # Performance-related comments
        elif any(word in comment_lower for word in [
            'performance', 'slow', 'optimize', 'inefficient', 'memory leak'
        ]):
            error_type = ErrorType.PERFORMANCE_ISSUE
            severity = Severity.MEDIUM
        
        # Logic errors
        elif any(word in comment_lower for word in [
            'bug', 'error', 'wrong', 'incorrect', 'broken', 'fail'
        ]):
            error_type = ErrorType.LOGIC_ERROR
            severity = Severity.HIGH
        
        # Code quality issues
        elif any(word in comment_lower for word in [
            'refactor', 'clean', 'readable', 'maintainable', 'duplicate'
        ]):
            error_type = ErrorType.CODE_SMELL
            severity = Severity.LOW
        
        return GroundTruthError(
            type=error_type,
            severity=severity,
            line_number=comment.get('line', 1) or 1,
            column_number=0,
            message=comment_body[:200],  # Truncate long comments
            confidence=0.85,
            verified_by=['code_review', 'expert']
        )
