


from typing import TypedDict, Annotated, Optional, List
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
from pydantic import BaseModel, Field, HttpUrl, field_validator
import json


class FootwearRow(BaseModel):
    """Single footwear product row from tariff table"""
    row_index: int = Field(..., description="Original DataFrame row index")
    description: Optional[str] = Field(None, description="Product description")
    hs_code: Optional[str] = Field(None, description="HS tariff code")
    tariff_rate: Optional[str] = Field(None, description="Tariff rate")
    url: Optional[HttpUrl] = Field(None, description="Detail page URL")

    
    class Config:
        extra = "forbid"
    


data = {
    "row_index": "3",
    "description": "Leather shoes for men",
    "hs_code": "6403.59",
    "tariff_rate": "8%",
    "url": "https://www.example.com/shoes/123",

    # Extra fields (funktionieren nur, wenn extra='allow' gesetzt ist)
    "descriptioin": "",     # bewusst falsch geschrieben
    "note": "Sample row",   # beliebiges Zusatzfeld
}

try:
    FootwearRow(**data)
except Exception as e:
    print(f"an exception occured {e}")