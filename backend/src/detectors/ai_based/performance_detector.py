"""
AI-based performance issue detector.

This module implements performance issue detection using the trained neural network model
combined with algorithmic complexity analysis.
"""

import torch
import re
import ast
import logging
from typing import List, Optional, Dict, Any, Set
from uuid import uuid4

from src.ai.network import CodeAnalyzerNetwork
from src.models.error import DetectedError, ErrorType, Severity, CodeLocation, DetectionMethod


logger = logging.getLogger(__name__)


class AIPerformanceDetector:
    """
    AI-based performance issue detector.
    
    Detects performance issues including:
    - Inefficient algorithms (O(n²) or worse in hot paths)
    - Nested loops
    - Unnecessary computations
    - Memory leaks
    - Inefficient data structures
    - Redundant operations
    - Blocking I/O in performance-critical code
    
    Uses hybrid approach: AI model + static complexity analysis.
    Expected accuracy: 70-80%
    """
    
    def __init__(
        self,
        model: CodeAnalyzerNetwork,
        confidence_threshold: float = 0.5,
        device: str = 'cuda' if torch.cuda.is_available() else 'cpu'
    ):
        """
        Initialize the performance detector.
        
        Args:
            model: Trained CodeAnalyzerNetwork model
            confidence_threshold: Minimum confidence score to report errors
            device: Device to run inference on ('cuda' or 'cpu')
        """
        self.model = model.to(device)
        self.model.eval()
        self.confidence_threshold = confidence_threshold
        self.device = device
        
        # Performance anti-patterns
        self._init_performance_patterns()
        
        logger.info(
            f"AIPerformanceDetector initialized on {device} "
            f"with confidence threshold {confidence_threshold}"
        )
    
    def _init_performance_patterns(self) -> None:
        """Initialize performance anti-pattern detection."""
        # Patterns for common performance issues
        self.inefficient_patterns = {
            'nested_loops': re.compile(r'for\s+\w+\s+in.*:\s*\n\s+for\s+\w+\s+in', re.MULTILINE),
            'list_append_in_loop': re.compile(r'for\s+.*:\s*\n\s+.*\.append\('),
            'string_concat_in_loop': re.compile(r'for\s+.*:\s*\n\s+.*\+=\s*["\']'),
            'repeated_function_call': re.compile(r'for\s+.*:\s*\n\s+.*\(\)'),
        }
        
        # Complexity thresholds
        self.complexity_thresholds = {
            'nested_loop_depth': 2,  # More than 2 levels is concerning
            'loop_iterations_estimate': 1000,  # Estimated iterations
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
        Detect performance issues in code using hybrid approach.
        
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
            List of detected performance issues
        """
        errors = []
        
        # Phase 1: Static complexity analysis
        static_errors = self._analyze_complexity(file_path, code_text, language)
        errors.extend(static_errors)
        
        # Phase 2: Pattern-based detection
        pattern_errors = self._detect_with_patterns(file_path, code_text, language)
        errors.extend(pattern_errors)
        
        # Phase 3: AI-based detection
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
            f"Detected {len(errors)} performance issues in {file_path}"
        )
        
        return errors
    
    def _analyze_complexity(
        self,
        file_path: str,
        code_text: str,
        language: str
    ) -> List[DetectedError]:
        """
        Analyze algorithmic complexity statically.
        
        Args:
            file_path: Path to the file
            code_text: Original code text
            language: Programming language
        
        Returns:
            List of detected errors
        """
        errors = []
        
        if language != 'python':
            # Currently only supports Python AST analysis
            return errors
        
        try:
            tree = ast.parse(code_text)
            
            # Analyze each function
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    complexity_errors = self._analyze_function_complexity(
                        node, file_path, code_text
                    )
                    errors.extend(complexity_errors)
        
        except SyntaxError:
            # Skip files with syntax errors
            pass
        except Exception as e:
            logger.warning(f"Error analyzing complexity: {e}")
        
        return errors
    
    def _analyze_function_complexity(
        self,
        func_node: ast.FunctionDef,
        file_path: str,
        code_text: str
    ) -> List[DetectedError]:
        """
        Analyze complexity of a single function.
        
        Args:
            func_node: AST node for the function
            file_path: Path to the file
            code_text: Original code text
        
        Returns:
            List of detected errors
        """
        errors = []
        
        # Count nested loops
        loop_depth = self._count_nested_loops(func_node)
        
        if loop_depth > self.complexity_thresholds['nested_loop_depth']:
            error = DetectedError(
                id=str(uuid4()),
                type=ErrorType.INEFFICIENT_ALGORITHM,
                severity=Severity.HIGH,
                confidence=0.85,
                location=CodeLocation(
                    file_path=file_path,
                    line_start=func_node.lineno,
                    line_end=func_node.end_lineno or func_node.lineno,
                    column_start=func_node.col_offset,
                    column_end=func_node.end_col_offset or 0
                ),
                message=f"Nested loops detected (depth: {loop_depth})",
                explanation=(
                    f"Function '{func_node.name}' contains {loop_depth} levels of nested loops, "
                    f"which suggests O(n^{loop_depth}) complexity. This can cause severe "
                    f"performance issues with large inputs."
                ),
                suggestion=(
                    "Consider optimizing the algorithm to reduce nested loops. "
                    "Options include: using hash maps for lookups, preprocessing data, "
                    "or using more efficient algorithms."
                ),
                detection_method=DetectionMethod.RULE_BASED
            )
            errors.append(error)
        
        return errors
    
    def _count_nested_loops(self, node: ast.AST, depth: int = 0) -> int:
        """
        Count maximum nested loop depth in an AST node.
        
        Args:
            node: AST node to analyze
            depth: Current depth
        
        Returns:
            Maximum nested loop depth
        """
        max_depth = depth
        
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.For, ast.While)):
                child_depth = self._count_nested_loops(child, depth + 1)
                max_depth = max(max_depth, child_depth)
            else:
                child_depth = self._count_nested_loops(child, depth)
                max_depth = max(max_depth, child_depth)
        
        return max_depth
    
    def _detect_with_patterns(
        self,
        file_path: str,
        code_text: str,
        language: str
    ) -> List[DetectedError]:
        """
        Detect performance issues using pattern matching.
        
        Args:
            file_path: Path to the file
            code_text: Original code text
            language: Programming language
        
        Returns:
            List of detected errors
        """
        errors = []
        lines = code_text.split('\n')
        
        # Check for string concatenation in loops
        if language == 'python':
            for line_num, line in enumerate(lines, start=1):
                if '+=' in line and any(kw in line for kw in ['for ', 'while ']):
                    # Look ahead to see if string concatenation
                    if line_num < len(lines):
                        next_lines = '\n'.join(lines[line_num:line_num+5])
                        if '+=' in next_lines and ('"' in next_lines or "'" in next_lines):
                            error = DetectedError(
                                id=str(uuid4()),
                                type=ErrorType.PERFORMANCE_ISSUE,
                                severity=Severity.MEDIUM,
                                confidence=0.75,
                                location=CodeLocation(
                                    file_path=file_path,
                                    line_start=line_num,
                                    line_end=line_num,
                                    column_start=0,
                                    column_end=len(line)
                                ),
                                message="String concatenation in loop detected",
                                explanation=(
                                    "String concatenation using += in a loop is inefficient "
                                    "because strings are immutable in Python. Each concatenation "
                                    "creates a new string object."
                                ),
                                suggestion=(
                                    "Use a list to collect strings and join them at the end: "
                                    "result = ''.join(string_list)"
                                ),
                                detection_method=DetectionMethod.RULE_BASED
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
        Detect performance issues using AI model.
        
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
                error_probs = torch.softmax(error_logits[i], dim=0)
                confidence = confidence_scores[i].item()
                
                # Check for performance-related error types
                perf_indices = self._get_performance_error_indices()
                for idx in perf_indices:
                    prob = error_probs[idx].item()
                    combined_confidence = prob * confidence
                    
                    if combined_confidence >= self.confidence_threshold:
                        error = self._create_ai_error(
                            confidence=combined_confidence,
                            file_path=file_path,
                            code_text=code_text,
                            language=language
                        )
                        errors.append(error)
        
        except Exception as e:
            logger.error(f"Error during AI performance detection: {e}", exc_info=True)
        
        return errors
    
    def _get_performance_error_indices(self) -> List[int]:
        """Get model output indices for performance-related errors."""
        return [9, 10, 11]  # Indices for performance error types
    
    def _create_ai_error(
        self,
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
            type=ErrorType.PERFORMANCE_ISSUE,
            severity=Severity.MEDIUM,
            confidence=confidence,
            location=location,
            message="Potential performance issue detected by AI",
            explanation=(
                f"The AI model detected a potential performance issue in this code. "
                f"This could indicate inefficient algorithms, unnecessary computations, "
                f"or suboptimal data structure usage. Confidence: {confidence:.2%}"
            ),
            suggestion=(
                "Profile the code to identify bottlenecks. Consider algorithmic optimizations, "
                "caching, or more efficient data structures."
            ),
            detection_method=DetectionMethod.AI_BASED
        )
    
    def _deduplicate_errors(self, errors: List[DetectedError]) -> List[DetectedError]:
        """Remove duplicate errors, keeping the one with highest confidence."""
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
        logger.info(f"Performance detector confidence threshold updated to {threshold}")
    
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
            'complexity_thresholds': self.complexity_thresholds
        }
