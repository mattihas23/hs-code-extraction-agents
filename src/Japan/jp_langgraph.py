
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
from bs4 import BeautifulSoup



# Define the paths for outputs

BASEPATH = Path(__file__).resolve().parent
Mermaid_path = BASEPATH / "customs_mermaid.png"
jp_excel = BASEPATH / "tariff_codes" / "jp_excel.xlsx"


# Load environment variables
load_dotenv(dotenv_path="../../.env")

# State Definition
class ScraperState(TypedDict):
    url: str
    driver: webdriver.Chrome
    html_content: str
    links : str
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


# Node 2: Extract Tariff Link with AI
def extract_tariff_link_node(state: ScraperState) -> ScraperState:
    """Uses Claude AI to find the most recent tariff link"""
    print("Node 2: Extracting tariff link with AI...")
    
    current_year = datetime.now().year
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    
    if not api_key:
        return {**state, "error": "Anthropic API key not found"}
    
    client = anthropic.Anthropic(api_key=api_key)
    
    message = client.messages.create(
        model="claude-3-5-haiku-20241022",
        max_tokens=500,
        messages=[{
            "role": "user",
            "content": f"""You are analyzing HTML from the Japan Customs Tariff website.

Current date: Year {current_year}

TASK:
1. Look for all <a> tags with href attributes containing dates (years and months)
2. Find the MOST RECENT link - the one with the latest year AND month
3. Links follow patterns like: /english/tariff/2025_04_01/index.htm
4. Return ONLY the complete URL starting with https://www.customs.go.jp

IMPORTANT: Return ONLY the URL, nothing else.

HTML Content:
{state['html_content'][:10000]}

URL:"""
        }]
    )
    
    url = message.content[0].text.strip()
    print(f"AI found latest tariff link: {url}")
    
    return {**state, "tariff_link": url}


# Node 3: Open Tariff Link
def open_tariff_link_node(state: ScraperState) -> ScraperState:
    """Opens the extracted tariff link"""
    print("Node 3: Opening tariff link...")
    print(f"URL: {state['tariff_link']}")
    
    driver = state["driver"]
    
    try:
        driver.get(state["tariff_link"])
        time.sleep(5)
        tariff_html = driver.page_source
        
        return {**state, "tariff_html": tariff_html}
    except Exception as e:
        print(f"Error opening tariff link: {e}")
        return {**state, "error": str(e)}


# Node 4: Extract Tables
def extract_tables_node(state: ScraperState) -> ScraperState:
    """Extracts all tables from the tariff page"""
    print("Node 4: Extracting tables...")
    
    try:
        tables = pd.read_html(state["tariff_html"])
        soup = BeautifulSoup(state["tariff_html"], "html.parser")
        html_tables = soup.find_all("table")

        #define the basewebpage 
        basewebpage = os.path.dirname(state['driver'].current_url)
        print(f"this is the basewebpage: {basewebpage}")
       

        # Extract links for each table
        for idx, (df, html_table) in enumerate(zip(tables, html_tables)):
            links = []
            rows = html_table.find_all("tr")  # ALLE Zeilen, nicht [1:]
            
            for row in rows:
                link = row.find("a")
                if link and link.get("href"):
                    href = link["href"]
                    if href.startswith("/"):
                        full_url = f"{basewebpage}{href}"
                    elif href.startswith("http"):
                        full_url = href
                    else:
                        full_url = f"{basewebpage}/{href}"
                    links.append(full_url)
                else:
                    links.append(None)
            
            # Entferne die erste (Header) wenn nötig
            if len(links) > len(df):
                links = links[-len(df):]  # Nimm die letzten N Einträge
            
            if len(links) == len(df):
                df["URL"] = links
                print(f"✓ Table {idx}: URL column added")
        
        return {**state, "tables": tables}
    except Exception as e:
        print(f"Error extracting tables: {e}")
        return {**state, "error": str(e)}

#Node 5: filter for the relevant links
def check_for_relevant_column(state: ScraperState) -> ScraperState:
    """filter for the relevant links """
    print("Node 5: AI Filter for footwear...")

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return {**state, "error": "Anthropic API key not found"}
    
    client = anthropic.Anthropic(api_key=api_key)
    subset_tables = []

    for idx, df in enumerate(state["tables"]):
    # Konvertiere DataFrame zu String für AI
        table_str = df.to_string(index=True, max_rows=None)
        
        message = client.messages.create(
            model="claude-3-5-haiku-20241022",
            max_tokens=1000,
            messages=[{
                "role": "user",
                "content": f"""Analyze this table and find ALL rows related to FOOTWEAR (shoes, boots, sandals, slippers, etc.).

                Return ONLY the row indices (numbers) as a comma-separated list. If no footwear rows exist, return "NONE".

                TABLE:
                {table_str}

                ROW INDICES:"""
                            }]
                        )

        response = message.content[0].text.strip()
        print(f"Table {idx} - AI response: {response}")
        
        if response != "NONE":
            try:
                # Parse indices
                indices = [int(i.strip()) for i in response.split(',')]
                filtered_df = df.iloc[indices]
                subset_tables.append(filtered_df)
                print(f"✓ Table {idx}: Found {len(filtered_df)} footwear rows")
            except Exception as e:
                print(f"✗ Table {idx}: Could not parse indices - {e}")
    
    print(f"\nTotal: {len(subset_tables)} tables with footwear")
    return {**state, "subset_tables": subset_tables}

# Node 6: Navigate to Detail Pages
def navigate_to_details_node(state: ScraperState) -> ScraperState:
    """Clicks on extracted links and scrapes detail pages"""
    print("Node 6: Navigating to detail pages...")
    
    driver = state["driver"]
    detail_pages = []
    
    # Sammle alle URLs aus subset_tables
    for table_idx, df in enumerate(state["subset_tables"]):
        if "URL" in df.columns:
            for row_idx, row in df.iterrows():
                url = row.get("URL")
                
                if url and pd.notna(url):
                    try:
                        print(f"Opening: {url}")
                        driver.get(url)
                        time.sleep(3)
                        
                        # Speichere Seiten-Daten
                        detail_pages.append({
                            "url": url,
                            "html": driver.page_source,
                            "title": driver.title,
                            "table_idx": table_idx,
                            "row_idx": row_idx
                        })
                        
                        print(f"✓ Scraped: {driver.title[:50]}...")
                        
                    except Exception as e:
                        print(f"✗ Error opening {url}: {e}")
    
    print(f"\nTotal: {len(detail_pages)} detail pages scraped")
    return {**state, "detail_pages": detail_pages}



# Node 7: Cleanup
def cleanup_node(state: ScraperState) -> ScraperState:
    """Closes the browser"""
    print("Node 7: Cleanup - closing browser...")
    
    if state.get("driver"):
        state["driver"].quit()
    
    return state


# Build the Graph
def create_scraper_graph():
    """Creates and compiles the LangGraph workflow"""
    
    workflow = StateGraph(ScraperState)
    
    # Add nodes
    workflow.add_node("scrape_website", scrape_website_node)
    workflow.add_node("extract_link", extract_tariff_link_node)
    workflow.add_node("open_tariff", open_tariff_link_node)
    workflow.add_node("extract_tables", extract_tables_node)
    workflow.add_node("filter_footwear", check_for_relevant_column)
    workflow.add_node("navigate_details", navigate_to_details_node)
    workflow.add_node("cleanup", cleanup_node)
    
    # Add edges (flow)
    workflow.set_entry_point("scrape_website")
    workflow.add_edge("scrape_website", "extract_link")
    workflow.add_edge("extract_link", "open_tariff")
    workflow.add_edge("open_tariff", "extract_tables")
    workflow.add_edge("extract_tables", "filter_footwear")
    workflow.add_edge("filter_footwear", "navigate_details")
    workflow.add_edge("navigate_details", "cleanup")
    workflow.add_edge("cleanup", END)
    
    return workflow.compile()


# Main execution
def main():
    """Execute the LangGraph workflow"""
    
    # Initialize state
    initial_state = {
        "url": "https://www.customs.go.jp/english/tariff/index.htm",
        "driver": None,
        "html_content": "",
        "tariff_link": "",
        "tariff_html": "",
        "tables": [],
        "subset_tables": [],
        "error": ""
    }
    
    # Create and run graph
    app = create_scraper_graph()
    app.get_graph().draw_mermaid_png(output_file_path=Mermaid_path)
    try:
        final_state = app.invoke(initial_state)
        
        if final_state.get("error"):
            print(f"Error occurred: {final_state['error']}")
        else:
            print(f"\nSuccess! Extracted {len(final_state['tables'])} tables")
            print(f"Latest tariff URL: {final_state['tariff_link']}")
            print(f"these are the tables: {final_state['tables']}")
            if final_state.get("subset_tables"):
                combined_df = pd.concat(final_state["subset_tables"], ignore_index=True)
                combined_df.to_excel(jp_excel, index=False)
                print(f"Tables saved to {jp_excel}")
            else:
                print("No footwear data found")
            
    except Exception as e:
        print(f"Error in main execution: {e}")


if __name__ == "__main__":
    main()