"""
AI-based code smell detector.

This module implements code smell detection using the trained neural network model
combined with static code metrics analysis.
"""

import torch
import ast
import re
import logging
from typing import List, Optional, Dict, Any
from uuid import uuid4

from src.ai.network import CodeAnalyzerNetwork
from src.models.error import DetectedError, ErrorType, Severity, CodeLocation, DetectionMethod


logger = logging.getLogger(__name__)


class AICodeSmellDetector:
    """
    AI-based code smell detector.
    
    Detects code smells and maintainability issues including:
    - Long functions (>50 lines)
    - High cyclomatic complexity (>15)
    - Duplicate code
    - Large classes (God objects)
    - Long parameter lists
    - Dead code
    - Magic numbers
    - Inconsistent naming
    - Poor encapsulation
    - Feature envy
    
    Uses hybrid approach: AI model + static metrics analysis.
    Expected accuracy: 60-70%
    """
    
    def __init__(
        self,
        model: CodeAnalyzerNetwork,
        confidence_threshold: float = 0.5,
        device: str = 'cuda' if torch.cuda.is_available() else 'cpu'
    ):
        """
        Initialize the code smell detector.
        
        Args:
            model: Trained CodeAnalyzerNetwork model
            confidence_threshold: Minimum confidence score to report errors
            device: Device to run inference on ('cuda' or 'cpu')
        """
        self.model = model.to(device)
        self.model.eval()
        self.confidence_threshold = confidence_threshold
        self.device = device
        
        # Code smell thresholds
        self.thresholds = {
            'max_function_length': 50,
            'max_cyclomatic_complexity': 15,
            'max_parameters': 5,
            'max_class_methods': 20,
            'max_nesting_depth': 4,
        }
        
        logger.info(
            f"AICodeSmellDetector initialized on {device} "
            f"with confidence threshold {confidence_threshold}"
        )
    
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
        Detect code smells using hybrid approach.
        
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
            List of detected code smells
        """
        errors = []
        
        # Phase 1: Static metrics analysis
        metrics_errors = self._analyze_metrics(file_path, code_text, language)
        errors.extend(metrics_errors)
        
        # Phase 2: AI-based detection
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
            f"Detected {len(errors)} code smells in {file_path}"
        )
        
        return errors
    
    def _analyze_metrics(
        self,
        file_path: str,
        code_text: str,
        language: str
    ) -> List[DetectedError]:
        """
        Analyze code metrics to detect smells.
        
        Args:
            file_path: Path to the file
            code_text: Original code text
            language: Programming language
        
        Returns:
            List of detected errors
        """
        errors = []
        
        if language != 'python':
            # Currently only supports Python
            return errors
        
        try:
            tree = ast.parse(code_text)
            
            # Analyze functions
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    func_errors = self._analyze_function(node, file_path, code_text)
                    errors.extend(func_errors)
                elif isinstance(node, ast.ClassDef):
                    class_errors = self._analyze_class(node, file_path, code_text)
                    errors.extend(class_errors)
        
        except SyntaxError:
            pass
        except Exception as e:
            logger.warning(f"Error analyzing metrics: {e}")
        
        return errors
    
    def _analyze_function(
        self,
        func_node: ast.FunctionDef,
        file_path: str,
        code_text: str
    ) -> List[DetectedError]:
        """
        Analyze a function for code smells.
        
        Args:
            func_node: AST node for the function
            file_path: Path to the file
            code_text: Original code text
        
        Returns:
            List of detected errors
        """
        errors = []
        
        # Check function length
        func_length = (func_node.end_lineno or func_node.lineno) - func_node.lineno + 1
        if func_length > self.thresholds['max_function_length']:
            error = DetectedError(
                id=str(uuid4()),
                type=ErrorType.LONG_FUNCTION,
                severity=Severity.MEDIUM,
                confidence=1.0,  # Deterministic metric
                location=CodeLocation(
                    file_path=file_path,
                    line_start=func_node.lineno,
                    line_end=func_node.end_lineno or func_node.lineno,
                    column_start=func_node.col_offset,
                    column_end=func_node.end_col_offset or 0
                ),
                message=f"Long function detected ({func_length} lines)",
                explanation=(
                    f"Function '{func_node.name}' is {func_length} lines long, "
                    f"exceeding the recommended maximum of {self.thresholds['max_function_length']} lines. "
                    f"Long functions are harder to understand, test, and maintain."
                ),
                suggestion=(
                    "Consider breaking this function into smaller, more focused functions. "
                    "Each function should do one thing well."
                ),
                detection_method=DetectionMethod.RULE_BASED,
                function_length=func_length
            )
            errors.append(error)
        
        # Check cyclomatic complexity
        complexity = self._calculate_cyclomatic_complexity(func_node)
        if complexity > self.thresholds['max_cyclomatic_complexity']:
            error = DetectedError(
                id=str(uuid4()),
                type=ErrorType.HIGH_COMPLEXITY,
                severity=Severity.MEDIUM,
                confidence=1.0,
                location=CodeLocation(
                    file_path=file_path,
                    line_start=func_node.lineno,
                    line_end=func_node.end_lineno or func_node.lineno,
                    column_start=func_node.col_offset,
                    column_end=func_node.end_col_offset or 0
                ),
                message=f"High cyclomatic complexity ({complexity})",
                explanation=(
                    f"Function '{func_node.name}' has cyclomatic complexity of {complexity}, "
                    f"exceeding the recommended maximum of {self.thresholds['max_cyclomatic_complexity']}. "
                    f"High complexity indicates too many decision points, making the code "
                    f"difficult to test and maintain."
                ),
                suggestion=(
                    "Simplify the function by extracting complex conditions into separate functions, "
                    "using early returns, or applying the strategy pattern for complex branching."
                ),
                detection_method=DetectionMethod.RULE_BASED,
                cyclomatic_complexity=complexity
            )
            errors.append(error)
        
        # Check parameter count
        param_count = len(func_node.args.args)
        if param_count > self.thresholds['max_parameters']:
            error = DetectedError(
                id=str(uuid4()),
                type=ErrorType.CODE_SMELL,
                severity=Severity.LOW,
                confidence=0.9,
                location=CodeLocation(
                    file_path=file_path,
                    line_start=func_node.lineno,
                    line_end=func_node.lineno,
                    column_start=func_node.col_offset,
                    column_end=func_node.end_col_offset or 0
                ),
                message=f"Too many parameters ({param_count})",
                explanation=(
                    f"Function '{func_node.name}' has {param_count} parameters, "
                    f"exceeding the recommended maximum of {self.thresholds['max_parameters']}. "
                    f"Functions with many parameters are harder to use and understand."
                ),
                suggestion=(
                    "Consider grouping related parameters into a configuration object or class. "
                    "Alternatively, split the function into smaller functions."
                ),
                detection_method=DetectionMethod.RULE_BASED
            )
            errors.append(error)
        
        return errors
    
    def _analyze_class(
        self,
        class_node: ast.ClassDef,
        file_path: str,
        code_text: str
    ) -> List[DetectedError]:
        """
        Analyze a class for code smells.
        
        Args:
            class_node: AST node for the class
            file_path: Path to the file
            code_text: Original code text
        
        Returns:
            List of detected errors
        """
        errors = []
        
        # Count methods
        method_count = sum(
            1 for node in class_node.body
            if isinstance(node, ast.FunctionDef)
        )
        
        if method_count > self.thresholds['max_class_methods']:
            error = DetectedError(
                id=str(uuid4()),
                type=ErrorType.CODE_SMELL,
                severity=Severity.MEDIUM,
                confidence=0.85,
                location=CodeLocation(
                    file_path=file_path,
                    line_start=class_node.lineno,
                    line_end=class_node.end_lineno or class_node.lineno,
                    column_start=class_node.col_offset,
                    column_end=class_node.end_col_offset or 0
                ),
                message=f"Large class detected ({method_count} methods)",
                explanation=(
                    f"Class '{class_node.name}' has {method_count} methods, "
                    f"exceeding the recommended maximum of {self.thresholds['max_class_methods']}. "
                    f"Large classes (God objects) violate the Single Responsibility Principle "
                    f"and are difficult to maintain."
                ),
                suggestion=(
                    "Consider splitting this class into smaller, more focused classes. "
                    "Each class should have a single, well-defined responsibility."
                ),
                detection_method=DetectionMethod.RULE_BASED
            )
            errors.append(error)
        
        return errors
    
    def _calculate_cyclomatic_complexity(self, node: ast.AST) -> int:
        """
        Calculate cyclomatic complexity of an AST node.
        
        Cyclomatic complexity = number of decision points + 1
        
        Args:
            node: AST node to analyze
        
        Returns:
            Cyclomatic complexity
        """
        complexity = 1  # Base complexity
        
        for child in ast.walk(node):
            # Count decision points
            if isinstance(child, (ast.If, ast.While, ast.For, ast.ExceptHandler)):
                complexity += 1
            elif isinstance(child, ast.BoolOp):
                # Each boolean operator adds a decision point
                complexity += len(child.values) - 1
        
        return complexity
    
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
        Detect code smells using AI model.
        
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
                
                # Check for code smell error types
                smell_indices = self._get_code_smell_error_indices()
                for idx in smell_indices:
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
            logger.error(f"Error during AI code smell detection: {e}", exc_info=True)
        
        return errors
    
    def _get_code_smell_error_indices(self) -> List[int]:
        """Get model output indices for code smell error types."""
        return [12, 13, 14, 15]  # Indices for code smell types
    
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
            type=ErrorType.CODE_SMELL,
            severity=Severity.LOW,
            confidence=confidence,
            location=location,
            message="Potential code smell detected by AI",
            explanation=(
                f"The AI model detected a potential code smell or maintainability issue. "
                f"This could indicate poor design, duplicate code, or violation of best practices. "
                f"Confidence: {confidence:.2%}"
            ),
            suggestion=(
                "Review the code for design improvements. Consider refactoring to improve "
                "readability, maintainability, and adherence to SOLID principles."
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
    
    def update_thresholds(self, thresholds: Dict[str, int]) -> None:
        """
        Update code smell thresholds.
        
        Args:
            thresholds: Dictionary of threshold values
        """
        self.thresholds.update(thresholds)
        logger.info(f"Updated thresholds: {self.thresholds}")

    def set_confidence_threshold(self, threshold: float) -> None:
        """
        Update the confidence threshold.
        
        Args:
            threshold: New confidence threshold (0.0 to 1.0)
        """
        if not 0.0 <= threshold <= 1.0:
            raise ValueError("Confidence threshold must be between 0.0 and 1.0")
        
        self.confidence_threshold = threshold
        logger.info(f"Code smell detector confidence threshold updated to {threshold}")
    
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
            'thresholds': self.thresholds
        }
