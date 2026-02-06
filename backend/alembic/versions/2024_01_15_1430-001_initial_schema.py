"""Initial database schema

Revision ID: 001
Revises: 
Create Date: 2024-01-15 14:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create initial database schema."""
    
    # Create projects table
    op.create_table(
        'projects',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('size_mb', sa.Float(), nullable=False),
        sa.Column('files_count', sa.Integer(), nullable=False),
        sa.Column('languages', postgresql.JSON(astext_type=sa.Text()), nullable=False),
        sa.Column('status', sa.String(50), nullable=False, server_default='uploaded'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),
        sa.Column('auto_delete', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('extra_metadata', postgresql.JSON(astext_type=sa.Text()), nullable=True),
    )
    
    # Create indexes for projects
    op.create_index('idx_project_status', 'projects', ['status'])
    op.create_index('idx_project_created_at', 'projects', ['created_at'])
    op.create_index('idx_project_deleted_at', 'projects', ['deleted_at'])
    
    # Create model_versions table
    op.create_table(
        'model_versions',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('version', sa.String(50), nullable=False, unique=True),
        sa.Column('name', sa.String(255), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('architecture', sa.String(100), nullable=True),
        sa.Column('parameters_count', sa.Integer(), nullable=True),
        sa.Column('model_size_mb', sa.Float(), nullable=True),
        sa.Column('training_dataset_size', sa.Integer(), nullable=True),
        sa.Column('training_duration_hours', sa.Float(), nullable=True),
        sa.Column('training_config', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('accuracy', sa.Float(), nullable=True),
        sa.Column('precision', sa.Float(), nullable=True),
        sa.Column('recall', sa.Float(), nullable=True),
        sa.Column('f1_score', sa.Float(), nullable=True),
        sa.Column('false_positive_rate', sa.Float(), nullable=True),
        sa.Column('syntax_error_accuracy', sa.Float(), nullable=True),
        sa.Column('semantic_error_accuracy', sa.Float(), nullable=True),
        sa.Column('security_vulnerability_accuracy', sa.Float(), nullable=True),
        sa.Column('performance_issue_accuracy', sa.Float(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('is_production', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('model_path', sa.String(500), nullable=True),
        sa.Column('checkpoint_path', sa.String(500), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('created_by', sa.String(255), nullable=True),
    )
    
    # Create indexes for model_versions
    op.create_index('idx_model_version', 'model_versions', ['version'])
    op.create_index('idx_model_is_active', 'model_versions', ['is_active'])
    op.create_index('idx_model_is_production', 'model_versions', ['is_production'])
    op.create_index('idx_model_created_at', 'model_versions', ['created_at'])
    
    # Create analysis_results table
    op.create_table(
        'analysis_results',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('project_id', sa.String(36), sa.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False),
        sa.Column('model_version_id', sa.String(36), sa.ForeignKey('model_versions.id'), nullable=True),
        sa.Column('status', sa.String(50), nullable=False, server_default='queued'),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('duration_seconds', sa.Integer(), nullable=True),
        sa.Column('confidence_threshold', sa.Float(), nullable=False, server_default='0.5'),
        sa.Column('max_analysis_time', sa.Integer(), nullable=True),
        sa.Column('total_files_analyzed', sa.Integer(), nullable=True),
        sa.Column('total_lines_analyzed', sa.Integer(), nullable=True),
        sa.Column('total_errors_found', sa.Integer(), nullable=True),
        sa.Column('critical_count', sa.Integer(), nullable=True, server_default='0'),
        sa.Column('high_count', sa.Integer(), nullable=True, server_default='0'),
        sa.Column('medium_count', sa.Integer(), nullable=True, server_default='0'),
        sa.Column('low_count', sa.Integer(), nullable=True, server_default='0'),
        sa.Column('false_positive_estimate', sa.Float(), nullable=True),
        sa.Column('accuracy_estimate', sa.Float(), nullable=True),
        sa.Column('errors', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('quality_metrics', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('file_analysis', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('error_traceback', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
    )
    
    # Create indexes for analysis_results
    op.create_index('idx_analysis_project_id', 'analysis_results', ['project_id'])
    op.create_index('idx_analysis_status', 'analysis_results', ['status'])
    op.create_index('idx_analysis_created_at', 'analysis_results', ['created_at'])
    op.create_index('idx_analysis_model_version', 'analysis_results', ['model_version_id'])
    
    # Create feedback table
    op.create_table(
        'feedback',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('analysis_id', sa.String(36), sa.ForeignKey('analysis_results.id', ondelete='CASCADE'), nullable=False),
        sa.Column('error_id', sa.String(36), nullable=False),
        sa.Column('error_type', sa.String(100), nullable=False),
        sa.Column('rating', sa.Integer(), nullable=False),
        sa.Column('is_true_positive', sa.Boolean(), nullable=True),
        sa.Column('is_false_positive', sa.Boolean(), nullable=True),
        sa.Column('comment', sa.Text(), nullable=True),
        sa.Column('suggested_fix', sa.Text(), nullable=True),
        sa.Column('user_id', sa.String(255), nullable=True),
        sa.Column('user_email', sa.String(255), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
    )
    
    # Create indexes for feedback
    op.create_index('idx_feedback_analysis_id', 'feedback', ['analysis_id'])
    op.create_index('idx_feedback_error_type', 'feedback', ['error_type'])
    op.create_index('idx_feedback_rating', 'feedback', ['rating'])
    op.create_index('idx_feedback_created_at', 'feedback', ['created_at'])
    
    # Create audit_logs table
    op.create_table(
        'audit_logs',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('operation', sa.String(100), nullable=False),
        sa.Column('resource_type', sa.String(100), nullable=False),
        sa.Column('resource_id', sa.String(36), nullable=True),
        sa.Column('user_id', sa.String(255), nullable=True),
        sa.Column('user_email', sa.String(255), nullable=True),
        sa.Column('ip_address', sa.String(45), nullable=True),
        sa.Column('method', sa.String(10), nullable=True),
        sa.Column('endpoint', sa.String(500), nullable=True),
        sa.Column('request_data', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('status_code', sa.Integer(), nullable=True),
        sa.Column('response_data', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('duration_ms', sa.Integer(), nullable=True),
        sa.Column('timestamp', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('extra_metadata', postgresql.JSON(astext_type=sa.Text()), nullable=True),
    )
    
    # Create indexes for audit_logs
    op.create_index('idx_audit_operation', 'audit_logs', ['operation'])
    op.create_index('idx_audit_resource_type', 'audit_logs', ['resource_type'])
    op.create_index('idx_audit_resource_id', 'audit_logs', ['resource_id'])
    op.create_index('idx_audit_user_id', 'audit_logs', ['user_id'])
    op.create_index('idx_audit_timestamp', 'audit_logs', ['timestamp'])


def downgrade() -> None:
    """Drop all tables."""
    
    # Drop tables in reverse order (respecting foreign keys)
    op.drop_table('audit_logs')
    op.drop_table('feedback')
    op.drop_table('analysis_results')
    op.drop_table('model_versions')
    op.drop_table('projects')
