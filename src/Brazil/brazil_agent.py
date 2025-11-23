import pandas as pd
from pathlib import Path
import time
from io import StringIO
from pdf2image import convert_from_path
import base64
import os
from dotenv import load_dotenv
from anthropic import Anthropic
from src.utils.paths import ROOT, CONFIG_DIR, DATA_DIR, BIN_DIR, ENV_FILE



from langgraph.graph import StateGraph, END
from typing import TypedDict, List, Optional, Annotated
from operator import add


# ==========================================
# CONFIGURATION
# ==========================================

BASEPATH = ROOT
excel_path = DATA_DIR / "brazil_agent_output.xlsx"

# Load environment
dotenv_path = ENV_FILE
load_dotenv(dotenv_path=dotenv_path)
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


def navigate_to_webpage(ExtractionState):
    






