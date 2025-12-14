import pandas as pd
from pathlib import Path
import time
from io import StringIO
from pdf2image import convert_from_path
import base64
import PyPDF2
import os
from dotenv import load_dotenv
#from src.utils.paths import ROOT, CONFIG_DIR, DATA_DIR, BIN_DIR, ENV_FILE
from langchain_core.messages import HumanMessage
import sys
from pathlib import Path

from langgraph.graph import StateGraph, END
from typing import TypedDict, List, Optional, Annotated
from operator import add

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from config.llm_config import get_llm

#import the directories
from src.utils.paths import ENV_FILE, EVAL_DIR, DATA_DIR, LS_EU, EU_URL, DOWNLOAD_DIR

#Eval state yes or no
Eval_state = True

#define the model for the agent
MODEL_parsing = "gpt-4o-mini"
MODEL = "haiku"

#define the langsmith project name
os.environ["LANGCHAIN_PROJECT"] = LS_EU



# ==========================================
# CONFIGURATION
# ==========================================

BASEPATH = Path(__file__).resolve().parent.parent.parent

print(F"THIS IS THE BASEPATH:", BASEPATH)
pdf_path = BASEPATH / "data" / "OJ_L_202402522_EN_TXT.pdf"
POPPLER_PATH = r"C:\Users\41798\Downloads\Release-25.07.0-0\poppler-25.07.0\Library\bin"

# Load environment
load_dotenv(dotenv_path=ENV_FILE)
api_key = os.environ.get("ANTHROPIC_API_KEY")

if not api_key:
    raise ValueError("ANTHROPIC_API_KEY not found!")

print(f"✓ API Key loaded: {api_key[:20]}...")

# ==========================================
# STATE DEFINITION (FIXED!)
# ==========================================

class ExtractionState(TypedDict):
    """State for PDF extraction workflow"""
    url: str
    driver: webdriver.Chrome
    html_content: str
    pdf_download_link: str
    pdf_path: Optional[Path]
    relevant_pages: List[int]  # Neu: Seiten mit Apparel/Footwear/Accessories
    pages_to_process: List[int]
    current_page: Optional[int]
    all_dataframes: Annotated[List[pd.DataFrame], add]  # Use operator.add!
    errors: Annotated[List[str], add]  # Use operator.add!
    total_pages: int
    temp_image: Optional[Path]
    image_data: Optional[str]
    csv_text: Optional[str]

# ==========================================
# NODES 
# ==========================================

def scrape_website_node(state: ExtractionState) -> dict:
    """Launches browser and navigates to EU tariff website"""
    print("Node 1: Launching chrome browser...")
    
    options = webdriver.ChromeOptions()
    
    # Chrome Einstellungen: PDFs automatisch herunterladen statt anzeigen
    # Verwende DATA_DIR statt DOWNLOAD_DIR
    prefs = {
        "download.default_directory": str(DATA_DIR),
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "plugins.always_open_pdf_externally": True,  # PDFs nicht im Browser öffnen
        "safebrowsing.enabled": True
    }
    options.add_experimental_option("prefs", prefs)
    
    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()), 
        options=options
    )
    
    try:
        driver.get(state["url"])
        print(f"Page loaded: {state['url']}")
        html = driver.page_source
        time.sleep(5)
        
        return {
            "driver": driver,
            "html_content": html
        }
    except Exception as e:
        print(f"Error in scrape_website_node: {e}")
        driver.quit()
        return {"errors": [str(e)]}


def close_popup_node(state: ExtractionState) -> dict:
    """Closes popup/cookie banner on EU website"""
    print("Node 2: Attempting to close popup/banner...")
    
    driver = state["driver"]
    
    try:
        # Warte bis zu 10 Sekunden auf das Popup
        wait = WebDriverWait(driver, 10)
        
        # Versuche verschiedene gängige Selektoren für Cookie-Banner
        possible_selectors = [
            # EU-spezifischer Survey-Popup-Button (höchste Priorität)
            "//a[@id='ec-survey-pop-up-button-close']",
            "//a[@class='ecsi-button-close']",
            # Buttons mit Text
            "//button[contains(text(), 'Accept')]",
            "//button[contains(text(), 'Akzeptieren')]",
            "//button[contains(text(), 'OK')]",
            "//button[contains(text(), 'Close')]",
            "//button[contains(text(), 'Schließen')]",
            "//a[contains(text(), 'Accept')]",
            "//a[contains(text(), 'Close')]",
            # IDs
            "//button[@id='accept']",
            "//button[@id='cookie-accept']",
            "//button[@id='close']",
            # Classes
            "//button[contains(@class, 'accept')]",
            "//button[contains(@class, 'cookie')]",
            "//button[contains(@class, 'close')]",
            "//div[contains(@class, 'modal')]//button",
        ]
        
        popup_closed = False
        for selector in possible_selectors:
            try:
                button = wait.until(EC.element_to_be_clickable((By.XPATH, selector)))
                button.click()
                print(f"✓ Popup closed with selector: {selector}")
                popup_closed = True
                time.sleep(2)
                break
            except:
                continue
        
        if not popup_closed:
            print("ℹ No popup found or already closed")
        
        # HTML nach dem Schließen neu erfassen
        html = driver.page_source
        
        return {"html_content": html}
        
    except Exception as e:
        print(f"⚠ Popup handling: {e}")
        # Kein Fehler, da Popup optional ist
        return {}


def extract_download_link_node(state: ExtractionState) -> dict:
    """Uses LLM to find the English PDF download link"""
    print("Node 2: Extracting English PDF download link with AI...")
    
    # LangChain LLM - using config
    llm = get_llm(MODEL)
    
    # Prompt erstellen
    prompt = f"""You are analyzing HTML from the EU Tariff website.

TASK:
1. Look for all <a> tags with href attributes that link to PDF files
2. Find the link to the ENGLISH version of the tariff PDF document
3. Look for keywords like "EN", "English", "EN.pdf", "TXT" in the link or surrounding text
4. The PDF link should contain ".pdf" in the href

IMPORTANT: Return ONLY the complete URL or href to the English PDF file, nothing else.
If it's a relative URL, return it as-is.

HTML Content:
{state['html_content'][:15000]}

PDF LINK:"""
    
    try:
        # LLM aufrufen
        response = llm.invoke([HumanMessage(content=prompt)])
        pdf_link = response.content.strip()
        print(f"AI found English PDF link: {pdf_link}")
        
        # Wenn relativer Link, zur vollständigen URL machen
        if pdf_link and not pdf_link.startswith("http"):
            # Basis-URL extrahieren
            from urllib.parse import urljoin
            pdf_link = urljoin(state["url"], pdf_link)
            print(f"Full PDF URL: {pdf_link}")
        
        return {"pdf_download_link": pdf_link}
        
    except Exception as e:
        error = f"Error extracting PDF link: {e}"
        print(f"✗ {error}")
        return {"errors": [error]}


def download_pdf_node(state: ExtractionState) -> dict:
    """Navigates to PDF URL - Chrome auto-downloads due to settings"""
    print("Node 3: Downloading PDF...")
    
    pdf_link = state.get("pdf_download_link")
    driver = state["driver"]
    
    if not pdf_link:
        return {"errors": ["No PDF download link found"]}
    
    try:
        # Timestamp für Dateinamen erstellen
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        final_filename = f"eu_pdf_{timestamp}.pdf"
        
        # Navigiere zur PDF-URL - Chrome lädt automatisch herunter
        print(f"Navigating to PDF URL: {pdf_link}")
        print("Chrome will auto-download the PDF (no viewer)...")
        
        driver.get(pdf_link)
        
        # Warte bis Download startet/abgeschlossen ist
        print("Waiting for download to complete...")
        
        max_wait = 120  # 2 Minuten
        waited = 0
        download_path = None
        
        while waited < max_wait:
            time.sleep(2)
            waited += 2
            
            # Suche nach .crdownload (Download in Progress) in DATA_DIR
            crdownload_files = list(DATA_DIR.glob("*.crdownload"))
            
            if crdownload_files:
                print(f"  Download in progress... ({waited}s)")
                continue
            
            # Suche nach PDF-Dateien in DATA_DIR
            pdf_files = list(DATA_DIR.glob("*.pdf"))
            
            if pdf_files:
                # Finde neueste PDF-Datei (die gerade heruntergeladen wurde)
                latest_pdf = max(pdf_files, key=lambda p: p.stat().st_mtime)
                
                # Prüfe ob Datei innerhalb der letzten 2 Minuten erstellt wurde
                import time as time_module
                file_age = time_module.time() - latest_pdf.stat().st_mtime
                
                if file_age < 120:  # Datei ist frisch (< 2 Minuten alt)
                    final_path = DATA_DIR / final_filename
                    
                    # Benenne um zu eu_pdf_TIMESTAMP.pdf
                    if latest_pdf.name != final_filename:
                        if final_path.exists():
                            final_path.unlink()  # Lösche falls bereits existiert
                        latest_pdf.rename(final_path)
                        print(f"✓ Renamed {latest_pdf.name} to {final_filename}")
                    else:
                        final_path = latest_pdf
                    
                    file_size = final_path.stat().st_size / 1024 / 1024
                    print(f"✓ PDF downloaded to: {final_path}")
                    print(f"  File size: {file_size:.2f} MB")
                    
                    return {"pdf_path": final_path}
            
            if waited >= max_wait:
                break
        
        # Timeout - Fallback zu direktem Download
        print("⚠ Auto-download timeout, trying direct download...")
        import requests
        
        response = requests.get(pdf_link, timeout=120)
        response.raise_for_status()
        
        download_path = DATA_DIR / final_filename
        
        with open(download_path, "wb") as f:
            f.write(response.content)
        
        print(f"✓ PDF downloaded via direct request to: {download_path}")
        print(f"  File size: {len(response.content) / 1024 / 1024:.2f} MB")
        
        return {"pdf_path": download_path}
        
    except Exception as e:
        error = f"Error downloading PDF: {e}"
        print(f"✗ {error}")
        import traceback
        traceback.print_exc()
        return {"errors": [error]}



def find_relevant_pages_node(state: ExtractionState) -> dict:
    """Finds pages related to Apparel, Footwear, and Accessories via Vision AI"""
    print("Node 4: Analyzing PDF pages with Vision AI to find relevant chapters...")
    
    pdf_path = state.get("pdf_path")
    
    if not pdf_path or not pdf_path.exists():
        # Fallback: Suche neuestes eu_pdf im DATA_DIR
        print("  Searching for latest eu_pdf in DATA_DIR...")
        pdf_files = list(DATA_DIR.glob("eu_pdf_*.pdf"))
        
        if not pdf_files:
            return {"errors": ["No PDF file found in DATA_DIR"]}
        
        # Neueste Datei basierend auf Timestamp im Namen
        pdf_path = max(pdf_files, key=lambda p: p.stat().st_mtime)
        print(f"  Found: {pdf_path.name}")
    
    try:
        print(f"Opening PDF: {pdf_path}")
        
        # Get total pages
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            total_pages = len(pdf_reader.pages)
            print(f"Total pages in PDF: {total_pages}")
        
        # Analysiere die ersten 30 Seiten (Inhaltsverzeichnis ist meist am Anfang)
        pages_to_analyze = min(10, total_pages)
        print(f"\nAnalyzing first {pages_to_analyze} pages with Vision AI...")
        
        llm = get_llm(MODEL_parsing)
        relevant_pages = []
        
        # Batch-weise analysieren (3 Seiten auf einmal für bessere Rate Limit Kontrolle)
        batch_size = 3
        
        for batch_start in range(0, pages_to_analyze, batch_size):
            batch_end = min(batch_start + batch_size, pages_to_analyze)
            print(f"\nProcessing pages {batch_start + 1} to {batch_end}...")
            
            # Konvertiere jede Seite zu Image und encode
            batch_images = []
            for page_num in range(batch_start, batch_end):
                try:
                    # Convert PDF page to image
                    images = convert_from_path(
                        str(pdf_path),
                        first_page=page_num + 1,
                        last_page=page_num + 1,
                        dpi=150,  # Niedrigere DPI für schnellere Verarbeitung
                        poppler_path=POPPLER_PATH
                    )
                    
                    # Save temporarily
                    temp_file = BASEPATH / f"temp_toc_page{page_num + 1}.png"
                    images[0].save(temp_file)
                    
                    # Encode to base64
                    with open(temp_file, "rb") as f:
                        image_data = base64.b64encode(f.read()).decode()
                    
                    batch_images.append({
                        "page_num": page_num + 1,
                        "image_data": image_data,
                        "temp_file": temp_file
                    })
                    
                    print(f"  ✓ Converted page {page_num + 1} to image")
                    
                except Exception as e:
                    print(f"  ✗ Error converting page {page_num + 1}: {e}")
                    continue
            
            # Analysiere Batch mit Vision AI
            for img_data in batch_images:
                # Retry-Logik für Rate Limits
                max_retries = 3
                retry_count = 0
                response_text = None
                
                while retry_count < max_retries and response_text is None:
                    try:
                        message = HumanMessage(
                            content=[
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:image/png;base64,{img_data['image_data']}"
                                    }
                                },
                                {
                                    "type": "text",
                                    "text": """Analyze this page from an EU Customs Tariff document.

FIND ONLY these specific chapters:

**Chapter 64: FOOTWEAR**
- Finished footwear products: shoes, boots, sandals, slippers
- Worn on feet

**Chapter 61: APPAREL - Knitted or crocheted**
- Finished clothing articles: shirts, sweaters, dresses, underwear
- Already manufactured clothing, NOT raw fabric

**Chapter 62: APPAREL - Not knitted**
- Finished clothing articles: jackets, trousers, coats, suits
- Already manufactured clothing, NOT raw fabric

**Chapter 65: ACCESSORIES - Headgear**
- Hats, caps, berets (worn on head)

EXCLUDE (DO NOT extract):
❌ Chapter 42: Leather goods, bags, suitcases
❌ Chapter 50-60: Raw fabrics, yarns, threads, knitted/crocheted FABRICS
❌ Chapter 63: Blankets, bed linens, towels, curtains (household textiles)
❌ Chapters with "fabric", "textile material", "woven fabric"

If this page shows Table of Contents for chapters 61, 62, 64, or 65 ONLY:
Extract: CHAPTER_NUMBER|START_PAGE|END_PAGE

If this page shows a chapter heading:
Return: CHAPTER_FOUND|PAGE_NUMBER

Otherwise: NONE

Examples:
61|350|380
62|381|420
64|450|475
65|476|490
NONE

RESPONSE:"""
                                }
                            ]
                        )
                        
                        response = llm.invoke([message])
                        response_text = response.content.strip()
                        
                    except Exception as e:
                        error_msg = str(e)
                        if "rate_limit" in error_msg.lower() or "429" in error_msg:
                            retry_count += 1
                            wait_time = 5 * retry_count  # Exponential backoff: 5s, 10s, 15s
                            print(f"  ⚠ Rate limit hit on page {img_data['page_num']}, waiting {wait_time}s... (retry {retry_count}/{max_retries})")
                            time.sleep(wait_time)
                        else:
                            print(f"  ✗ Error analyzing page {img_data['page_num']}: {e}")
                            break
                
                if response_text is None:
                    print(f"  ✗ Failed to analyze page {img_data['page_num']} after {max_retries} retries")
                    if img_data['temp_file'].exists():
                        img_data['temp_file'].unlink()
                    continue
                
                try:
                    
                    print(f"  Page {img_data['page_num']} - LLM: {response_text}")
                    
                    # Whitelist - Only chapters 61, 62, 64, 65 (NO 42!)
                    ALLOWED_CHAPTERS = ['61', '62', '64', '65']
                    
                    # Parse response
                    if response_text != "NONE":
                        if "|" in response_text:
                            for line in response_text.split('\n'):
                                line = line.strip()
                                if '|' in line:
                                    parts = line.split('|')
                                    if parts[0] == "CHAPTER_FOUND":
                                        # Chapter gefunden, füge nächste 30 Seiten hinzu
                                        start = int(parts[1])
                                        for p in range(start, min(start + 30, total_pages + 1)):
                                            relevant_pages.append(p)
                                    else:
                                        # TOC-Eintrag mit Range
                                        try:
                                            chapter = parts[0].strip()
                                            
                                            # FILTER: Nur erlaubte Kapitel (ohne 42!)
                                            if chapter not in ALLOWED_CHAPTERS:
                                                print(f"    ⚠ Skipping Chapter {chapter} (not in whitelist)")
                                                continue
                                            
                                            start_page = int(parts[1].strip())
                                            end_page = int(parts[2].strip()) if len(parts) > 2 and parts[2].strip().isdigit() else start_page + 30
                                            
                                            print(f"    ✓ Found Chapter {chapter}: Pages {start_page}-{end_page}")
                                            
                                            for p in range(start_page, min(end_page + 1, total_pages + 1)):
                                                relevant_pages.append(p)
                                        except:
                                            pass
                    
                    # Cleanup temp file
                    if img_data['temp_file'].exists():
                        img_data['temp_file'].unlink()
                        
                except Exception as e:
                    print(f"  ✗ Error parsing response for page {img_data['page_num']}: {e}")
                    if img_data['temp_file'].exists():
                        img_data['temp_file'].unlink()
                    continue
            
            # Rate limiting zwischen Batches (wichtig!)
            print(f"  Waiting 5 seconds before next batch...")
            time.sleep(5)
        
        # Duplikate entfernen und sortieren
        relevant_pages = sorted(list(set(relevant_pages)))
        
        print(f"\n{'='*60}")
        print(f"FOUND {len(relevant_pages)} RELEVANT PAGES")
        if relevant_pages:
            print(f"Page ranges: {relevant_pages[:10]}...{relevant_pages[-10:] if len(relevant_pages) > 10 else ''}")
        print(f"{'='*60}\n")
        
        return {
            "pdf_path": pdf_path,
            "relevant_pages": relevant_pages,
            "pages_to_process": relevant_pages,
            "total_pages": len(relevant_pages)
        }
        
    except Exception as e:
        error = f"Error finding relevant pages: {e}"
        print(f"✗ {error}")
        import traceback
        traceback.print_exc()
        return {"errors": [error]}


def get_next_page(state: ExtractionState) -> dict:
    """Get next page to process"""
    pages = state["pages_to_process"]
    
    if pages:
        next_page = pages[0]
        remaining = pages[1:]
        
        print(f"\n{'='*60}")
        print(f"Processing Page {next_page} ({len(remaining)} remaining)")
        print(f"{'='*60}")
        
        return {
            "current_page": next_page,
            "pages_to_process": remaining,
            "temp_image": None,
            "image_data": None,
            "csv_text": None
        }
    else:
        print(f"\n{'='*60}")
        print("No more pages to process")
        print(f"{'='*60}")
        return {
            "current_page": None
        }

def convert_to_image(state: ExtractionState) -> dict:
    """Convert PDF page to image"""
    page_num = state["current_page"]
    
    # Verwende heruntergeladenes PDF oder Fallback auf statischen Pfad
    current_pdf_path = state.get("pdf_path") or pdf_path
    
    try:
        print(f"  Converting page {page_num} to image...")
        print(f"  Using PDF: {current_pdf_path}")
        images = convert_from_path(
            str(current_pdf_path),
            first_page=page_num,
            last_page=page_num,
            dpi=300,
            poppler_path=POPPLER_PATH
        )
        
        temp_file = BASEPATH / f"temp_page{page_num}.png"
        images[0].save(temp_file)
        
        print(f"  ✓ Image saved")
        return {"temp_image": temp_file}
        
    except Exception as e:
        error = f"Page {page_num} conversion error: {e}"
        print(f"  ✗ {error}")
        return {
            "temp_image": None,
            "errors": [error]
        }

def encode_image(state: ExtractionState) -> dict:
    """Encode image to base64"""
    temp_file = state.get("temp_image")
    
    if not temp_file or not temp_file.exists():
        return {"image_data": None}
    
    try:
        print(f"  Encoding image...")
        with open(temp_file, "rb") as f:
            image_data = base64.b64encode(f.read()).decode()
        
        print(f"  ✓ Image encoded")
        return {"image_data": image_data}
        
    except Exception as e:
        error = f"Encoding error: {e}"
        print(f"  ✗ {error}")
        return {
            "image_data": None,
            "errors": [error]
        }

def extract_with_claude(state: ExtractionState) -> dict:
    """Call Claude Vision API - WITH LANGSMITH TRACKING"""
    image_data = state.get("image_data")
    
    if not image_data:
        return {"csv_text": None}
    
    try:
        print(f"  Calling Claude Vision API...")
        
        # LangChain ChatAnthropic - using config
        llm = get_llm(MODEL)
        
        # Message im LangChain-Format mit Image
        message = HumanMessage(
            content=[
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/png;base64,{image_data}"
                    }
                },
                {
                    "type": "text",
                    "text": """Extract customs tariff table as pipe-delimited format.

Format: CN_code|Description|Duty_rate|Unit

Use PIPE (|) as separator, NOT comma!

Rules:
- Each HS code = separate row
- Skip table headers
- Return ONLY the data

Example:
6401|Waterproof footwear with outer soles, uppers of rubber|17|pa
6401 10 00|Footwear incorporating protective metal toecap|17|pa"""
                }
            ]
        )
        
        # LLM Call - wird automatisch von LangSmith getrackt!
        response = llm.invoke([message])
        
        print(f"  ✓ Data extracted from Claude")
        # Token-Info erscheint automatisch in LangSmith!
        
        return {"csv_text": response.content}
        
    except Exception as e:
        error = f"Claude API error: {e}"
        print(f"  ✗ {error}")
        return {
            "csv_text": None,
            "errors": [error]
        }

def parse_csv(state: ExtractionState) -> dict:
    """Parse CSV response and filter out non-table content"""
    csv_text = state.get("csv_text")
    page_num = state["current_page"]
    
    if not csv_text:
        print(f"  ⚠ No CSV text to parse")
        return {}
    
    # Check if LLM says there's no table
    if "no customs tariff table" in csv_text.lower() or "no table" in csv_text.lower():
        print(f"  ⚠ Page {page_num}: No tariff table found - skipping")
        return {}
    
    try:
        print(f"  Parsing pipe-delimited data...")
        
        # Bereinige den Text: Entferne einleitende Zeilen ohne Pipe-Delimiter
        lines = csv_text.strip().split('\n')
        cleaned_lines = []
        
        for line in lines:
            # Nur Zeilen behalten, die mindestens ein Pipe (|) enthalten
            if '|' in line:
                cleaned_lines.append(line)
        
        # Wenn keine validen Zeilen gefunden wurden
        if not cleaned_lines:
            print(f"  ⚠ Page {page_num}: No valid pipe-delimited data found - skipping")
            return {}
        
        cleaned_text = '\n'.join(cleaned_lines)
        
        df = pd.read_csv(
            StringIO(cleaned_text),
            sep='|',
            names=['CN_code', 'Description', 'Duty_rate', 'Unit'],
            engine='python'
        )
        
        # Entferne leere Zeilen
        df = df.dropna(how='all')
        
        # Entferne Zeilen wo CN_code leer ist
        df = df[df['CN_code'].notna() & (df['CN_code'].astype(str).str.strip() != '')]
        
        # Wenn DataFrame leer ist nach Bereinigung, überspringe
        if len(df) == 0:
            print(f"  ⚠ Page {page_num}: No valid data after cleaning - skipping")
            return {}
        
        df['page'] = page_num
        
        print(f"  ✓ Extracted {len(df)} rows")
        
        return {"all_dataframes": [df]}
        
    except Exception as e:
        error = f"CSV parsing error: {e}"
        print(f"  ✗ {error}")
        return {"errors": [error]}

def cleanup(state: ExtractionState) -> dict:
    """Cleanup temporary files"""
    temp_file = state.get("temp_image")
    
    if temp_file and temp_file.exists():
        try:
            temp_file.unlink()
        except:
            pass
    
    # Rate limiting
    time.sleep(1)
    
    return {}

def cleanup_driver(state: ExtractionState) -> dict:
    """Closes the browser driver"""
    print("\nClosing browser...")
    
    driver = state.get("driver")
    if driver:
        try:
            driver.quit()
            print("✓ Browser closed")
        except:
            pass
    
    return {}

def categorize_hs_code(hs_code):
    """Determine category based on HS code"""
    if pd.isna(hs_code):
        return "UNKNOWN"
    
    hs_str = str(hs_code).strip()
    
    # Extract first 2 digits
    if len(hs_str) >= 2:
        chapter = hs_str[:2]
        
        if chapter == '61' or chapter == '62':
            return "APPAREL"
        elif chapter == '64':
            return "FOOTWEAR"
        elif chapter == '65':
            return "ACCESSORIES"
    
    return "UNKNOWN"


def save_results(state: ExtractionState) -> dict:
    """Save final results with date and category columns"""
    print(f"\n{'='*60}")
    print(f"FINAL RESULTS")
    print(f"{'='*60}")
    
    if state["all_dataframes"]:
        final = pd.concat(state["all_dataframes"], ignore_index=True)
        
        print(f"Total rows: {len(final)}")
        print(f"Successful pages: {len(state['all_dataframes'])}/{state['total_pages']}")
        
        if state["errors"]:
            print(f"\nErrors: {len(state['errors'])}")
            for error in state["errors"]:
                print(f"  - {error}")
        
        # Add date column
        from datetime import datetime
        current_date = datetime.now().strftime("%Y-%m-%d")
        final['Date'] = current_date
        
        # Rename CN_code to HS_Code
        if 'CN_code' in final.columns:
            final = final.rename(columns={'CN_code': 'HS_Code'})
        
        # Add category column based on HS code
        final['Category'] = final['HS_Code'].apply(categorize_hs_code)
        
        # Reorder columns: Date, Category, HS_Code, Description, Duty_rate, Unit, page
        column_order = ['Date', 'Category', 'HS_Code', 'Description', 'Duty_rate', 'Unit', 'page']
        # Only include columns that exist
        column_order = [col for col in column_order if col in final.columns]
        final = final[column_order]
        
        print(f"\nPreview:")
        print(final.head(20))
        
        print(f"\nCategory breakdown:")
        print(final['Category'].value_counts())
        
        # Determine output directory based on Eval_state
        if Eval_state:
            output_dir = EVAL_DIR
        else:
            output_dir = DATA_DIR
        
        # Create filename with timestamp and model
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filename = f"eu_tariff_data_{MODEL}_{timestamp}.xlsx"
        output_path = output_dir / filename
        
        final.to_excel(output_path, index=False)
        print(f"\n✓ Saved to {output_path}")
        
    else:
        print("\n✗ No data extracted")
    
    print(f"{'='*60}")
    
    return {}

# ==========================================
# ROUTING 
# ==========================================

def should_continue(state: ExtractionState) -> str:
    """Decide whether to continue processing or end"""
    current = state.get("current_page")
    
    print(f"  [Router] Current page: {current}")
    
    if current is None:
        print(f"  [Router] → Going to SAVE")
        return "save"
    else:
        print(f"  [Router] → Going to CONVERT")
        return "convert"

# ==========================================
# GRAPH DEFINITION
# ==========================================

def create_extraction_graph():
    """Create LangGraph workflow"""
    
    workflow = StateGraph(ExtractionState)
    
    # Add nodes
    workflow.add_node("scrape_website", scrape_website_node)
    workflow.add_node("close_popup", close_popup_node)
    workflow.add_node("extract_download_link", extract_download_link_node)
    workflow.add_node("download_pdf", download_pdf_node)
    workflow.add_node("find_relevant_pages", find_relevant_pages_node)
    workflow.add_node("get_next_page", get_next_page)
    workflow.add_node("convert", convert_to_image)
    workflow.add_node("encode", encode_image)
    workflow.add_node("extract", extract_with_claude)
    workflow.add_node("parse", parse_csv)
    workflow.add_node("cleanup", cleanup)
    workflow.add_node("save", save_results)
    workflow.add_node("cleanup_driver", cleanup_driver)
    
    # Define edges
    workflow.set_entry_point("scrape_website")
    workflow.add_edge("scrape_website", "close_popup")
    workflow.add_edge("close_popup", "extract_download_link")
    workflow.add_edge("extract_download_link", "download_pdf")
    workflow.add_edge("download_pdf", "find_relevant_pages")
    workflow.add_edge("find_relevant_pages", "get_next_page")
    
    workflow.add_conditional_edges(
        "get_next_page",
        should_continue,
        {
            "convert": "convert",
            "save": "save"
        }
    )
    
    workflow.add_edge("convert", "encode")
    workflow.add_edge("encode", "extract")
    workflow.add_edge("extract", "parse")
    workflow.add_edge("parse", "cleanup")
    workflow.add_edge("cleanup", "get_next_page")
    workflow.add_edge("save", "cleanup_driver")
    workflow.add_edge("cleanup_driver", END)
    
    return workflow.compile()

# ==========================================
# MAIN EXECUTION
# ==========================================

if __name__ == "__main__":
    print("="*60)
    print("CLAUDE VISION TABLE EXTRACTION WITH LANGGRAPH")
    print("="*60)
    
    # Initial state
    initial_state = {
        "url": EU_URL,
        "driver": None,
        "html_content": "",
        "pdf_download_link": "",
        "pdf_path": None,
        "relevant_pages": [],
        "pages_to_process": [],  # Wird von find_relevant_pages_node gefüllt
        "current_page": None,
        "all_dataframes": [],
        "errors": [],
        "total_pages": 0,
        "temp_image": None,
        "image_data": None,
        "csv_text": None
    }
    
    # Create and run graph
    app = create_extraction_graph()
    
    try:
        final_state = app.invoke(
            initial_state,
            config={"recursion_limit": 500}  # Erhöhe Limit für viele Seiten
        )

        # Optional: Als Mermaid-Code speichern
        mermaid_code = app.get_graph().draw_mermaid_png(output_file_path=BASEPATH / "eu_workflow_diagram.png")
      
        print("\n✓ Workflow completed!")
        
    except Exception as e:
        print(f"\n✗ Workflow failed: {e}")
        import traceback
        traceback.print_exc()