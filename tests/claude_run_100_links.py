from pathlib import Path
import os
import time
import re
from dotenv import load_dotenv

# ========================================
# SETUP: LADE .ENV (MIT DEBUGGING)
# ========================================
script_path = Path(__file__).resolve()
print(f"📄 Script: {script_path}")

# Berechne .env Pfad
# Script: bydo/AgenticAI/src/agents/script.py
# .env:   bydo/AgenticAI/.env
# Also: ../../.env (2x hoch, nicht 3x!)
env_path = script_path.parent.parent.parent / ".env"

print(f"🔍 Looking for .env at: {env_path}")
print(f"✅ .env exists: {env_path.exists()}")

if not env_path.exists():
    print(f"\n❌ ERROR: .env not found!")
    print(f"Create file at: {env_path}")
    print(f"With content: ANTHROPIC_API_KEY=sk-ant-your-key")
    exit(1)

load_dotenv(dotenv_path=env_path)

api_key = os.environ.get("ANTHROPIC_API_KEY")
if api_key:
    print(f"✅ API Key loaded: {api_key[:15]}...{api_key[-4:]}\n")
else:
    print(f"\n❌ ERROR: ANTHROPIC_API_KEY not found in .env!")
    print(f".env content:")
    print(env_path.read_text())
    exit(1)

# ========================================
# MAIN FUNCTION
# ========================================
def find_all_footwear_links(links_list: list, provider: str = 'claude', model: str = None) -> list:
    """
    Find ALL footwear links using Ollama OR Claude API.
    
    Args:
        links_list: List of URLs
        provider: 'ollama' or 'claude'
        model: Model name (optional)
        
    Returns:
        list: All URLs about footwear
    """
    
    # ⏱️ START TIMER
    start_time = time.time()
    
    # ✅ DEFAULT MODELS (FIX: "claude" ist KEIN gültiger Name!)
    if model is None or model == "claude":
        model = 'llama3' if provider == 'ollama' else 'claude-3-5-haiku-20241022'
    
    # Format context
    context = "\n".join(links_list)
    
    print(f"📋 Checking {len(links_list)} links...")
    print(f"🤖 Using: {provider.upper()} - {model}")
    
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
    
    # Call appropriate API
    if provider == 'ollama':
        import ollama
        response = ollama.chat(
            model=model,
            messages=[{'role': 'user', 'content': prompt}]
        )
        answer = response['message']['content'].strip()
        tokens_info = None
        
    elif provider == 'claude':
        import anthropic

        # Get API key
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        
        if not api_key:
            raise ValueError("❌ ANTHROPIC_API_KEY not loaded!")
        
        # Create client
        client = anthropic.Anthropic(api_key=api_key)
        
        # Call API
        try:
            message = client.messages.create(
                model=model,
                max_tokens=500,
                messages=[{'role': 'user', 'content': prompt}]
            )
            answer = message.content[0].text.strip()
            tokens_info = (message.usage.input_tokens, message.usage.output_tokens)
            
        except Exception as e:
            print(f"\n❌ API ERROR: {e}")
            if "credit" in str(e).lower():
                print("💰 Possible issue: No credit balance!")
                print("   Check: https://console.anthropic.com/settings/billing")
            raise
        
    else:
        raise ValueError(f"Unknown provider: {provider}")
    
    # Parse URLs
    urls = []
    for line in answer.split('\n'):
        line = line.strip()
        if not line:
            continue
        
        line = re.sub(r'^\d+[\.\):\-]\s*', '', line)
        line = re.sub(r'^url:\s*', '', line, flags=re.IGNORECASE)
        line = line.strip('"\'')
        
        if 'www.' in line or 'http' in line or '.com' in line or '.io' in line:
            urls.append(line)
    
    # ⏱️ STOP TIMER
    end_time = time.time()
    elapsed = end_time - start_time
    
    # Results
    print(f"✅ Found {len(urls)} footwear URL(s)")
    print(f"⏱️  Total time: {elapsed:.2f} seconds")
    
    if tokens_info:
        print(f"💰 Tokens: Input={tokens_info[0]}, Output={tokens_info[1]}")
    
    return urls


# ========================================
# TEST
# ========================================
if __name__ == "__main__":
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
    
    print("="*60)
    print("TEST: CLAUDE API")
    print("="*60)
    
    # ✅ FIX: Nutze korrekten Modellnamen ODER lass ihn weg (dann wird Default genutzt)
    urls_claude = find_all_footwear_links(links, provider="claude")  # Nutzt automatisch Haiku
    # ODER explizit:
    # urls_claude = find_all_footwear_links(links, provider="claude", model="claude-3-5-haiku-20241022")
    
    print(f"\nResult: {urls_claude}\n")
    print("="*60)