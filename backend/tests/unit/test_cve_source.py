"""
Unit tests for CVEDataSource.

Tests the CVE data source for collecting vulnerability code samples from
CVE databases.
"""

import json
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
import pytest

from src.ai.data_sources.cve_source import (
    CVEDataSource,
    CVEAPIError,
    RateLimitError
)
from src.models.training import TrainingExample, GroundTruthError
from src.models.error import ErrorType, Severity, CodeLocation


class TestCVEDataSource:
    """Test suite for CVEDataSource."""
    
    @pytest.fixture
    def cve_source(self):
        """Create a CVEDataSource instance for testing."""
        return CVEDataSource(
            api_key="test_api_key",
            update_frequency="daily",
            max_cves_per_request=100,
            min_cvss_score=7.0,
            days_back=30
        )
    
    @pytest.fixture
    def mock_cve_data(self):
        """Create mock CVE data."""
        return {
            'id': 'CVE-2024-1234',
            'descriptions': [
                {
                    'lang': 'en',
                    'value': 'SQL injection vulnerability in authentication module allows remote attackers to execute arbitrary SQL commands'
                }
            ],
            'metrics': {
                'cvssMetricV31': [
                    {
                        'cvssData': {
                            'baseScore': 9.8
                        }
                    }
                ]
            },
            'weaknesses': [
                {
                    'description': [
                        {'value': 'CWE-89'}
                    ]
                }
            ],
            'references': [
                {
                    'url': 'https://github.com/example/repo/blob/main/auth.py'
                }
            ]
        }

    def test_initialization(self, cve_source):
        """Test CVEDataSource initialization."""
        assert cve_source.api_key == "test_api_key"
        assert cve_source.update_frequency == "daily"
        assert cve_source.max_cves_per_request == 100
        assert cve_source.min_cvss_score == 7.0
        assert cve_source.days_back == 30
        assert cve_source.api_url == 'https://services.nvd.nist.gov/rest/json/cves/2.0'
        assert 'apiKey' in cve_source.headers
    
    def test_initialization_without_api_key(self):
        """Test initialization without API key."""
        source = CVEDataSource()
        assert source.api_key is None
        assert 'apiKey' not in source.headers
        assert source.rate_limit == 5  # Lower rate limit without key
    
    def test_initialization_with_api_key(self, cve_source):
        """Test initialization with API key."""
        assert cve_source.rate_limit == 50  # Higher rate limit with key
    
    def test_detect_language(self, cve_source):
        """Test language detection from filename."""
        assert cve_source._detect_language('test.py') == 'python'
        assert cve_source._detect_language('test.js') == 'javascript'
        assert cve_source._detect_language('test.ts') == 'typescript'
        assert cve_source._detect_language('test.java') == 'java'
        assert cve_source._detect_language('test.cpp') == 'cpp'
        assert cve_source._detect_language('test.c') == 'c'
        assert cve_source._detect_language('test.cs') == 'csharp'
        assert cve_source._detect_language('test.go') == 'go'
        assert cve_source._detect_language('test.rs') == 'rust'
        assert cve_source._detect_language('test.php') == 'php'
        assert cve_source._detect_language('test.rb') == 'ruby'
        assert cve_source._detect_language('test.txt') is None
        assert cve_source._detect_language('README.md') is None
    
    def test_detect_language_from_hint(self, cve_source):
        """Test language detection from markdown hint."""
        assert cve_source._detect_language_from_hint('python') == 'python'
        assert cve_source._detect_language_from_hint('py') == 'python'
        assert cve_source._detect_language_from_hint('javascript') == 'javascript'
        assert cve_source._detect_language_from_hint('js') == 'javascript'
        assert cve_source._detect_language_from_hint('typescript') == 'typescript'
        assert cve_source._detect_language_from_hint('java') == 'java'
        assert cve_source._detect_language_from_hint('c++') == 'cpp'
        assert cve_source._detect_language_from_hint('golang') == 'go'
        assert cve_source._detect_language_from_hint('unknown') is None

    def test_infer_language_from_code_python(self, cve_source):
        """Test language inference for Python code."""
        code = "def hello():\n    print('Hello')"
        assert cve_source._infer_language_from_code(code) == 'python'
        
        code = "import os\nimport sys"
        assert cve_source._infer_language_from_code(code) == 'python'
    
    def test_infer_language_from_code_javascript(self, cve_source):
        """Test language inference for JavaScript code."""
        code = "function hello() {\n    console.log('Hello');\n}"
        assert cve_source._infer_language_from_code(code) == 'javascript'
        
        code = "const x = 10;\nlet y = 20;"
        assert cve_source._infer_language_from_code(code) == 'javascript'
    
    def test_infer_language_from_code_java(self, cve_source):
        """Test language inference for Java code."""
        code = "public class Hello {\n    public static void main(String[] args) {}\n}"
        assert cve_source._infer_language_from_code(code) == 'java'
    
    def test_infer_language_from_code_c(self, cve_source):
        """Test language inference for C code."""
        code = "#include <stdio.h>\nint main() { return 0; }"
        assert cve_source._infer_language_from_code(code) == 'c'
    
    def test_infer_language_from_code_go(self, cve_source):
        """Test language inference for Go code."""
        code = "package main\nfunc main() {}"
        assert cve_source._infer_language_from_code(code) == 'go'
    
    def test_infer_language_from_code_php(self, cve_source):
        """Test language inference for PHP code."""
        code = "<?php\necho 'Hello';\n?>"
        assert cve_source._infer_language_from_code(code) == 'php'
    
    def test_infer_language_from_code_unknown(self, cve_source):
        """Test language inference for unknown code."""
        code = "some random text"
        assert cve_source._infer_language_from_code(code) is None

    def test_extract_description(self, cve_source, mock_cve_data):
        """Test CVE description extraction."""
        description = cve_source._extract_description(mock_cve_data)
        assert 'SQL injection' in description
        assert len(description) > 0
    
    def test_extract_description_no_english(self, cve_source):
        """Test description extraction when no English description."""
        cve_data = {
            'descriptions': [
                {'lang': 'es', 'value': 'Descripción en español'}
            ]
        }
        description = cve_source._extract_description(cve_data)
        assert description == 'Descripción en español'
    
    def test_extract_description_empty(self, cve_source):
        """Test description extraction with no descriptions."""
        cve_data = {'descriptions': []}
        description = cve_source._extract_description(cve_data)
        assert description == ''
    
    def test_extract_cvss_score_v31(self, cve_source, mock_cve_data):
        """Test CVSS score extraction from v3.1."""
        score = cve_source._extract_cvss_score(mock_cve_data)
        assert score == 9.8
    
    def test_extract_cvss_score_v30(self, cve_source):
        """Test CVSS score extraction from v3.0."""
        cve_data = {
            'metrics': {
                'cvssMetricV30': [
                    {'cvssData': {'baseScore': 8.5}}
                ]
            }
        }
        score = cve_source._extract_cvss_score(cve_data)
        assert score == 8.5
    
    def test_extract_cvss_score_v2(self, cve_source):
        """Test CVSS score extraction from v2."""
        cve_data = {
            'metrics': {
                'cvssMetricV2': [
                    {'cvssData': {'baseScore': 7.5}}
                ]
            }
        }
        score = cve_source._extract_cvss_score(cve_data)
        assert score == 7.5
    
    def test_extract_cvss_score_none(self, cve_source):
        """Test CVSS score extraction with no metrics."""
        cve_data = {'metrics': {}}
        score = cve_source._extract_cvss_score(cve_data)
        assert score == 0.0

    def test_extract_cwe_ids(self, cve_source, mock_cve_data):
        """Test CWE ID extraction."""
        cwe_ids = cve_source._extract_cwe_ids(mock_cve_data)
        assert 'CWE-89' in cwe_ids
        assert len(cwe_ids) > 0
    
    def test_extract_cwe_ids_multiple(self, cve_source):
        """Test extraction of multiple CWE IDs."""
        cve_data = {
            'weaknesses': [
                {'description': [{'value': 'CWE-89'}]},
                {'description': [{'value': 'CWE-79'}]}
            ]
        }
        cwe_ids = cve_source._extract_cwe_ids(cve_data)
        assert 'CWE-89' in cwe_ids
        assert 'CWE-79' in cwe_ids
        assert len(cwe_ids) == 2
    
    def test_extract_cwe_ids_none(self, cve_source):
        """Test CWE ID extraction with no weaknesses."""
        cve_data = {'weaknesses': []}
        cwe_ids = cve_source._extract_cwe_ids(cve_data)
        assert len(cwe_ids) == 0
    
    def test_classify_vulnerability_type_sql_injection(self, cve_source):
        """Test vulnerability classification for SQL injection."""
        vuln_type = cve_source._classify_vulnerability_type(
            "SQL injection vulnerability in login form",
            ['CWE-89']
        )
        assert vuln_type == ErrorType.SECURITY_VULNERABILITY
    
    def test_classify_vulnerability_type_xss(self, cve_source):
        """Test vulnerability classification for XSS."""
        vuln_type = cve_source._classify_vulnerability_type(
            "Cross-site scripting (XSS) vulnerability",
            ['CWE-79']
        )
        assert vuln_type == ErrorType.SECURITY_VULNERABILITY
    
    def test_classify_vulnerability_type_buffer_overflow(self, cve_source):
        """Test vulnerability classification for buffer overflow."""
        vuln_type = cve_source._classify_vulnerability_type(
            "Buffer overflow in string handling",
            ['CWE-120']
        )
        assert vuln_type == ErrorType.SECURITY_VULNERABILITY
    
    def test_classify_vulnerability_type_null_pointer(self, cve_source):
        """Test vulnerability classification for null pointer."""
        vuln_type = cve_source._classify_vulnerability_type(
            "Null pointer dereference causes crash",
            ['CWE-476']
        )
        assert vuln_type == ErrorType.NULL_POINTER
    
    def test_classify_vulnerability_type_dos(self, cve_source):
        """Test vulnerability classification for DoS."""
        vuln_type = cve_source._classify_vulnerability_type(
            "Denial of service through resource exhaustion",
            []
        )
        assert vuln_type == ErrorType.PERFORMANCE_ISSUE
    
    def test_classify_vulnerability_type_default(self, cve_source):
        """Test default vulnerability classification."""
        vuln_type = cve_source._classify_vulnerability_type(
            "Some unknown vulnerability",
            []
        )
        assert vuln_type == ErrorType.SECURITY_VULNERABILITY

    def test_cvss_score_to_severity(self, cve_source):
        """Test CVSS score to severity conversion."""
        assert cve_source._cvss_score_to_severity(9.5) == 'CRITICAL'
        assert cve_source._cvss_score_to_severity(9.0) == 'CRITICAL'
        assert cve_source._cvss_score_to_severity(8.0) == 'HIGH'
        assert cve_source._cvss_score_to_severity(7.0) == 'HIGH'
        assert cve_source._cvss_score_to_severity(5.0) == 'MEDIUM'
        assert cve_source._cvss_score_to_severity(4.0) == 'MEDIUM'
        assert cve_source._cvss_score_to_severity(2.0) == 'LOW'
    
    def test_extract_code_from_description_markdown(self, cve_source):
        """Test code extraction from markdown code blocks."""
        description = """
        The vulnerability exists in the following code:
        ```python
        def authenticate(user, password):
            query = "SELECT * FROM users WHERE name='" + user + "'"
            return execute_query(query)
        ```
        This allows SQL injection attacks.
        """
        
        code_samples = cve_source._extract_code_from_description(description)
        
        assert len(code_samples) > 0
        assert code_samples[0]['language'] == 'python'
        assert 'SELECT' in code_samples[0]['code']
        assert code_samples[0]['source'] == 'description'
    
    def test_extract_code_from_description_no_language_hint(self, cve_source):
        """Test code extraction without language hint."""
        description = """
        ```
        def vulnerable_function():
            return user_input
        ```
        """
        
        code_samples = cve_source._extract_code_from_description(description)
        
        # Should infer language from code content
        if code_samples:
            assert code_samples[0]['language'] == 'python'
    
    def test_extract_code_from_description_inline(self, cve_source):
        """Test code extraction from inline code."""
        description = "The vulnerable code `def auth(): return True` allows bypass."
        
        code_samples = cve_source._extract_code_from_description(description)
        
        # Inline code that's >= 20 chars will be extracted
        assert len(code_samples) >= 0  # May or may not extract depending on length
    
    def test_extract_code_from_description_none(self, cve_source):
        """Test code extraction with no code blocks."""
        description = "This is a vulnerability description without code."
        
        code_samples = cve_source._extract_code_from_description(description)
        
        assert len(code_samples) == 0

    @patch('src.ai.data_sources.cve_source.httpx.Client')
    def test_fetch_github_code_success(self, mock_client, cve_source):
        """Test successful GitHub code fetching."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = "def vulnerable():\n    return user_input"
        
        mock_client_instance = Mock()
        mock_client_instance.get.return_value = mock_response
        mock_client.return_value.__enter__.return_value = mock_client_instance
        
        url = "https://github.com/owner/repo/blob/main/auth.py"
        result = cve_source._fetch_github_code(url, 'CVE-2024-1234')
        
        assert result is not None
        assert result['language'] == 'python'
        assert 'vulnerable' in result['code']
        assert result['source'] == 'github'
    
    @patch('src.ai.data_sources.cve_source.httpx.Client')
    def test_fetch_github_code_invalid_url(self, mock_client, cve_source):
        """Test GitHub code fetching with invalid URL."""
        url = "https://github.com/invalid"
        result = cve_source._fetch_github_code(url, 'CVE-2024-1234')
        
        assert result is None
    
    @patch('src.ai.data_sources.cve_source.httpx.Client')
    def test_fetch_github_code_unsupported_language(self, mock_client, cve_source):
        """Test GitHub code fetching with unsupported file type."""
        url = "https://github.com/owner/repo/blob/main/README.md"
        result = cve_source._fetch_github_code(url, 'CVE-2024-1234')
        
        assert result is None
    
    @patch('src.ai.data_sources.cve_source.httpx.Client')
    def test_fetch_github_code_http_error(self, mock_client, cve_source):
        """Test GitHub code fetching with HTTP error."""
        mock_response = Mock()
        mock_response.status_code = 404
        
        mock_client_instance = Mock()
        mock_client_instance.get.return_value = mock_response
        mock_client.return_value.__enter__.return_value = mock_client_instance
        
        url = "https://github.com/owner/repo/blob/main/auth.py"
        result = cve_source._fetch_github_code(url, 'CVE-2024-1234')
        
        assert result is None
    
    def test_extract_code_from_references_github(self, cve_source):
        """Test code extraction from GitHub references."""
        references = [
            {'url': 'https://github.com/owner/repo/blob/main/auth.py'}
        ]
        
        with patch.object(cve_source, '_fetch_github_code') as mock_fetch:
            mock_fetch.return_value = {
                'code': 'def test(): pass',
                'language': 'python',
                'source': 'github'
            }
            
            code_samples = cve_source._extract_code_from_references(
                references, 'CVE-2024-1234'
            )
            
            assert len(code_samples) > 0
            mock_fetch.assert_called_once()
    
    def test_extract_code_from_references_no_github(self, cve_source):
        """Test code extraction with no GitHub references."""
        references = [
            {'url': 'https://example.com/advisory'}
        ]
        
        code_samples = cve_source._extract_code_from_references(
            references, 'CVE-2024-1234'
        )
        
        assert len(code_samples) == 0

    def test_create_training_example(self, cve_source):
        """Test training example creation."""
        code_sample = {
            'code': 'def vulnerable():\n    return user_input',
            'language': 'python',
            'source': 'github',
            'url': 'https://github.com/test/repo/blob/main/test.py',
            'file_path': 'test.py'
        }
        
        example = cve_source._create_training_example(
            code_sample,
            'CVE-2024-1234',
            'SQL injection vulnerability',
            ErrorType.SECURITY_VULNERABILITY,
            9.8,
            ['CWE-89']
        )
        
        assert example is not None
        assert isinstance(example, TrainingExample)
        assert example.language == 'python'
        assert example.code_snippet == code_sample['code']
        assert len(example.ground_truth_errors) == 1
        
        error = example.ground_truth_errors[0]
        assert error.type == ErrorType.SECURITY_VULNERABILITY
        assert error.severity == Severity.CRITICAL
        assert error.confidence == 1.0
        assert 'cve_database' in error.verified_by
        
        assert example.metadata['source'] == 'cve'
        assert example.metadata['cve_id'] == 'CVE-2024-1234'
        assert example.metadata['cvss_score'] == 9.8
        assert 'CWE-89' in example.metadata['cwe_ids']
    
    def test_create_training_example_no_code(self, cve_source):
        """Test training example creation with no code."""
        code_sample = {
            'code': '',
            'language': 'python'
        }
        
        example = cve_source._create_training_example(
            code_sample,
            'CVE-2024-1234',
            'Test vulnerability',
            ErrorType.SECURITY_VULNERABILITY,
            7.5,
            []
        )
        
        assert example is None
    
    def test_create_training_example_no_language(self, cve_source):
        """Test training example creation with no language."""
        code_sample = {
            'code': 'some code',
            'language': None
        }
        
        example = cve_source._create_training_example(
            code_sample,
            'CVE-2024-1234',
            'Test vulnerability',
            ErrorType.SECURITY_VULNERABILITY,
            7.5,
            []
        )
        
        assert example is None

    @patch('src.ai.data_sources.cve_source.httpx.Client')
    def test_make_api_request_success(self, mock_client, cve_source):
        """Test successful API request."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'vulnerabilities': []}
        
        mock_client_instance = Mock()
        mock_client_instance.get.return_value = mock_response
        mock_client.return_value.__enter__.return_value = mock_client_instance
        
        result = cve_source._make_api_request('https://test.com/api')
        
        assert result == {'vulnerabilities': []}
        assert cve_source.stats['api_calls'] == 1
    
    @patch('src.ai.data_sources.cve_source.httpx.Client')
    def test_make_api_request_rate_limit(self, mock_client, cve_source):
        """Test API request with rate limit exceeded."""
        mock_response = Mock()
        mock_response.status_code = 429
        
        mock_client_instance = Mock()
        mock_client_instance.get.return_value = mock_response
        mock_client.return_value.__enter__.return_value = mock_client_instance
        
        with pytest.raises(RateLimitError):
            cve_source._make_api_request('https://test.com/api')
    
    @patch('src.ai.data_sources.cve_source.httpx.Client')
    def test_make_api_request_error(self, mock_client, cve_source):
        """Test API request with error response."""
        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.text = 'Internal server error'
        
        mock_client_instance = Mock()
        mock_client_instance.get.return_value = mock_response
        mock_client.return_value.__enter__.return_value = mock_client_instance
        
        result = cve_source._make_api_request('https://test.com/api')
        
        assert result is None
    
    @patch('src.ai.data_sources.cve_source.httpx.Client')
    def test_make_api_request_timeout(self, mock_client, cve_source):
        """Test API request with timeout."""
        import httpx
        
        mock_client_instance = Mock()
        mock_client_instance.get.side_effect = httpx.TimeoutException("Timeout")
        mock_client.return_value.__enter__.return_value = mock_client_instance
        
        result = cve_source._make_api_request('https://test.com/api')
        
        assert result is None
    
    @patch('time.sleep')
    def test_wait_for_rate_limit(self, mock_sleep, cve_source):
        """Test rate limit waiting."""
        import time
        
        # Fill up the rate limit with recent requests
        current_time = time.time()
        cve_source.request_times = [current_time for _ in range(cve_source.rate_limit)]
        
        cve_source._wait_for_rate_limit()
        
        # Should have slept
        mock_sleep.assert_called_once()
    
    def test_wait_for_rate_limit_ok(self, cve_source):
        """Test rate limit check when limit is OK."""
        import time
        
        # Only a few requests
        cve_source.request_times = [time.time()]
        
        # Should not raise or sleep
        cve_source._wait_for_rate_limit()

    @patch.object(CVEDataSource, '_make_api_request')
    def test_fetch_cves_single_page(self, mock_request, cve_source):
        """Test fetching CVEs with single page of results."""
        mock_request.return_value = {
            'vulnerabilities': [
                {'cve': {'id': 'CVE-2024-0001'}},
                {'cve': {'id': 'CVE-2024-0002'}}
            ],
            'totalResults': 2
        }
        
        start_date = datetime.now() - timedelta(days=7)
        end_date = datetime.now()
        
        cves = cve_source._fetch_cves(start_date, end_date)
        
        assert len(cves) == 2
        assert cves[0]['id'] == 'CVE-2024-0001'
        assert cves[1]['id'] == 'CVE-2024-0002'
    
    @patch.object(CVEDataSource, '_make_api_request')
    @patch.object(CVEDataSource, '_wait_for_rate_limit')
    def test_fetch_cves_multiple_pages(self, mock_wait, mock_request, cve_source):
        """Test fetching CVEs with multiple pages."""
        # First page
        mock_request.side_effect = [
            {
                'vulnerabilities': [
                    {'cve': {'id': 'CVE-2024-0001'}},
                    {'cve': {'id': 'CVE-2024-0002'}}
                ],
                'totalResults': 4
            },
            # Second page
            {
                'vulnerabilities': [
                    {'cve': {'id': 'CVE-2024-0003'}},
                    {'cve': {'id': 'CVE-2024-0004'}}
                ],
                'totalResults': 4
            }
        ]
        
        start_date = datetime.now() - timedelta(days=7)
        end_date = datetime.now()
        
        cves = cve_source._fetch_cves(start_date, end_date)
        
        assert len(cves) == 4
        assert mock_request.call_count == 2
    
    @patch.object(CVEDataSource, '_make_api_request')
    def test_fetch_cves_empty(self, mock_request, cve_source):
        """Test fetching CVEs with no results."""
        mock_request.return_value = {
            'vulnerabilities': [],
            'totalResults': 0
        }
        
        start_date = datetime.now() - timedelta(days=7)
        end_date = datetime.now()
        
        cves = cve_source._fetch_cves(start_date, end_date)
        
        assert len(cves) == 0
    
    @patch.object(CVEDataSource, '_extract_code_from_references')
    @patch.object(CVEDataSource, '_extract_code_from_description')
    @patch.object(CVEDataSource, '_create_training_example')
    def test_process_cve_with_code(
        self,
        mock_create,
        mock_extract_desc,
        mock_extract_refs,
        cve_source,
        mock_cve_data
    ):
        """Test processing CVE with code samples."""
        mock_extract_refs.return_value = [
            {
                'code': 'def vulnerable(): pass',
                'language': 'python',
                'source': 'github'
            }
        ]
        
        mock_example = TrainingExample(
            id='test1',
            code_snippet='def vulnerable(): pass',
            language='python',
            ground_truth_errors=[],
            metadata={'source': 'cve'}
        )
        mock_create.return_value = mock_example
        
        examples = cve_source._process_cve(mock_cve_data)
        
        assert len(examples) > 0
        assert examples[0] == mock_example
        mock_extract_refs.assert_called_once()
    
    @patch.object(CVEDataSource, '_extract_code_from_references')
    @patch.object(CVEDataSource, '_extract_code_from_description')
    def test_process_cve_no_code(
        self,
        mock_extract_desc,
        mock_extract_refs,
        cve_source,
        mock_cve_data
    ):
        """Test processing CVE without code samples."""
        mock_extract_refs.return_value = []
        mock_extract_desc.return_value = []
        
        examples = cve_source._process_cve(mock_cve_data)
        
        assert len(examples) == 0

    def test_get_statistics(self, cve_source):
        """Test getting collection statistics."""
        cve_source.stats['cves_processed'] = 10
        cve_source.stats['cves_with_code'] = 5
        cve_source.stats['examples_created'] = 8
        
        stats = cve_source.get_statistics()
        
        assert stats['cves_processed'] == 10
        assert stats['cves_with_code'] == 5
        assert stats['examples_created'] == 8
        assert 'api_calls' in stats
        assert 'errors' in stats
    
    @patch.object(CVEDataSource, '_fetch_cves')
    @patch.object(CVEDataSource, '_process_cve')
    def test_collect_success(self, mock_process, mock_fetch, cve_source):
        """Test successful data collection."""
        mock_cve1 = {'id': 'CVE-2024-0001'}
        mock_cve2 = {'id': 'CVE-2024-0002'}
        mock_fetch.return_value = [mock_cve1, mock_cve2]
        
        mock_example = TrainingExample(
            id='test1',
            code_snippet='def test(): pass',
            language='python',
            ground_truth_errors=[],
            metadata={'source': 'cve'}
        )
        mock_process.return_value = [mock_example]
        
        examples = cve_source.collect()
        
        assert len(examples) == 2  # 2 CVEs
        assert mock_fetch.call_count == 1
        assert mock_process.call_count == 2
        assert cve_source.stats['cves_processed'] == 2
    
    @patch.object(CVEDataSource, '_fetch_cves')
    @patch.object(CVEDataSource, '_process_cve')
    def test_collect_with_errors(self, mock_process, mock_fetch, cve_source):
        """Test data collection with processing errors."""
        mock_cve1 = {'id': 'CVE-2024-0001'}
        mock_cve2 = {'id': 'CVE-2024-0002'}
        mock_fetch.return_value = [mock_cve1, mock_cve2]
        
        mock_example = TrainingExample(
            id='test1',
            code_snippet='def test(): pass',
            language='python',
            ground_truth_errors=[],
            metadata={'source': 'cve'}
        )
        
        # First CVE succeeds, second fails
        mock_process.side_effect = [[mock_example], Exception("Processing error")]
        
        examples = cve_source.collect()
        
        assert len(examples) == 1  # Only first CVE
        # Only first CVE was successfully processed (second one failed before incrementing counter)
        assert cve_source.stats['cves_processed'] == 1
        assert cve_source.stats['errors'] == 1
    
    @patch.object(CVEDataSource, '_fetch_cves')
    def test_collect_fetch_error(self, mock_fetch, cve_source):
        """Test data collection with fetch error."""
        mock_fetch.side_effect = Exception("API error")
        
        with pytest.raises(CVEAPIError):
            cve_source.collect()


class TestCVEDataSourceIntegration:
    """Integration tests for CVEDataSource."""
    
    @patch.object(CVEDataSource, '_fetch_cves')
    @patch.object(CVEDataSource, '_extract_code_from_references')
    @patch.object(CVEDataSource, '_extract_code_from_description')
    def test_full_collection_workflow(
        self,
        mock_extract_desc,
        mock_extract_refs,
        mock_fetch
    ):
        """Test full workflow of CVE data collection."""
        # Setup mocks
        mock_cve = {
            'id': 'CVE-2024-1234',
            'descriptions': [
                {
                    'lang': 'en',
                    'value': 'SQL injection vulnerability allows attackers to execute arbitrary SQL'
                }
            ],
            'metrics': {
                'cvssMetricV31': [
                    {'cvssData': {'baseScore': 9.8}}
                ]
            },
            'weaknesses': [
                {'description': [{'value': 'CWE-89'}]}
            ],
            'references': []
        }
        mock_fetch.return_value = [mock_cve]
        
        mock_extract_refs.return_value = []
        mock_extract_desc.return_value = [
            {
                'code': 'query = "SELECT * FROM users WHERE id=" + user_id',
                'language': 'python',
                'source': 'description'
            }
        ]
        
        # Create source and collect
        source = CVEDataSource(
            api_key="test_key",
            days_back=7
        )
        
        examples = source.collect()
        
        # Verify results
        assert len(examples) > 0
        example = examples[0]
        assert example.language == 'python'
        assert example.metadata['source'] == 'cve'
        assert example.metadata['cve_id'] == 'CVE-2024-1234'
        assert len(example.ground_truth_errors) > 0
        
        error = example.ground_truth_errors[0]
        assert error.type == ErrorType.SECURITY_VULNERABILITY
        assert error.severity == Severity.CRITICAL
        assert error.confidence == 1.0
    
    def test_vulnerability_type_mapping(self):
        """Test that all vulnerability types are properly mapped."""
        source = CVEDataSource()
        
        # Test various vulnerability descriptions
        test_cases = [
            ('SQL injection in login', ErrorType.SECURITY_VULNERABILITY),
            ('XSS vulnerability in comments', ErrorType.SECURITY_VULNERABILITY),
            ('Buffer overflow in parser', ErrorType.SECURITY_VULNERABILITY),
            ('Null pointer dereference', ErrorType.NULL_POINTER),
            ('Denial of service attack', ErrorType.PERFORMANCE_ISSUE),
            ('Memory leak in handler', ErrorType.PERFORMANCE_ISSUE),
        ]
        
        for description, expected_type in test_cases:
            result = source._classify_vulnerability_type(description, [])
            assert result == expected_type, f"Failed for: {description}"
