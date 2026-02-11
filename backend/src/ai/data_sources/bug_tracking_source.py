"""
Bug tracking systems data source for collecting real-world bug reports.

This module collects training data from bug tracking systems like JIRA,
Bugzilla, and GitHub Issues.
"""

import logging
import re
from typing import List, Optional, Dict, Any
import requests
from datetime import datetime, timedelta

from src.models.training import TrainingExample, GroundTruthError
from src.models.error import ErrorType, Severity


logger = logging.getLogger(__name__)


class BugTrackingSource:
    """
    Collect training data from bug tracking systems.
    
    Focuses on:
    - Bug reports with code snippets
    - Stack traces
    - Error descriptions
    - Fix commits
    """
    
    def __init__(
        self,
        github_token: Optional[str] = None,
        jira_url: Optional[str] = None,
        jira_email: Optional[str] = None,
        jira_api_token: Optional[str] = None,
        max_samples: int = 5000
    ):
        """
        Initialize bug tracking data source.
        
        Args:
            github_token: GitHub API token
            jira_url: JIRA instance URL
            jira_email: JIRA user email
            jira_api_token: JIRA API token
            max_samples: Maximum samples to collect
        """
        self.github_token = github_token
        self.jira_url = jira_url
        self.jira_email = jira_email
        self.jira_api_token = jira_api_token
        self.max_samples = max_samples
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'AI-Code-Analyzer/1.0'
        })
    
    def collect(self) -> List[TrainingExample]:
        """
        Collect training examples from all bug tracking systems.
        
        Returns:
            List of TrainingExample objects
        """
        examples = []
        
        # Collect from GitHub Issues
        if self.github_token:
            try:
                github_examples = self._collect_from_github_issues()
                examples.extend(github_examples)
                logger.info(f"Collected {len(github_examples)} examples from GitHub Issues")
            except Exception as e:
                logger.error(f"Failed to collect from GitHub Issues: {e}")
        
        # Collect from JIRA
        if self.jira_url and self.jira_email and self.jira_api_token:
            try:
                jira_examples = self._collect_from_jira()
                examples.extend(jira_examples)
                logger.info(f"Collected {len(jira_examples)} examples from JIRA")
            except Exception as e:
                logger.error(f"Failed to collect from JIRA: {e}")
        
        logger.info(f"Total collected from bug tracking: {len(examples)}")
        return examples[:self.max_samples]
    
    def _collect_from_github_issues(self) -> List[TrainingExample]:
        """
        Collect bug reports from GitHub Issues.
        
        Returns:
            List of TrainingExample objects
        """
        examples = []
        
        # GitHub API endpoint
        url = "https://api.github.com/search/issues"
        
        # Set authorization header
        self.session.headers.update({
            'Authorization': f'token {self.github_token}',
            'Accept': 'application/vnd.github.v3+json'
        })
        
        # Search for issues with code snippets and bug labels
        # Focus on popular repositories
        popular_repos = [
            'facebook/react',
            'microsoft/vscode',
            'nodejs/node',
            'python/cpython',
            'golang/go'
        ]
        
        for repo in popular_repos:
            try:
                # Search for closed bug issues with code
                query = f'repo:{repo} is:issue is:closed label:bug'
                
                response = self.session.get(
                    url,
                    params={
                        'q': query,
                        'sort': 'updated',
                        'order': 'desc',
                        'per_page': 20
                    },
                    timeout=30
                )
                
                if response.status_code != 200:
                    logger.warning(f"GitHub API returned status {response.status_code}")
                    continue
                
                data = response.json()
                issues = data.get('items', [])
                
                for issue in issues:
                    # Extract code snippets from issue body
                    body = issue.get('body', '')
                    if not body:
                        continue
                    
                    code_snippets = self._extract_code_snippets(body)
                    
                    for snippet, language in code_snippets:
                        # Create error from issue
                        error = self._create_error_from_issue(issue)
                        
                        example = TrainingExample(
                            id=f"github_issue_{issue['id']}_{hash(snippet)}",
                            code_snippet=snippet,
                            language=language or 'unknown',
                            ground_truth_errors=[error],
                            metadata={
                                'source': 'github_issues',
                                'repo': repo,
                                'issue_number': issue['number'],
                                'issue_title': issue['title'],
                                'issue_url': issue['html_url'],
                                'created_at': issue['created_at'],
                                'closed_at': issue.get('closed_at')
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
    
    def _collect_from_jira(self) -> List[TrainingExample]:
        """
        Collect bug reports from JIRA.
        
        Returns:
            List of TrainingExample objects
        """
        examples = []
        
        # JIRA REST API endpoint
        url = f"{self.jira_url}/rest/api/3/search"
        
        # Set basic auth
        self.session.auth = (self.jira_email, self.jira_api_token)
        
        try:
            # JQL query for bugs with code
            jql = 'project = YOUR_PROJECT AND issuetype = Bug AND status = Closed'
            
            response = self.session.get(
                url,
                params={
                    'jql': jql,
                    'maxResults': 100,
                    'fields': 'summary,description,created,resolved'
                },
                timeout=30
            )
            
            if response.status_code != 200:
                logger.warning(f"JIRA API returned status {response.status_code}")
                return examples
            
            data = response.json()
            issues = data.get('issues', [])
            
            for issue in issues:
                fields = issue.get('fields', {})
                description = fields.get('description', '')
                
                if not description:
                    continue
                
                # Extract code from JIRA description
                # JIRA uses {code} blocks
                code_blocks = re.findall(
                    r'\{code(?::(\w+))?\}(.*?)\{code\}',
                    description,
                    re.DOTALL
                )
                
                for language, code in code_blocks:
                    if not code.strip():
                        continue
                    
                    error = GroundTruthError(
                        type=ErrorType.LOGIC_ERROR,
                        severity=Severity.MEDIUM,
                        line_number=1,
                        column_number=0,
                        message=fields.get('summary', 'Bug from JIRA'),
                        confidence=0.7,
                        verified_by=['jira', 'bug_report']
                    )
                    
                    example = TrainingExample(
                        id=f"jira_{issue['key']}_{hash(code)}",
                        code_snippet=code.strip(),
                        language=language or 'unknown',
                        ground_truth_errors=[error],
                        metadata={
                            'source': 'jira',
                            'issue_key': issue['key'],
                            'summary': fields.get('summary'),
                            'created': fields.get('created'),
                            'resolved': fields.get('resolved')
                        }
                    )
                    
                    examples.append(example)
        
        except Exception as e:
            logger.error(f"Error collecting from JIRA: {e}")
        
        return examples
    
    def _extract_code_snippets(
        self,
        text: str
    ) -> List[tuple[str, Optional[str]]]:
        """
        Extract code snippets from markdown text.
        
        Args:
            text: Markdown text
            
        Returns:
            List of (code, language) tuples
        """
        snippets = []
        
        # Match markdown code blocks with language
        pattern = r'```(\w+)?\n(.*?)```'
        matches = re.findall(pattern, text, re.DOTALL)
        
        for language, code in matches:
            if code.strip():
                snippets.append((code.strip(), language or None))
        
        return snippets
    
    def _create_error_from_issue(
        self,
        issue: Dict[str, Any]
    ) -> GroundTruthError:
        """
        Create error object from GitHub issue.
        
        Args:
            issue: GitHub issue data
            
        Returns:
            GroundTruthError object
        """
        # Determine error type from labels
        labels = [label['name'].lower() for label in issue.get('labels', [])]
        
        error_type = ErrorType.LOGIC_ERROR
        severity = Severity.MEDIUM
        
        if 'security' in labels or 'vulnerability' in labels:
            error_type = ErrorType.SECURITY_VULNERABILITY
            severity = Severity.CRITICAL
        elif 'performance' in labels:
            error_type = ErrorType.PERFORMANCE_ISSUE
            severity = Severity.MEDIUM
        elif 'crash' in labels or 'runtime' in labels:
            error_type = ErrorType.RUNTIME_ERROR
            severity = Severity.HIGH
        
        return GroundTruthError(
            type=error_type,
            severity=severity,
            line_number=1,
            column_number=0,
            message=issue.get('title', 'Bug from GitHub issue'),
            confidence=0.8,
            verified_by=['github_issue', 'community']
        )
