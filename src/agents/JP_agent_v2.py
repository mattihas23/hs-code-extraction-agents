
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
from pydantic import BaseModel, HttpUrl, field_validator, ValidationError

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from config.llm_config import get_llm

#import the directories

from src.utils.paths import ENV_FILE, EVAL_DIR, DATA_DIR, LS_JAPAN

#Eval yes or no
Eval_state = True

#define the model for the agent
MODEL = "gemini-flash"

#define the langsmith project name

os.environ["LANGCHAIN_PROJECT"] = LS_JAPAN

# Define the paths for outputs

Mermaid_path = DATA_DIR / "jp_reflection.png"


print(f"this is the dotenv path: {ENV_FILE}")
# Load environment variables
load_dotenv(dotenv_path=ENV_FILE)
print(f"LANGCHAIN_PROJECT: {os.getenv('LANGCHAIN_PROJECT')}")


# Pydantic Model for Tariff Link Validation
class TariffLinkValidator(BaseModel):
    url: HttpUrl
    year: int
    month: int
    day: int
    
    @field_validator('url')
    @classmethod
    def validate_japan_customs_url(cls, v):
        """Validate that URL points to Japan Customs with date pattern"""
        url_str = str(v)
        
        # Check domain
        if 'customs.go.jp' not in url_str:
            raise ValueError('URL must point to customs.go.jp domain')
        
        # Check path
        if '/english/tariff/' not in url_str:
            raise ValueError('URL must contain /english/tariff/ path')
        
        # Check date pattern (YYYY_MM_DD)
        date_pattern = r'/(\d{4})_(\d{2})_(\d{2})/'
        if not re.search(date_pattern, url_str):
            raise ValueError('URL must contain date pattern (YYYY_MM_DD), e.g., /2025_04_01/')
        
        return v
    
    @field_validator('year')
    @classmethod
    def validate_year(cls, v):
        """Validate year is reasonable"""
        current_year = datetime.now().year
        if v < 2020 or v > current_year + 1:
            raise ValueError(f'Year must be between 2020 and {current_year + 1}')
        return v
    
    @field_validator('month')
    @classmethod
    def validate_month(cls, v):
        """Validate month is 1-12"""
        if v < 1 or v > 12:
            raise ValueError('Month must be between 1 and 12')
        return v
    
    @field_validator('day')
    @classmethod
    def validate_day(cls, v):
        """Validate day is 1-31"""
        if v < 1 or v > 31:
            raise ValueError('Day must be between 1 and 31')
        return v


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
    reflection_feedback: str  # Reflection feedback
    reflection_iterations: int  # Track iterations
    needs_refinement: bool  # Whether data needs refinement
    link_reflection_iterations: int  # Track link extraction retries
    filter_reflection_iterations: int  # Track filter retries
    extraction_reflection_iterations: int  # Track extraction retries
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
{state['html_content']}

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


# Reflection 1: Validate extracted tariff link with Pydantic
def reflect_tariff_link_node(state: ScraperState) -> ScraperState:
    """Validates tariff link using Pydantic for strict type checking"""
    print("Reflection 1: Validating tariff link with Pydantic...")
    
    tariff_link = state.get("tariff_link", "")
    year = state.get("tariff_year", 0)
    month = state.get("tariff_month", 0)
    day = state.get("tariff_day", 0)
    
    current_iteration = state.get("link_reflection_iterations", 0) + 1
    
    try:
        # Pydantic Validation
        validated_link = TariffLinkValidator(
            url=tariff_link,
            year=year,
            month=month,
            day=day
        )
        
        print(f"✓ Pydantic Validation PASSED:")
        print(f"  URL: {validated_link.url}")
        print(f"  Date: {validated_link.year}-{validated_link.month:02d}-{validated_link.day:02d}")
        print(f"  Domain: customs.go.jp ✓")
        print(f"  Path: /english/tariff/ ✓")
        
        return {
            **state,
            "needs_refinement": False,
            "link_reflection_iterations": current_iteration,
            "reflection_feedback": "Pydantic validation passed - URL is valid"
        }
        
    except ValidationError as e:
        # Pydantic validation failed - CRITICAL ERROR, stop agent
        print(f"\n{'='*60}")
        print(f"✗ CRITICAL: Pydantic Validation FAILED")
        print(f"{'='*60}")
        for error in e.errors():
            print(f"  - {error['loc'][0]}: {error['msg']}")
        print(f"{'='*60}")
        print(f"Agent terminated due to invalid tariff link.")
        print(f"{'='*60}\n")
        
        return {
            **state,
            "error": f"CRITICAL: Pydantic validation failed - {str(e)}",
            "needs_refinement": False,
            "link_reflection_iterations": current_iteration,
            "reflection_feedback": f"Pydantic validation failed: {str(e)}"
        }
    
    except Exception as e:
        print(f"✗ Reflection error: {e}")
        return {
            **state,
            "needs_refinement": False,
            "link_reflection_iterations": current_iteration,
            "reflection_feedback": f"Reflection error: {e}"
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
    
    # LangChain ChatAnthropic - using config
    llm = get_llm(MODEL)
    
    subset_tables = []

    for idx, df in enumerate(state["tables"]):
        # Konvertiere DataFrame zu String für AI
        table_str = df.to_string(index=True, max_rows=None)
        
        # Extremely strict prompt - ONLY footwear, apparel, and clothing accessories
        prompt = f"""STRICT FILTERING TASK - Only extract these THREE categories:

**CATEGORY 1: FOOTWEAR** (Chapter 64)
✓ ONLY items worn on feet: shoes, boots, sandals, slippers, sneakers
✗ NOT: shoe parts, shoe-making materials

**CATEGORY 2: APPAREL** (Chapters 61, 62)
✓ ONLY clothing worn on the body: shirts, pants, dresses, jackets, coats, suits, sweaters, skirts, underwear
✗ NOT: fabric, yarn, blankets, towels, bedding, curtains, household textiles

**CATEGORY 3: ACCESSORIES** (Chapters 65, 42 - clothing accessories only)
✓ ONLY items worn WITH clothing:
  - Headgear: hats, caps, berets (Chapter 65)
  - Hand: gloves, mittens
  - Neck: scarves, neckties, bow ties
  - Waist: belts
✗ NOT: bags, luggage, umbrellas, wallets, purses, handbags

CRITICAL EXCLUSIONS (ignore completely):
❌ Blankets, bed linens, towels (Chapter 63)
❌ Carpets, rugs, mats (Chapter 57)  
❌ Umbrellas, walking sticks (Chapter 66)
❌ Bags, suitcases, backpacks (Chapter 42 - travel goods)
❌ Fabric, yarn, thread (Chapters 50-56)
❌ Jewelry, watches, eyewear
❌ Industrial equipment, safety gear

RESPONSE FORMAT:
ROW_INDEX|CATEGORY

Where CATEGORY must be EXACTLY: FOOTWEAR, APPAREL, or ACCESSORIES

If NOTHING matches these three categories, return: NONE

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
                    # Extrahiere Indices und Kategorien
                    indices = [row[0] for row in rows_data]
                    categories = [row[1] for row in rows_data]
                    
                    # DOUBLE CHECK: Validate categories are in allowed list
                    ALLOWED_CATEGORIES = ['FOOTWEAR', 'APPAREL', 'ACCESSORIES']
                    valid_rows = []
                    valid_categories = []
                    
                    for idx, cat in zip(indices, categories):
                        if cat in ALLOWED_CATEGORIES:
                            valid_rows.append(idx)
                            valid_categories.append(cat)
                        else:
                            print(f"  ⚠ Rejected invalid category: '{cat}' at row {idx}")
                    
                    if not valid_rows:
                        print(f"✗ Table {idx}: No valid categories after filtering")
                        continue
                    
                    # Filter DataFrame
                    filtered_df = df.iloc[valid_rows].copy()
                    
                    # Füge Kategorie-Spalte hinzu
                    filtered_df['CATEGORY'] = valid_categories
                    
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


# Reflection 2: Validate filtered categories
def reflect_filter_node(state: ScraperState) -> ScraperState:
    """Reflects on category filtering quality"""
    print("Reflection 2: Validating category filtering...")
    
    subset_tables = state.get("subset_tables", [])
    
    if not subset_tables:
        print("⚠ No data to validate - skipping reflection")
        return {**state, "needs_refinement": False}
    
    # Create summary
    total_rows = sum(len(df) for df in subset_tables)
    categories = []
    for df in subset_tables:
        if 'CATEGORY' in df.columns:
            categories.extend(df['CATEGORY'].tolist())
    
    from collections import Counter
    category_counts = Counter(categories)
    
    llm = get_llm(MODEL)
    
    prompt = f"""You are validating category filtering results.

EXTRACTED DATA:
Total rows: {total_rows}
Categories found: {dict(category_counts)}
Number of tables: {len(subset_tables)}

VALIDATION CHECKS:
1. Are all three categories present (FOOTWEAR, APPAREL, ACCESSORIES)?
2. Are the counts reasonable (not too few)?
3. Does the distribution make sense?

RESPOND:
QUALITY: GOOD or NEEDS_REFINEMENT
REASON: Brief explanation

RESPONSE:"""
    
    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        feedback = response.content.strip()
        print(f"Filter validation: {feedback}")
        
        needs_refinement = "NEEDS_REFINEMENT" in feedback
        current_iteration = state.get("filter_reflection_iterations", 0) + 1
        
        # Max 2 iterations
        if current_iteration >= 2:
            needs_refinement = False
            
        return {
            **state,
            "needs_refinement": needs_refinement,
            "filter_reflection_iterations": current_iteration,
            "reflection_feedback": feedback
        }
    except Exception as e:
        print(f"Reflection error: {e}")
        return {**state, "needs_refinement": False, "filter_reflection_iterations": 1}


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


# Node 7: Reflection - Quality Check
def reflection_node(state: ScraperState) -> ScraperState:
    """Reflects on extracted data quality and suggests improvements"""
    print("Node 7: Reflection - Analyzing data quality...")
    
    extracted_data = state.get("extracted_tariff_data", [])
    
    if not extracted_data:
        return {
            **state,
            "reflection_feedback": "No data extracted",
            "needs_refinement": False,
            "reflection_iterations": state.get("reflection_iterations", 0) + 1
        }
    
    # Convert to DataFrame for analysis
    df = pd.DataFrame(extracted_data)
    
    # Prepare summary for LLM
    summary = f"""
Total HS Codes extracted: {len(df)}
Categories: {df['category'].value_counts().to_dict() if 'category' in df.columns else 'N/A'}
Sample data (first 5 rows):
{df.head(5).to_string()}
"""
    
    llm = get_llm(MODEL)
    
    prompt = f"""You are a quality control agent reviewing extracted customs tariff data.

EXTRACTED DATA SUMMARY:
{summary}

QUALITY CHECKS:
1. Are HS codes valid? (should be numeric, 4-10 digits)
2. Are descriptions meaningful and in English?
3. Are all three categories (FOOTWEAR, APPAREL, ACCESSORIES) represented?
4. Any duplicate or malformed entries?
5. Is the data coverage sufficient?

RESPOND IN THIS FORMAT:
QUALITY: GOOD or NEEDS_REFINEMENT
ISSUES: List any issues found (or "None")
SUGGESTIONS: Specific improvements (or "None")

ANALYSIS:"""
    
    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        feedback = response.content.strip()
        
        print(f"\n{'='*60}")
        print("REFLECTION FEEDBACK:")
        print(f"{'='*60}")
        print(feedback)
        print(f"{'='*60}\n")
        
        # Check if refinement is needed
        needs_refinement = "NEEDS_REFINEMENT" in feedback
        current_iteration = state.get("reflection_iterations", 0) + 1
        
        # Maximum 2 reflection iterations to prevent infinite loops
        if needs_refinement and current_iteration >= 2:
            print("⚠ Maximum reflection iterations reached. Proceeding with current data.")
            needs_refinement = False
        
        return {
            **state,
            "reflection_feedback": feedback,
            "needs_refinement": needs_refinement,
            "reflection_iterations": current_iteration
        }
        
    except Exception as e:
        print(f"Error in reflection: {e}")
        return {
            **state,
            "reflection_feedback": f"Reflection error: {e}",
            "needs_refinement": False,
            "reflection_iterations": state.get("reflection_iterations", 0) + 1
        }


# Node 8: Cleanup
def cleanup_node(state: ScraperState) -> ScraperState:
    """Closes the browser"""
    print("Node 8: Cleanup - closing browser...")
    
    if state.get("driver"):
        state["driver"].quit()
    
    return state


# Router: Decide whether to retry or finish
def should_retry_extraction(state: ScraperState) -> str:
    """Decides whether to retry data extraction based on reflection feedback"""
    # Check for critical errors first
    if state.get("error"):
        print(f"  [Reflection Router] Critical error detected - aborting workflow")
        return "finish"
    
    needs_refinement = state.get("needs_refinement", False)
    iterations = state.get("reflection_iterations", 0)
    
    if needs_refinement and iterations < 2:
        print(f"  [Reflection Router] Issues found - retrying extraction (iteration {iterations})")
        return "retry"
    else:
        print(f"  [Reflection Router] Quality acceptable or max iterations reached - proceeding to cleanup")
        return "finish"


# Build the Graph
def create_scraper_graph():
    """Creates and compiles the LangGraph workflow with reflection at each LLM step"""
    
    workflow = StateGraph(ScraperState)
    
    # Add nodes
    workflow.add_node("scrape_website", scrape_website_node)
    workflow.add_node("extract_link", extract_tariff_link_node)
    workflow.add_node("reflect_link", reflect_tariff_link_node)
    workflow.add_node("open_tariff", open_tariff_link_node)
    workflow.add_node("extract_tables", extract_tables_node)
    workflow.add_node("filter_footwear", check_for_relevant_column)
    workflow.add_node("reflect_filter", reflect_filter_node)
    workflow.add_node("navigate_details", navigate_to_details_node)
    workflow.add_node("reflect_extraction", reflection_node)
    workflow.add_node("cleanup", cleanup_node)
    
    # Add edges (flow with reflection loops)
    workflow.set_entry_point("scrape_website")
    workflow.add_edge("scrape_website", "extract_link")
    workflow.add_edge("extract_link", "reflect_link")
    
    # Conditional: Retry link extraction or proceed
    workflow.add_conditional_edges(
        "reflect_link",
        should_retry_extraction,
        {
            "retry": "extract_link",
            "finish": "open_tariff"
        }
    )
    
    workflow.add_edge("open_tariff", "extract_tables")
    workflow.add_edge("extract_tables", "filter_footwear")
    workflow.add_edge("filter_footwear", "reflect_filter")
    
    # Conditional: Retry filtering or proceed
    workflow.add_conditional_edges(
        "reflect_filter",
        should_retry_extraction,
        {
            "retry": "filter_footwear",
            "finish": "navigate_details"
        }
    )
    
    workflow.add_edge("navigate_details", "reflect_extraction")
    
    # Conditional: Retry extraction or finish
    workflow.add_conditional_edges(
        "reflect_extraction",
        should_retry_extraction,
        {
            "retry": "navigate_details",
            "finish": "cleanup"
        }
    )
    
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
        "tariff_day": 0,
        "tariff_html": "",
        "tables": [],
        "subset_tables": [],
        "extracted_tariff_data": [],
        "reflection_feedback": "",
        "reflection_iterations": 0,
        "link_reflection_iterations": 0,
        "filter_reflection_iterations": 0,
        "extraction_reflection_iterations": 0,
        "needs_refinement": False,
        "error": ""
    }
    
    # Create and run graph
    app = create_scraper_graph()
    app.get_graph().draw_mermaid_png(output_file_path=Mermaid_path)
    
    # LangSmith configuration with tags
    config = {
        "tags": [
            f"model:{MODEL}",
            "jp_agent_v2"
        ]
    }
    
    try:
        final_state = app.invoke(initial_state, config=config)
        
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

                # Create timestamp
                year = final_state["tariff_year"]
                month = final_state["tariff_month"]
                day = final_state["tariff_day"]
                current_time = datetime.now().strftime("%H-%M-%S")
                
                # Filename: version_model_date_time
                filename = f"jp_agent_v2_{MODEL}_{year}-{month:02d}-{day:02d}_{current_time}.xlsx"
                
                if Eval_state:
                    output_file = EVAL_DIR / filename
                else:
                    output_file = DATA_DIR / filename
                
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