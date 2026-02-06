"""Property-based tests for privacy and network isolation.

**Property 25: Privacy and Network Isolation**
*For any* analysis operation, the system should not transmit code to external services
without explicit user consent and should support fully offline operation
**Validates: Requirements 11.3, 11.4**
"""

import pytest
import os
import sys
from pathlib import Path

# Add src to path
backend_path = Path(__file__).parent.parent.parent
sys.path.insert(0, str(backend_path / "src"))

from hypothesis import given, strategies as st, assume, HealthCheck
from hypothesis import settings as hypothesis_settings

# Import the module file directly without going through __init__
import importlib.util
spec = importlib.util.spec_from_file_location(
    "offline_mode",
    backend_path / "src" / "core" / "offline_mode.py"
)
offline_mode = importlib.util.module_from_spec(spec)
spec.loader.exec_module(offline_mode)

OfflineModeService = offline_mode.OfflineModeService
OfflineModeConfig = offline_mode.OfflineModeConfig
NetworkIsolationValidator = offline_mode.NetworkIsolationValidator


# Strategy for hostnames
hostname_strategy = st.text(
    alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"), whitelist_characters="-"),
    min_size=3,
    max_size=20,
).map(lambda x: f"{x}.com" if "." not in x else x)

# Strategy for ports
port_strategy = st.integers(min_value=1, max_value=65535)


class TestOfflineModeProperties:
    """Property-based tests for offline mode."""

    @given(enabled=st.booleans())
    @hypothesis_settings(max_examples=50, deadline=None)
    def test_offline_mode_can_be_toggled(self, enabled: bool):
        """
        Property: Offline mode should be toggleable.
        
        For any boolean value, offline mode should be able to be
        enabled or disabled accordingly.
        """
        # Arrange
        config = OfflineModeConfig(enabled=enabled)
        service = OfflineModeService(config)
        
        # Assert
        assert service.is_enabled() == enabled

    @given(enabled=st.booleans())
    @hypothesis_settings(max_examples=50, deadline=None)
    def test_offline_mode_status_reflects_configuration(self, enabled: bool):
        """
        Property: Offline mode status should reflect configuration.
        
        For any configuration, the status should accurately report
        the current offline mode state.
        """
        # Arrange
        config = OfflineModeConfig(enabled=enabled)
        service = OfflineModeService(config)
        
        # Act
        status = service.get_status()
        
        # Assert
        assert status["enabled"] == enabled
        assert "block_external_connections" in status
        assert "allow_localhost" in status

    @given(
        host=hostname_strategy,
        allow_localhost=st.booleans(),
    )
    @hypothesis_settings(
        max_examples=50,
        deadline=None,
        suppress_health_check=[HealthCheck.filter_too_much],
    )
    def test_localhost_access_respects_configuration(
        self, host: str, allow_localhost: bool
    ):
        """
        Property: Localhost access should respect configuration.
        
        For any localhost configuration, the service should allow
        or block localhost connections accordingly.
        """
        # Arrange
        config = OfflineModeConfig(
            enabled=True,
            allow_localhost=allow_localhost,
        )
        service = OfflineModeService(config)
        
        # Act & Assert
        if host in ["localhost", "127.0.0.1", "::1"]:
            assert service.is_host_allowed(host) == allow_localhost
        # For non-localhost hosts, should be blocked
        elif host not in config.allowed_hosts:
            assert service.is_host_allowed(host) is False

    @given(
        hosts=st.lists(hostname_strategy, min_size=1, max_size=5, unique=True),
        test_host=hostname_strategy,
    )
    @hypothesis_settings(
        max_examples=30,
        deadline=None,
        suppress_health_check=[HealthCheck.filter_too_much],
    )
    def test_allowed_hosts_list_is_respected(
        self, hosts: list, test_host: str
    ):
        """
        Property: Allowed hosts list should be respected.
        
        For any list of allowed hosts, only those hosts should
        be permitted when offline mode is enabled.
        """
        # Arrange
        config = OfflineModeConfig(
            enabled=True,
            allowed_hosts=hosts,
            allow_localhost=False,
        )
        service = OfflineModeService(config)
        
        # Act & Assert
        if test_host in hosts:
            assert service.is_host_allowed(test_host) is True
        else:
            assert service.is_host_allowed(test_host) is False

    @given(
        host=hostname_strategy,
        port=port_strategy,
    )
    @hypothesis_settings(
        max_examples=50,
        deadline=None,
        suppress_health_check=[HealthCheck.filter_too_much],
    )
    def test_external_connections_blocked_when_enabled(
        self, host: str, port: int
    ):
        """
        Property: External connections should be blocked when offline mode is enabled.
        
        For any external host, connections should be blocked when
        offline mode is enabled with block_external_connections=True.
        """
        assume(host not in ["localhost", "127.0.0.1", "::1"])
        
        # Arrange
        config = OfflineModeConfig(
            enabled=True,
            block_external_connections=True,
            allow_localhost=True,
        )
        service = OfflineModeService(config)
        
        # Act & Assert
        with pytest.raises(ConnectionError):
            service.validate_connection(host, port)

    @given(
        host=hostname_strategy,
        port=port_strategy,
    )
    @hypothesis_settings(
        max_examples=50,
        deadline=None,
        suppress_health_check=[HealthCheck.filter_too_much],
    )
    def test_connections_allowed_when_offline_mode_disabled(
        self, host: str, port: int
    ):
        """
        Property: All connections should be allowed when offline mode is disabled.
        
        For any host and port, connections should be allowed when
        offline mode is disabled.
        """
        # Arrange
        config = OfflineModeConfig(enabled=False)
        service = OfflineModeService(config)
        
        # Act
        result = service.validate_connection(host, port)
        
        # Assert
        assert result is True

    @given(enabled=st.booleans())
    @hypothesis_settings(max_examples=50, deadline=None)
    def test_enable_disable_methods_work(self, enabled: bool):
        """
        Property: Enable and disable methods should work correctly.
        
        For any initial state, calling enable() or disable() should
        change the offline mode state accordingly.
        """
        # Arrange
        config = OfflineModeConfig(enabled=enabled)
        service = OfflineModeService(config)
        
        # Act - toggle state
        if enabled:
            service.disable()
            assert service.is_enabled() is False
            service.enable()
            assert service.is_enabled() is True
        else:
            service.enable()
            assert service.is_enabled() is True
            service.disable()
            assert service.is_enabled() is False


class TestNetworkIsolationProperties:
    """Property-based tests for network isolation."""

    @given(operation_name=st.text(min_size=1, max_size=100))
    @hypothesis_settings(max_examples=50, deadline=None)
    def test_validation_passes_when_offline_mode_disabled(
        self, operation_name: str
    ):
        """
        Property: Validation should pass when offline mode is disabled.
        
        For any operation, validation should pass when offline mode
        is not enabled.
        """
        # Arrange
        config = OfflineModeConfig(enabled=False)
        service = OfflineModeService(config)
        validator = NetworkIsolationValidator(service)
        
        # Act
        result = validator.validate_no_external_calls(operation_name)
        
        # Assert
        assert result is True

    @given(data_size=st.integers(min_value=0, max_value=1000000))
    @hypothesis_settings(max_examples=50, deadline=None)
    def test_data_transmission_blocked_in_offline_mode(self, data_size: int):
        """
        Property: Data transmission should be blocked in offline mode.
        
        For any data size, transmission should be blocked when
        offline mode is enabled with block_external_connections=True.
        """
        # Arrange
        config = OfflineModeConfig(
            enabled=True,
            block_external_connections=True,
        )
        service = OfflineModeService(config)
        validator = NetworkIsolationValidator(service)
        
        # Act & Assert
        with pytest.raises(ConnectionError):
            validator.check_data_transmission(data_size)

    @given(data_size=st.integers(min_value=0, max_value=1000000))
    @hypothesis_settings(max_examples=50, deadline=None)
    def test_data_transmission_allowed_when_offline_disabled(self, data_size: int):
        """
        Property: Data transmission should be allowed when offline mode is disabled.
        
        For any data size, transmission should be allowed when
        offline mode is not enabled.
        """
        # Arrange
        config = OfflineModeConfig(enabled=False)
        service = OfflineModeService(config)
        validator = NetworkIsolationValidator(service)
        
        # Act
        result = validator.check_data_transmission(data_size)
        
        # Assert
        assert result is True

    @given(
        url=st.text(
            alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd")),
            min_size=5,
            max_size=20,
        ).map(lambda x: f"https://{x}.com/api"),
    )
    @hypothesis_settings(max_examples=30, deadline=None)
    def test_api_calls_blocked_in_offline_mode(self, url: str):
        """
        Property: API calls should be blocked in offline mode.
        
        For any external API URL, calls should be blocked when
        offline mode is enabled.
        """
        # Arrange
        config = OfflineModeConfig(
            enabled=True,
            block_external_connections=True,
            allow_localhost=False,
        )
        service = OfflineModeService(config)
        validator = NetworkIsolationValidator(service)
        
        # Act & Assert
        with pytest.raises(ConnectionError):
            validator.validate_api_call(url)

    @given(
        url=st.text(
            alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd")),
            min_size=5,
            max_size=20,
        ).map(lambda x: f"https://{x}.com/api"),
    )
    @hypothesis_settings(max_examples=30, deadline=None)
    def test_api_calls_allowed_when_offline_disabled(self, url: str):
        """
        Property: API calls should be allowed when offline mode is disabled.
        
        For any API URL, calls should be allowed when offline mode
        is not enabled.
        """
        # Arrange
        config = OfflineModeConfig(enabled=False)
        service = OfflineModeService(config)
        validator = NetworkIsolationValidator(service)
        
        # Act
        result = validator.validate_api_call(url)
        
        # Assert
        assert result is True


class TestPrivacyConfigurationProperties:
    """Property-based tests for privacy configuration."""

    @given(
        enabled=st.booleans(),
        block_external=st.booleans(),
        allow_localhost=st.booleans(),
    )
    @hypothesis_settings(max_examples=50, deadline=None)
    def test_configuration_preserves_all_privacy_settings(
        self,
        enabled: bool,
        block_external: bool,
        allow_localhost: bool,
    ):
        """
        Property: Configuration should preserve all privacy settings.
        
        For any combination of privacy settings, all values should
        be stored and retrievable correctly.
        """
        # Arrange & Act
        config = OfflineModeConfig(
            enabled=enabled,
            block_external_connections=block_external,
            allow_localhost=allow_localhost,
        )
        
        # Assert
        assert config.enabled == enabled
        assert config.block_external_connections == block_external
        assert config.allow_localhost == allow_localhost

    @given(
        hosts=st.lists(hostname_strategy, min_size=0, max_size=10, unique=True),
    )
    @hypothesis_settings(max_examples=50, deadline=None)
    def test_allowed_hosts_list_preserved(self, hosts: list):
        """
        Property: Allowed hosts list should be preserved in configuration.
        
        For any list of allowed hosts, the configuration should
        store and return the exact same list.
        """
        # Arrange & Act
        config = OfflineModeConfig(
            enabled=True,
            allowed_hosts=hosts,
        )
        
        # Assert
        assert config.allowed_hosts == hosts
        assert len(config.allowed_hosts) == len(hosts)


# Run tests with pytest
if __name__ == "__main__":
    pytest.main([__file__, "-v"])
