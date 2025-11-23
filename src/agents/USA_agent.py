
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, END
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from dotenv import load_dotenv
import os
import time
import anthropic
from datetime import datetime
import pandas as pd
import operator
from pathlib import Path
from datetime import datetime
from bs4 import BeautifulSoup
from src.utils.paths import ROOT, CONFIG_DIR, DATA_DIR, BIN_DIR, ENV_FILE, DOWNLOAD_DIR
import shutil
from pathlib import Path



# ==========================================
# CONFIGURATION
# ==========================================

BASEPATH = ROOT
excel_path = DATA_DIR / "USA_agent_output.xlsx"


# Load environment
dotenv_path = ENV_FILE
load_dotenv(dotenv_path=dotenv_path)
api_key = os.environ.get("ANTHROPIC_API_KEY")

if not api_key:
    raise ValueError("ANTHROPIC_API_KEY not found!")

print(f"✓ API Key loaded: {api_key[:20]}...")
print("Starts Switerland_ai agent")
# State Definition
class ScraperState(TypedDict):
    url: str
    driver: webdriver.Chrome
    html_content: str
    tariff_link: str
    tariff_html: str
    tables: list
    subset_tables: list
    detail_pages : list
    error: str


# Node 1: Scrape Initial Website
def scrape_website_node(state: ScraperState) -> ScraperState:
    """Launches browser and scrapes the main customs website"""
    print("Node 1: Launching chrome browser...")
    
    options = webdriver.ChromeOptions()
    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()), 
        options=options
    )
    
    try:
        driver.get(state["url"])
        print("Page loaded...")
        html = driver.page_source
        time.sleep(10)
        
        return {
            **state,
            "driver": driver,
            "html_content": html
        }
    

    except Exception as e:
        print(f"Error in scrape_website_node: {e}")
        driver.quit()
        return {**state, "error": str(e)}