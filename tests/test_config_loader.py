"""
Unit tests for ConfigLoader
"""

import pytest
from pathlib import Path
from backend.config_loader import ConfigLoader


class TestConfigLoader:
    """Test suite for configuration loading."""

    def test_load_config_success(self):
        """Test successful configuration loading."""
        config = ConfigLoader('config.yaml')
        assert config is not None
        assert config.get('server.port') == 7474

    def test_get_server_port(self):
        """Test retrieving server port."""
        config = ConfigLoader('config.yaml')
        port = config.server_port
        assert port == 7474
        assert isinstance(port, int)

    def test_get_server_host(self):
        """Test retrieving server host."""
        config = ConfigLoader('config.yaml')
        host = config.server_host
        assert host == "127.0.0.1"
        assert isinstance(host, str)

    def test_get_with_default(self):
        """Test getting config value with default."""
        config = ConfigLoader('config.yaml')
        value = config.get('nonexistent.key', 'default_value')
        assert value == 'default_value'

    def test_get_nested_value(self):
        """Test getting nested configuration value."""
        config = ConfigLoader('config.yaml')
        k_factor = config.get('analytics.comparative_analysis.elo.k_factor')
        assert k_factor == 20

    def test_file_not_found(self):
        """Test error handling for missing config file."""
        with pytest.raises(FileNotFoundError):
            ConfigLoader('nonexistent.yaml')
