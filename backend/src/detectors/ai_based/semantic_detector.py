"""
AI-based semantic error detector.

This module implements semantic error detection using the trained neural network model.
Semantic errors are logical issues that are syntactically correct but semantically wrong.
"""

import torch
import logging
from typing import List, Optional, Dict, Any
from uuid import uuid4

from src.ai.network import CodeAnalyzerNetwork, ModelConfig
from src.models.error import DetectedError, ErrorType, Severity, CodeLocation, DetectionMethod


logger = logging.getLogger(__name__)


class AISemanticDetector:
    """
    AI-based semantic error detector.
    
    Uses the trained CodeAnalyzerNetwork to detect semantic errors in code.
    Semantic errors include:
    - Logic errors (incorrect algorithm implementation)
    - Incorrect API usage
    - Type mismatches not caught by static analysis
    - Incorrect control flow
    - Missing error handling
    
    Expected accuracy: >90%
    """
    
    def __init__(
        self,
        model: CodeAnalyzerNetwork,
        confidence_threshold: float = 0.5,
        device: str = 'cuda' if torch.cuda.is_available() else 'cpu'
    ):
        """
        Initialize the semantic detector.
        
        Args:
            model: Trained CodeAnalyzerNetwork model
            confidence_threshold: Minimum confidence score to report errors
            device: Device to run inference on ('cuda' or 'cpu')
        """
        self.model = model.to(device)
        self.model.eval()  # Set to evaluation mode
        self.confidence_threshold = confidence_threshold
        self.device = device
        
        # Error type mapping from model output indices
        self.error_type_mapping = {
            0: ErrorType.SEMANTIC_ERROR,
            1: ErrorType.LOGIC_ERROR,
            2: ErrorType.TYPE_ERROR,
            3: ErrorType.UNDEFINED_VARIABLE,
            # Add more mappings as needed
        }
        
        logger.info(
            f"AISemanticDetector initialized on {device} "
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
        Detect semantic errors in code using AI model.
        
        Args:
            ast_node_features: AST node features [num_nodes, embedding_dim]
            ast_adjacency_matrix: AST adjacency matrix [num_nodes, num_nodes]
            code_sequence: Code token sequence [batch_size, seq_len, embedding_dim]
            file_path: Path to the file being analyzed
            code_text: Original code text
            language: Programming language
            ast_batch_indices: Batch assignment for AST nodes
            sequence_padding_mask: Padding mask for sequences
        
        Returns:
            List of detected semantic errors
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
                max_prob, predicted_error_idx = torch.max(error_probs, dim=0)
                
                # Get confidence score
                confidence = confidence_scores[i].item()
                
                # Only report if confidence exceeds threshold
                if confidence < self.confidence_threshold:
                    continue
                
                # Get severity
                severity_probs = torch.softmax(severity_logits[i], dim=0)
                _, predicted_severity_idx = torch.max(severity_probs, dim=0)
                severity = self._map_severity(predicted_severity_idx.item())
                
                # Map error type
                error_type = self.error_type_mapping.get(
                    predicted_error_idx.item(),
                    ErrorType.SEMANTIC_ERROR
                )
                
                # Only report semantic-related errors
                if error_type not in [
                    ErrorType.SEMANTIC_ERROR,
                    ErrorType.LOGIC_ERROR
                ]:
                    continue
                
                # Create error object
                error = self._create_error(
                    error_type=error_type,
                    severity=severity,
                    confidence=confidence,
                    file_path=file_path,
                    code_text=code_text,
                    language=language
                )
                
                errors.append(error)
            
            logger.info(
                f"Detected {len(errors)} semantic errors in {file_path} "
                f"with confidence >= {self.confidence_threshold}"
            )
            
        except Exception as e:
            logger.error(f"Error during semantic detection: {e}", exc_info=True)
        
        return errors
    
    def _map_severity(self, severity_idx: int) -> Severity:
        """Map severity index to Severity enum."""
        severity_mapping = {
            0: Severity.CRITICAL,
            1: Severity.HIGH,
            2: Severity.MEDIUM,
            3: Severity.LOW
        }
        return severity_mapping.get(severity_idx, Severity.MEDIUM)
    
    def _create_error(
        self,
        error_type: ErrorType,
        severity: Severity,
        confidence: float,
        file_path: str,
        code_text: str,
        language: str
    ) -> DetectedError:
        """
        Create a DetectedError object with appropriate message and explanation.
        
        Args:
            error_type: Type of error detected
            severity: Severity level
            confidence: Confidence score
            file_path: Path to the file
            code_text: Original code text
            language: Programming language
        
        Returns:
            DetectedError object
        """
        # Estimate location (simplified - in production, use attention weights)
        lines = code_text.split('\n')
        line_number = len(lines) // 2  # Middle of the code as approximation
        
        location = CodeLocation(
            file_path=file_path,
            line_start=max(1, line_number),
            line_end=max(1, line_number),
            column_start=0,
            column_end=len(lines[line_number - 1]) if line_number <= len(lines) else 0
        )
        
        # Generate message and explanation based on error type
        if error_type == ErrorType.SEMANTIC_ERROR:
            message = "Potential semantic error detected"
            explanation = (
                f"The AI model detected a potential semantic error in this code. "
                f"This could indicate incorrect logic, improper API usage, or "
                f"type mismatches not caught by static analysis. "
                f"Confidence: {confidence:.2%}"
            )
            suggestion = (
                "Review the logic and ensure the code behaves as intended. "
                "Check API documentation and type compatibility."
            )
        elif error_type == ErrorType.LOGIC_ERROR:
            message = "Potential logic error detected"
            explanation = (
                f"The AI model detected a potential logic error in this code. "
                f"This could indicate incorrect algorithm implementation, "
                f"wrong control flow, or missing edge case handling. "
                f"Confidence: {confidence:.2%}"
            )
            suggestion = (
                "Review the algorithm logic and test with various inputs. "
                "Consider edge cases and boundary conditions."
            )
        else:
            message = f"Potential {error_type.value} detected"
            explanation = (
                f"The AI model detected a potential issue of type {error_type.value}. "
                f"Confidence: {confidence:.2%}"
            )
            suggestion = "Review the code and verify correctness."
        
        return DetectedError(
            id=str(uuid4()),
            type=error_type,
            severity=severity,
            confidence=confidence,
            location=location,
            message=message,
            explanation=explanation,
            suggestion=suggestion,
            detection_method=DetectionMethod.AI_BASED
        )
    
    def set_confidence_threshold(self, threshold: float) -> None:
        """
        Update the confidence threshold.
        
        Args:
            threshold: New confidence threshold (0.0 to 1.0)
        """
        if not 0.0 <= threshold <= 1.0:
            raise ValueError("Confidence threshold must be between 0.0 and 1.0")
        
        self.confidence_threshold = threshold
        logger.info(f"Confidence threshold updated to {threshold}")
    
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
            'num_parameters': self.model.get_num_parameters(),
            'error_types_supported': [
                ErrorType.SEMANTIC_ERROR.value,
                ErrorType.LOGIC_ERROR.value
            ]
        }
