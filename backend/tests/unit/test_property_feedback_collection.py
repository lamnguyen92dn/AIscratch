"""
Property-based tests for Feedback Collection.

Feature: ai-code-analyzer
Property 12: Feedback Collection Consistency
Validates: Requirements 6.2

Tests that user feedback is consistently recorded using a 1-5 rating scale
and that feedback data maintains integrity across operations.
"""

import pytest
from hypothesis import given, strategies as st, assume
from datetime import datetime

from src.core.feedback_collector import FeedbackCollector, ErrorFeedback


# Strategies for generating test data
error_ids = st.text(min_size=5, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd')))
project_ids = st.text(min_size=5, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd')))
analysis_ids = st.text(min_size=5, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd')))
ratings = st.integers(min_value=1, max_value=5)
comments = st.text(min_size=0, max_size=500)
user_ids = st.one_of(st.none(), st.text(min_size=5, max_size=50))


class TestFeedbackCollectionProperties:
    """
    Property-based tests for feedback collection.
    
    Property 12: Feedback Collection Consistency
    - User feedback should be recorded with 1-5 rating scale
    - Feedback data should maintain integrity
    - Statistics should be consistent with recorded feedback
    """
    
    @given(
        error_id=error_ids,
        project_id=project_ids,
        analysis_id=analysis_ids,
        rating=ratings,
        is_true_positive=st.booleans(),
        comment=comments,
        user_id=user_ids
    )
    def test_feedback_recording_consistency(
        self,
        error_id: str,
        project_id: str,
        analysis_id: str,
        rating: int,
        is_true_positive: bool,
        comment: str,
        user_id: str
    ):
        """
        Feature: ai-code-analyzer, Property 12: Feedback Collection Consistency
        
        Property: For any valid feedback input, the system should:
        1. Accept ratings in 1-5 range
        2. Record feedback with all provided data
        3. Maintain consistency between true_positive and false_positive flags
        4. Generate unique feedback IDs
        
        Validates: Requirements 6.2
        """
        # Arrange
        collector = FeedbackCollector()
        
        # Act
        feedback = collector.record_feedback(
            error_id=error_id,
            project_id=project_id,
            analysis_id=analysis_id,
            rating=rating,
            is_true_positive=is_true_positive,
            comment=comment,
            user_id=user_id
        )
        
        # Assert - Property 1: Rating is in 1-5 range
        assert 1 <= feedback.rating <= 5, f"Rating {feedback.rating} not in 1-5 range"
        
        # Assert - Property 2: All data is recorded correctly
        assert feedback.error_id == error_id
        assert feedback.project_id == project_id
        assert feedback.analysis_id == analysis_id
        assert feedback.rating == rating
        assert feedback.is_true_positive == is_true_positive
        assert feedback.comment == comment
        assert feedback.user_id == user_id
        
        # Assert - Property 3: Consistency between true_positive and false_positive
        assert feedback.is_true_positive != feedback.is_false_positive, \
            "Feedback cannot be both true positive and false positive"
        
        if is_true_positive:
            assert not feedback.is_false_positive
        else:
            assert feedback.is_false_positive
        
        # Assert - Property 4: Unique feedback ID is generated
        assert feedback.id is not None
        assert len(feedback.id) > 0
        
        # Assert - Property 5: Timestamp is set
        assert feedback.timestamp is not None
        assert isinstance(feedback.timestamp, datetime)
    
    @given(
        error_id=error_ids,
        project_id=project_ids,
        analysis_id=analysis_ids,
        rating=st.integers(min_value=-100, max_value=100),
        is_true_positive=st.booleans()
    )
    def test_rating_validation(
        self,
        error_id: str,
        project_id: str,
        analysis_id: str,
        rating: int,
        is_true_positive: bool
    ):
        """
        Feature: ai-code-analyzer, Property 12: Feedback Collection Consistency
        
        Property: The system should only accept ratings in the 1-5 range
        and reject all other values.
        
        Validates: Requirements 6.2
        """
        # Arrange
        collector = FeedbackCollector()
        
        # Act & Assert
        if 1 <= rating <= 5:
            # Valid rating - should succeed
            feedback = collector.record_feedback(
                error_id=error_id,
                project_id=project_id,
                analysis_id=analysis_id,
                rating=rating,
                is_true_positive=is_true_positive
            )
            assert feedback.rating == rating
        else:
            # Invalid rating - should raise ValueError
            with pytest.raises(ValueError, match="Rating must be between 1 and 5"):
                collector.record_feedback(
                    error_id=error_id,
                    project_id=project_id,
                    analysis_id=analysis_id,
                    rating=rating,
                    is_true_positive=is_true_positive
                )
    
    @given(
        error_id=error_ids,
        project_id=project_ids,
        analysis_id=analysis_ids,
        feedback_list=st.lists(
            st.tuples(ratings, st.booleans()),
            min_size=1,
            max_size=50
        )
    )
    def test_multiple_feedback_consistency(
        self,
        error_id: str,
        project_id: str,
        analysis_id: str,
        feedback_list: list
    ):
        """
        Feature: ai-code-analyzer, Property 12: Feedback Collection Consistency
        
        Property: When multiple feedback entries are recorded for the same error,
        all entries should be retrievable and maintain their individual properties.
        
        Validates: Requirements 6.2
        """
        # Arrange
        collector = FeedbackCollector()
        recorded_feedback = []
        
        # Act - Record multiple feedback entries
        for rating, is_true_positive in feedback_list:
            feedback = collector.record_feedback(
                error_id=error_id,
                project_id=project_id,
                analysis_id=analysis_id,
                rating=rating,
                is_true_positive=is_true_positive
            )
            recorded_feedback.append(feedback)
        
        # Assert - All feedback should be retrievable
        retrieved_feedback = collector.get_feedback_for_error(error_id)
        
        assert len(retrieved_feedback) == len(feedback_list), \
            f"Expected {len(feedback_list)} feedback entries, got {len(retrieved_feedback)}"
        
        # Assert - Each feedback entry maintains its properties
        for original, retrieved in zip(recorded_feedback, retrieved_feedback):
            assert original.id == retrieved.id
            assert original.rating == retrieved.rating
            assert original.is_true_positive == retrieved.is_true_positive
            assert original.is_false_positive == retrieved.is_false_positive
    
    @given(
        feedback_data=st.lists(
            st.tuples(
                error_ids,
                project_ids,
                analysis_ids,
                ratings,
                st.booleans()
            ),
            min_size=10,
            max_size=100
        )
    )
    def test_feedback_statistics_consistency(self, feedback_data: list):
        """
        Feature: ai-code-analyzer, Property 12: Feedback Collection Consistency
        
        Property: Feedback statistics should be consistent with recorded feedback:
        1. Total count matches number of feedback entries
        2. Average rating is within valid range
        3. True positive rate + false positive rate = 1.0
        4. Rating distribution sums to total count
        
        Validates: Requirements 6.2
        """
        # Arrange
        collector = FeedbackCollector()
        
        # Act - Record all feedback
        for error_id, project_id, analysis_id, rating, is_true_positive in feedback_data:
            collector.record_feedback(
                error_id=error_id,
                project_id=project_id,
                analysis_id=analysis_id,
                rating=rating,
                is_true_positive=is_true_positive
            )
        
        # Get statistics
        stats = collector.get_feedback_statistics()
        
        # Assert - Property 1: Total count matches
        assert stats.total_feedback_count == len(feedback_data), \
            f"Expected {len(feedback_data)} feedback entries, got {stats.total_feedback_count}"
        
        # Assert - Property 2: Average rating is in valid range
        assert 1.0 <= stats.average_rating <= 5.0, \
            f"Average rating {stats.average_rating} not in 1-5 range"
        
        # Assert - Property 3: Rates sum to 1.0 (with floating point tolerance)
        rate_sum = stats.true_positive_rate + stats.false_positive_rate
        assert abs(rate_sum - 1.0) < 0.01, \
            f"True positive rate + false positive rate = {rate_sum}, expected 1.0"
        
        # Assert - Property 4: Rating distribution sums to total count
        distribution_sum = sum(stats.rating_distribution.values())
        assert distribution_sum == stats.total_feedback_count, \
            f"Rating distribution sum {distribution_sum} != total count {stats.total_feedback_count}"
        
        # Assert - Property 5: Each rating count is non-negative
        for rating, count in stats.rating_distribution.items():
            assert count >= 0, f"Rating {rating} has negative count {count}"
            assert 1 <= rating <= 5, f"Invalid rating {rating} in distribution"
    
    @given(
        project_id=project_ids,
        feedback_data=st.lists(
            st.tuples(
                error_ids,
                analysis_ids,
                ratings,
                st.booleans()
            ),
            min_size=1,
            max_size=50
        )
    )
    def test_project_feedback_retrieval(
        self,
        project_id: str,
        feedback_data: list
    ):
        """
        Feature: ai-code-analyzer, Property 12: Feedback Collection Consistency
        
        Property: All feedback for a specific project should be retrievable
        and match the recorded feedback.
        
        Validates: Requirements 6.2
        """
        # Arrange
        collector = FeedbackCollector()
        
        # Act - Record all feedback for the same project
        for error_id, analysis_id, rating, is_true_positive in feedback_data:
            collector.record_feedback(
                error_id=error_id,
                project_id=project_id,
                analysis_id=analysis_id,
                rating=rating,
                is_true_positive=is_true_positive
            )
        
        # Retrieve feedback for project
        project_feedback = collector.get_feedback_for_project(project_id)
        
        # Assert - All feedback is retrieved
        assert len(project_feedback) == len(feedback_data), \
            f"Expected {len(feedback_data)} feedback entries, got {len(project_feedback)}"
        
        # Assert - All feedback belongs to the correct project
        for feedback in project_feedback:
            assert feedback.project_id == project_id, \
                f"Feedback {feedback.id} has wrong project_id {feedback.project_id}"
    
    @given(
        error_id=error_ids,
        project_id=project_ids,
        analysis_id=analysis_ids,
        rating=ratings,
        is_true_positive=st.booleans()
    )
    def test_feedback_immutability(
        self,
        error_id: str,
        project_id: str,
        analysis_id: str,
        rating: int,
        is_true_positive: bool
    ):
        """
        Feature: ai-code-analyzer, Property 12: Feedback Collection Consistency
        
        Property: Once recorded, feedback data should remain immutable.
        The timestamp should be set at creation and not change.
        
        Validates: Requirements 6.2
        """
        # Arrange
        collector = FeedbackCollector()
        
        # Act - Record feedback
        feedback = collector.record_feedback(
            error_id=error_id,
            project_id=project_id,
            analysis_id=analysis_id,
            rating=rating,
            is_true_positive=is_true_positive
        )
        
        # Store original values
        original_id = feedback.id
        original_timestamp = feedback.timestamp
        original_rating = feedback.rating
        
        # Retrieve feedback
        retrieved = collector.get_feedback_for_error(error_id)
        
        # Assert - Feedback data is immutable
        assert len(retrieved) > 0
        retrieved_feedback = retrieved[0]
        
        assert retrieved_feedback.id == original_id
        assert retrieved_feedback.timestamp == original_timestamp
        assert retrieved_feedback.rating == original_rating
        assert retrieved_feedback.error_id == error_id
        assert retrieved_feedback.project_id == project_id
        assert retrieved_feedback.is_true_positive == is_true_positive
