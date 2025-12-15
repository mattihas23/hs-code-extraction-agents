import requests
import sys
from pathlib import Path
import re
from bs4 import BeautifulSoup
import pandas as pd

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from src.utils.paths import VALIDATION_DATA_DIR

path = "https://publications.europa.eu/resource/cellar/bb24a915-9729-11ef-a130-01aa75ed71a1.0004.03/DOC_1"


def download_html_from_url(url, output_file):
    """
    Download HTML content from URL and save as TXT file
    
    Args:
        url: URL to download from
        output_file: Path where to save the HTML content
    
    Returns:
        True if successful, False otherwise
    """
    print(f"Downloading HTML from: {url}")
    
    try:
        response = requests.get(url, timeout=60)
        response.raise_for_status()
        html_content = response.text
        
        print(f"✓ Downloaded {len(html_content)} characters")
        
        # Save to file
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        print(f"✓ Saved HTML to {output_file}")
        return True
        
    except Exception as e:
        print(f"✗ Error downloading HTML: {e}")
        import traceback
        traceback.print_exc()
        return False


def extract_specific_tables_to_excel(html_file, output_file, target_table_numbers=[68, 69, 71, 72]):
    """
    Extract specific table numbers from HTML file and save as Excel file
    
    Args:
        html_file: Path to HTML file containing the tables
        output_file: Path where to save the Excel file
        target_table_numbers: List of table numbers (not chapters!) to extract
    
    Returns:
        True if successful, False otherwise
    """
    print(f"\nReading HTML from: {html_file}")
    print(f"Target tables: {target_table_numbers}")
    
    try:
        # Read HTML file
        with open(html_file, 'r', encoding='utf-8') as f:
            html_content = f.read()
        
        print(f"✓ HTML loaded ({len(html_content)} characters)")
        
        # Parse HTML
        soup = BeautifulSoup(html_content, "html.parser")
        
        # Find ALL tables with class 'oj-table'
        tables = soup.find_all('table', class_='oj-table')
        print(f"✓ Found {len(tables)} tables total")
        
        # Collect data for each target table
        tables_data = {}
        
        # Process only the target tables
        for table_num in target_table_numbers:
            table_idx = table_num - 1  # Convert to 0-based index
            
            if table_idx >= len(tables):
                print(f"⚠ Table {table_num} not found (only {len(tables)} tables exist)")
                continue
            
            table = tables[table_idx]
            print(f"✓ Processing table {table_num}")
            
            # Try to find chapter information before this table
            chapter_info = ""
            prev_element = table.find_previous('p', class_='oj-ti-grseq-1')
            if prev_element:
                text = prev_element.get_text(strip=True)
                if 'KAPITEL' in text:
                    chapter_info = text
            
            # Find all rows in this table
            rows = table.find_all('tr', class_='oj-table')
            table_data = []
            
            for row in rows:
                cells = row.find_all('td', class_='oj-table')
                
                if len(cells) < 2:
                    continue
                
                # Extract columns (handle different column counts)
                col1 = cells[0].get_text(strip=True)  # KN-Code
                col2 = cells[1].get_text(strip=True) if len(cells) > 1 else ""  # Description
                col3 = cells[2].get_text(strip=True) if len(cells) > 2 else ""  # Tariff
                col4 = cells[3].get_text(strip=True) if len(cells) > 3 else ""  # Unit
                
                # Skip header rows
                if col1 in ['KN-Code', '1', '2', '3', '4'] or 'Warenbezeichnung' in col2:
                    continue
                
                # Clean up superscripts and links from tariff column
                col3 = re.sub(r'\(\d+\)', '', col3).strip()  # Remove footnote references
                
                # Clean up HTML entities and superscripts from unit column
                col4 = col4.replace('³', '3').replace('²', '2').strip()
                
                # Skip completely empty rows
                if not col1 and not col2:
                    continue
                
                # Skip rows without HS_Code
                if not col1:
                    continue
                
                # Add to data
                table_data.append({
                    'HS_Code': col1,
                    'Description': col2,
                    'Zollsatz': col3,
                    'Maßeinheit': col4
                })
            
            if table_data:
                tables_data[table_num] = {
                    'data': table_data,
                    'chapter_info': chapter_info
                }
                print(f"  → Extracted {len(table_data)} rows from table {table_num}")
        
        if not tables_data:
            print("✗ No data found for the specified tables")
            return False
        
        # Save to Excel with multiple sheets
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
            # Create combined sheet
            all_data = []
            for table_num in sorted(tables_data.keys()):
                for row in tables_data[table_num]['data']:
                    row_copy = row.copy()
                    row_copy['Table_Number'] = table_num
                    row_copy['Chapter_Info'] = tables_data[table_num]['chapter_info']
                    all_data.append(row_copy)
            
            df_all = pd.DataFrame(all_data)
            # Reorder columns
            df_all = df_all[['Table_Number', 'Chapter_Info', 'HS_Code', 'Description', 'Zollsatz', 'Maßeinheit']]
            df_all.to_excel(writer, sheet_name='All Tables', index=False)
            
            # Save each table separately
            for table_num in sorted(tables_data.keys()):
                df = pd.DataFrame(tables_data[table_num]['data'])
                sheet_name = f'Table {table_num}'
                df.to_excel(writer, sheet_name=sheet_name, index=False)
                print(f"  → Sheet '{sheet_name}': {len(df)} rows")
        
        print(f"\n✓ Saved to Excel: {output_file}")
        print(f"  Total tables extracted: {len(tables_data)}")
        print(f"  Total rows: {len(all_data)}")
        return True
        
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


# Main execution
if __name__ == "__main__":
    print("="*60)
    print("EU TARIFF DATA EXTRACTION")
    print("="*60)
    
    html_file = VALIDATION_DATA_DIR / "eu_validation_html.txt"
    
    # Step 1: Download HTML if not exists
    if not html_file.exists():
        print("\nStep 1: Downloading HTML from URL...")
        success = download_html_from_url(path, html_file)
        
        if not success:
            print(f"\n{'='*60}")
            print(f"DOWNLOAD FAILED")
            print(f"{'='*60}")
            sys.exit(1)
    else:
        print(f"\nStep 1: HTML file already exists: {html_file}")
    
    # Step 2: Extract specific tables to Excel
    print("\nStep 2: Extracting tables 68, 69, 71, 72 to Excel...")
    output_file = VALIDATION_DATA_DIR / "eu_validation.xlsx"
    
    success = extract_specific_tables_to_excel(html_file, output_file, target_table_numbers=[68, 69, 71, 72])
    
    if success:
        print(f"\n{'='*60}")
        print(f"EXTRACTION COMPLETE")
        print(f"{'='*60}")
        print(f"HTML file: {html_file}")
        print(f"Excel file: {output_file}")
    else:
        print(f"\n{'='*60}")
        print(f"EXTRACTION FAILED")
        print(f"{'='*60}")
        sys.exit(1)
