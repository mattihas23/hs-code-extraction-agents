import ollama
import time

def find_all_footwear_links(links_list: list, model: str = 'mistral') -> list:
    """
    Find ALL footwear links (kann mehrere sein).
    
    Returns:
        list: All URLs about footwear
    """
    
    context = "\n".join(links_list)
    
    print(f"📋 Checking {len(links_list)} links...")
    
    prompt = f"""Analyze these links from a Swiss customs website.

Task: Identify ALL links related to FOOTWEAR (shoes, boots, Schuhe, Fussbekleidung, Kapitel 64).

Instructions:
- Look for keywords: Schuhe, footwear, boots, Kapitel 64, HS code 64
- Return ONLY the URLs (part after "->")
- Put each URL on a new line
- NO explanations, NO numbering

Links:
{context}

Footwear URLs (one per line):"""
    
    # ⏱️ START TIMER
    print("⏳ Asking LLM...")
    start_time = time.time()
    
    response = ollama.chat(
        model=model,
        messages=[{'role': 'user', 'content': prompt}]
    )
    
    # ⏱️ STOP TIMER
    end_time = time.time()
    elapsed = end_time - start_time
    
    answer = response['message']['content'].strip()
    
    # Parse URLs from response
    urls = []
    for line in answer.split('\n'):
        line = line.strip()
        if line and ('http' in line or '/' in line):
            # Clean up
            if '->' in line:
                line = line.split('->')[-1].strip()
            # Remove prefixes like "1.", "URL:", etc
            import re
            line = re.sub(r'^\d+[\.\)]\s*', '', line)
            line = line.replace('URL:', '').strip()
            
            if line:
                urls.append(line)
    
    # ✅ RESULTS WITH TIMING
    print(f"✅ Found {len(urls)} footwear URL(s)")
    print(f"⏱️  Response time: {elapsed:.2f} seconds")
    
    return urls


# Test
if __name__ == "__main__":
    print("="*60)
    print("FOOTWEAR LINK FINDER")
    print("="*60)
    
    links = [
        '64 -> https://www.bazg.admin.ch/.../64_schuhe.pdf',
        '64. Schuhe, Gamaschen -> /dam/.../64_schuhe.pdf',
        '71. Perlen -> /dam/.../71_perlen.pdf'
    ]
    
    # Run with timing
    footwear_urls = find_all_footwear_links(links)
    
    # Print results
    print("\n" + "="*60)
    print("RESULTS:")
    print("="*60)
    for i, url in enumerate(footwear_urls, 1):
        print(f"{i}. {url}")
    print("="*60)