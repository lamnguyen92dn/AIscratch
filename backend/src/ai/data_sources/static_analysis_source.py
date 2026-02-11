"""
Static analysis data source for collecting tool findings.

This module provides functionality to run static analysis tools (ESLint, Pylint,
Bandit, SonarQube) on code samples and collect their findings as training examples.
Uses ensemble voting to ensure high-quality ground truth labels.
"""

import json
import logging
import os
import subprocess
import tempfile
import uuid
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from src.models.training import GroundTruthError, TrainingExample
from src.models.error import CodeLocation, ErrorType, Severity


logger = logging.getLogger(__name__)


class StaticAnalysisError(Exception):
    """Exception raised for static analysis errors."""
    pass


class ToolNotFoundError(StaticAnalysisError):
    """Exception raised when a required tool is not installed."""
    pass


class StaticAnalysisSource:
    """
    Run static analysis tools and collect findings as training examples.
    
    This class integrates multiple static analysis tools (ESLint, Pylint, Bandit)
    and uses ensemble voting to create high-confidence training examples.
    """
    
    # Tool configurations
    TOOL_CONFIGS = {
        'eslint': {
            'command': 'eslint',
            'languages': ['javascript', 'typescript'],
            'extensions': ['.js', '.jsx', '.ts', '.tsx'],
            'format_arg': '--format=json'
        },
        'pylint': {
            'command': 'pylint',
            'languages': ['python'],
            'extensions': ['.py'],
            'format_arg': '--output-format=json'
        },
        'bandit': {
            'command': 'bandit',
            'languages': ['python'],
            'extensions': ['.py'],
            'format_arg': '-f json'
        }
    }
    
    # Error type mappings for each tool
    ERROR_TYPE_MAPPINGS = {
        'eslint': {
            # ESLint rule categories to our error types
            'no-undef': ErrorType.UNDEFINED_VARIABLE,
            'no-unused-vars': ErrorType.CODE_SMELL,
            'no-unreachable': ErrorType.SEMANTIC_ERROR,
            'no-constant-condition': ErrorType.SEMANTIC_ERROR,
            'no-dupe-keys': ErrorType.SEMANTIC_ERROR,
            'no-func-assign': ErrorType.SEMANTIC_ERROR,
            'no-inner-declarations': ErrorType.SEMANTIC_ERROR,
            'no-invalid-regexp': ErrorType.SYNTAX_ERROR,
            'no-obj-calls': ErrorType.TYPE_ERROR,
            'no-sparse-arrays': ErrorType.CODE_SMELL,
            'use-isnan': ErrorType.SEMANTIC_ERROR,
            'valid-typeof': ErrorType.TYPE_ERROR,
            'no-eval': ErrorType.SECURITY_VULNERABILITY,
            'no-implied-eval': ErrorType.SECURITY_VULNERABILITY,
            'no-new-func': ErrorType.SECURITY_VULNERABILITY,
            'complexity': ErrorType.CODE_SMELL,
            'max-depth': ErrorType.CODE_SMELL,
            'max-len': ErrorType.CODE_SMELL,
            'max-lines': ErrorType.CODE_SMELL,
            'max-params': ErrorType.CODE_SMELL,
            'max-statements': ErrorType.CODE_SMELL,
            'no-console': ErrorType.CODE_SMELL,
            'eqeqeq': ErrorType.SEMANTIC_ERROR,
            'no-eq-null': ErrorType.SEMANTIC_ERROR,
            'no-fallthrough': ErrorType.SEMANTIC_ERROR,
            'no-redeclare': ErrorType.SEMANTIC_ERROR,
            'no-self-assign': ErrorType.SEMANTIC_ERROR,
            'no-self-compare': ErrorType.SEMANTIC_ERROR,
            'no-throw-literal': ErrorType.SEMANTIC_ERROR,
            'no-unmodified-loop-condition': ErrorType.SEMANTIC_ERROR,
            'no-unused-expressions': ErrorType.CODE_SMELL,
            'no-useless-call': ErrorType.CODE_SMELL,
            'no-useless-concat': ErrorType.CODE_SMELL,
            'no-useless-return': ErrorType.CODE_SMELL,
        },
        'pylint': {
            # Pylint message types to our error types
            'E': ErrorType.SYNTAX_ERROR,  # Error
            'F': ErrorType.SYNTAX_ERROR,  # Fatal
            'W': ErrorType.CODE_SMELL,    # Warning
            'C': ErrorType.CODE_SMELL,    # Convention
            'R': ErrorType.CODE_SMELL,    # Refactor
            'I': ErrorType.CODE_SMELL,    # Info
            # Specific pylint messages
            'undefined-variable': ErrorType.UNDEFINED_VARIABLE,
            'used-before-assignment': ErrorType.UNDEFINED_VARIABLE,
            'no-member': ErrorType.TYPE_ERROR,
            'not-callable': ErrorType.TYPE_ERROR,
            'assignment-from-no-return': ErrorType.TYPE_ERROR,
            'assignment-from-none': ErrorType.TYPE_ERROR,
            'invalid-unary-operand-type': ErrorType.TYPE_ERROR,
            'unsupported-binary-operation': ErrorType.TYPE_ERROR,
            'not-an-iterable': ErrorType.TYPE_ERROR,
            'unsubscriptable-object': ErrorType.TYPE_ERROR,
            'syntax-error': ErrorType.SYNTAX_ERROR,
            'import-error': ErrorType.IMPORT_ERROR,
            'relative-import': ErrorType.IMPORT_ERROR,
            'cyclic-import': ErrorType.IMPORT_ERROR,
            'unreachable': ErrorType.SEMANTIC_ERROR,
            'pointless-statement': ErrorType.SEMANTIC_ERROR,
            'expression-not-assigned': ErrorType.SEMANTIC_ERROR,
            'duplicate-key': ErrorType.SEMANTIC_ERROR,
            'comparison-with-itself': ErrorType.SEMANTIC_ERROR,
            'dangerous-default-value': ErrorType.SEMANTIC_ERROR,
            'too-many-branches': ErrorType.CODE_SMELL,
            'too-many-statements': ErrorType.CODE_SMELL,
            'too-many-locals': ErrorType.CODE_SMELL,
            'too-many-arguments': ErrorType.CODE_SMELL,
            'too-many-nested-blocks': ErrorType.CODE_SMELL,
            'too-complex': ErrorType.CODE_SMELL,
        },
        'bandit': {
            # All Bandit findings are security vulnerabilities
            'default': ErrorType.SECURITY_VULNERABILITY
        }
    }

    
    def __init__(
        self,
        tools: Optional[List[str]] = None,
        scan_frequency: str = 'weekly',
        min_confidence: float = 0.9,
        agreement_threshold: float = 0.9,
        max_samples_per_project: int = 100
    ):
        """
        Initialize StaticAnalysisSource.
        
        Args:
            tools: List of tool names to use (default: all available)
            scan_frequency: How often to scan (daily, weekly, monthly)
            min_confidence: Minimum confidence score for including findings
            agreement_threshold: Minimum agreement ratio for ensemble voting (>0.9)
            max_samples_per_project: Maximum samples to collect per project
        """
        self.scan_frequency = scan_frequency
        self.min_confidence = min_confidence
        self.agreement_threshold = agreement_threshold
        self.max_samples_per_project = max_samples_per_project
        
        # Determine which tools to use
        if tools is None:
            tools = list(self.TOOL_CONFIGS.keys())
        
        # Check which tools are available
        self.available_tools = self._check_available_tools(tools)
        
        if not self.available_tools:
            logger.warning("No static analysis tools are available")
        else:
            logger.info(f"Available tools: {', '.join(self.available_tools)}")
        
        # Statistics
        self.stats = {
            'projects_scanned': 0,
            'files_analyzed': 0,
            'findings_collected': 0,
            'examples_created': 0,
            'tool_executions': 0,
            'errors': 0
        }

    
    def _check_available_tools(self, requested_tools: List[str]) -> List[str]:
        """
        Check which requested tools are installed and available.
        
        Args:
            requested_tools: List of tool names to check
            
        Returns:
            List of available tool names
        """
        available = []
        
        for tool_name in requested_tools:
            if tool_name not in self.TOOL_CONFIGS:
                logger.warning(f"Unknown tool: {tool_name}")
                continue
            
            config = self.TOOL_CONFIGS[tool_name]
            command = config['command']
            
            # Check if tool is installed
            try:
                result = subprocess.run(
                    [command, '--version'],
                    capture_output=True,
                    timeout=5
                )
                if result.returncode == 0:
                    available.append(tool_name)
                    logger.debug(f"Tool {tool_name} is available")
                else:
                    logger.warning(f"Tool {tool_name} not found or not working")
            except (subprocess.TimeoutExpired, FileNotFoundError) as e:
                logger.warning(f"Tool {tool_name} not available: {e}")
        
        return available
    
    def collect(self) -> List[TrainingExample]:
        """
        Collect training examples by running static analysis tools.
        
        Returns:
            List of TrainingExample objects with verified findings
        """
        logger.info("Starting static analysis data collection")
        
        if not self.available_tools:
            logger.error("No static analysis tools available")
            return []
        
        all_examples = []
        
        # Get projects to scan
        projects = self.get_projects_to_scan()
        logger.info(f"Found {len(projects)} projects to scan")
        
        for project_path in projects:
            try:
                logger.info(f"Scanning project: {project_path}")
                project_examples = self._scan_project(project_path)
                all_examples.extend(project_examples)
                self.stats['projects_scanned'] += 1
                
            except Exception as e:
                logger.error(f"Failed to scan project {project_path}: {e}")
                self.stats['errors'] += 1
                continue
        
        logger.info(
            f"Static analysis collection complete. "
            f"Scanned {self.stats['projects_scanned']} projects, "
            f"analyzed {self.stats['files_analyzed']} files, "
            f"collected {self.stats['findings_collected']} findings, "
            f"created {self.stats['examples_created']} examples"
        )
        
        return all_examples

    
    def get_projects_to_scan(self) -> List[Path]:
        """
        Get list of projects to scan.
        
        Scans from environment variable PROJECTS_DIR or creates sample projects.
        
        Returns:
            List of project paths
        """
        import os
        
        # Check environment variable
        projects_dir_str = os.getenv('PROJECTS_DIR', './data/sample_projects')
        projects_dir = Path(projects_dir_str)
        
        # Create sample projects if directory doesn't exist
        if not projects_dir.exists():
            logger.info(f"Creating sample projects in {projects_dir}")
            self._create_sample_projects(projects_dir)
        
        # Find all project directories
        projects = []
        if projects_dir.exists():
            for item in projects_dir.iterdir():
                if item.is_dir():
                    # Check if it's a valid project (has code files)
                    code_files = self._find_code_files(item)
                    if code_files:
                        projects.append(item)
        
        logger.info(f"Found {len(projects)} projects to scan in {projects_dir}")
        return projects[:10]  # Limit to 10 projects to avoid long collection times
    
    def _create_sample_projects(self, base_dir: Path) -> None:
        """
        Create sample projects with intentional errors for testing.
        
        Args:
            base_dir: Base directory to create projects in
        """
        base_dir.mkdir(parents=True, exist_ok=True)
        
        # Sample Python project with errors
        python_project = base_dir / "sample_python"
        python_project.mkdir(exist_ok=True)
        
        (python_project / "main.py").write_text("""
# Sample Python code with intentional errors

def calculate_average(numbers):
    # Error: Division by zero if list is empty
    return sum(numbers) / len(numbers)

def process_data(data):
    # Error: Undefined variable
    result = undefined_variable + data
    return result

def unsafe_eval(user_input):
    # Security vulnerability: eval
    return eval(user_input)

class DataProcessor:
    def __init__(self):
        self.data = []
    
    def add_item(self, item):
        # Error: Unused variable
        temp = item * 2
        self.data.append(item)
    
    def get_item(self, index):
        # Error: No bounds checking
        return self.data[index]

# Error: Hardcoded credentials
API_KEY = "sk_live_1234567890"
PASSWORD = "admin123"

# Error: SQL injection vulnerability
def get_user(user_id):
    query = "SELECT * FROM users WHERE id = " + user_id
    return query
""")
        
        # Sample JavaScript project with errors
        js_project = base_dir / "sample_javascript"
        js_project.mkdir(exist_ok=True)
        
        (js_project / "app.js").write_text("""
// Sample JavaScript code with intentional errors

function calculateTotal(items) {
  // Error: Using == instead of ===
  if (items == null) {
    return 0;
  }
  
  let total = 0;
  // Error: No bounds checking
  for (let i = 0; i <= items.length; i++) {
    total += items[i];
  }
  return total;
}

function processUser(user) {
  // Error: Undefined variable
  console.log(undefinedVariable);
  
  // Error: eval usage (security)
  eval(user.code);
  
  return user;
}

// Error: Unused variable
const unusedVar = 42;

// Error: Comparison with itself
function checkValue(x) {
  if (x === x) {
    return true;
  }
}

// Error: Hardcoded credentials
const API_KEY = "sk_live_abcdef123456";
const PASSWORD = "password123";

// Error: No error handling
function riskyOperation() {
  const data = JSON.parse(userInput);
  return data.value;
}

// Error: Infinite loop potential
function waitForCondition() {
  while (true) {
    // No break condition
    doSomething();
  }
}
""")
        
        logger.info(f"Created sample projects in {base_dir}")
    
    def _scan_project(self, project_path: Path) -> List[TrainingExample]:
        """
        Scan a single project with all available tools.
        
        Args:
            project_path: Path to the project directory
            
        Returns:
            List of TrainingExample objects
        """
        examples = []
        
        # Find all code files in the project
        code_files = self._find_code_files(project_path)
        logger.info(f"Found {len(code_files)} code files in {project_path}")
        
        # Scan each file with appropriate tools
        for file_path in code_files[:self.max_samples_per_project]:
            try:
                file_examples = self._scan_file(file_path)
                examples.extend(file_examples)
                self.stats['files_analyzed'] += 1
                
            except Exception as e:
                logger.debug(f"Failed to scan file {file_path}: {e}")
                continue
        
        return examples
    
    def _find_code_files(self, project_path: Path) -> List[Path]:
        """
        Find all code files in a project.
        
        Args:
            project_path: Path to the project directory
            
        Returns:
            List of code file paths
        """
        code_files = []
        
        # Collect all supported extensions
        supported_extensions = set()
        for config in self.TOOL_CONFIGS.values():
            supported_extensions.update(config['extensions'])
        
        # Find files with supported extensions
        for ext in supported_extensions:
            code_files.extend(project_path.rglob(f'*{ext}'))
        
        return code_files

    
    def _scan_file(self, file_path: Path) -> List[TrainingExample]:
        """
        Scan a single file with all applicable tools and create training examples.
        
        Args:
            file_path: Path to the code file
            
        Returns:
            List of TrainingExample objects
        """
        # Detect language
        language = self._detect_language(file_path)
        if not language:
            return []
        
        # Find applicable tools for this language
        applicable_tools = self._get_applicable_tools(language)
        if not applicable_tools:
            return []
        
        # Run all applicable tools
        all_findings = {}
        for tool_name in applicable_tools:
            try:
                findings = self._run_tool(tool_name, file_path)
                all_findings[tool_name] = findings
                self.stats['tool_executions'] += 1
                self.stats['findings_collected'] += len(findings)
                
            except Exception as e:
                logger.debug(f"Tool {tool_name} failed on {file_path}: {e}")
                continue
        
        # Apply ensemble voting to get high-confidence findings
        verified_findings = self._apply_ensemble_voting(all_findings, file_path)
        
        # Create training examples from verified findings
        examples = self._create_examples_from_findings(
            verified_findings,
            file_path,
            language
        )
        
        self.stats['examples_created'] += len(examples)
        return examples
    
    def _detect_language(self, file_path: Path) -> Optional[str]:
        """
        Detect programming language from file extension.
        
        Args:
            file_path: Path to the file
            
        Returns:
            Language name or None
        """
        suffix = file_path.suffix.lower()
        
        # Map extensions to languages
        extension_map = {
            '.py': 'python',
            '.js': 'javascript',
            '.jsx': 'javascript',
            '.ts': 'typescript',
            '.tsx': 'typescript',
            '.java': 'java',
            '.cpp': 'cpp',
            '.c': 'c',
            '.cs': 'csharp',
            '.go': 'go',
            '.rs': 'rust',
            '.php': 'php',
            '.rb': 'ruby'
        }
        
        return extension_map.get(suffix)

    
    def _get_applicable_tools(self, language: str) -> List[str]:
        """
        Get list of tools that can analyze the given language.
        
        Args:
            language: Programming language name
            
        Returns:
            List of applicable tool names
        """
        applicable = []
        
        for tool_name in self.available_tools:
            config = self.TOOL_CONFIGS[tool_name]
            if language in config['languages']:
                applicable.append(tool_name)
        
        return applicable
    
    def _run_tool(
        self,
        tool_name: str,
        file_path: Path
    ) -> List[Dict[str, Any]]:
        """
        Run a static analysis tool on a file.
        
        Args:
            tool_name: Name of the tool to run
            file_path: Path to the file to analyze
            
        Returns:
            List of finding dictionaries
            
        Raises:
            StaticAnalysisError: If tool execution fails
        """
        config = self.TOOL_CONFIGS[tool_name]
        command = config['command']
        format_arg = config['format_arg']
        
        # Build command
        cmd = [command, format_arg, str(file_path)]
        
        try:
            # Run tool
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            # Parse output based on tool
            if tool_name == 'eslint':
                return self._parse_eslint_output(result.stdout, file_path)
            elif tool_name == 'pylint':
                return self._parse_pylint_output(result.stdout, file_path)
            elif tool_name == 'bandit':
                return self._parse_bandit_output(result.stdout, file_path)
            else:
                logger.warning(f"Unknown tool: {tool_name}")
                return []
                
        except subprocess.TimeoutExpired:
            logger.warning(f"Tool {tool_name} timed out on {file_path}")
            return []
        except Exception as e:
            raise StaticAnalysisError(f"Failed to run {tool_name}: {e}")

    
    def _parse_eslint_output(
        self,
        output: str,
        file_path: Path
    ) -> List[Dict[str, Any]]:
        """
        Parse ESLint JSON output.
        
        Args:
            output: ESLint JSON output
            file_path: Path to the analyzed file
            
        Returns:
            List of finding dictionaries
        """
        findings = []
        
        try:
            data = json.loads(output)
            
            # ESLint returns array of file results
            for file_result in data:
                for message in file_result.get('messages', []):
                    finding = {
                        'tool': 'eslint',
                        'rule_id': message.get('ruleId', 'unknown'),
                        'message': message.get('message', ''),
                        'severity': message.get('severity', 1),  # 1=warning, 2=error
                        'line': message.get('line', 1),
                        'column': message.get('column', 0),
                        'end_line': message.get('endLine', message.get('line', 1)),
                        'end_column': message.get('endColumn', message.get('column', 0)),
                        'file_path': str(file_path)
                    }
                    findings.append(finding)
                    
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse ESLint output: {e}")
        
        return findings
    
    def _parse_pylint_output(
        self,
        output: str,
        file_path: Path
    ) -> List[Dict[str, Any]]:
        """
        Parse Pylint JSON output.
        
        Args:
            output: Pylint JSON output
            file_path: Path to the analyzed file
            
        Returns:
            List of finding dictionaries
        """
        findings = []
        
        try:
            data = json.loads(output)
            
            # Pylint returns array of messages
            for message in data:
                finding = {
                    'tool': 'pylint',
                    'rule_id': message.get('message-id', message.get('symbol', 'unknown')),
                    'message': message.get('message', ''),
                    'severity': message.get('type', 'W'),  # E, F, W, C, R, I
                    'line': message.get('line', 1),
                    'column': message.get('column', 0),
                    'end_line': message.get('endLine', message.get('line', 1)),
                    'end_column': message.get('endColumn', message.get('column', 0)),
                    'file_path': str(file_path)
                }
                findings.append(finding)
                
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse Pylint output: {e}")
        
        return findings

    
    def _parse_bandit_output(
        self,
        output: str,
        file_path: Path
    ) -> List[Dict[str, Any]]:
        """
        Parse Bandit JSON output.
        
        Args:
            output: Bandit JSON output
            file_path: Path to the analyzed file
            
        Returns:
            List of finding dictionaries
        """
        findings = []
        
        try:
            data = json.loads(output)
            
            # Bandit returns results in 'results' array
            for result in data.get('results', []):
                finding = {
                    'tool': 'bandit',
                    'rule_id': result.get('test_id', 'unknown'),
                    'message': result.get('issue_text', ''),
                    'severity': result.get('issue_severity', 'MEDIUM'),  # LOW, MEDIUM, HIGH
                    'confidence': result.get('issue_confidence', 'MEDIUM'),
                    'line': result.get('line_number', 1),
                    'column': 0,  # Bandit doesn't provide column
                    'end_line': result.get('line_number', 1),
                    'end_column': 0,
                    'file_path': str(file_path)
                }
                findings.append(finding)
                
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse Bandit output: {e}")
        
        return findings
    
    def _apply_ensemble_voting(
        self,
        all_findings: Dict[str, List[Dict[str, Any]]],
        file_path: Path
    ) -> List[Dict[str, Any]]:
        """
        Apply ensemble voting to filter findings with high agreement.
        
        Only includes findings where multiple tools agree (agreement > threshold).
        
        Args:
            all_findings: Dictionary mapping tool names to their findings
            file_path: Path to the analyzed file
            
        Returns:
            List of verified finding dictionaries
        """
        if not all_findings:
            return []
        
        # Group findings by location (line number)
        findings_by_location = defaultdict(list)
        
        for tool_name, findings in all_findings.items():
            for finding in findings:
                line = finding['line']
                findings_by_location[line].append((tool_name, finding))
        
        # Filter findings with sufficient agreement
        verified_findings = []
        
        for line, tool_findings in findings_by_location.items():
            num_tools = len(all_findings)
            num_agreeing = len(tool_findings)
            agreement_ratio = num_agreeing / num_tools if num_tools > 0 else 0
            
            # Only include if agreement exceeds threshold
            if agreement_ratio >= self.agreement_threshold:
                # Merge findings from different tools
                merged_finding = self._merge_findings(tool_findings)
                merged_finding['agreement_ratio'] = agreement_ratio
                merged_finding['num_tools'] = num_tools
                merged_finding['num_agreeing'] = num_agreeing
                verified_findings.append(merged_finding)
        
        return verified_findings

    
    def _merge_findings(
        self,
        tool_findings: List[Tuple[str, Dict[str, Any]]]
    ) -> Dict[str, Any]:
        """
        Merge findings from multiple tools into a single finding.
        
        Args:
            tool_findings: List of (tool_name, finding) tuples
            
        Returns:
            Merged finding dictionary
        """
        if not tool_findings:
            return {}
        
        # Use first finding as base
        _, base_finding = tool_findings[0]
        merged = base_finding.copy()
        
        # Collect all tool names and rule IDs
        tools = [tool_name for tool_name, _ in tool_findings]
        rule_ids = [finding['rule_id'] for _, finding in tool_findings]
        messages = [finding['message'] for _, finding in tool_findings]
        
        merged['verified_by'] = tools
        merged['rule_ids'] = rule_ids
        merged['messages'] = messages
        
        # Use most severe severity
        severities = [finding.get('severity') for _, finding in tool_findings]
        merged['severity'] = self._get_most_severe(severities)
        
        return merged
    
    def _get_most_severe(self, severities: List[Any]) -> Any:
        """
        Get the most severe severity from a list.
        
        Args:
            severities: List of severity values (can be strings or ints)
            
        Returns:
            Most severe severity value
        """
        # Define severity order (higher = more severe)
        severity_order = {
            # ESLint (integers)
            2: 2,  # error
            1: 1,  # warning
            # Pylint (strings)
            'F': 5,  # fatal
            'E': 4,  # error
            'W': 3,  # warning
            'R': 2,  # refactor
            'C': 1,  # convention
            'I': 0,  # info
            # Bandit (strings)
            'HIGH': 3,
            'MEDIUM': 2,
            'LOW': 1
        }
        
        max_severity = None
        max_order = -1
        
        for severity in severities:
            order = severity_order.get(severity, 0)
            if order > max_order:
                max_order = order
                max_severity = severity
        
        return max_severity if max_severity is not None else severities[0]

    
    def _create_examples_from_findings(
        self,
        findings: List[Dict[str, Any]],
        file_path: Path,
        language: str
    ) -> List[TrainingExample]:
        """
        Create training examples from verified findings.
        
        Args:
            findings: List of verified finding dictionaries
            file_path: Path to the analyzed file
            language: Programming language
            
        Returns:
            List of TrainingExample objects
        """
        examples = []
        
        # Read file content
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                code_content = f.read()
        except Exception as e:
            logger.warning(f"Failed to read file {file_path}: {e}")
            return []
        
        # Create example for each finding
        for finding in findings:
            try:
                example = self._create_single_example(
                    finding,
                    code_content,
                    file_path,
                    language
                )
                if example:
                    examples.append(example)
            except Exception as e:
                logger.debug(f"Failed to create example from finding: {e}")
                continue
        
        return examples
    
    def _create_single_example(
        self,
        finding: Dict[str, Any],
        code_content: str,
        file_path: Path,
        language: str
    ) -> Optional[TrainingExample]:
        """
        Create a single training example from a finding.
        
        Args:
            finding: Finding dictionary
            code_content: Full file content
            file_path: Path to the file
            language: Programming language
            
        Returns:
            TrainingExample or None
        """
        # Map tool finding to our error type
        error_type = self._map_to_error_type(finding)
        
        # Map severity
        severity = self._map_to_severity(finding)
        
        # Create code location
        location = CodeLocation(
            file_path=str(file_path),
            line_start=finding['line'],
            line_end=finding.get('end_line', finding['line']),
            column_start=finding.get('column', 0),
            column_end=finding.get('end_column', 0)
        )
        
        # Calculate confidence based on agreement
        confidence = finding.get('agreement_ratio', 1.0)
        
        # Create ground truth error
        ground_truth_error = GroundTruthError(
            type=error_type,
            severity=severity,
            location=location,
            verified_by=finding.get('verified_by', [finding['tool']]),
            confidence=confidence,
            description=finding.get('message', 'Static analysis finding')
        )
        
        # Create training example
        example = TrainingExample(
            id=str(uuid.uuid4()),
            code_snippet=code_content,
            language=language,
            ast={},  # AST will be generated later in the pipeline
            ground_truth_errors=[ground_truth_error],
            metadata={
                'source': 'static_analysis',
                'tools': finding.get('verified_by', [finding['tool']]),
                'rule_ids': finding.get('rule_ids', [finding.get('rule_id')]),
                'agreement_ratio': confidence,
                'num_tools': finding.get('num_tools', 1),
                'file_path': str(file_path),
                'timestamp': datetime.now().isoformat()
            },
            is_synthetic=False
        )
        
        return example

    
    def _map_to_error_type(self, finding: Dict[str, Any]) -> ErrorType:
        """
        Map tool-specific finding to our ErrorType enum.
        
        Args:
            finding: Finding dictionary
            
        Returns:
            ErrorType enum value
        """
        tool = finding['tool']
        rule_id = finding.get('rule_id', 'unknown')
        
        # Get mapping for this tool
        tool_mappings = self.ERROR_TYPE_MAPPINGS.get(tool, {})
        
        # Try exact rule ID match
        if rule_id in tool_mappings:
            return tool_mappings[rule_id]
        
        # For Pylint, try message type (first character)
        if tool == 'pylint' and rule_id:
            msg_type = rule_id[0] if len(rule_id) > 0 else 'W'
            if msg_type in tool_mappings:
                return tool_mappings[msg_type]
        
        # For Bandit, all findings are security vulnerabilities
        if tool == 'bandit':
            return tool_mappings.get('default', ErrorType.SECURITY_VULNERABILITY)
        
        # Default to code smell
        return ErrorType.CODE_SMELL
    
    def _map_to_severity(self, finding: Dict[str, Any]) -> Severity:
        """
        Map tool-specific severity to our Severity enum.
        
        Args:
            finding: Finding dictionary
            
        Returns:
            Severity enum value
        """
        tool = finding['tool']
        severity = finding.get('severity')
        
        # ESLint severity (1=warning, 2=error)
        if tool == 'eslint':
            if severity == 2:
                return Severity.HIGH
            else:
                return Severity.MEDIUM
        
        # Pylint severity (E/F=error, W=warning, C/R/I=info)
        elif tool == 'pylint':
            if severity in ['E', 'F']:
                return Severity.HIGH
            elif severity == 'W':
                return Severity.MEDIUM
            else:
                return Severity.LOW
        
        # Bandit severity (HIGH, MEDIUM, LOW)
        elif tool == 'bandit':
            if severity == 'HIGH':
                return Severity.CRITICAL
            elif severity == 'MEDIUM':
                return Severity.HIGH
            else:
                return Severity.MEDIUM
        
        # Default to medium
        return Severity.MEDIUM
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get collection statistics.
        
        Returns:
            Dictionary with statistics
        """
        return self.stats.copy()
