"""
CVE data source for collecting vulnerability code samples.

This module provides functionality to collect training examples from CVE
(Common Vulnerabilities and Exposures) databases, focusing on security
vulnerabilities with code samples.
"""

import logging
import re
import time
import uuid
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Set
from urllib.parse import urlencode

import httpx

from src.models.training import GroundTruthError, TrainingExample
from src.models.error import CodeLocation, ErrorType, Severity


logger = logging.getLogger(__name__)


class CVEAPIError(Exception):
    """Exception raised for CVE API errors."""
    pass


class RateLimitError(CVEAPIError):
    """Exception raised when CVE API rate limit is exceeded."""
    pass


class CVEDataSource:
    """
    Collect vulnerability code samples from CVE databases.
    
    This class uses the NVD (National Vulnerability Database) API to fetch
    CVE data and extract vulnerable code samples for training.
    """
    
    # Vulnerability types mapped to error types
    VULNERABILITY_TYPES = {
        'sql injection': ErrorType.SECURITY_VULNERABILITY,
        'xss': ErrorType.SECURITY_VULNERABILITY,
        'cross-site scripting': ErrorType.SECURITY_VULNERABILITY,
        'buffer overflow': ErrorType.SECURITY_VULNERABILITY,
        'buffer overrun': ErrorType.SECURITY_VULNERABILITY,
        'memory corruption': ErrorType.SECURITY_VULNERABILITY,
        'use after free': ErrorType.SECURITY_VULNERABILITY,
        'null pointer': ErrorType.NULL_POINTER,
        'null dereference': ErrorType.NULL_POINTER,
        'command injection': ErrorType.SECURITY_VULNERABILITY,
        'code injection': ErrorType.SECURITY_VULNERABILITY,
        'path traversal': ErrorType.SECURITY_VULNERABILITY,
        'directory traversal': ErrorType.SECURITY_VULNERABILITY,
        'authentication bypass': ErrorType.SECURITY_VULNERABILITY,
        'authorization bypass': ErrorType.SECURITY_VULNERABILITY,
        'privilege escalation': ErrorType.SECURITY_VULNERABILITY,
        'denial of service': ErrorType.PERFORMANCE_ISSUE,
        'dos': ErrorType.PERFORMANCE_ISSUE,
        'resource exhaustion': ErrorType.PERFORMANCE_ISSUE,
        'infinite loop': ErrorType.PERFORMANCE_ISSUE,
        'memory leak': ErrorType.PERFORMANCE_ISSUE,
        'race condition': ErrorType.SEMANTIC_ERROR,
        'deadlock': ErrorType.SEMANTIC_ERROR,
        'integer overflow': ErrorType.SECURITY_VULNERABILITY,
        'integer underflow': ErrorType.SECURITY_VULNERABILITY,
        'format string': ErrorType.SECURITY_VULNERABILITY,
        'hardcoded credential': ErrorType.SECURITY_VULNERABILITY,
        'hardcoded password': ErrorType.SECURITY_VULNERABILITY,
        'insecure random': ErrorType.SECURITY_VULNERABILITY,
        'weak crypto': ErrorType.SECURITY_VULNERABILITY,
        'weak encryption': ErrorType.SECURITY_VULNERABILITY,
    }
    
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
        api_key: Optional[str] = None,
        api_url: str = 'https://services.nvd.nist.gov/rest/json/cves/2.0',
        update_frequency: str = 'daily',
        max_cves_per_request: int = 100,
        min_cvss_score: float = 7.0,
        days_back: int = 30
    ):
        """
        Initialize CVEDataSource.
        
        Args:
            api_key: NVD API key for higher rate limits (optional)
            api_url: NVD API base URL
            update_frequency: How often to update (daily, weekly, monthly)
            max_cves_per_request: Maximum CVEs to fetch per request
            min_cvss_score: Minimum CVSS score to consider (7.0 = HIGH)
            days_back: Number of days to look back for CVEs
        """
        self.api_key = api_key
        self.api_url = api_url
        self.update_frequency = update_frequency
        self.max_cves_per_request = min(max_cves_per_request, 2000)  # NVD limit
        self.min_cvss_score = min_cvss_score
        self.days_back = days_back
        
        # API configuration
        self.headers = {
            "Accept": "application/json"
        }
        if api_key:
            self.headers["apiKey"] = api_key
        
        # Rate limiting (NVD allows 5 requests per 30 seconds without key,
        # 50 requests per 30 seconds with key)
        self.rate_limit = 50 if api_key else 5
        self.rate_window = 30  # seconds
        self.request_times: List[float] = []
        
        # Statistics
        self.stats = {
            'cves_processed': 0,
            'cves_with_code': 0,
            'examples_created': 0,
            'api_calls': 0,
            'errors': 0
        }
    
    def collect(self) -> List[TrainingExample]:
        """
        Collect training examples from CVE database.
        
        Returns:
            List of TrainingExample objects with vulnerability code samples
            
        Raises:
            CVEAPIError: If CVE API requests fail
            RateLimitError: If rate limit is exceeded
        """
        logger.info(f"Starting CVE data collection (last {self.days_back} days)")
        all_examples = []
        
        try:
            # Calculate date range
            end_date = datetime.now()
            start_date = end_date - timedelta(days=self.days_back)
            
            # Fetch CVEs in the date range
            cves = self._fetch_cves(start_date, end_date)
            logger.info(f"Fetched {len(cves)} CVEs")
            
            # Process each CVE
            for cve_data in cves:
                try:
                    examples = self._process_cve(cve_data)
                    all_examples.extend(examples)
                    self.stats['cves_processed'] += 1
                    
                    if examples:
                        self.stats['cves_with_code'] += 1
                    
                except Exception as e:
                    logger.warning(f"Failed to process CVE {cve_data.get('id', 'unknown')}: {e}")
                    self.stats['errors'] += 1
                    continue
            
            logger.info(
                f"CVE collection complete. "
                f"Processed {self.stats['cves_processed']} CVEs, "
                f"found {self.stats['cves_with_code']} with code samples, "
                f"created {self.stats['examples_created']} examples"
            )
            
        except Exception as e:
            logger.error(f"CVE collection failed: {e}")
            raise CVEAPIError(f"Failed to collect CVE data: {e}")
        
        return all_examples
    
    def _fetch_cves(
        self,
        start_date: datetime,
        end_date: datetime
    ) -> List[Dict[str, Any]]:
        """
        Fetch CVEs from NVD API within date range.
        
        Args:
            start_date: Start date for CVE search
            end_date: End date for CVE search
            
        Returns:
            List of CVE data dictionaries
        """
        all_cves = []
        start_index = 0
        
        while True:
            # Build query parameters
            params = {
                'pubStartDate': start_date.strftime('%Y-%m-%dT%H:%M:%S.000'),
                'pubEndDate': end_date.strftime('%Y-%m-%dT%H:%M:%S.000'),
                'resultsPerPage': min(self.max_cves_per_request, 2000),
                'startIndex': start_index
            }
            
            # Add CVSS score filter if specified
            if self.min_cvss_score > 0:
                params['cvssV3Severity'] = self._cvss_score_to_severity(self.min_cvss_score)
            
            # Make API request
            response = self._make_api_request(self.api_url, params)
            
            if not response:
                break
            
            # Extract CVEs from response
            vulnerabilities = response.get('vulnerabilities', [])
            if not vulnerabilities:
                break
            
            # Add CVEs to list
            for vuln in vulnerabilities:
                cve = vuln.get('cve', {})
                if cve:
                    all_cves.append(cve)
            
            # Check if there are more results
            total_results = response.get('totalResults', 0)
            start_index += len(vulnerabilities)
            
            if start_index >= total_results:
                break
            
            # Respect rate limits
            self._wait_for_rate_limit()
        
        return all_cves
    
    def _process_cve(self, cve_data: Dict[str, Any]) -> List[TrainingExample]:
        """
        Process a single CVE to extract training examples.
        
        Args:
            cve_data: CVE data from NVD API
            
        Returns:
            List of TrainingExample objects
        """
        examples = []
        cve_id = cve_data.get('id', 'unknown')
        
        # Extract CVE metadata
        description = self._extract_description(cve_data)
        cvss_score = self._extract_cvss_score(cve_data)
        cwe_ids = self._extract_cwe_ids(cve_data)
        references = cve_data.get('references', [])
        
        # Classify vulnerability type
        vuln_type = self._classify_vulnerability_type(description, cwe_ids)
        
        # Try to find code samples in references
        code_samples = self._extract_code_from_references(references, cve_id)
        
        # If no code samples found, try to extract from description
        if not code_samples:
            code_samples = self._extract_code_from_description(description)
        
        # Create training examples from code samples
        for code_sample in code_samples:
            try:
                example = self._create_training_example(
                    code_sample,
                    cve_id,
                    description,
                    vuln_type,
                    cvss_score,
                    cwe_ids
                )
                if example:
                    examples.append(example)
                    self.stats['examples_created'] += 1
            except Exception as e:
                logger.debug(f"Failed to create example from code sample: {e}")
                continue
        
        return examples
    
    def _extract_description(self, cve_data: Dict[str, Any]) -> str:
        """
        Extract CVE description.
        
        Args:
            cve_data: CVE data dictionary
            
        Returns:
            Description string
        """
        descriptions = cve_data.get('descriptions', [])
        
        # Prefer English description
        for desc in descriptions:
            if desc.get('lang') == 'en':
                return desc.get('value', '')
        
        # Fallback to first description
        if descriptions:
            return descriptions[0].get('value', '')
        
        return ''
    
    def _extract_cvss_score(self, cve_data: Dict[str, Any]) -> float:
        """
        Extract CVSS score from CVE data.
        
        Args:
            cve_data: CVE data dictionary
            
        Returns:
            CVSS score (0.0-10.0)
        """
        metrics = cve_data.get('metrics', {})
        
        # Try CVSS v3.1 first
        cvss_v31 = metrics.get('cvssMetricV31', [])
        if cvss_v31:
            return cvss_v31[0].get('cvssData', {}).get('baseScore', 0.0)
        
        # Try CVSS v3.0
        cvss_v30 = metrics.get('cvssMetricV30', [])
        if cvss_v30:
            return cvss_v30[0].get('cvssData', {}).get('baseScore', 0.0)
        
        # Try CVSS v2
        cvss_v2 = metrics.get('cvssMetricV2', [])
        if cvss_v2:
            return cvss_v2[0].get('cvssData', {}).get('baseScore', 0.0)
        
        return 0.0
    
    def _extract_cwe_ids(self, cve_data: Dict[str, Any]) -> List[str]:
        """
        Extract CWE (Common Weakness Enumeration) IDs.
        
        Args:
            cve_data: CVE data dictionary
            
        Returns:
            List of CWE IDs
        """
        cwe_ids = []
        weaknesses = cve_data.get('weaknesses', [])
        
        for weakness in weaknesses:
            descriptions = weakness.get('description', [])
            for desc in descriptions:
                value = desc.get('value', '')
                if value.startswith('CWE-'):
                    cwe_ids.append(value)
        
        return cwe_ids
    
    def _classify_vulnerability_type(
        self,
        description: str,
        cwe_ids: List[str]
    ) -> ErrorType:
        """
        Classify vulnerability type from description and CWE IDs.
        
        Args:
            description: CVE description
            cwe_ids: List of CWE IDs
            
        Returns:
            ErrorType enum value
        """
        description_lower = description.lower()
        
        # Check description for known vulnerability patterns
        for pattern, error_type in self.VULNERABILITY_TYPES.items():
            if pattern in description_lower:
                return error_type
        
        # Check CWE IDs for specific vulnerability types
        # CWE-89: SQL Injection
        if 'CWE-89' in cwe_ids:
            return ErrorType.SECURITY_VULNERABILITY
        
        # CWE-79: XSS
        if 'CWE-79' in cwe_ids:
            return ErrorType.SECURITY_VULNERABILITY
        
        # CWE-120, CWE-121, CWE-122: Buffer Overflow
        if any(cwe in cwe_ids for cwe in ['CWE-120', 'CWE-121', 'CWE-122']):
            return ErrorType.SECURITY_VULNERABILITY
        
        # CWE-476: NULL Pointer Dereference
        if 'CWE-476' in cwe_ids:
            return ErrorType.NULL_POINTER
        
        # Default to security vulnerability for CVEs
        return ErrorType.SECURITY_VULNERABILITY
    
    def _extract_code_from_references(
        self,
        references: List[Dict[str, Any]],
        cve_id: str
    ) -> List[Dict[str, Any]]:
        """
        Extract code samples from CVE references.
        
        Args:
            references: List of reference dictionaries
            cve_id: CVE ID for logging
            
        Returns:
            List of code sample dictionaries
        """
        code_samples = []
        
        for ref in references:
            url = ref.get('url', '')
            
            # Check if reference is to GitHub
            if 'github.com' in url:
                code_sample = self._fetch_github_code(url, cve_id)
                if code_sample:
                    code_samples.append(code_sample)
            
            # Check if reference is to exploit-db or other code repositories
            elif any(domain in url for domain in ['exploit-db.com', 'gitlab.com', 'bitbucket.org']):
                # For now, we'll skip these as they require different handling
                # In a production system, we'd implement fetchers for each
                pass
        
        return code_samples
    
    def _fetch_github_code(
        self,
        url: str,
        cve_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Fetch code from GitHub URL.
        
        Args:
            url: GitHub URL
            cve_id: CVE ID for logging
            
        Returns:
            Code sample dictionary or None
        """
        try:
            # Parse GitHub URL to extract repo and file path
            # Example: https://github.com/owner/repo/blob/main/file.py
            match = re.match(
                r'https://github\.com/([^/]+)/([^/]+)/blob/([^/]+)/(.+)',
                url
            )
            
            if not match:
                return None
            
            owner, repo, branch, file_path = match.groups()
            
            # Detect language from file extension
            language = self._detect_language(file_path)
            if not language:
                return None
            
            # Fetch raw file content
            raw_url = f'https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{file_path}'
            
            with httpx.Client(timeout=10.0) as client:
                response = client.get(raw_url)
                
                if response.status_code == 200:
                    return {
                        'code': response.text,
                        'language': language,
                        'source': 'github',
                        'url': url,
                        'file_path': file_path
                    }
        
        except Exception as e:
            logger.debug(f"Failed to fetch GitHub code for {cve_id}: {e}")
        
        return None
    
    def _extract_code_from_description(
        self,
        description: str
    ) -> List[Dict[str, Any]]:
        """
        Extract code snippets from CVE description.
        
        Args:
            description: CVE description text
            
        Returns:
            List of code sample dictionaries
        """
        code_samples = []
        
        # Look for code blocks in markdown format
        code_block_pattern = r'```(\w+)?\n(.*?)```'
        matches = re.findall(code_block_pattern, description, re.DOTALL)
        
        for lang_hint, code in matches:
            # Try to detect language
            language = self._detect_language_from_hint(lang_hint) if lang_hint else None
            
            if not language:
                # Try to infer from code content
                language = self._infer_language_from_code(code)
            
            if language:
                code_samples.append({
                    'code': code.strip(),
                    'language': language,
                    'source': 'description',
                    'url': None,
                    'file_path': None
                })
        
        # Look for inline code snippets (less reliable)
        if not code_samples:
            inline_pattern = r'`([^`]{20,})`'
            matches = re.findall(inline_pattern, description)
            
            for code in matches:
                language = self._infer_language_from_code(code)
                if language:
                    code_samples.append({
                        'code': code.strip(),
                        'language': language,
                        'source': 'description',
                        'url': None,
                        'file_path': None
                    })
        
        return code_samples
    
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
    
    def _detect_language_from_hint(self, hint: str) -> Optional[str]:
        """
        Detect language from markdown code block hint.
        
        Args:
            hint: Language hint from code block
            
        Returns:
            Language name or None
        """
        hint_lower = hint.lower()
        
        # Map common hints to our language names
        hint_map = {
            'python': 'python',
            'py': 'python',
            'javascript': 'javascript',
            'js': 'javascript',
            'typescript': 'typescript',
            'ts': 'typescript',
            'java': 'java',
            'c++': 'cpp',
            'cpp': 'cpp',
            'c': 'c',
            'csharp': 'csharp',
            'cs': 'csharp',
            'go': 'go',
            'golang': 'go',
            'rust': 'rust',
            'rs': 'rust',
            'php': 'php',
            'ruby': 'ruby',
            'rb': 'ruby'
        }
        
        return hint_map.get(hint_lower)
    
    def _infer_language_from_code(self, code: str) -> Optional[str]:
        """
        Infer programming language from code content.
        
        Args:
            code: Code snippet
            
        Returns:
            Language name or None
        """
        code_lower = code.lower()
        
        # Simple heuristics for language detection
        if 'def ' in code or 'import ' in code or 'print(' in code:
            return 'python'
        elif 'function ' in code or 'const ' in code or 'let ' in code or 'var ' in code:
            return 'javascript'
        elif 'public class' in code or 'private class' in code:
            return 'java'
        elif '#include' in code:
            return 'c' if '.h' in code else 'cpp'
        elif 'func ' in code and 'package ' in code:
            return 'go'
        elif '<?php' in code or '$_' in code:
            return 'php'
        
        return None
    
    def _create_training_example(
        self,
        code_sample: Dict[str, Any],
        cve_id: str,
        description: str,
        vuln_type: ErrorType,
        cvss_score: float,
        cwe_ids: List[str]
    ) -> Optional[TrainingExample]:
        """
        Create a training example from code sample and CVE data.
        
        Args:
            code_sample: Code sample dictionary
            cve_id: CVE ID
            description: CVE description
            vuln_type: Vulnerability type
            cvss_score: CVSS score
            cwe_ids: List of CWE IDs
            
        Returns:
            TrainingExample or None
        """
        code = code_sample.get('code', '')
        language = code_sample.get('language')
        
        if not code or not language:
            return None
        
        # All CVE vulnerabilities are CRITICAL severity
        severity = Severity.CRITICAL
        
        # Create code location (entire snippet)
        lines = code.split('\n')
        location = CodeLocation(
            file_path=code_sample.get('file_path', '<cve_sample>'),
            line_start=1,
            line_end=len(lines),
            column_start=0,
            column_end=len(lines[-1]) if lines else 0
        )
        
        # Create ground truth error
        ground_truth_error = GroundTruthError(
            type=vuln_type,
            severity=severity,
            location=location,
            verified_by=['cve_database'],
            confidence=1.0,  # CVEs are verified vulnerabilities
            description=description[:200]  # Limit length
        )
        
        # Create training example
        example = TrainingExample(
            id=str(uuid.uuid4()),
            code_snippet=code,
            language=language,
            ast={},  # AST will be generated later in the pipeline
            ground_truth_errors=[ground_truth_error],
            metadata={
                'source': 'cve',
                'cve_id': cve_id,
                'cvss_score': cvss_score,
                'cwe_ids': cwe_ids,
                'code_source': code_sample.get('source'),
                'url': code_sample.get('url'),
                'timestamp': datetime.now().isoformat()
            },
            is_synthetic=False
        )
        
        return example
    
    def _cvss_score_to_severity(self, score: float) -> str:
        """
        Convert CVSS score to NVD severity string.
        
        Args:
            score: CVSS score (0.0-10.0)
            
        Returns:
            Severity string for NVD API
        """
        if score >= 9.0:
            return 'CRITICAL'
        elif score >= 7.0:
            return 'HIGH'
        elif score >= 4.0:
            return 'MEDIUM'
        else:
            return 'LOW'
    
    def _make_api_request(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Make a request to the NVD API with error handling.
        
        Args:
            url: API endpoint URL
            params: Query parameters
            
        Returns:
            Response JSON or None
            
        Raises:
            RateLimitError: If rate limit is exceeded
            CVEAPIError: If API request fails
        """
        self.stats['api_calls'] += 1
        
        # Wait for rate limit if necessary
        self._wait_for_rate_limit()
        
        try:
            with httpx.Client(timeout=30.0) as client:
                response = client.get(url, headers=self.headers, params=params)
                
                # Record request time for rate limiting
                self.request_times.append(time.time())
                
                # Handle rate limiting
                if response.status_code == 429:
                    raise RateLimitError("Rate limit exceeded")
                
                # Handle other errors
                if response.status_code >= 400:
                    logger.warning(
                        f"NVD API request failed: {response.status_code} - {response.text}"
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
            raise CVEAPIError(f"Failed to make API request: {e}")
    
    def _wait_for_rate_limit(self):
        """
        Wait if necessary to respect rate limits.
        
        NVD API allows:
        - Without API key: 5 requests per 30 seconds
        - With API key: 50 requests per 30 seconds
        """
        current_time = time.time()
        
        # Remove old request times outside the window
        self.request_times = [
            t for t in self.request_times
            if current_time - t < self.rate_window
        ]
        
        # Check if we're at the limit
        if len(self.request_times) >= self.rate_limit:
            # Calculate how long to wait
            oldest_request = self.request_times[0]
            wait_time = self.rate_window - (current_time - oldest_request)
            
            if wait_time > 0:
                logger.info(f"Rate limit reached. Waiting {wait_time:.1f} seconds")
                time.sleep(wait_time + 0.1)  # Add small buffer
                
                # Clear old requests after waiting
                current_time = time.time()
                self.request_times = [
                    t for t in self.request_times
                    if current_time - t < self.rate_window
                ]
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get collection statistics.
        
        Returns:
            Dictionary with statistics
        """
        return self.stats.copy()
