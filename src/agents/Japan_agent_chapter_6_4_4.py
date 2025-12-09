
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
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage
import re
import json
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from config.llm_config import get_llm

#import the directories

from src.utils.paths import ENV_FILE, EVAL_DIR, DATA_DIR, LS_JAPAN

#Eval yes or no
Eval_state = True

#define the model for the agent
MODEL = "gpt-4o-mini"

#define the langsmith project name

os.environ["LANGCHAIN_PROJECT"] = LS_JAPAN

# Define the paths for outputs

Mermaid_path = DATA_DIR / "customs_mermaid.png"


print(f"this is the dotenv path: {ENV_FILE}")
# Load environment variables
load_dotenv(dotenv_path=ENV_FILE)
print(f"LANGCHAIN_PROJECT: {os.getenv('LANGCHAIN_PROJECT')}")


# State Definition
class ScraperState(TypedDict):
    url: str
    driver: webdriver.Chrome
    html_content: str
    tariff_link: str
    tariff_year : int
    tariff_month : int
    tariff_day : int
    tariff_html: str
    tables: list
    subset_tables: list
    detail_pages : list
    extracted_tariff_data: list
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


# Node 2: Extract Tariff Link with AI - MIT LANGSMITH TRACKING
def extract_tariff_link_node(state: ScraperState) -> ScraperState:
    """Uses Claude AI to find the most recent tariff link and extracts date"""
    print("Node 2: Extracting tariff link with AI...")
    
    current_year = datetime.now().year
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    
    if not api_key:
        return {**state, "error": "Anthropic API key not found"}
    
    # LangChain ChatAnthropic - using config
    llm = get_llm(MODEL)
    
    # Prompt erstellen
    prompt = f"""You are analyzing HTML from the Japan Customs Tariff website.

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
    
    # LLM aufrufen
    response = llm.invoke([HumanMessage(content=prompt)])
    url = response.content.strip()
    print(f"AI found latest tariff link: {url}")
    
    # NEU: Datum aus URL extrahieren
    # Pattern: /english/tariff/2025_04_01/index.htm
    date_pattern = r'/(\d{4})_(\d{2})_(\d{2})/'
    match = re.search(date_pattern, url)
    
    if match:
        year = int(match.group(1))
        month = int(match.group(2))
        day = int(match.group(3))
        print(f"✓ Extracted date: {year}-{month:02d}-{day:02d}")
        
        return {
            **state,
            "tariff_link": url,
            "tariff_year": year,
            "tariff_month": month,
            "tariff_day": day
        }
    else:
        print("⚠ Could not extract date from URL - using defaults")
        now = datetime.now()
        year = now.year
        month = now.month
        day = now.day
        return {
            **state,
            "tariff_link": url,
            "tariff_year": year,      
            "tariff_month": month,     
            "tariff_day": day        
        }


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
    """Filter for footwear, apparel, and accessories - WITH LANGSMITH TRACKING"""
    print("Node 5: AI Filter for footwear, apparel, and accessories...")

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return {**state, "error": "Anthropic API key not found"}
    
    # LangChain ChatAnthropic - using config
    llm = get_llm(MODEL)  # Erhöht für mehr Kategorien
    
    subset_tables = []

    for idx, df in enumerate(state["tables"]):
        # Konvertiere DataFrame zu String für AI
        table_str = df.to_string(index=True, max_rows=None)
        
        # Erweiterter Prompt für alle drei Kategorien
        prompt = f"""Analyze this table and find ALL rows related to these categories:

1. FOOTWEAR: shoes, boots, sandals, slippers, sneakers, etc.
2. APPAREL: clothing, shirts, pants, dresses, jackets, coats, suits, etc.
3. ACCESSORIES: hats, caps, gloves, scarves, belts, ties, etc.

For EACH row you find, return in this format:
ROW_INDEX|CATEGORY

Where CATEGORY is one of: FOOTWEAR, APPAREL, ACCESSORIES

Example format:
5|FOOTWEAR
7|APPAREL
12|ACCESSORIES

If no relevant rows exist, return "NONE".

TABLE:
{table_str}

RESULTS:"""
        
        # LLM aufrufen
        response = llm.invoke([HumanMessage(content=prompt)])
        response_text = response.content.strip()
        
        print(f"Table {idx} - AI response: {response_text}")
        
        if response_text != "NONE":
            try:
                # Parse response: "5|FOOTWEAR"
                rows_data = []
                for line in response_text.split('\n'):
                    line = line.strip()
                    if '|' in line:
                        parts = line.split('|')
                        row_idx = int(parts[0].strip())
                        category = parts[1].strip().upper()
                        rows_data.append((row_idx, category))
                
                if rows_data:
                    # Extrahiere Indices
                    indices = [row[0] for row in rows_data]
                    categories = [row[1] for row in rows_data]
                    
                    # Filter DataFrame
                    filtered_df = df.iloc[indices].copy()
                    
                    # Füge Kategorie-Spalte hinzu
                    filtered_df['CATEGORY'] = categories
                    
                    subset_tables.append(filtered_df)
                    
                    # Statistik ausgeben
                    category_counts = {}
                    for cat in categories:
                        category_counts[cat] = category_counts.get(cat, 0) + 1
                    
                    print(f"✓ Table {idx}: Found {len(filtered_df)} rows")
                    for cat, count in category_counts.items():
                        print(f"  - {cat}: {count} rows")
                else:
                    print(f"✗ Table {idx}: Could not parse response")
                    
            except Exception as e:
                print(f"✗ Table {idx}: Error parsing - {e}")
    
    print(f"\n{'='*60}")
    print(f"TOTAL: {len(subset_tables)} tables with relevant products")
    
    # Gesamtstatistik
    if subset_tables:
        all_categories = []
        for df in subset_tables:
            if 'CATEGORY' in df.columns:
                all_categories.extend(df['CATEGORY'].tolist())
        
        if all_categories:
            from collections import Counter
            category_totals = Counter(all_categories)
            print(f"\nBreakdown:")
            for cat, count in category_totals.items():
                print(f"  {cat}: {count} rows")
    print(f"{'='*60}\n")
    
    return {**state, "subset_tables": subset_tables}

# Node 6: Navigate to Detail Pages
def navigate_to_details_node(state: ScraperState) -> ScraperState:
    """Navigates to detail pages and extracts first 3 columns"""
    print("Node 6: Navigating to detail pages and extracting tables...")
    
    driver = state["driver"]
    all_tables = []
    
    date_str = f"{state['tariff_year']}-{state['tariff_month']:02d}-{state['tariff_day']:02d}"
    
    # Durch alle URLs iterieren
    for table_idx, df in enumerate(state["subset_tables"]):
        if "URL" not in df.columns:
            continue
            
        for row_idx, row in df.iterrows():
            url = row.get("URL")
            category = row.get("CATEGORY", "UNKNOWN")
            
            if url and pd.notna(url):
                try:
                    print(f"\nProcessing: {url} ({category})")
                    
                    driver.get(url)
                    time.sleep(3)
                    
                    # BeautifulSoup verwenden statt pd.read_html
                    soup = BeautifulSoup(driver.page_source, "html.parser")
                    tables = soup.find_all("table")
                    
                    if not tables:
                        print(f"  ✗ No tables found on page")
                        continue
                    
                    # Finde die größte Tabelle
                    largest_table = max(tables, key=lambda t: len(t.find_all("tr")))
                    
                    # Extrahiere Daten als Strings
                    data = []
                    for tr in largest_table.find_all("tr"):
                        cols = tr.find_all(["td", "th"])
                        cols_text = [col.get_text(strip=True) for col in cols[:3]]
                        if cols_text:
                            data.append(cols_text)
                    
                    if len(data) < 2:
                        print(f"  ✗ Table too small")
                        continue
                    
                    # DataFrame erstellen
                    extracted_table = pd.DataFrame(data[1:], columns=data[0])
                    
                    print(f"  ✓ Found table with {len(extracted_table)} rows, {len(extracted_table.columns)} columns")
                    
                    # Erste 3 Spalten
                    if len(extracted_table.columns) >= 3:
                        extracted_table = extracted_table.iloc[:, :3].copy()
                        extracted_table.columns = ['Code1', 'Code2', 'Description']
                        
                        # Code1: Leere Strings zu NaN, dann forward fill
                        extracted_table["Code1"] = extracted_table["Code1"].replace("", pd.NA).ffill()
                        
                        # Code2: Leere Strings zu NaN
                        extracted_table["Code2"] = extracted_table["Code2"].replace("", pd.NA)
                        
                        # Codes zusammenführen
                        def merge_codes(row):
                            code1 = str(row["Code1"]) if pd.notna(row["Code1"]) else ""
                            code2 = str(row["Code2"]) if pd.notna(row["Code2"]) else ""
                            
                            # Wenn Code2 leer oder nur Nullen/Punkte
                            if not code2 or code2 == "nan" :
                                return code1
                            else:
                                return f"{code1}.{code2}"
                        
                        extracted_table["HS_Code"] = extracted_table.apply(merge_codes, axis=1)
                        
                        # Nur HS_Code und Description
                        extracted_table = extracted_table[["HS_Code", "Description"]].copy()
                        
                        # Metadata hinzufügen
                        extracted_table['date'] = date_str
                        extracted_table['category'] = category
                        extracted_table['source_url'] = url
                        
                        all_tables.append(extracted_table)
                        print(all_tables)
                        
                        print(f"  ✓ Extracted {len(extracted_table)} rows")
                    else:
                        print(f"  ✗ Table has only {len(extracted_table.columns)} columns (need 3)")
                
                except Exception as e:
                    print(f"  ✗ Error: {e}")
    
    # Concateniere ALLE Tabellen
    if all_tables:
        combined_df = pd.concat(all_tables, ignore_index=True)
        
        # Nur unique HS Codes behalten (erste Vorkommnis)
        combined_df = combined_df.drop_duplicates(subset=["HS_Code"], keep="first")
        
        print(f"\n{'='*60}")
        print(f"TOTAL: Combined {len(all_tables)} tables into {len(combined_df)} unique HS codes")
        print(f"{'='*60}\n")
    else:
        combined_df = pd.DataFrame()
        print("\n✗ No tables extracted")
    
    return {
        **state, 
        "extracted_tariff_data": combined_df.to_dict('records') if not combined_df.empty else []
    }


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
        "tariff_year": 0,
        "tariff_month": 0,
        "tariff_day":0,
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
                df = pd.DataFrame(final_state["extracted_tariff_data"])
            
                # Spaltenreihenfolge: date, category, dann die 3 Spalten
                column_order = ['date', 'category', 'HS_Code', 'Description', 'source_url']
                df = df[column_order]

                #create timestamp

                year = final_state["tariff_year"]
                month = final_state["tariff_month"]
                day = final_state["tariff_day"]
                current_time = datetime.now().strftime("%H-%M-%S")

                #while evaluating the filename has currentime included when in use not current time is included
                #and is also saved somewhere else in evaldir

                if Eval_state:
                    filename = f"jp_tariff_data_{MODEL}_{year}-{month:02d}-{day:02d}_{current_time}.xlsx"
                    output_file = EVAL_DIR / filename
                    df.to_excel(output_file, index=False)
                else:
                    filename = f"jp_tariff_data_{MODEL}_{year}-{month:02d}-{day:02d}.xlsx"
                    output_file = EVAL_DIR / filename
                    df.to_excel(output_file, index=False)
                
                print(f"\n✓ Saved {len(df)} rows to {output_file}")
                print(f"\nBreakdown by category:")
                print(df['category'].value_counts())
            else:
                print("No footwear data found")
            
    except Exception as e:
        print(f"Error in main execution: {e}")


if __name__ == "__main__":
    main()