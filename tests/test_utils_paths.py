"""
Tests for the paths utility module.
"""
import pytest
from pathlib import Path
from src.utils.paths import (
    ROOT,
    CONFIG_DIR,
    DATA_DIR,
    BIN_DIR,
    ENV_FILE,
    SWISS_URL,
    CANADA_URL,
    USA_URL,
    JAPAN_URL,
    DOWNLOAD_DIR
)


class TestPaths:
    """Test cases for path utilities."""
    
    def test_root_is_path(self):
        """Test that ROOT is a Path object."""
        assert isinstance(ROOT, Path)
        assert ROOT.exists()
    
    def test_config_dir(self):
        """Test CONFIG_DIR path."""
        assert isinstance(CONFIG_DIR, Path)
        assert CONFIG_DIR == ROOT / "config"
    
    def test_data_dir(self):
        """Test DATA_DIR path."""
        assert isinstance(DATA_DIR, Path)
        assert DATA_DIR == ROOT / "data"
    
    def test_bin_dir(self):
        """Test BIN_DIR path."""
        assert isinstance(BIN_DIR, Path)
        assert BIN_DIR == ROOT / "bin"
    
    def test_env_file(self):
        """Test ENV_FILE path."""
        assert isinstance(ENV_FILE, Path)
        assert ENV_FILE == ROOT / ".env"
    
    def test_swiss_url(self):
        """Test SWISS_URL is a valid string."""
        assert isinstance(SWISS_URL, str)
        assert "bazg.admin.ch" in SWISS_URL
    
    def test_canada_url(self):
        """Test CANADA_URL is a valid string."""
        assert isinstance(CANADA_URL, str)
        assert "cbsa-asfc.gc.ca" in CANADA_URL
    
    def test_usa_url(self):
        """Test USA_URL is a valid string."""
        assert isinstance(USA_URL, str)
        assert "usitc.gov" in USA_URL
    
    def test_japan_url(self):
        """Test JAPAN_URL is a valid string."""
        assert isinstance(JAPAN_URL, str)
        assert "customs.go.jp" in JAPAN_URL
    
    def test_download_dir(self):
        """Test DOWNLOAD_DIR path."""
        assert isinstance(DOWNLOAD_DIR, Path)
        assert DOWNLOAD_DIR == Path.home() / "Downloads"



