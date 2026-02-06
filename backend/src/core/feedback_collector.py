"""
Feedback Collector for Learning Engine.

This module collects user feedback on error detection accuracy to improve the model.
Validates: Requirements 6.2
"""

import logging
from datetime import datetime
from typing import Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator

from ..models.error import DetectedError


logger = logging.getLogger(__name__)


class ErrorFeedback(BaseModel):
    """User feedback on a detected error."""
    
    id: str = Field(default_factory=lambda: str(uuid4()), description="Unique feedback ID")
    error_id: str = Field(..., description="ID of the detected error")
    project_id: str = Field(..., description="ID of the project")
    analysis_id: str = Field(..., description="ID of the analysis run")
    
    # User rating (1-5 scale)
    rating: int = Field(
        ...,
        ge=1,
        le=5,
        description="User rating (1=very inaccurate, 5=very accurate)"
    )
    
    # Feedback classification
    is_true_positive: bool = Field(
        ...,
        description="Whether the detected error is a true positive"
    )
    is_false_positive: bool = Field(
        default=False,
        description="Whether the detected error is a false positive"
    )
    
    # Optional details
    comment: str = Field(
        default="",
        description="Optional user comment explaining the feedback"
    )
    
    # Metadata
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp when feedback was submitted"
    )
    user_id: Optional[str] = Field(
        None,
        description="Optional user identifier"
    )
    
    @field_validator('rating')
    @classmethod
    def validate_rating(cls, v: int) -> int:
        """Validate rating is in 1-5 range."""
        if not 1 <= v <= 5:
            raise ValueError("Rating must be between 1 and 5")
        return v
    
    @field_validator('is_false_positive')
    @classmethod
    def validate_false_positive(cls, v: bool, info) -> bool:
        """Validate false positive is consistent with true positive."""
        if 'is_true_positive' in info.data:
            if v and info.data['is_true_positive']:
                raise ValueError("Cannot be both true positive and false positive")
        return v
    
    model_config = {
        "json_schema_extra": {
            "example": {
                "id": "fb_123abc",
                "error_id": "err_456def",
                "project_id": "proj_789ghi",
                "analysis_id": "analysis_012jkl",
                "rating": 5,
                "is_true_positive": True,
                "is_false_positive": False,
                "comment": "Correctly identified the null pointer issue",
                "timestamp": "2024-01-15T10:45:00Z",
                "user_id": "user_345mno"
            }
        }
    }


class FeedbackStatistics(BaseModel):
    """Aggregated feedback statistics."""
    
    total_feedback_count: int = Field(..., ge=0, description="Total number of feedback entries")
    average_rating: float = Field(..., ge=1.0, le=5.0, description="Average rating across all feedback")
    true_positive_rate: float = Field(..., ge=0.0, le=1.0, description="Rate of true positives")
    false_positive_rate: float = Field(..., ge=0.0, le=1.0, description="Rate of false positives")
    
    # Breakdown by rating
    rating_distribution: Dict[int, int] = Field(
        default_factory=dict,
        description="Count of feedback per rating (1-5)"
    )
    
    # Breakdown by error type
    feedback_by_error_type: Dict[str, int] = Field(
        default_factory=dict,
        description="Count of feedback per error type"
    )
    
    # Breakdown by severity
    feedback_by_severity: Dict[str, int] = Field(
        default_factory=dict,
        description="Count of feedback per severity level"
    )
    
    model_config = {
        "json_schema_extra": {
            "example": {
                "total_feedback_count": 1000,
                "average_rating": 4.2,
                "true_positive_rate": 0.85,
                "false_positive_rate": 0.15,
                "rating_distribution": {
                    "1": 50,
                    "2": 100,
                    "3": 150,
                    "4": 300,
                    "5": 400
                },
                "feedback_by_error_type": {
                    "syntax_error": 200,
                    "semantic_error": 300,
                    "security_vulnerability": 250,
                    "code_smell": 250
                },
                "feedback_by_severity": {
                    "critical": 200,
                    "high": 300,
                    "medium": 300,
                    "low": 200
                }
            }
        }
    }


class FeedbackCollector:
    """
    Collects and manages user feedback on error detection accuracy.
    
    This class implements the feedback collection system that allows users to rate
    the accuracy of detected errors on a 1-5 scale. The feedback is stored and
    used to improve the model over time.
    
    Validates: Requirements 6.2
    """
    
    def __init__(self, db_session=None):
        """
        Initialize the FeedbackCollector.
        
        Args:
            db_session: Optional database session. If None, will create new sessions.
        """
        self.db_session = db_session
        self.feedback_cache: List[ErrorFeedback] = []
        logger.info("FeedbackCollector initialized")
    
    def record_feedback(
        self,
        error_id: str,
        project_id: str,
        analysis_id: str,
        rating: int,
        is_true_positive: bool,
        comment: str = "",
        user_id: Optional[str] = None
    ) -> ErrorFeedback:
        """
        Record user feedback for a detected error.
        
        Args:
            error_id: ID of the detected error
            project_id: ID of the project
            analysis_id: ID of the analysis run
            rating: User rating (1-5 scale, 5 = very accurate)
            is_true_positive: Whether the error is a true positive
            comment: Optional user comment
            user_id: Optional user identifier
        
        Returns:
            ErrorFeedback: The recorded feedback object
        
        Raises:
            ValueError: If rating is not in 1-5 range
        
        Example:
            >>> collector = FeedbackCollector()
            >>> feedback = collector.record_feedback(
            ...     error_id="err_123",
            ...     project_id="proj_456",
            ...     analysis_id="analysis_789",
            ...     rating=5,
            ...     is_true_positive=True,
            ...     comment="Great detection!"
            ... )
            >>> feedback.rating
            5
        """
        # Validate rating
        if not 1 <= rating <= 5:
            raise ValueError(f"Rating must be between 1 and 5, got {rating}")
        
        # Create feedback object
        feedback = ErrorFeedback(
            error_id=error_id,
            project_id=project_id,
            analysis_id=analysis_id,
            rating=rating,
            is_true_positive=is_true_positive,
            is_false_positive=not is_true_positive,
            comment=comment,
            user_id=user_id,
            timestamp=datetime.utcnow()
        )
        
        # Store in cache
        self.feedback_cache.append(feedback)
        
        # Persist to database
        self._persist_feedback(feedback)
        
        logger.info(
            f"Recorded feedback for error {error_id}: "
            f"rating={rating}, true_positive={is_true_positive}"
        )
        
        return feedback
    
    def get_feedback_for_error(self, error_id: str) -> List[ErrorFeedback]:
        """
        Get all feedback for a specific error.
        
        Args:
            error_id: ID of the error
        
        Returns:
            List[ErrorFeedback]: List of feedback entries for the error
        """
        # Check cache first
        cached_feedback = [fb for fb in self.feedback_cache if fb.error_id == error_id]
        
        if cached_feedback:
            return cached_feedback
        
        # Query database
        feedback = self._query_feedback_by_error(error_id)
        
        return feedback
    
    def get_feedback_for_project(self, project_id: str) -> List[ErrorFeedback]:
        """
        Get all feedback for a specific project.
        
        Args:
            project_id: ID of the project
        
        Returns:
            List[ErrorFeedback]: List of feedback entries for the project
        """
        # Check cache first
        cached_feedback = [fb for fb in self.feedback_cache if fb.project_id == project_id]
        
        if cached_feedback:
            return cached_feedback
        
        # Query database
        feedback = self._query_feedback_by_project(project_id)
        
        return feedback
    
    def get_feedback_statistics(
        self,
        project_id: Optional[str] = None,
        error_type: Optional[str] = None,
        severity: Optional[str] = None
    ) -> FeedbackStatistics:
        """
        Get aggregated feedback statistics.
        
        Args:
            project_id: Optional project ID to filter by
            error_type: Optional error type to filter by
            severity: Optional severity level to filter by
        
        Returns:
            FeedbackStatistics: Aggregated statistics
        """
        # Get all feedback (filtered if needed)
        all_feedback = self._get_filtered_feedback(project_id, error_type, severity)
        
        if not all_feedback:
            return FeedbackStatistics(
                total_feedback_count=0,
                average_rating=0.0,
                true_positive_rate=0.0,
                false_positive_rate=0.0,
                rating_distribution={},
                feedback_by_error_type={},
                feedback_by_severity={}
            )
        
        # Calculate statistics
        total_count = len(all_feedback)
        total_rating = sum(fb.rating for fb in all_feedback)
        average_rating = total_rating / total_count
        
        true_positives = sum(1 for fb in all_feedback if fb.is_true_positive)
        false_positives = sum(1 for fb in all_feedback if fb.is_false_positive)
        
        true_positive_rate = true_positives / total_count
        false_positive_rate = false_positives / total_count
        
        # Rating distribution
        rating_distribution = {}
        for rating in range(1, 6):
            rating_distribution[rating] = sum(1 for fb in all_feedback if fb.rating == rating)
        
        # Get error type and severity distributions
        feedback_by_error_type = self._get_error_type_distribution(all_feedback)
        feedback_by_severity = self._get_severity_distribution(all_feedback)
        
        return FeedbackStatistics(
            total_feedback_count=total_count,
            average_rating=average_rating,
            true_positive_rate=true_positive_rate,
            false_positive_rate=false_positive_rate,
            rating_distribution=rating_distribution,
            feedback_by_error_type=feedback_by_error_type,
            feedback_by_severity=feedback_by_severity
        )
    
    def clear_cache(self):
        """Clear the feedback cache."""
        self.feedback_cache.clear()
        logger.info("Feedback cache cleared")
    
    def _persist_feedback(self, feedback: ErrorFeedback):
        """
        Persist feedback to database.
        
        Args:
            feedback: Feedback object to persist
        """
        # TODO: Implement database persistence
        # For now, just log
        logger.debug(f"Persisting feedback {feedback.id} to database")
    
    def _query_feedback_by_error(self, error_id: str) -> List[ErrorFeedback]:
        """
        Query feedback from database by error ID.
        
        Args:
            error_id: ID of the error
        
        Returns:
            List[ErrorFeedback]: List of feedback entries
        """
        # TODO: Implement database query
        # For now, return empty list
        return []
    
    def _query_feedback_by_project(self, project_id: str) -> List[ErrorFeedback]:
        """
        Query feedback from database by project ID.
        
        Args:
            project_id: ID of the project
        
        Returns:
            List[ErrorFeedback]: List of feedback entries
        """
        # TODO: Implement database query
        # For now, return empty list
        return []
    
    def _get_filtered_feedback(
        self,
        project_id: Optional[str] = None,
        error_type: Optional[str] = None,
        severity: Optional[str] = None
    ) -> List[ErrorFeedback]:
        """
        Get filtered feedback based on criteria.
        
        Args:
            project_id: Optional project ID to filter by
            error_type: Optional error type to filter by
            severity: Optional severity level to filter by
        
        Returns:
            List[ErrorFeedback]: Filtered feedback list
        """
        # Start with all feedback
        feedback = self.feedback_cache.copy()
        
        # Apply filters
        if project_id:
            feedback = [fb for fb in feedback if fb.project_id == project_id]
        
        # TODO: Add error_type and severity filtering when we have error metadata
        
        return feedback
    
    def _get_error_type_distribution(self, feedback: List[ErrorFeedback]) -> Dict[str, int]:
        """
        Get distribution of feedback by error type.
        
        Args:
            feedback: List of feedback entries
        
        Returns:
            Dict[str, int]: Count of feedback per error type
        """
        # TODO: Implement when we have error metadata
        return {}
    
    def _get_severity_distribution(self, feedback: List[ErrorFeedback]) -> Dict[str, int]:
        """
        Get distribution of feedback by severity.
        
        Args:
            feedback: List of feedback entries
        
        Returns:
            Dict[str, int]: Count of feedback per severity level
        """
        # TODO: Implement when we have error metadata
        return {}
