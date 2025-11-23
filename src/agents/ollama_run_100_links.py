import ollama
import time
import re

def find_all_footwear_links(links_list: list, model: str = 'llama3') -> list:
    """
    Find ALL footwear links (kann mehrere sein).
    
    Returns:
        list: All URLs about footwear
    """
    
    # ⏱️ START TIMER GANZ AM ANFANG
    start_time = time.time()
    
    # Format: one URL per line (no "->")
    context = "\n".join(links_list)
    
    print(f"📋 Checking {len(links_list)} links...")
    
    prompt = f"""Analyze these URLs from various trading websites.

Task: Identify ALL URLs related to FOOTWEAR (shoes, boots, footwear in URL).

Instructions:
- Look for keywords in the URL: footwear, shoes, boots, schuhe
- Return ONLY the complete URLs
- Put each URL on a new line
- NO explanations, NO numbering
- Return the URLs EXACTLY as they appear

URLs:
{context}

Footwear URLs (one per line):"""
    
    print("⏳ Asking LLM...")
    
    response = ollama.chat(
        model=model,
        messages=[{'role': 'user', 'content': prompt}]
    )
    
    answer = response['message']['content'].strip()
    
    # Parse URLs from response
    urls = []
    for line in answer.split('\n'):
        line = line.strip()
        
        # Skip empty lines
        if not line:
            continue
            
        # Clean up common prefixes/formatting
        # Remove numbering like "1.", "1)", etc.
        line = re.sub(r'^\d+[\.\):\-]\s*', '', line)
        # Remove "URL:", "url:", etc.
        line = re.sub(r'^url:\s*', '', line, flags=re.IGNORECASE)
        # Remove quotes
        line = line.strip('"\'')
        
        # Check if it looks like a URL
        if 'www.' in line or 'http' in line or '.com' in line or '.io' in line:
            urls.append(line)
    
    # ⏱️ STOP TIMER AM ENDE
    end_time = time.time()
    elapsed = end_time - start_time
    
    # ✅ RESULTS WITH TIMING - IMMER ANZEIGEN!
    print(f"✅ Found {len(urls)} footwear URL(s)")
    print(f"⏱️  Total time: {elapsed:.2f} seconds")
    
    return urls


# Test
if __name__ == "__main__":
    print("="*60)
    print("FOOTWEAR LINK FINDER")
    print("="*60)
    
    links = [
        "www.alpha-market.com",
        "www.dataflow.io",
        "www.eurotrade.net",
        "www.urbanstyle.org",
        "www.globaltextile.com",
        "www.tradezonehub.com",
        "www.smartimports.io",
        "www.asianexports.co.jp",
        "www.nordicgoods.eu",
        "www.africantrading.co.za",
        "www.pacificlogistics.com",
        "www.importmaster.ca",
        "www.brtrade.com.br",
        "www.oceanicdistribution.com",
        "www.finegoods.us",
        "www.exportassist.org",
        "www.worldlink.biz",
        "www.intertrade.hk",
        "www.customhouse.ch",
        "www.tariffinsight.com",
        "www.commercegate.co.uk",
        "www.globalgateway.jp",
        "www.fastimports.com",
        "www.continentalsupply.net",
        "www.tradeconnect.ca",
        "www.latinmerch.com",
        "www.cargohub.io",
        "www.marketwatcher.org",
        "www.tradevision.co.nz",
        "www.commercezone.de",
        "www.ecomsphere.com",
        "www.logipoint.net",
        "www.freightbase.org",
        "www.porttracker.com",
        "www.eastasiatrade.jp",
        "www.shippinginsight.ca",
        "www.tradelens.eu",
        "www.importdatahub.com",
        "www.worldtariffs.net",
        "www.tradeassist.us",
        "www.marketintelligence.org",
        "www.translogistics.co.uk",
        "www.tradeadvisor.hk",
        "www.oceanicgoods.com",
        "www.ecomdata.net",
        "www.supplystream.org",
        "www.trademarketplace.eu",
        "www.globalimports.com",
        "www.internationalehub.ch",
        "www.commercecloud.io",
        "www.freightvision.co",
        "www.tradeatlas.org",
        "www.tradeengineer.ca",
        "www.globalsupplychain.net",
        "www.tradeintelligence.com",
        "www.dataexports.org",
        "www.logisticsportal.de",
        "www.commerceflow.ca",
        "www.westcoastimports.com",
        "www.merchanthub.io",
        "www.interglobal.net",
        "www.customdata.org",
        "www.tradepredictor.com",
        "www.tradelab.eu",
        "www.tradeai.org",
        "www.commercenet.io",
        "www.tariffdata.us",
        "www.internationaltrade.org",
        "www.ecomnetwork.jp",
        "www.importbridge.net",
        "www.markettrade.ai",
        "www.datalogistics.ca",
        "www.ecomresearch.org",
        "www.productflow.io",
        "www.tradewise.org",
        "www.hstracker.net",
        "www.worldsupplychain.eu",
        "www.exportnetwork.com",
        "www.importsmart.org",
        "www.ai-tradehub.com",
        "www.industrialconnect.de",
        "www.globalinsight.biz",
        "www.goodsdistribution.ca",
        "www.marketexchange.io",
        "www.ecomport.net",
        "www.datatrade.ai",
        "www.transcontinental.org",
        "www.ecomvision.jp",
        "www.customportal.eu",
        "www.freightstream.ca",
        "www.eurocommerce.net",
        "www.tradeexchange.io",
        "www.logisticsview.org",
        "www.importanalysis.com",
        "www.tradefootwearhub.com",      
        "www.footwear-marketplace.io",   
        "www.tradezoneglobal.net",
        "www.supplyinsight.ai",
        "www.globaltradesolutions.org",
        "www.customaihub.com",
        "www.commerceinsight.ca",
        "www.marketresearchlab.io",
        "www.tradegateway.org",
        "www.dataconnect.biz",
        "www.internationalflow.net"
    ]
    
    # Run with timing
    footwear_urls = find_all_footwear_links(links, model='mistral')
    
    # Print results
    print("\n" + "="*60)
    print("RESULTS:")
    print("="*60)
    if footwear_urls:
        for i, url in enumerate(footwear_urls, 1):
            print(f"{i}. {url}")
    else:
        print("❌ No footwear links found!")
    print("="*60)