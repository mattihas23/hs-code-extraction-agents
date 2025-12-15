from bs4 import BeautifulSoup
import requests
import pandas as pd
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from src.utils.paths import VALIDATION_DATA_DIR


path_1 = "https://publications.europa.eu/resource/cellar/bb24a915-9729-11ef-a130-01aa75ed71a1.0004.03/DOC_1"


def extract_tables_from_url(url):
    """Extract all tables from URL and return as list of DataFrames"""
    print(f"Fetching HTML from: {url}")
    
    try:
        # Fetch HTML
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        html_content = response.text
        
        print(f"✓ HTML fetched ({len(html_content)} characters)")
        
        # Extract tables using pandas
        tables = pd.read_html(html_content)
        
        print(f"✓ Found {len(tables)} tables")
        
        # Also parse with BeautifulSoup for additional analysis
        soup = BeautifulSoup(html_content, "html.parser")
        html_tables = soup.find_all("table")

        
        print(f"✓ BeautifulSoup found {len(html_tables)} table elements")
        
        return tables, html_content
        
    except Exception as e:
        print(f"✗ Error extracting tables: {e}")
        return [], None


# Extract tables
tables, html_content = extract_tables_from_url(path_1)

# Save HTML content to TXT
if html_content:
    html_output_file = VALIDATION_DATA_DIR / "eu_validation_html.txt"
    with open(html_output_file, 'w', encoding='utf-8') as f:
        f.write(html_content)
    print(f"\n✓ Saved HTML content to {html_output_file}")
    print(f"  HTML size: {len(html_content)} characters")

if tables:
    print(f"\n{'='*60}")
    print(f"TABLE SUMMARY")
    print(f"{'='*60}")
    
    # Prepare text output
    output_text = []
    output_text.append("="*80)
    output_text.append(f"EU VALIDATION DATA - EXTRACTED TABLES")
    output_text.append(f"Source: {path_1}")
    output_text.append(f"Extraction Date: {pd.Timestamp.now()}")
    output_text.append(f"Total Tables Found: {len(tables)}")
    output_text.append("="*80)
    output_text.append("\n")
    
    for idx, df in enumerate(tables):
        print(f"\nTable {idx + 1}:")
        print(f"  Rows: {len(df)}")
        print(f"  Columns: {len(df.columns)}")
        print(f"  Column names: {list(df.columns)}")
        print(f"  Preview (first 3 rows):")
        print(df.head(3))
        
        # Add to text output
        output_text.append(f"\n{'='*80}")
        output_text.append(f"TABLE {idx + 1}")
        output_text.append(f"{'='*80}")
        output_text.append(f"Rows: {len(df)}, Columns: {len(df.columns)}")
        output_text.append(f"Column names: {list(df.columns)}")
        output_text.append("-"*80)
        output_text.append(df.to_string(index=False))
        output_text.append("\n")
    
    # Save to TXT file
    output_file_txt = VALIDATION_DATA_DIR / "eu_validation_tables.txt"
    
    with open(output_file_txt, 'w', encoding='utf-8') as f:
        f.write('\n'.join(output_text))
    
    print(f"\n✓ Saved {len(tables)} tables to {output_file_txt}")
    
    # Extract specific table 87
    table_number = 87
    if len(tables) >= table_number:
        table_87 = tables[table_number - 1]  # Index is 0-based
        
        print(f"\n{'='*60}")
        print(f"EXTRACTING TABLE {table_number}")
        print(f"{'='*60}")
        print(f"Rows: {len(table_87)}")
        print(f"Columns: {len(table_87.columns)}")
        print(f"Column names: {list(table_87.columns)}")
        print(f"\nPreview:")
        print(table_87.head(10))
        
        # Save Table 87 to Excel
        output_file_excel = VALIDATION_DATA_DIR / f"eu_validation_table_{table_number}.xlsx"
        table_87.to_excel(output_file_excel, index=False)
        
        print(f"\n✓ Saved Table {table_number} to {output_file_excel}")
    else:
        print(f"\n⚠ Table {table_number} not found (only {len(tables)} tables available)")
    
else:
    print("\n✗ No tables found")
