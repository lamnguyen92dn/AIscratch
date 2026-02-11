"""
Competitive programming data source for collecting code examples.

This module collects code submissions from competitive programming platforms
like LeetCode, Codeforces, and HackerRank.
"""

import logging
import time
from typing import List, Optional, Dict, Any
import requests
from datetime import datetime

from src.models.training import TrainingExample, GroundTruthError
from src.models.error import ErrorType, Severity


logger = logging.getLogger(__name__)


class CompetitiveProgrammingSource:
    """
    Collect training data from competitive programming platforms.
    
    Focuses on:
    - Wrong submissions (common mistakes)
    - Edge case failures
    - Time/space complexity issues
    - Algorithm implementation errors
    """
    
    def __init__(
        self,
        leetcode_session: Optional[str] = None,
        codeforces_api_key: Optional[str] = None,
        codeforces_api_secret: Optional[str] = None,
        max_samples: int = 5000
    ):
        """
        Initialize competitive programming data source.
        
        Args:
            leetcode_session: LeetCode session cookie
            codeforces_api_key: Codeforces API key
            codeforces_api_secret: Codeforces API secret
            max_samples: Maximum samples to collect
        """
        self.leetcode_session = leetcode_session
        self.codeforces_api_key = codeforces_api_key
        self.codeforces_api_secret = codeforces_api_secret
        self.max_samples = max_samples
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'AI-Code-Analyzer/1.0'
        })
    
    def collect(self) -> List[TrainingExample]:
        """
        Collect training examples from all platforms.
        
        Returns:
            List of TrainingExample objects
        """
        examples = []
        
        # Collect from LeetCode
        if self.leetcode_session:
            try:
                leetcode_examples = self._collect_from_leetcode()
                examples.extend(leetcode_examples)
                logger.info(f"Collected {len(leetcode_examples)} examples from LeetCode")
            except Exception as e:
                logger.error(f"Failed to collect from LeetCode: {e}")
        
        # Collect from Codeforces
        if self.codeforces_api_key and self.codeforces_api_secret:
            try:
                codeforces_examples = self._collect_from_codeforces()
                examples.extend(codeforces_examples)
                logger.info(f"Collected {len(codeforces_examples)} examples from Codeforces")
            except Exception as e:
                logger.error(f"Failed to collect from Codeforces: {e}")
        
        logger.info(f"Total collected from competitive programming: {len(examples)}")
        return examples[:self.max_samples]
    
    def _collect_from_leetcode(self) -> List[TrainingExample]:
        """
        Collect wrong submissions from LeetCode.
        
        Returns:
            List of TrainingExample objects
        """
        examples = []
        
        # LeetCode GraphQL API endpoint
        url = "https://leetcode.com/graphql"
        
        # Set session cookie
        self.session.cookies.set('LEETCODE_SESSION', self.leetcode_session)
        
        # Query for recent submissions
        query = """
        query recentSubmissions($limit: Int!) {
            recentSubmissionList(limit: $limit) {
                title
                titleSlug
                timestamp
                statusDisplay
                lang
                code
                runtime
                memory
            }
        }
        """
        
        try:
            response = self.session.post(
                url,
                json={
                    'query': query,
                    'variables': {'limit': 100}
                },
                timeout=30
            )
            
            if response.status_code != 200:
                logger.warning(f"LeetCode API returned status {response.status_code}")
                return examples
            
            data = response.json()
            submissions = data.get('data', {}).get('recentSubmissionList', [])
            
            for submission in submissions:
                # Focus on wrong submissions
                status = submission.get('statusDisplay', '')
                if status not in ['Wrong Answer', 'Time Limit Exceeded', 'Runtime Error']:
                    continue
                
                code = submission.get('code', '')
                lang = submission.get('lang', '')
                
                if not code or not lang:
                    continue
                
                # Map LeetCode language to standard names
                language = self._map_language(lang)
                
                # Create error based on status
                error = self._create_error_from_status(status, code)
                
                example = TrainingExample(
                    id=f"leetcode_{submission.get('titleSlug')}_{submission.get('timestamp')}",
                    code_snippet=code,
                    language=language,
                    ground_truth_errors=[error],
                    metadata={
                        'source': 'leetcode',
                        'problem': submission.get('title'),
                        'status': status,
                        'timestamp': submission.get('timestamp')
                    }
                )
                
                examples.append(example)
                
                # Rate limiting
                time.sleep(0.1)
        
        except Exception as e:
            logger.error(f"Error collecting from LeetCode: {e}")
        
        return examples
    
    def _collect_from_codeforces(self) -> List[TrainingExample]:
        """
        Collect wrong submissions from Codeforces.
        
        Returns:
            List of TrainingExample objects
        """
        examples = []
        
        # Codeforces API endpoint
        url = "https://codeforces.com/api/problemset.recentStatus"
        
        try:
            response = self.session.get(
                url,
                params={'count': 100},
                timeout=30
            )
            
            if response.status_code != 200:
                logger.warning(f"Codeforces API returned status {response.status_code}")
                return examples
            
            data = response.json()
            
            if data.get('status') != 'OK':
                logger.warning(f"Codeforces API error: {data.get('comment')}")
                return examples
            
            submissions = data.get('result', [])
            
            for submission in submissions:
                # Focus on wrong submissions
                verdict = submission.get('verdict', '')
                if verdict not in ['WRONG_ANSWER', 'TIME_LIMIT_EXCEEDED', 'RUNTIME_ERROR']:
                    continue
                
                # Get submission details
                problem = submission.get('problem', {})
                author = submission.get('author', {})
                
                # Fetch source code (requires additional API call)
                # Note: Codeforces doesn't provide source code in public API
                # This is a limitation - we can only get metadata
                
                # For now, create example with metadata only
                # In production, you'd need to scrape or use authorized API
                example_id = f"codeforces_{submission.get('id')}"
                
                # Skip if we can't get actual code
                # This is a placeholder for when code access is available
                logger.debug(f"Codeforces submission {example_id} - code not accessible via public API")
                
                # Rate limiting
                time.sleep(0.2)
        
        except Exception as e:
            logger.error(f"Error collecting from Codeforces: {e}")
        
        return examples
    
    def _map_language(self, platform_lang: str) -> str:
        """
        Map platform-specific language names to standard names.
        
        Args:
            platform_lang: Language name from platform
            
        Returns:
            Standard language name
        """
        mapping = {
            'python': 'python',
            'python3': 'python',
            'java': 'java',
            'javascript': 'javascript',
            'cpp': 'cpp',
            'c++': 'cpp',
            'c': 'c',
            'csharp': 'csharp',
            'c#': 'csharp',
            'go': 'go',
            'rust': 'rust',
            'ruby': 'ruby',
            'php': 'php',
            'typescript': 'typescript'
        }
        
        return mapping.get(platform_lang.lower(), platform_lang.lower())
    
    def _create_error_from_status(
        self,
        status: str,
        code: str
    ) -> GroundTruthError:
        """
        Create error object from submission status.
        
        Args:
            status: Submission status
            code: Source code
            
        Returns:
            GroundTruthError object
        """
        error_mapping = {
            'Wrong Answer': (ErrorType.LOGIC_ERROR, Severity.HIGH),
            'Time Limit Exceeded': (ErrorType.PERFORMANCE_ISSUE, Severity.MEDIUM),
            'Runtime Error': (ErrorType.RUNTIME_ERROR, Severity.HIGH),
            'Memory Limit Exceeded': (ErrorType.PERFORMANCE_ISSUE, Severity.MEDIUM)
        }
        
        error_type, severity = error_mapping.get(
            status,
            (ErrorType.LOGIC_ERROR, Severity.MEDIUM)
        )
        
        return GroundTruthError(
            type=error_type,
            severity=severity,
            line_number=1,
            column_number=0,
            message=f"Competitive programming: {status}",
            confidence=0.8,
            verified_by=['competitive_platform']
        )
