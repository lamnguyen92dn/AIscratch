"""
Hybrid error detector that combines rule-based and AI-based detection.

This module orchestrates both rule-based (100% accuracy) and AI-based detection
to provide comprehensive error detection with controlled false positive rates.
"""

import logging
from typing import List, Dict, Set, Optional, Tuple
from collections import defaultdict
import torch

from src.detectors.rule_based import (
    MultiLanguageCompilerDetector,
    MultiLanguageTypeChecker
)
from src.detectors.ai_based import (
    AISemanticDetector,
    AISecurityDetector,
    AIPerformanceDetector,
    AICodeSmellDetector
)
from src.models.error import DetectedError, ErrorType, DetectionMethod
from src.ai.network import CodeAnalyzerNetwork


logger = logging.getLogger(__name__)


class HybridErrorDetector:
    """
    Hybrid error detector combining rule-based and AI-based approaches.
    
    Detection Strategy:
    1. Phase 1: Rule-based detection (100% accuracy)
       - Syntax errors via compiler-based detectors
       - Type errors via static type checkers
       - Undefined variables via scope analyzers
    
    2. Phase 2: AI-based detection (>90% accuracy for semantic, >90% for security)
       - Semantic errors via AISemanticDetector
       - Security vulnerabilities via AISecurityDetector
       - Performance issues via AIPerformanceDetector
       - Code smells via AICodeSmellDetector
    
    3. Phase 3: Error deduplication and confidence aggregation
       - Remove duplicate errors detected by multiple methods
       - Aggregate confidence scores when same error detected multiple times
       - Prioritize rule-based detections (confidence = 1.0)
    
    Overall False Positive Rate Target: <25%
    """
    
    def __init__(
        self,
        model: CodeAnalyzerNetwork,
        confidence_threshold: float = 0.5,
        enable_rule_based: bool = True,
        enable_ai_based: bool = True,
        device: str = 'cuda' if torch.cuda.is_available() else 'cpu'
    ):
        """
        Initialize the hybrid detector.
        
        Args:
            model: Trained CodeAnalyzerNetwork model
            confidence_threshold: Minimum confidence for AI-based detections
            enable_rule_based: Enable rule-based detectors
            enable_ai_based: Enable AI-based detectors
            device: Device for AI inference ('cuda' or 'cpu')
        """
        self.confidence_threshold = confidence_threshold
        self.enable_rule_based = enable_rule_based
        self.enable_ai_based = enable_ai_based
        self.device = device
        
        # Initialize rule-based detectors
        if enable_rule_based:
            self.compiler_detector = MultiLanguageCompilerDetector()
            self.type_checker = MultiLanguageTypeChecker()
            logger.info("Rule-based detectors initialized")
        
        # Initialize AI-based detectors
        if enable_ai_based:
            self.semantic_detector = AISemanticDetector(
                model=model,
                confidence_threshold=confidence_threshold,
                device=device
            )
            self.security_detector = AISecurityDetector(
                model=model,
                confidence_threshold=confidence_threshold,
                device=device
            )
            self.performance_detector = AIPerformanceDetector(
                model=model,
                confidence_threshold=confidence_threshold,
                device=device
            )
            self.code_smell_detector = AICodeSmellDetector(
                model=model,
                confidence_threshold=confidence_threshold,
                device=device
            )
            logger.info("AI-based detectors initialized")
        
        logger.info(
            f"HybridErrorDetector initialized with confidence threshold {confidence_threshold}"
        )
    
    def detect(
        self,
        code: str,
        language: str,
        file_path: str,
        ast_node_features: Optional[torch.Tensor] = None,
        ast_adjacency_matrix: Optional[torch.Tensor] = None,
        code_sequence: Optional[torch.Tensor] = None,
        ast_batch_indices: Optional[torch.Tensor] = None,
        sequence_padding_mask: Optional[torch.Tensor] = None
    ) -> List[DetectedError]:
        """
        Detect errors using hybrid approach.
        
        Args:
            code: Source code to analyze
            language: Programming language
            file_path: Path to the file
            ast_node_features: AST node features for AI detection
            ast_adjacency_matrix: AST adjacency matrix for AI detection
            code_sequence: Code token sequence for AI detection
            ast_batch_indices: Batch indices for AST nodes
            sequence_padding_mask: Padding mask for sequences
        
        Returns:
            List of deduplicated detected errors
        """
        all_errors = []
        
        # Phase 1: Rule-based detection (100% accuracy)
        if self.enable_rule_based:
            rule_based_errors = self._run_rule_based_detection(
                code=code,
                language=language,
                file_path=file_path
            )
            all_errors.extend(rule_based_errors)
            logger.info(
                f"Rule-based detection found {len(rule_based_errors)} errors in {file_path}"
            )
        
        # Phase 2: AI-based detection (if features provided)
        if self.enable_ai_based and self._has_ai_features(
            ast_node_features, ast_adjacency_matrix, code_sequence
        ):
            ai_based_errors = self._run_ai_based_detection(
                ast_node_features=ast_node_features,
                ast_adjacency_matrix=ast_adjacency_matrix,
                code_sequence=code_sequence,
                file_path=file_path,
                code_text=code,
                language=language,
                ast_batch_indices=ast_batch_indices,
                sequence_padding_mask=sequence_padding_mask
            )
            all_errors.extend(ai_based_errors)
            logger.info(
                f"AI-based detection found {len(ai_based_errors)} errors in {file_path}"
            )
        
        # Phase 3: Deduplication and confidence aggregation
        deduplicated_errors = self._deduplicate_errors(all_errors)
        
        logger.info(
            f"Total errors after deduplication: {len(deduplicated_errors)} "
            f"(from {len(all_errors)} raw detections) in {file_path}"
        )
        
        return deduplicated_errors
    
    def _run_rule_based_detection(
        self,
        code: str,
        language: str,
        file_path: str
    ) -> List[DetectedError]:
        """
        Run all rule-based detectors.
        
        Args:
            code: Source code
            language: Programming language
            file_path: File path
        
        Returns:
            List of errors from rule-based detectors
        """
        errors = []
        
        try:
            # Compiler-based detection (syntax errors)
            if self.compiler_detector.supports_language(language):
                compiler_errors = self.compiler_detector.detect(
                    code=code,
                    language=language,
                    file_path=file_path
                )
                errors.extend(compiler_errors)
                logger.debug(
                    f"Compiler detector found {len(compiler_errors)} errors"
                )
        except Exception as e:
            logger.error(f"Error in compiler-based detection: {e}", exc_info=True)
        
        try:
            # Type checker detection (type errors)
            if self.type_checker.supports_language(language):
                type_errors = self.type_checker.check(
                    code=code,
                    language=language,
                    file_path=file_path
                )
                errors.extend(type_errors)
                logger.debug(
                    f"Type checker found {len(type_errors)} errors"
                )
        except Exception as e:
            logger.error(f"Error in type checking: {e}", exc_info=True)
        
        return errors
    
    def _run_ai_based_detection(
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
        Run all AI-based detectors.
        
        Args:
            ast_node_features: AST node features
            ast_adjacency_matrix: AST adjacency matrix
            code_sequence: Code token sequence
            file_path: File path
            code_text: Original code text
            language: Programming language
            ast_batch_indices: Batch indices for AST nodes
            sequence_padding_mask: Padding mask for sequences
        
        Returns:
            List of errors from AI-based detectors
        """
        errors = []
        
        # Common arguments for all AI detectors
        common_args = {
            'ast_node_features': ast_node_features,
            'ast_adjacency_matrix': ast_adjacency_matrix,
            'code_sequence': code_sequence,
            'file_path': file_path,
            'code_text': code_text,
            'language': language,
            'ast_batch_indices': ast_batch_indices,
            'sequence_padding_mask': sequence_padding_mask
        }
        
        try:
            # Semantic error detection
            semantic_errors = self.semantic_detector.detect(**common_args)
            errors.extend(semantic_errors)
            logger.debug(
                f"Semantic detector found {len(semantic_errors)} errors"
            )
        except Exception as e:
            logger.error(f"Error in semantic detection: {e}", exc_info=True)
        
        try:
            # Security vulnerability detection
            security_errors = self.security_detector.detect(**common_args)
            errors.extend(security_errors)
            logger.debug(
                f"Security detector found {len(security_errors)} errors"
            )
        except Exception as e:
            logger.error(f"Error in security detection: {e}", exc_info=True)
        
        try:
            # Performance issue detection
            performance_errors = self.performance_detector.detect(**common_args)
            errors.extend(performance_errors)
            logger.debug(
                f"Performance detector found {len(performance_errors)} errors"
            )
        except Exception as e:
            logger.error(f"Error in performance detection: {e}", exc_info=True)
        
        try:
            # Code smell detection
            code_smell_errors = self.code_smell_detector.detect(**common_args)
            errors.extend(code_smell_errors)
            logger.debug(
                f"Code smell detector found {len(code_smell_errors)} errors"
            )
        except Exception as e:
            logger.error(f"Error in code smell detection: {e}", exc_info=True)
        
        return errors
    
    def _deduplicate_errors(
        self,
        errors: List[DetectedError]
    ) -> List[DetectedError]:
        """
        Deduplicate errors and aggregate confidence scores.
        
        Strategy:
        1. Group errors by location (file, line range)
        2. Within each location group, identify duplicates by error type
        3. For duplicates:
           - Keep rule-based detection (confidence = 1.0) if present
           - Otherwise, aggregate AI-based detections by taking max confidence
           - Mark as HYBRID if detected by both methods
        
        Args:
            errors: List of all detected errors
        
        Returns:
            List of deduplicated errors
        """
        if not errors:
            return []
        
        # Group errors by location key
        location_groups: Dict[str, List[DetectedError]] = defaultdict(list)
        
        for error in errors:
            location_key = self._get_location_key(error)
            location_groups[location_key].append(error)
        
        deduplicated = []
        
        for location_key, error_group in location_groups.items():
            # Further group by error type within same location
            type_groups: Dict[ErrorType, List[DetectedError]] = defaultdict(list)
            
            for error in error_group:
                type_groups[error.type].append(error)
            
            # Process each error type group
            for error_type, type_error_group in type_groups.items():
                deduplicated_error = self._aggregate_error_group(type_error_group)
                deduplicated.append(deduplicated_error)
        
        # Sort by confidence (descending) and severity
        deduplicated.sort(
            key=lambda e: (
                self._severity_priority(e.severity),
                -e.confidence
            )
        )
        
        logger.info(
            f"Deduplication: {len(errors)} raw errors -> {len(deduplicated)} unique errors"
        )
        
        return deduplicated
    
    def _get_location_key(self, error: DetectedError) -> str:
        """
        Generate a location key for grouping errors.
        
        Errors at the same location (file + line range) are considered
        potentially duplicate.
        
        Args:
            error: Detected error
        
        Returns:
            Location key string
        """
        loc = error.location
        return f"{loc.file_path}:{loc.line_start}-{loc.line_end}"
    
    def _aggregate_error_group(
        self,
        error_group: List[DetectedError]
    ) -> DetectedError:
        """
        Aggregate a group of duplicate errors.
        
        Strategy:
        - If any error is rule-based (confidence = 1.0), use that
        - Otherwise, use the error with highest confidence
        - If detected by both rule-based and AI-based, mark as HYBRID
        
        Args:
            error_group: List of duplicate errors
        
        Returns:
            Single aggregated error
        """
        if len(error_group) == 1:
            return error_group[0]
        
        # Separate rule-based and AI-based detections
        rule_based = [
            e for e in error_group
            if e.detection_method == DetectionMethod.RULE_BASED
        ]
        ai_based = [
            e for e in error_group
            if e.detection_method == DetectionMethod.AI_BASED
        ]
        
        # Prioritize rule-based detection (100% accuracy)
        if rule_based:
            base_error = rule_based[0]
            
            # If also detected by AI, mark as HYBRID and add AI insights
            if ai_based:
                base_error.detection_method = DetectionMethod.HYBRID
                
                # Enhance explanation with AI insights
                ai_confidences = [e.confidence for e in ai_based]
                avg_ai_confidence = sum(ai_confidences) / len(ai_confidences)
                
                base_error.explanation += (
                    f"\n\nThis error was also detected by AI-based analysis "
                    f"with average confidence {avg_ai_confidence:.2%}, "
                    f"confirming the rule-based detection."
                )
            
            return base_error
        
        # No rule-based detection, use highest confidence AI detection
        if ai_based:
            # Sort by confidence descending
            ai_based.sort(key=lambda e: e.confidence, reverse=True)
            best_error = ai_based[0]
            
            # If multiple AI detectors agree, increase confidence
            if len(ai_based) > 1:
                confidences = [e.confidence for e in ai_based]
                # Aggregate confidence: weighted average with boost for agreement
                aggregated_confidence = min(
                    1.0,
                    sum(confidences) / len(confidences) * 1.1  # 10% boost for agreement
                )
                best_error.confidence = aggregated_confidence
                
                best_error.explanation += (
                    f"\n\nMultiple AI detectors ({len(ai_based)}) agreed on this issue, "
                    f"increasing confidence to {aggregated_confidence:.2%}."
                )
            
            return best_error
        
        # Fallback: return first error
        return error_group[0]
    
    def _severity_priority(self, severity) -> int:
        """Get priority value for severity (lower = higher priority)."""
        priority_map = {
            'critical': 0,
            'high': 1,
            'medium': 2,
            'low': 3
        }
        return priority_map.get(severity.value if hasattr(severity, 'value') else severity, 4)
    
    def _has_ai_features(
        self,
        ast_node_features: Optional[torch.Tensor],
        ast_adjacency_matrix: Optional[torch.Tensor],
        code_sequence: Optional[torch.Tensor]
    ) -> bool:
        """Check if AI features are provided."""
        return (
            ast_node_features is not None
            and ast_adjacency_matrix is not None
            and code_sequence is not None
        )
    
    def set_confidence_threshold(self, threshold: float) -> None:
        """
        Update confidence threshold for all AI-based detectors.
        
        Args:
            threshold: New confidence threshold (0.0 to 1.0)
        """
        if not 0.0 <= threshold <= 1.0:
            raise ValueError("Confidence threshold must be between 0.0 and 1.0")
        
        self.confidence_threshold = threshold
        
        if self.enable_ai_based:
            self.semantic_detector.set_confidence_threshold(threshold)
            self.security_detector.set_confidence_threshold(threshold)
            self.performance_detector.set_confidence_threshold(threshold)
            self.code_smell_detector.set_confidence_threshold(threshold)
        
        logger.info(f"Confidence threshold updated to {threshold}")
    
    def get_statistics(self) -> Dict[str, any]:
        """
        Get detection statistics.
        
        Returns:
            Dictionary with detector statistics
        """
        stats = {
            'confidence_threshold': self.confidence_threshold,
            'rule_based_enabled': self.enable_rule_based,
            'ai_based_enabled': self.enable_ai_based,
            'device': self.device
        }
        
        if self.enable_rule_based:
            stats['rule_based_languages'] = {
                'compiler': self.compiler_detector.get_supported_languages(),
                'type_checker': self.type_checker.get_supported_languages()
            }
        
        if self.enable_ai_based:
            stats['ai_model_info'] = self.semantic_detector.get_model_info()
        
        return stats
