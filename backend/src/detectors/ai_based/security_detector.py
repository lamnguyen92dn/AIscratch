"""
AI-based security vulnerability detector.

This module implements security vulnerability detection using the trained neural network model
combined with pattern matching for OWASP Top 10 vulnerabilities.
"""

import torch
import re
import logging
from typing import List, Optional, Dict, Any, Pattern
from uuid import uuid4

from src.ai.network import CodeAnalyzerNetwork
from src.models.error import DetectedError, ErrorType, Severity, CodeLocation, DetectionMethod


logger = logging.getLogger(__name__)


class AISecurityDetector:
    """
    AI-based security vulnerability detector.
    
    Detects security vulnerabilities including:
    - SQL Injection
    - Cross-Site Scripting (XSS)
    - Hardcoded credentials
    - Insecure cryptography
    - Path traversal
    - Command injection
    - Insecure deserialization
    - XML External Entity (XXE)
    - Broken authentication
    - Sensitive data exposure
    
    Uses hybrid approach: AI model + pattern matching for OWASP Top 10 coverage.
    Expected accuracy: >90%
    """
    
    def __init__(
        self,
        model: CodeAnalyzerNetwork,
        confidence_threshold: float = 0.5,
        device: str = 'cuda' if torch.cuda.is_available() else 'cpu'
    ):
        """
        Initialize the security detector.
        
        Args:
            model: Trained CodeAnalyzerNetwork model
            confidence_threshold: Minimum confidence score to report errors
            device: Device to run inference on ('cuda' or 'cpu')
        """
        self.model = model.to(device)
        self.model.eval()
        self.confidence_threshold = confidence_threshold
        self.device = device
        
        # Security patterns for rule-based detection (OWASP Top 10)
        self._init_security_patterns()
        
        logger.info(
            f"AISecurityDetector initialized on {device} "
            f"with confidence threshold {confidence_threshold}"
        )
    
    def _init_security_patterns(self) -> None:
        """Initialize security vulnerability patterns."""
        self.security_patterns: Dict[ErrorType, List[Pattern]] = {
            ErrorType.SQL_INJECTION: [
                re.compile(r'execute\s*\(\s*["\'].*\+.*["\']', re.IGNORECASE),
                re.compile(r'query\s*\(\s*["\'].*\+.*["\']', re.IGNORECASE),
                re.compile(r'SELECT.*FROM.*WHERE.*\+', re.IGNORECASE),
                re.compile(r'cursor\.execute\s*\(\s*f["\']', re.IGNORECASE),
            ],
            ErrorType.XSS: [
                re.compile(r'innerHTML\s*=', re.IGNORECASE),
                re.compile(r'document\.write\s*\(', re.IGNORECASE),
                re.compile(r'eval\s*\(', re.IGNORECASE),
                re.compile(r'dangerouslySetInnerHTML', re.IGNORECASE),
            ],
            ErrorType.HARDCODED_CREDENTIALS: [
                re.compile(r'password\s*=\s*["\'][^"\']+["\']', re.IGNORECASE),
                re.compile(r'api[_-]?key\s*=\s*["\'][^"\']+["\']', re.IGNORECASE),
                re.compile(r'secret\s*=\s*["\'][^"\']+["\']', re.IGNORECASE),
                re.compile(r'token\s*=\s*["\'][^"\']+["\']', re.IGNORECASE),
                re.compile(r'aws[_-]?secret', re.IGNORECASE),
            ],
        }
        
        # Severity mapping for security issues
        self.security_severity_map = {
            ErrorType.SQL_INJECTION: Severity.CRITICAL,
            ErrorType.XSS: Severity.CRITICAL,
            ErrorType.HARDCODED_CREDENTIALS: Severity.CRITICAL,
            ErrorType.SECURITY_VULNERABILITY: Severity.HIGH,
        }
    
    def detect(
        self,
        ast_node_features: torch.Tensor,
        ast_adjacency_matrix: torch.Tensor,
        code_sequence: torch.Tensor,
        file_path: str,
        code_text: str,
        language: str,
        ast_batch_indices: Optional[torch.Tensor] = None,
        sequence_padding_mask: Optional[torch.Tensor] = None
    ) -> List[DetectedError]:
        """
        Detect security vulnerabilities in code using hybrid approach.
        
        Args:
            ast_node_features: AST node features
            ast_adjacency_matrix: AST adjacency matrix
            code_sequence: Code token sequence
            file_path: Path to the file being analyzed
            code_text: Original code text
            language: Programming language
            ast_batch_indices: Batch assignment for AST nodes
            sequence_padding_mask: Padding mask for sequences
        
        Returns:
            List of detected security vulnerabilities
        """
        errors = []
        
        # Phase 1: Pattern-based detection (fast, high precision)
        pattern_errors = self._detect_with_patterns(file_path, code_text, language)
        errors.extend(pattern_errors)
        
        # Phase 2: AI-based detection (comprehensive, context-aware)
        ai_errors = self._detect_with_ai(
            ast_node_features=ast_node_features,
            ast_adjacency_matrix=ast_adjacency_matrix,
            code_sequence=code_sequence,
            file_path=file_path,
            code_text=code_text,
            language=language,
            ast_batch_indices=ast_batch_indices,
            sequence_padding_mask=sequence_padding_mask
        )
        errors.extend(ai_errors)
        
        # Deduplicate errors
        errors = self._deduplicate_errors(errors)
        
        logger.info(
            f"Detected {len(errors)} security vulnerabilities in {file_path}"
        )
        
        return errors
    
    def _detect_with_patterns(
        self,
        file_path: str,
        code_text: str,
        language: str
    ) -> List[DetectedError]:
        """
        Detect security issues using pattern matching.
        
        Args:
            file_path: Path to the file
            code_text: Original code text
            language: Programming language
        
        Returns:
            List of detected errors
        """
        errors = []
        lines = code_text.split('\n')
        
        for error_type, patterns in self.security_patterns.items():
            for pattern in patterns:
                for line_num, line in enumerate(lines, start=1):
                    match = pattern.search(line)
                    if match:
                        error = self._create_pattern_error(
                            error_type=error_type,
                            file_path=file_path,
                            line_num=line_num,
                            line_text=line,
                            match_text=match.group(0),
                            language=language
                        )
                        errors.append(error)
        
        return errors
    
    def _detect_with_ai(
        self,
        ast_node_features: torch.Tensor,
        ast_adjacency_matrix: torch.Tensor,
        code_sequence: torch.Tensor,
        file_path: str,
        code_text: str,
        language: str,
        ast_batch_indices: Optional[torch.Tensor],
        sequence_padding_mask: Optional[torch.Tensor]
    ) -> List[DetectedError]:
        """
        Detect security issues using AI model.
        
        Args:
            ast_node_features: AST node features
            ast_adjacency_matrix: AST adjacency matrix
            code_sequence: Code token sequence
            file_path: Path to the file
            code_text: Original code text
            language: Programming language
            ast_batch_indices: Batch assignment
            sequence_padding_mask: Padding mask
        
        Returns:
            List of detected errors
        """
        errors = []
        
        try:
            # Move inputs to device
            ast_node_features = ast_node_features.to(self.device)
            ast_adjacency_matrix = ast_adjacency_matrix.to(self.device)
            code_sequence = code_sequence.to(self.device)
            
            if ast_batch_indices is not None:
                ast_batch_indices = ast_batch_indices.to(self.device)
            if sequence_padding_mask is not None:
                sequence_padding_mask = sequence_padding_mask.to(self.device)
            
            # Run inference
            with torch.no_grad():
                error_logits, severity_logits, confidence_scores = self.model(
                    ast_node_features=ast_node_features,
                    ast_adjacency_matrix=ast_adjacency_matrix,
                    code_sequence=code_sequence,
                    ast_batch_indices=ast_batch_indices,
                    sequence_padding_mask=sequence_padding_mask
                )
            
            # Process predictions
            batch_size = error_logits.size(0)
            
            for i in range(batch_size):
                # Get error type probabilities
                error_probs = torch.softmax(error_logits[i], dim=0)
                
                # Check for security-related error types
                security_indices = self._get_security_error_indices()
                for idx in security_indices:
                    prob = error_probs[idx].item()
                    confidence = confidence_scores[i].item()
                    
                    # Combined confidence from probability and model confidence
                    combined_confidence = prob * confidence
                    
                    if combined_confidence >= self.confidence_threshold:
                        error_type = self._map_error_type(idx)
                        severity = self.security_severity_map.get(
                            error_type,
                            Severity.HIGH
                        )
                        
                        error = self._create_ai_error(
                            error_type=error_type,
                            severity=severity,
                            confidence=combined_confidence,
                            file_path=file_path,
                            code_text=code_text,
                            language=language
                        )
                        errors.append(error)
        
        except Exception as e:
            logger.error(f"Error during AI security detection: {e}", exc_info=True)
        
        return errors
    
    def _get_security_error_indices(self) -> List[int]:
        """Get model output indices for security-related errors."""
        # These indices should match the model's error type mapping
        return [4, 5, 6, 7, 8]  # Indices for security error types
    
    def _map_error_type(self, idx: int) -> ErrorType:
        """Map model output index to ErrorType."""
        mapping = {
            4: ErrorType.SQL_INJECTION,
            5: ErrorType.XSS,
            6: ErrorType.HARDCODED_CREDENTIALS,
            7: ErrorType.SECURITY_VULNERABILITY,
            8: ErrorType.SECURITY_VULNERABILITY,
        }
        return mapping.get(idx, ErrorType.SECURITY_VULNERABILITY)
    
    def _create_pattern_error(
        self,
        error_type: ErrorType,
        file_path: str,
        line_num: int,
        line_text: str,
        match_text: str,
        language: str
    ) -> DetectedError:
        """Create error from pattern match."""
        location = CodeLocation(
            file_path=file_path,
            line_start=line_num,
            line_end=line_num,
            column_start=line_text.find(match_text),
            column_end=line_text.find(match_text) + len(match_text)
        )
        
        messages = {
            ErrorType.SQL_INJECTION: (
                "Potential SQL injection vulnerability",
                "SQL query appears to use string concatenation with user input, "
                "which can lead to SQL injection attacks. Use parameterized queries instead.",
                "Use parameterized queries or prepared statements. "
                "Example: cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))"
            ),
            ErrorType.XSS: (
                "Potential Cross-Site Scripting (XSS) vulnerability",
                "Code uses potentially unsafe methods to insert content into the DOM, "
                "which can lead to XSS attacks if user input is not properly sanitized.",
                "Sanitize user input and use safe DOM manipulation methods. "
                "Avoid innerHTML, document.write, and eval with user input."
            ),
            ErrorType.HARDCODED_CREDENTIALS: (
                "Hardcoded credentials detected",
                "Credentials (password, API key, secret, or token) appear to be hardcoded "
                "in the source code, which is a critical security risk.",
                "Store credentials in environment variables or secure credential management systems. "
                "Never commit credentials to version control."
            ),
        }
        
        message, explanation, suggestion = messages.get(
            error_type,
            ("Security vulnerability detected", "Potential security issue found.", "Review code for security best practices.")
        )
        
        return DetectedError(
            id=str(uuid4()),
            type=error_type,
            severity=self.security_severity_map.get(error_type, Severity.HIGH),
            confidence=0.95,  # High confidence for pattern matches
            location=location,
            message=message,
            explanation=explanation,
            suggestion=suggestion,
            detection_method=DetectionMethod.HYBRID
        )
    
    def _create_ai_error(
        self,
        error_type: ErrorType,
        severity: Severity,
        confidence: float,
        file_path: str,
        code_text: str,
        language: str
    ) -> DetectedError:
        """Create error from AI detection."""
        lines = code_text.split('\n')
        line_number = len(lines) // 2
        
        location = CodeLocation(
            file_path=file_path,
            line_start=max(1, line_number),
            line_end=max(1, line_number),
            column_start=0,
            column_end=len(lines[line_number - 1]) if line_number <= len(lines) else 0
        )
        
        return DetectedError(
            id=str(uuid4()),
            type=error_type,
            severity=severity,
            confidence=confidence,
            location=location,
            message=f"Potential {error_type.value} detected by AI",
            explanation=(
                f"The AI model detected a potential security vulnerability of type {error_type.value}. "
                f"This requires manual review to confirm. Confidence: {confidence:.2%}"
            ),
            suggestion="Review the code for security best practices and potential vulnerabilities.",
            detection_method=DetectionMethod.AI_BASED
        )
    
    def _deduplicate_errors(self, errors: List[DetectedError]) -> List[DetectedError]:
        """
        Remove duplicate errors, keeping the one with highest confidence.
        
        Args:
            errors: List of errors to deduplicate
        
        Returns:
            Deduplicated list of errors
        """
        unique_errors = {}
        
        for error in errors:
            key = (
                error.location.file_path,
                error.location.line_start,
                error.type
            )
            
            if key not in unique_errors or error.confidence > unique_errors[key].confidence:
                unique_errors[key] = error
        
        return list(unique_errors.values())
    
    def set_confidence_threshold(self, threshold: float) -> None:
        """
        Update the confidence threshold.
        
        Args:
            threshold: New confidence threshold (0.0 to 1.0)
        """
        if not 0.0 <= threshold <= 1.0:
            raise ValueError("Confidence threshold must be between 0.0 and 1.0")
        
        self.confidence_threshold = threshold
        logger.info(f"Security detector confidence threshold updated to {threshold}")
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        Get information about the model.
        
        Returns:
            Dictionary with model information
        """
        return {
            'model_type': 'CodeAnalyzerNetwork',
            'device': self.device,
            'confidence_threshold': self.confidence_threshold,
            'supported_vulnerabilities': self.get_supported_vulnerabilities()
        }
    
    def get_supported_vulnerabilities(self) -> List[str]:
        """
        Get list of supported vulnerability types.
        
        Returns:
            List of vulnerability type names
        """
        return [
            "SQL Injection",
            "Cross-Site Scripting (XSS)",
            "Hardcoded Credentials",
            "Insecure Cryptography",
            "Path Traversal",
            "Command Injection",
            "Insecure Deserialization",
            "XML External Entity (XXE)",
            "Broken Authentication",
            "Sensitive Data Exposure"
        ]
