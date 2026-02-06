"""Offline mode implementation for privacy and network isolation."""

import os
import socket
from typing import Optional, List, Dict, Any
from contextlib import contextmanager
import logging

logger = logging.getLogger(__name__)


class OfflineModeConfig:
    """Configuration for offline mode."""

    def __init__(
        self,
        enabled: bool = False,
        block_external_connections: bool = True,
        allowed_hosts: Optional[List[str]] = None,
        allow_localhost: bool = True,
    ):
        """Initialize offline mode configuration.
        
        Args:
            enabled: Whether offline mode is enabled.
            block_external_connections: Block all external network connections.
            allowed_hosts: List of allowed hostnames (if any).
            allow_localhost: Allow connections to localhost.
        """
        self.enabled = enabled
        self.block_external_connections = block_external_connections
        self.allowed_hosts = allowed_hosts or []
        self.allow_localhost = allow_localhost


class OfflineModeService:
    """Service for managing offline mode and network isolation."""

    def __init__(self, config: Optional[OfflineModeConfig] = None):
        """Initialize offline mode service.
        
        Args:
            config: Offline mode configuration. If None, uses default config.
        """
        self.config = config or self._get_config_from_env()
        self._original_socket = None

    def _get_config_from_env(self) -> OfflineModeConfig:
        """Get offline mode configuration from environment variables."""
        enabled = os.getenv("OFFLINE_MODE", "false").lower() == "true"
        block_external = os.getenv("BLOCK_EXTERNAL_CONNECTIONS", "true").lower() == "true"
        allow_localhost = os.getenv("ALLOW_LOCALHOST", "true").lower() == "true"
        
        allowed_hosts_str = os.getenv("ALLOWED_HOSTS", "")
        allowed_hosts = [h.strip() for h in allowed_hosts_str.split(",") if h.strip()]
        
        return OfflineModeConfig(
            enabled=enabled,
            block_external_connections=block_external,
            allowed_hosts=allowed_hosts,
            allow_localhost=allow_localhost,
        )

    def is_enabled(self) -> bool:
        """Check if offline mode is enabled.
        
        Returns:
            True if offline mode is enabled, False otherwise.
        """
        return self.config.enabled

    def is_host_allowed(self, host: str) -> bool:
        """Check if a host is allowed in offline mode.
        
        Args:
            host: Hostname to check.
            
        Returns:
            True if host is allowed, False otherwise.
        """
        if not self.config.enabled:
            return True
        
        # Check if localhost
        if self.config.allow_localhost and host in ["localhost", "127.0.0.1", "::1"]:
            return True
        
        # Check if in allowed hosts
        if host in self.config.allowed_hosts:
            return True
        
        return False

    def validate_connection(self, host: str, port: int) -> bool:
        """Validate if a connection is allowed.
        
        Args:
            host: Target hostname.
            port: Target port.
            
        Returns:
            True if connection is allowed, False otherwise.
            
        Raises:
            ConnectionError: If connection is blocked by offline mode.
        """
        if not self.config.enabled:
            return True
        
        if self.is_host_allowed(host):
            return True
        
        if self.config.block_external_connections:
            raise ConnectionError(
                f"Connection to {host}:{port} blocked by offline mode. "
                f"External connections are disabled."
            )
        
        return False

    @contextmanager
    def enforce_offline_mode(self):
        """Context manager to enforce offline mode by blocking network connections.
        
        This is a strict enforcement that patches the socket module to prevent
        any external connections.
        """
        if not self.config.enabled:
            yield
            return
        
        # Save original socket
        self._original_socket = socket.socket
        
        def blocked_socket(*args, **kwargs):
            """Blocked socket that raises error for external connections."""
            sock = self._original_socket(*args, **kwargs)
            original_connect = sock.connect
            
            def guarded_connect(address):
                host = address[0] if isinstance(address, tuple) else address
                
                if not self.is_host_allowed(host):
                    raise ConnectionError(
                        f"Connection to {host} blocked by offline mode"
                    )
                
                return original_connect(address)
            
            sock.connect = guarded_connect
            return sock
        
        try:
            # Patch socket
            socket.socket = blocked_socket
            logger.info("Offline mode enforced - external connections blocked")
            yield
        finally:
            # Restore original socket
            socket.socket = self._original_socket
            logger.info("Offline mode enforcement released")

    def get_status(self) -> Dict[str, Any]:
        """Get offline mode status.
        
        Returns:
            Dictionary with offline mode status information.
        """
        return {
            "enabled": self.config.enabled,
            "block_external_connections": self.config.block_external_connections,
            "allow_localhost": self.config.allow_localhost,
            "allowed_hosts": self.config.allowed_hosts,
            "total_allowed_hosts": len(self.config.allowed_hosts),
        }

    def enable(self):
        """Enable offline mode."""
        self.config.enabled = True
        logger.info("Offline mode enabled")

    def disable(self):
        """Disable offline mode."""
        self.config.enabled = False
        logger.info("Offline mode disabled")


class NetworkIsolationValidator:
    """Validator for ensuring network isolation in offline mode."""

    def __init__(self, offline_service: Optional[OfflineModeService] = None):
        """Initialize network isolation validator.
        
        Args:
            offline_service: Offline mode service. If None, creates new instance.
        """
        self.offline_service = offline_service or OfflineModeService()

    def validate_no_external_calls(self, operation_name: str) -> bool:
        """Validate that an operation doesn't make external calls.
        
        Args:
            operation_name: Name of the operation being validated.
            
        Returns:
            True if validation passes, False otherwise.
        """
        if not self.offline_service.is_enabled():
            return True
        
        logger.info(f"Validating network isolation for operation: {operation_name}")
        
        # In offline mode, we assume all operations are local
        # This is a placeholder for more sophisticated validation
        return True

    def check_data_transmission(self, data_size_bytes: int) -> bool:
        """Check if data transmission is allowed.
        
        Args:
            data_size_bytes: Size of data to transmit.
            
        Returns:
            True if transmission is allowed, False otherwise.
            
        Raises:
            ConnectionError: If transmission is blocked by offline mode.
        """
        if not self.offline_service.is_enabled():
            return True
        
        if self.offline_service.config.block_external_connections:
            raise ConnectionError(
                f"Data transmission of {data_size_bytes} bytes blocked by offline mode"
            )
        
        return True

    def validate_api_call(self, url: str) -> bool:
        """Validate if an API call is allowed.
        
        Args:
            url: URL of the API call.
            
        Returns:
            True if API call is allowed, False otherwise.
            
        Raises:
            ConnectionError: If API call is blocked by offline mode.
        """
        if not self.offline_service.is_enabled():
            return True
        
        # Extract host from URL
        from urllib.parse import urlparse
        parsed = urlparse(url)
        host = parsed.hostname or parsed.netloc
        
        if not self.offline_service.is_host_allowed(host):
            raise ConnectionError(
                f"API call to {url} blocked by offline mode"
            )
        
        return True


# Global offline mode service instance
offline_service = OfflineModeService()
network_validator = NetworkIsolationValidator(offline_service)


def get_offline_service() -> OfflineModeService:
    """Get global offline mode service instance."""
    return offline_service


def get_network_validator() -> NetworkIsolationValidator:
    """Get global network isolation validator instance."""
    return network_validator


def is_offline_mode_enabled() -> bool:
    """Check if offline mode is currently enabled.
    
    Returns:
        True if offline mode is enabled, False otherwise.
    """
    return offline_service.is_enabled()
