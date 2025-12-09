import pandas as pd
from pathlib import Path
import time
from io import StringIO
from pdf2image import convert_from_path
import base64
import os
from dotenv import load_dotenv
from anthropic import Anthropic
#from src.utils.paths import ROOT, CONFIG_DIR, DATA_DIR, BIN_DIR, ENV_FILE
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage
import sys
from pathlib import Path

from langgraph.graph import StateGraph, END
from typing import TypedDict, List, Optional, Annotated
from operator import add

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from config.llm_config import get_llm

#import the directories
from src.utils.paths import ENV_FILE, EVAL_DIR, DATA_DIR, LS_EU

#Eval state yes or no
Eval_state = False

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
excel_path = EVAL_DIR/ "eu_tariff_data.xlsx"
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
    
    try:
        print(f"  Converting page {page_num} to image...")
        images = convert_from_path(
            str(pdf_path),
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
        
        # LangChain ChatAnthropic statt direktem Anthropic
        llm = ChatAnthropic(
            model="claude-3-5-haiku-20241022",
            max_tokens=4000,
            anthropic_api_key=api_key
        )
        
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
    """Parse CSV response"""
    csv_text = state.get("csv_text")
    page_num = state["current_page"]
    
    if not csv_text:
        return {}
    
    try:
        print(f"  Parsing pipe-delimited data...")
        
        df = pd.read_csv(
            StringIO(csv_text),
            sep='|',
            names=['CN_code', 'Description', 'Duty_rate', 'Unit'],
            engine='python'
        )
        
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

def save_results(state: ExtractionState) -> dict:
    """Save final results"""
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
        
        print(f"\nPreview:")
        print(final.head(20))
        
        final.to_excel(excel_path, index=False)
        print(f"\n✓ Saved to {excel_path}")
        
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
    workflow.add_node("get_next_page", get_next_page)
    workflow.add_node("convert", convert_to_image)
    workflow.add_node("encode", encode_image)
    workflow.add_node("extract", extract_with_claude)
    workflow.add_node("parse", parse_csv)
    workflow.add_node("cleanup", cleanup)
    workflow.add_node("save", save_results)
    
    # Define edges
    workflow.set_entry_point("get_next_page")
    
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
    workflow.add_edge("save", END)
    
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
        "pages_to_process": list(range(463, 468)),  # Pages 463-467
        "current_page": None,
        "all_dataframes": [],
        "errors": [],
        "total_pages": 5,
        "temp_image": None,
        "image_data": None,
        "csv_text": None
    }
    
    # Create and run graph
    app = create_extraction_graph()
    
    try:
        final_state = app.invoke(
            initial_state,
            config={"recursion_limit": 50}  # Erhöhe Limit als Sicherheit
        )

        # Optional: Als Mermaid-Code speichern
        mermaid_code = app.get_graph().draw_mermaid_png(output_file_path=BASEPATH / "eu_workflow_diagram.png")
      
        print("\n✓ Workflow completed!")
        
    except Exception as e:
        print(f"\n✗ Workflow failed: {e}")
        import traceback
        traceback.print_exc()