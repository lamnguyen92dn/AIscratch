"""
Data sources for training dataset collection.

This module provides various data sources for collecting training examples:
- GitHubDataSource: Mine GitHub repositories for bug fix commits
- CVEDataSource: Collect vulnerability examples from CVE database
- StaticAnalysisSource: Run static analysis tools and collect results
- SyntheticDataGenerator: Generate synthetic training examples
- CompetitiveProgrammingSource: Collect from LeetCode, Codeforces, HackerRank
- AcademicDatasetsSource: Collect from Defects4J, CodeXGLUE, Devign
- BugTrackingSource: Collect from JIRA, Bugzilla, GitHub Issues
- CodeReviewSource: Collect from GitHub PRs, Gerrit, Phabricator
"""

from .github_source import GitHubDataSource
from .cve_source import CVEDataSource
from .static_analysis_source import StaticAnalysisSource
from .synthetic_data_generator import SyntheticDataGenerator
from .competitive_programming_source import CompetitiveProgrammingSource
from .academic_datasets_source import AcademicDatasetsSource
from .bug_tracking_source import BugTrackingSource
from .code_review_source import CodeReviewSource

__all__ = [
    'GitHubDataSource',
    'CVEDataSource',
    'StaticAnalysisSource',
    'SyntheticDataGenerator',
    'CompetitiveProgrammingSource',
    'AcademicDatasetsSource',
    'BugTrackingSource',
    'CodeReviewSource'
]
