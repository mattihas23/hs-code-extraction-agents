from bs4 import BeautifulSoup
import requests
import pandas as pd
import sys
from pathlib import Path
import re

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from src.utils.paths import VALIDATION_DATA_DIR


path_1 = "https://publications.europa.eu/resource/cellar/bb24a915-9729-11ef-a130-01aa75ed71a1.0004.03/DOC_1"


def extract_chapters_from_url(url, target_chapters=[64, 61, 62, 65]):
    """
    Extract specific chapters from EU Tariff URL
    
    Args:
        url: URL to EU tariff document
        target_chapters: List of chapter numbers to extract
    
    Returns:
        DataFrame with extracted data
    """
    print(f"Fetching HTML from: {url}")
    
    try:
        # Fetch HTML
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        html_content = response.text
        
        print(f"✓ HTML fetched ({len(html_content)} characters)")
        
        # Parse with BeautifulSoup
        soup = BeautifulSoup(html_content, "html.parser")
        
        # Find all table rows
        rows = soup.find_all('tr', class_='oj-table')
        print(f"✓ Found {len(rows)} table rows")
        
        # Extract data
        all_data = []
        current_chapter = None
        current_hs_code = None
        
        for row in rows:
            cells = row.find_all('td', class_='oj-table')
            
            if len(cells) < 2:
                continue
            
            # First column (HS Code or Chapter heading)
            first_col = cells[0].get_text(strip=True)
            
            # Second column (Description)
            second_col = cells[1].get_text(strip=True)
            
            # Check if this is a chapter heading
            chapter_match = re.search(r'KAPITEL\s+(\d+)', first_col, re.IGNORECASE)
            if chapter_match:
                chapter_num = int(chapter_match.group(1))
                
                # Only process target chapters
                if chapter_num in target_chapters:
                    current_chapter = chapter_num
                    print(f"✓ Found Chapter {current_chapter}: {second_col[:60]}...")
                else:
                    current_chapter = None  # Skip other chapters
                
                continue
            
            # Skip if not in target chapter
            if current_chapter is None:
                continue
            
            # Extract HS Code (format: digits with spaces)
            # Examples: "64 01 10 00", "6401 10 00", etc.
            hs_match = re.search(r'\d{2,4}\s*\d{2}\s*\d{2}(?:\s*\d{2})?', first_col)
            
            if hs_match:
                # New HS Code found
                current_hs_code = hs_match.group().replace(' ', '')
                
                # Normalize to 8 digits if needed
                if len(current_hs_code) == 6:
                    current_hs_code = current_hs_code + '00'
                elif len(current_hs_code) == 4:
                    current_hs_code = current_hs_code + '0000'
            
            # Add entry if we have both HS code and description
            if current_hs_code and second_col and second_col.strip():
                # Count hierarchy level (leading dashes)
                level_match = re.match(r'^(–+|\-+)', second_col)
                level = len(level_match.group(1)) if level_match else 0
                
                all_data.append({
                    'Chapter': current_chapter,
                    'HS_Code': current_hs_code,
                    'Description': second_col,
                    'Hierarchy_Level': level
                })
        
        # Create DataFrame
        df = pd.DataFrame(all_data)
        
        print(f"\n{'='*60}")
        print(f"EXTRACTION SUMMARY")
        print(f"{'='*60}")
        print(f"Total entries: {len(df)}")
        
        if len(df) > 0:
            print(f"\nBy Chapter:")
            chapter_counts = df.groupby('Chapter').size()
            for chapter, count in chapter_counts.items():
                print(f"  Chapter {chapter}: {count} entries")
            
            print(f"\nUnique HS Codes:")
            for chapter in target_chapters:
                chapter_df = df[df['Chapter'] == chapter]
                if len(chapter_df) > 0:
                    unique_codes = chapter_df['HS_Code'].nunique()
                    print(f"  Chapter {chapter}: {unique_codes} unique codes")
        
        print(f"{'='*60}\n")
        
        return df, html_content
        
    except Exception as e:
        print(f"✗ Error extracting data: {e}")
        import traceback
        traceback.print_exc()
        return pd.DataFrame(), None


# Execute extraction
print("Starting extraction of Chapters 64, 61, 62, 65...")
df, html_content = extract_chapters_from_url(path_1, target_chapters=[64, 61, 62, 65])

# Save HTML content to TXT (for debugging)
if html_content:
    html_output_file = VALIDATION_DATA_DIR / "eu_validation_html.txt"
    with open(html_output_file, 'w', encoding='utf-8') as f:
        f.write(html_content)
    print(f"✓ Saved HTML content to {html_output_file}")

# Save extracted data
if len(df) > 0:
    # Save as Excel
    excel_output_file = VALIDATION_DATA_DIR / "eu_chapters_64_61_62_65.xlsx"
    df.to_excel(excel_output_file, index=False, engine='openpyxl')
    print(f"✓ Saved {len(df)} entries to {excel_output_file}")
    
    # Save as CSV (backup)
    csv_output_file = VALIDATION_DATA_DIR / "eu_chapters_64_61_62_65.csv"
    df.to_csv(csv_output_file, index=False, encoding='utf-8')
    print(f"✓ Saved CSV backup to {csv_output_file}")
    
    # Save separate files per chapter
    for chapter in [64, 61, 62, 65]:
        chapter_df = df[df['Chapter'] == chapter]
        if len(chapter_df) > 0:
            chapter_file = VALIDATION_DATA_DIR / f"eu_chapter_{chapter}.xlsx"
            chapter_df.to_excel(chapter_file, index=False, engine='openpyxl')
            print(f"✓ Saved Chapter {chapter}: {len(chapter_df)} entries to {chapter_file}")
    
    # Display preview
    print(f"\n{'='*60}")
    print(f"DATA PREVIEW (First 20 entries)")
    print(f"{'='*60}")
    print(df.head(20).to_string(index=False))
    
    # Display statistics
    print(f"\n{'='*60}")
    print(f"DETAILED STATISTICS")
    print(f"{'='*60}")
    
    for chapter in [64, 61, 62, 65]:
        chapter_df = df[df['Chapter'] == chapter]
        if len(chapter_df) > 0:
            print(f"\n📦 CHAPTER {chapter}")
            print(f"   Total entries: {len(chapter_df)}")
            print(f"   Unique HS Codes: {chapter_df['HS_Code'].nunique()}")
            print(f"   Sample HS Codes: {', '.join(chapter_df['HS_Code'].unique()[:5])}")
            
            # Show hierarchy levels
            level_counts = chapter_df['Hierarchy_Level'].value_counts().sort_index()
            print(f"   Hierarchy levels:")
            for level, count in level_counts.items():
                indent = "     " + "  " * level
                print(f"{indent}Level {level}: {count} entries")
    
else:
    print("\n⚠️ No data extracted!")
    print("This could mean:")
    print("  1. The HTML structure is different than expected")
    print("  2. The chapters are not present in the document")
    print("  3. The class names have changed")
    print("\nCheck the saved HTML file for manual inspection.")

print(f"\n{'='*60}")
print(f"EXTRACTION COMPLETE")
print(f"{'='*60}")


