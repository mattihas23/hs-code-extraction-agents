"""
Pytest configuration and fixtures.
"""
import pytest
import sys
from pathlib import Path

# Add project root to path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


@pytest.fixture
def sample_url():
    """Sample URL for testing."""
    return "https://example.com"


@pytest.fixture
def sample_state():
    """Sample scraper state for testing."""
    return {
        "url": "https://example.com",
        "driver": None,
        "chapter_link": "",
        "chapter_links": [],
        "found_chapters": [],
        "extracted_data": None,
        "error": ""
    }



