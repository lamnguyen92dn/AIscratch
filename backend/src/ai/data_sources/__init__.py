"""
Data sources for training dataset collection.

This module provides various data sources for collecting training examples:
- GitHubDataSource: Mine GitHub repositories for bug fix commits
- CVEDataSource: Collect vulnerability examples from CVE database
- StaticAnalysisSource: Run static analysis tools and collect results
- SyntheticDataGenerator: Generate synthetic training examples
"""

from .github_source import GitHubDataSource
from .cve_source import CVEDataSource
from .static_analysis_source import StaticAnalysisSource
from .synthetic_data_generator import SyntheticDataGenerator

__all__ = [
    'GitHubDataSource',
    'CVEDataSource',
    'StaticAnalysisSource',
    'SyntheticDataGenerator'
]
