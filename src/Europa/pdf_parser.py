import pdfplumber
from pathlib import Path
import re
from collections import Counter


BASEPATH = Path(__file__).resolve().parent

pdf_path = BASEPATH / "OJ_L_202402522_EN_TXT.pdf"



def ultra_fast_search(pdf_path, keywords, top_n=10, min_score=5):
    """
    Ultra-schnelle Variante mit regex
    """
    
    # Compile regex pattern (nur einmal!)
    pattern = re.compile('|'.join(re.escape(kw.lower()) for kw in keywords))
    
    page_scores = Counter()
    
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            text = (page.extract_text() or "").lower()
            
            # Finde ALLE matches auf einmal
            matches = pattern.findall(text)
            
            if matches:
                page_scores[i] = len(matches)
            
            if i % 100 == 0:
                print(f"  {i}/{len(pdf.pages)}...")
    
    # Top N über min_score
    top_pages = [
        (page, score) 
        for page, score in page_scores.most_common(top_n)
        if score >= min_score
    ]
    
    print(f"\nTop {len(top_pages)} pages (min score: {min_score}):")
    for page, score in top_pages:
        print(f"  Page {page:4d}: {score:3d} matches")
    
    return [p for p, _ in top_pages]

# USAGE
keywords = ["footwear", "6401", "chapter 64", "tariff", "duty"]

top_pages = ultra_fast_search(
    pdf_path, 
    keywords, 
    top_n=15,
    min_score=5  # Mindestens 5 Treffer
)

results = ultra_fast_search(pdf_path, keywords)

print(f"\n✓ Found {len(results)} relevant pages:")
for r in results[:20]:
    print(f"  Page {r['page']}: {', '.join(r['matches'])}")