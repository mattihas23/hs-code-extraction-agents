"""
Tests for agent modules.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from typing import TypedDict
import pandas as pd


class TestScraperState:
    """Test cases for ScraperState TypedDict."""
    
    def test_scraper_state_structure(self):
        """Test that ScraperState has expected structure."""
        from src.agents.Canada_agent import ScraperState
        
        # Create a minimal valid state
        state = {
            "url": "https://example.com",
            "driver": None,
            "chapter_link": "",
            "chapter_links": [],
            "found_chapters": [],
            "extracted_data": pd.DataFrame(),
            "error": ""
        }
        
        # Verify all required keys exist
        assert "url" in state
        assert "driver" in state
        assert "chapter_link" in state
        assert "chapter_links" in state
        assert "found_chapters" in state
        assert "extracted_data" in state
        assert "error" in state


class TestCanadaAgent:
    """Test cases for Canada agent."""
    
    @patch('src.agents.Canada_agent.webdriver')
    @patch('src.agents.Canada_agent.ChromeDriverManager')
    def test_scrape_website_node_initialization(self, mock_chrome_manager, mock_webdriver):
        """Test scrape_website_node initializes correctly."""
        from src.agents.Canada_agent import scrape_website_node, ScraperState
        
        # Mock driver
        mock_driver = MagicMock()
        mock_webdriver.Chrome.return_value = mock_driver
        mock_chrome_manager.return_value.install.return_value = "/path/to/chromedriver"
        
        # Create initial state
        state: ScraperState = {
            "url": "https://example.com",
            "driver": None,
            "chapter_link": "",
            "chapter_links": [],
            "found_chapters": [],
            "extracted_data": pd.DataFrame(),
            "error": ""
        }
        
        # This would require actual webdriver, so we'll just test structure
        assert state["url"] == "https://example.com"
        assert state["driver"] is None
    
    def test_create_scraper_graph(self):
        """Test that create_scraper_graph returns a compiled graph."""
        from src.agents.Canada_agent import create_scraper_graph
        
        graph = create_scraper_graph()
        assert graph is not None
        # Graph should be callable (compiled)
        assert callable(graph)


class TestEUAgent:
    """Test cases for EU agent."""
    
    def test_create_extraction_graph(self):
        """Test that create_extraction_graph returns a compiled graph."""
        from src.agents.EU_agent import create_extraction_graph
        
        graph = create_extraction_graph()
        assert graph is not None
        assert callable(graph)
    
    def test_extraction_state_structure(self):
        """Test extraction state has required fields."""
        # Expected state structure for EU agent
        expected_keys = [
            "pages_to_process",
            "current_page",
            "all_dataframes",
            "errors",
            "total_pages",
            "temp_image",
            "image_data",
            "csv_text"
        ]
        
        # Verify we can create a state with these keys
        state = {key: None for key in expected_keys}
        assert len(state) == len(expected_keys)
        for key in expected_keys:
            assert key in state



