from typing import TypedDict
from langgraph.graph import StateGraph, END
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from dotenv import load_dotenv
import os
import time
import pandas as pd
from pathlib import Path
from bs4 import BeautifulSoup
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage
import json

# ==========================================
# CONFIGURATION
# ==========================================

BASEPATH = Path(__file__).resolve().parent
DATA_DIR = BASEPATH / "data"
DATA_DIR.mkdir(exist_ok=True)

excel_path = DATA_DIR / "Canada_agent_output.xlsx"

dotenv_path = BASEPATH.parent / ".env"
load_dotenv(dotenv_path=dotenv_path)
api_key = os.environ.get("ANTHROPIC_API_KEY")

if not api_key:
    raise ValueError("ANTHROPIC_API_KEY not found!")

print(f"✓ API Key loaded")

# ==========================================
# STATE DEFINITION
# ==========================================

class ScraperState(TypedDict):
    url: str
    driver: webdriver.Chrome
    chapter_link: str
    chapter_links: list
    found_chapters: list
    extracted_data: pd.DataFrame
    error: str

# ==========================================
# NODE 1: Scrape Website
# ==========================================

def scrape_website_node(state: ScraperState) -> ScraperState:
    """Launches browser"""
    print("\n" + "="*60)
    print("Node 1: Launching Chrome browser...")
    print("="*60)
    
    options = webdriver.ChromeOptions()
    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()), 
        options=options
    )
    
    try:
        print(f"Loading URL: {state['url']}")
        driver.get(state["url"])
        time.sleep(5)
        print(f"✓ Page loaded")
        
        return {**state, "driver": driver}
    
    except Exception as e:
        print(f"✗ Error: {e}")
        driver.quit()
        return {**state, "error": str(e)}

# ==========================================
# NODE 2: Find Chapter Link
# ==========================================

def find_chapter_link_node(state: ScraperState) -> ScraperState:
    """Finds the 'Customs Tariff by chapter' link"""
    print("\n" + "="*60)
    print("Node 2: Finding chapter link...")
    print("="*60)
    
    driver = state["driver"]
    
    try:
        html = driver.page_source
        base_url = "https://www.cbsa-asfc.gc.ca"
        
        soup = BeautifulSoup(html, "html.parser")
        
        # Finde "Customs Tariff by chapter" Link
        chapter_link = None
        for link in soup.find_all("a", href=True):
            text = link.get_text(strip=True).lower()
            if "customs tariff by chapter" in text:
                href = link["href"]
                if href.startswith("/"):
                    chapter_link = base_url + href
                else:
                    chapter_link = href
                print(f"✓ Found: {link.get_text(strip=True)}")
                print(f"  URL: {chapter_link}")
                break
        
        if chapter_link:
            return {**state, "chapter_link": chapter_link}
        else:
            return {**state, "error": "Chapter link not found"}
        
    except Exception as e:
        print(f"✗ Error: {e}")
        return {**state, "error": str(e)}

# ==========================================
# NODE 3: Navigate to Chapters
# ==========================================

def navigate_to_chapters_node(state: ScraperState) -> ScraperState:
    """Navigate to chapters page"""
    print("\n" + "="*60)
    print("Node 3: Navigating to chapters page...")
    print("="*60)
    
    driver = state["driver"]
    chapter_link = state.get("chapter_link")
    
    try:
        print(f"Navigating to: {chapter_link}")
        driver.get(chapter_link)
        time.sleep(5)
        print(f"✓ Chapters page loaded")
        
        return state
        
    except Exception as e:
        print(f"✗ Error: {e}")
        return {**state, "error": str(e)}

# ==========================================
# NODE 4: Extract Chapter Links
# ==========================================

def extract_chapter_links_node(state: ScraperState) -> ScraperState:
    """Extract all chapter links"""
    print("\n" + "="*60)
    print("Node 4: Extracting chapter links...")
    print("="*60)
    
    driver = state["driver"]
    
    try:
        html = driver.page_source
        base_url = "https://www.cbsa-asfc.gc.ca"
        
        soup = BeautifulSoup(html, "html.parser")
        
        chapters = []
        for link in soup.find_all("a", href=True):
            text = link.get_text(strip=True)
            href = link["href"]
            
            if href.startswith("/"):
                full_url = base_url + href
            elif href.startswith("http"):
                full_url = href
            else:
                full_url = base_url + "/" + href
            
            chapters.append({
                "text": text,
                "url": full_url
            })
        
        print(f"Found {len(chapters)} links")
        
        # Debug: Zeige einige Links
        for ch in chapters[:15]:
            print(f"  - {ch['text'][:60]}")
        
        return {**state, "chapter_links": chapters}
        
    except Exception as e:
        print(f"✗ Error: {e}")
        return {**state, "error": str(e)}

# ==========================================
# NODE 5: Find Relevant Chapters with AI
# ==========================================

def find_relevant_chapters_node(state: ScraperState) -> ScraperState:
    """Use AI to find Footwear, Apparel, Accessories chapters"""
    print("\n" + "="*60)
    print("Node 5: Finding relevant chapters with AI...")
    print("="*60)
    
    chapter_links = state.get("chapter_links", [])
    
    llm = ChatAnthropic(
        model="claude-3-5-haiku-20241022",
        max_tokens=2000,
        anthropic_api_key=api_key
    )
    
    try:
        # Erstelle Liste der Kapitel für AI
        chapter_list = "\n".join([
            f"{i}: {ch['text']}" 
            for i, ch in enumerate(chapter_links)
        ])
        
        prompt = f"""Analyze these links and find ALL indices related to:

1. FOOTWEAR: Chapter 64 (shoes, boots, footwear)
2. APPAREL: Chapters 61, 62 (clothing, garments)
3. ACCESSORIES: Chapters 65, 42 (headgear, hats, bags, leather goods)

Links:
{chapter_list}

Return as JSON array:
[
    {{"index": INDEX_NUMBER, "category": "FOOTWEAR", "name": "Chapter description"}},
    {{"index": INDEX_NUMBER, "category": "APPAREL", "name": "Chapter description"}}
]

Return ONLY valid JSON array, nothing else.

JSON:"""
        
        response = llm.invoke([HumanMessage(content=prompt)])
        response_text = response.content.strip()
        response_text = response_text.replace("```json", "").replace("```", "").strip()
        
        matches = json.loads(response_text)
        print(f"AI found {len(matches)} relevant chapters")
        
        found_chapters = []
        for match in matches:
            idx = match.get("index")
            if idx is not None and idx < len(chapter_links):
                found_chapters.append({
                    "category": match.get("category"),
                    "name": match.get("name"),
                    "url": chapter_links[idx]["url"]
                })
                print(f"  ✓ {match.get('category')}: {match.get('name')}")
        
        return {**state, "found_chapters": found_chapters}
        
    except Exception as e:
        print(f"✗ Error: {e}")
        return {**state, "error": str(e)}

# ==========================================
# NODE 6: Extract Data from Chapters
# ==========================================

def extract_chapter_data_node(state: ScraperState) -> ScraperState:
    """Navigate to each chapter and extract data"""
    print("\n" + "="*60)
    print("Node 6: Extracting data from chapters...")
    print("="*60)
    
    driver = state["driver"]
    found_chapters = state.get("found_chapters", [])
    all_data = []
    
    for idx, chapter in enumerate(found_chapters):
        print(f"\n--- {idx+1}/{len(found_chapters)}: {chapter['name']} ---")
        print(f"URL: {chapter['url']}")
        
        try:
            driver.get(chapter["url"])
            time.sleep(3)
            
            html = driver.page_source
            
            # Versuche Tabellen zu extrahieren
            try:
                tables = pd.read_html(html, flavor='lxml')
                
                for table_idx, df in enumerate(tables):
                    df["category"] = chapter["category"]
                    df["chapter_name"] = chapter["name"]
                    all_data.append(df)
                
                print(f"  ✓ Extracted {len(tables)} tables")
                
            except ValueError:
                print(f"  ✗ No tables found - extracting links instead")
                
                # Falls keine Tabellen, extrahiere Links
                soup = BeautifulSoup(html, "html.parser")
                links = []
                for link in soup.find_all("a", href=True):
                    links.append({
                        "text": link.get_text(strip=True),
                        "url": link["href"],
                        "category": chapter["category"],
                        "chapter_name": chapter["name"]
                    })
                
                if links:
                    df = pd.DataFrame(links)
                    all_data.append(df)
                    print(f"  ✓ Extracted {len(links)} links")
                
        except Exception as e:
            print(f"  ✗ Error: {e}")
    
    # Kombiniere alles
    if all_data:
        combined = pd.concat(all_data, ignore_index=True)
        combined.to_excel(excel_path, index=False)
        print(f"\n✓ Saved {len(combined)} rows to {excel_path}")
        return {**state, "extracted_data": combined}
    else:
        return {**state, "error": "No data extracted"}

# ==========================================
# NODE 7: Cleanup
# ==========================================

def cleanup_node(state: ScraperState) -> ScraperState:
    """Close browser"""
    print("\n" + "="*60)
    print("Node 7: Cleanup...")
    print("="*60)
    
    driver = state.get("driver")
    if driver:
        driver.quit()
        print("✓ Browser closed")
    
    return state

# ==========================================
# BUILD GRAPH
# ==========================================

def create_scraper_graph():
    workflow = StateGraph(ScraperState)
    
    workflow.add_node("scrape", scrape_website_node)
    workflow.add_node("find_link", find_chapter_link_node)
    workflow.add_node("navigate", navigate_to_chapters_node)
    workflow.add_node("extract_links", extract_chapter_links_node)
    workflow.add_node("find_chapters", find_relevant_chapters_node)
    workflow.add_node("extract_data", extract_chapter_data_node)
    workflow.add_node("cleanup", cleanup_node)
    
    workflow.set_entry_point("scrape")
    workflow.add_edge("scrape", "find_link")
    workflow.add_edge("find_link", "navigate")
    workflow.add_edge("navigate", "extract_links")
    workflow.add_edge("extract_links", "find_chapters")
    workflow.add_edge("find_chapters", "extract_data")
    workflow.add_edge("extract_data", "cleanup")
    workflow.add_edge("cleanup", END)
    
    return workflow.compile()

# ==========================================
# MAIN
# ==========================================

if __name__ == "__main__":
    print("\n" + "="*60)
    print("CANADA TARIFF AI AGENT")
    print("="*60)
    
    initial_state = {
        "url": "https://www.cbsa-asfc.gc.ca/trade-commerce/tariff-tarif/2024/menu-eng.html",
        "driver": None,
        "chapter_link": "",
        "chapter_links": [],
        "found_chapters": [],
        "extracted_data": pd.DataFrame(),
        "error": ""
    }
    
    app = create_scraper_graph()
    
    # Save diagram
    try:
        app.get_graph().draw_mermaid_png(
            output_file_path=BASEPATH / "canada_workflow.png"
        )
        print("✓ Workflow diagram saved")
    except:
        pass
    
    # Execute
    try:
        final_state = app.invoke(initial_state, config={"recursion_limit": 50})
        
        print("\n" + "="*60)
        print("WORKFLOW COMPLETED!")
        print("="*60)
        
        if final_state.get("error"):
            print(f"⚠ Error: {final_state['error']}")
        
    except Exception as e:
        print(f"\n✗ Workflow failed: {e}")
        import traceback
        traceback.print_exc()
