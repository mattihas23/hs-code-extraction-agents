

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
excel_path = DATA_DIR / "Switzerland_agent_output.xlsx"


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
    
# Node 2: Find Footwear Link
def extract_footwear_link_node(state: ScraperState) -> ScraperState:
    """Finds footwear-related link"""
    print("Node 2: Finding footwear link...")
    
    # 1. Filter Links
    soup = BeautifulSoup(state["html_content"], "html.parser")
    all_links = []
    
    for link in soup.find_all("a", href=True):
        text = link.get_text(strip=True)
        href = link["href"]
        all_links.append(f"{text} -> {href}")


    #Pre filter for footwear keywords
    footwear_keywords = ["schuh", "footwear", "64", "boot", "sandal"]
    filtered_links = [link for link in all_links
                      if any(keyword in link.lower() for keyword in footwear_keywords)
                      ]
    (DATA_DIR / "scraped_html_switzerland.txt").write_text(str(filtered_links), encoding="utf-8")
    print(f"Found {len(filtered_links)} links")

    # 4. If only 1 link, use it directly - NEU! (spart API call)
    if len(filtered_links) == 1:
        url = filtered_links[0].split(" -> ")[1]
        print(f"✓ Single match found: {url}")
        return {**state, "tariff_link": url}
    
    # 2. AI findet footwear link
    links_text = "\n".join(filtered_links)  # Erste 100 links
    
    client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
    
    message = client.messages.create(
        model="claude-3-5-haiku-20241022",
        max_tokens=300,
        messages=[{
            "role": "user",
            "content": f"""Find the link about FOOTWEAR (shoes, boots). Return ONLY the complete URL.

Links:
{links_text}

URL:"""
        }]
    )
    
    url = message.content[0].text.strip()
    print(f"✓ Footwear link: {url}")
    
    return {**state, "tariff_link": url}


# Node 3: Download File
def download_tariff_file_node(state: ScraperState) -> ScraperState:
    """Downloads the tariff file and moves it to DATA_DIR"""
    print("Node 3: Downloading tariff file...")
    
    driver = state["driver"]
    tariff_link = state["tariff_link"]
    
    try:
        # Merke aktuelle Dateien im Download-Ordner
        before_download = set(DOWNLOAD_DIR.glob("*"))
        
        # Öffne den Link (Download startet automatisch)
        print(f"Clicking link: {tariff_link}")
        driver.get(tariff_link)
        
        # Warte bis Download fertig ist (max 30 Sekunden)
        print("Waiting for download...")
        for i in range(30):
            time.sleep(1)
            print(f"Checking DOWNLOAD_DIR: {DOWNLOAD_DIR}")  # DEBUG
            current_files = set(DOWNLOAD_DIR.glob("*"))
            new_files = current_files - before_download
            
            # Prüfe ob neue Datei da ist und nicht mehr .crdownload oder .tmp
            complete_files = [f for f in new_files if not f.suffix in ['.crdownload', '.tmp', '.part']]
            
            if complete_files:
                latest_file = complete_files[0]
                break
        else:
            return {**state, "error": "Download timeout"}
        
        # Erstelle neuen Namen mit Timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_extension = latest_file.suffix
        new_path = DATA_DIR / f"Switzerland_{timestamp}{file_extension}"
        
        # Verschiebe von DOWNLOAD_DIR nach DATA_DIR
        shutil.move(str(latest_file), str(new_path))
        
        print(f"✓ File moved to: {new_path}")
        return {**state, "tariff_html": str(new_path)}
            
    except Exception as e:
        print(f"✗ Download error: {e}")
        return {**state, "error": str(e)}


# Build the Graph
def create_scraper_graph():
    """Creates and compiles the LangGraph workflow"""
    
    workflow = StateGraph(ScraperState)
    
    # Add nodes
    workflow.add_node("scrape_website", scrape_website_node)
    workflow.add_node("find_footwear", extract_footwear_link_node)
    workflow.add_node("download_file", download_tariff_file_node)
    
    # Add edges (flow)
    workflow.set_entry_point("scrape_website")
    workflow.add_edge("scrape_website", "find_footwear")
    workflow.add_edge("find_footwear", "download_file")
    workflow.add_edge("download_file", END)
    
    return workflow.compile()

