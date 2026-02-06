"""AI-based detectors"""

from src.detectors.ai_based.semantic_detector import AISemanticDetector
from src.detectors.ai_based.security_detector import AISecurityDetector
from src.detectors.ai_based.performance_detector import AIPerformanceDetector
from src.detectors.ai_based.code_smell_detector import AICodeSmellDetector


__all__ = [
    'AISemanticDetector',
    'AISecurityDetector',
    'AIPerformanceDetector',
    'AICodeSmellDetector',
]
