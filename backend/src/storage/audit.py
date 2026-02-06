"""Audit logging service for tracking all data access operations."""

import uuid
import logging
from datetime import datetime
from typing import Optional, Dict, Any, List
from contextlib import asynccontextmanager

from sqlalchemy import select, and_, or_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from .database import AuditLog, db_manager

logger = logging.getLogger(__name__)


class AuditLogService:
    """Service for managing audit logs."""

    async def log_operation(
        self,
        session: AsyncSession,
        operation: str,
        resource_type: str,
        resource_id: Optional[str] = None,
        user_id: Optional[str] = None,
        user_email: Optional[str] = None,
        ip_address: Optional[str] = None,
        method: Optional[str] = None,
        endpoint: Optional[str] = None,
        request_data: Optional[Dict[str, Any]] = None,
        response_data: Optional[Dict[str, Any]] = None,
        status_code: Optional[int] = None,
        duration_ms: Optional[int] = None,
        extra_metadata: Optional[Dict[str, Any]] = None,
    ) -> AuditLog:
        """Log an operation to the audit log.
        
        Args:
            session: Database session.
            operation: Operation name (e.g., "project_upload", "analysis_start").
            resource_type: Type of resource (e.g., "project", "analysis").
            resource_id: ID of the resource being accessed.
            user_id: User identifier.
            user_email: User email address.
            ip_address: IP address of the request.
            method: HTTP method.
            endpoint: API endpoint.
            request_data: Request data (will be sanitized).
            response_data: Response data (will be sanitized).
            status_code: HTTP status code.
            duration_ms: Operation duration in milliseconds.
            extra_metadata: Additional metadata.
            
        Returns:
            Created audit log entry.
        """
        # Sanitize sensitive data
        sanitized_request = self._sanitize_data(request_data) if request_data else None
        sanitized_response = self._sanitize_data(response_data) if response_data else None
        
        # Create audit log entry
        audit_log = AuditLog(
            id=str(uuid.uuid4()),
            operation=operation,
            resource_type=resource_type,
            resource_id=resource_id,
            user_id=user_id,
            user_email=user_email,
            ip_address=ip_address,
            method=method,
            endpoint=endpoint,
            request_data=sanitized_request,
            response_data=sanitized_response,
            status_code=status_code,
            duration_ms=duration_ms,
            timestamp=datetime.utcnow(),
            extra_metadata=extra_metadata,
        )
        
        session.add(audit_log)
        await session.commit()
        
        logger.info(
            f"Audit log created: {operation} on {resource_type} "
            f"(resource_id={resource_id}, user_id={user_id})"
        )
        
        return audit_log

    def _sanitize_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize sensitive data from logs.
        
        Args:
            data: Data to sanitize.
            
        Returns:
            Sanitized data with sensitive fields masked.
        """
        if not isinstance(data, dict):
            return data
        
        sensitive_keys = {
            "password",
            "token",
            "secret",
            "api_key",
            "private_key",
            "access_token",
            "refresh_token",
            "authorization",
        }
        
        sanitized = {}
        for key, value in data.items():
            key_lower = key.lower()
            
            # Check if key contains sensitive information
            if any(sensitive in key_lower for sensitive in sensitive_keys):
                sanitized[key] = "***REDACTED***"
            elif isinstance(value, dict):
                sanitized[key] = self._sanitize_data(value)
            elif isinstance(value, list):
                sanitized[key] = [
                    self._sanitize_data(item) if isinstance(item, dict) else item
                    for item in value
                ]
            else:
                sanitized[key] = value
        
        return sanitized

    async def get_logs(
        self,
        session: AsyncSession,
        operation: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        user_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[AuditLog]:
        """Get audit logs with optional filtering.
        
        Args:
            session: Database session.
            operation: Filter by operation name.
            resource_type: Filter by resource type.
            resource_id: Filter by resource ID.
            user_id: Filter by user ID.
            start_time: Filter by start time.
            end_time: Filter by end time.
            limit: Maximum number of logs to return.
            offset: Number of logs to skip.
            
        Returns:
            List of audit log entries.
        """
        # Build query
        stmt = select(AuditLog)
        
        # Apply filters
        conditions = []
        if operation:
            conditions.append(AuditLog.operation == operation)
        if resource_type:
            conditions.append(AuditLog.resource_type == resource_type)
        if resource_id:
            conditions.append(AuditLog.resource_id == resource_id)
        if user_id:
            conditions.append(AuditLog.user_id == user_id)
        if start_time:
            conditions.append(AuditLog.timestamp >= start_time)
        if end_time:
            conditions.append(AuditLog.timestamp <= end_time)
        
        if conditions:
            stmt = stmt.where(and_(*conditions))
        
        # Order by timestamp descending
        stmt = stmt.order_by(desc(AuditLog.timestamp))
        
        # Apply pagination
        stmt = stmt.limit(limit).offset(offset)
        
        # Execute query
        result = await session.execute(stmt)
        logs = result.scalars().all()
        
        return list(logs)

    async def get_log_by_id(
        self,
        session: AsyncSession,
        log_id: str,
    ) -> Optional[AuditLog]:
        """Get a specific audit log by ID.
        
        Args:
            session: Database session.
            log_id: Audit log ID.
            
        Returns:
            Audit log entry or None if not found.
        """
        stmt = select(AuditLog).where(AuditLog.id == log_id)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_logs_for_resource(
        self,
        session: AsyncSession,
        resource_type: str,
        resource_id: str,
        limit: int = 100,
    ) -> List[AuditLog]:
        """Get all audit logs for a specific resource.
        
        Args:
            session: Database session.
            resource_type: Type of resource.
            resource_id: ID of the resource.
            limit: Maximum number of logs to return.
            
        Returns:
            List of audit log entries for the resource.
        """
        return await self.get_logs(
            session=session,
            resource_type=resource_type,
            resource_id=resource_id,
            limit=limit,
        )

    async def get_logs_for_user(
        self,
        session: AsyncSession,
        user_id: str,
        limit: int = 100,
    ) -> List[AuditLog]:
        """Get all audit logs for a specific user.
        
        Args:
            session: Database session.
            user_id: User identifier.
            limit: Maximum number of logs to return.
            
        Returns:
            List of audit log entries for the user.
        """
        return await self.get_logs(
            session=session,
            user_id=user_id,
            limit=limit,
        )

    async def get_audit_statistics(
        self,
        session: AsyncSession,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """Get audit log statistics.
        
        Args:
            session: Database session.
            start_time: Start time for statistics.
            end_time: End time for statistics.
            
        Returns:
            Dictionary with audit statistics.
        """
        # Build base query
        stmt = select(AuditLog)
        
        # Apply time filters
        conditions = []
        if start_time:
            conditions.append(AuditLog.timestamp >= start_time)
        if end_time:
            conditions.append(AuditLog.timestamp <= end_time)
        
        if conditions:
            stmt = stmt.where(and_(*conditions))
        
        # Get all logs
        result = await session.execute(stmt)
        logs = result.scalars().all()
        
        # Calculate statistics
        total_logs = len(logs)
        operations_count = {}
        resource_types_count = {}
        users_count = {}
        
        for log in logs:
            # Count operations
            operations_count[log.operation] = operations_count.get(log.operation, 0) + 1
            
            # Count resource types
            resource_types_count[log.resource_type] = (
                resource_types_count.get(log.resource_type, 0) + 1
            )
            
            # Count users
            if log.user_id:
                users_count[log.user_id] = users_count.get(log.user_id, 0) + 1
        
        return {
            "total_logs": total_logs,
            "operations": operations_count,
            "resource_types": resource_types_count,
            "unique_users": len(users_count),
            "users": users_count,
            "start_time": start_time.isoformat() if start_time else None,
            "end_time": end_time.isoformat() if end_time else None,
        }


# Context manager for automatic audit logging
@asynccontextmanager
async def audit_context(
    operation: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    user_id: Optional[str] = None,
    user_email: Optional[str] = None,
    ip_address: Optional[str] = None,
    method: Optional[str] = None,
    endpoint: Optional[str] = None,
    request_data: Optional[Dict[str, Any]] = None,
):
    """Context manager for automatic audit logging.
    
    Usage:
        async with audit_context(
            operation="project_upload",
            resource_type="project",
            resource_id=project_id,
            user_id=user_id,
        ):
            # Perform operation
            result = await upload_project()
    """
    audit_service = AuditLogService()
    start_time = datetime.utcnow()
    error = None
    status_code = 200
    response_data = None
    
    try:
        yield
    except Exception as e:
        error = e
        status_code = 500
        response_data = {"error": str(e)}
        raise
    finally:
        # Calculate duration
        end_time = datetime.utcnow()
        duration_ms = int((end_time - start_time).total_seconds() * 1000)
        
        # Log operation
        async with db_manager.get_session() as session:
            await audit_service.log_operation(
                session=session,
                operation=operation,
                resource_type=resource_type,
                resource_id=resource_id,
                user_id=user_id,
                user_email=user_email,
                ip_address=ip_address,
                method=method,
                endpoint=endpoint,
                request_data=request_data,
                response_data=response_data,
                status_code=status_code,
                duration_ms=duration_ms,
                extra_metadata={"error": str(error)} if error else None,
            )


# Global audit log service instance
audit_service = AuditLogService()


def get_audit_service() -> AuditLogService:
    """Get global audit log service instance."""
    return audit_service
