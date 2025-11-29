"""
Test-Skript für LLM Configuration
----------------------------------
Führe dieses Skript aus, um die LLM-Config zu testen.

Usage:
    python config/test_llm_config.py              # Teste aktives Modell
    python config/test_llm_config.py --all        # Teste alle verfügbaren Modelle
    python config/test_llm_config.py --api        # Teste API-Calls (erfordert API Keys)
"""

from llm_config import get_llm, get_model_id, MODELS, ACTIVE_MODEL, MODEL_PROVIDERS
from langchain_core.messages import HumanMessage
import sys


def test_basic_config():
    """Teste die Basis-Konfiguration"""
    
    print("=" * 70)
    print("LLM Configuration Test - Basic")
    print("=" * 70)
    
    # Zeige aktives Modell
    print(f"\n✓ Active Model: {ACTIVE_MODEL}")
    print(f"  Model ID: {get_model_id()}")
    print(f"  Provider: {MODEL_PROVIDERS[ACTIVE_MODEL].upper()}")
    
    # Zeige alle verfügbaren Modelle gruppiert
    print(f"\n✓ Available Models by Provider:")
    from collections import defaultdict
    models_by_provider = defaultdict(list)
    for name, model_id in MODELS.items():
        provider = MODEL_PROVIDERS[name]
        models_by_provider[provider].append((name, model_id))
    
    for provider in ["anthropic", "openai", "google"]:
        if provider in models_by_provider:
            print(f"\n  {provider.upper()}:")
            for name, model_id in models_by_provider[provider]:
                marker = "→" if name == ACTIVE_MODEL else " "
                print(f"    {marker} {name:20} : {model_id}")
    
    # API Key Status
    import os
    print(f"\n✓ API Keys Status:")
    print(f"  ANTHROPIC_API_KEY: {'✓ Set' if os.environ.get('ANTHROPIC_API_KEY') else '✗ Missing'}")
    print(f"  OPENAI_API_KEY:    {'✓ Set' if os.environ.get('OPENAI_API_KEY') else '✗ Missing'}")
    print(f"  GOOGLE_API_KEY:    {'✓ Set' if os.environ.get('GOOGLE_API_KEY') else '✗ Missing'}")
    
    # Teste get_llm() für aktives Modell
    print(f"\n✓ Testing get_llm() for active model...")
    try:
        llm = get_llm()
        print(f"  ✓ Successfully created LLM instance")
        print(f"    Model: {llm.model if hasattr(llm, 'model') else 'N/A'}")
        temp = getattr(llm, 'temperature', None)
        print(f"    Temperature: {temp}")
    except Exception as e:
        print(f"  ✗ Error: {e}")
        return False
    
    # Teste mit benutzerdefinierten Parametern
    print(f"\n✓ Testing get_llm() with custom params...")
    try:
        llm = get_llm(max_tokens=4000, temperature=0.5)
        print(f"  ✓ Custom parameters applied successfully")
    except Exception as e:
        print(f"  ✗ Error: {e}")
        return False
    
    print(f"\n" + "=" * 70)
    print("Basic tests passed! ✓")
    print("=" * 70)
    
    return True


def test_all_models():
    """Teste alle verfügbaren Modelle"""
    
    print("\n" + "=" * 70)
    print("Testing All Model Initializations")
    print("=" * 70)
    
    import os
    results = {}
    
    for model_name in MODELS.keys():
        provider = MODEL_PROVIDERS[model_name]
        
        # Check if API key exists
        api_key_env = {
            "anthropic": "ANTHROPIC_API_KEY",
            "openai": "OPENAI_API_KEY",
            "google": "GOOGLE_API_KEY"
        }
        
        has_key = bool(os.environ.get(api_key_env[provider]))
        
        try:
            llm = get_llm(model_name)
            status = "✓ OK" if has_key else "✓ OK (no API key)"
            results[model_name] = (True, status)
        except Exception as e:
            results[model_name] = (False, f"✗ {str(e)[:50]}")
    
    # Print results
    print(f"\nResults:")
    for provider in ["anthropic", "openai", "google"]:
        print(f"\n{provider.upper()}:")
        for model_name in MODELS.keys():
            if MODEL_PROVIDERS[model_name] == provider:
                success, status = results[model_name]
                print(f"  {status:30} {model_name}")
    
    print(f"\n" + "=" * 70)
    return all(success for success, _ in results.values())


def test_api_calls():
    """Teste echte API-Calls (erfordert API Keys)"""
    
    print("\n" + "=" * 70)
    print("Testing API Calls (requires API Keys)")
    print("=" * 70)
    
    import os
    test_prompt = "Say 'Hello from AI' in exactly 3 words."
    
    # Teste nur Modelle, für die wir API Keys haben
    models_to_test = []
    
    if os.environ.get("ANTHROPIC_API_KEY"):
        models_to_test.append(("haiku", "Claude"))
    
    if os.environ.get("OPENAI_API_KEY"):
        models_to_test.append(("gpt-4o-mini", "OpenAI"))
    
    if os.environ.get("GOOGLE_API_KEY"):
        models_to_test.append(("gemini-flash", "Gemini"))
    
    if not models_to_test:
        print("\n⚠ No API keys found. Skipping API tests.")
        print("Set ANTHROPIC_API_KEY, OPENAI_API_KEY, or GOOGLE_API_KEY to test.")
        return True
    
    print(f"\nTesting {len(models_to_test)} model(s)...\n")
    
    for model_name, provider_label in models_to_test:
        print(f"{provider_label} ({model_name}):")
        try:
            llm = get_llm(model_name)
            response = llm.invoke([HumanMessage(content=test_prompt)])
            print(f"  ✓ Response: {response.content[:100]}")
        except Exception as e:
            print(f"  ✗ Error: {str(e)[:100]}")
            return False
    
    print(f"\n" + "=" * 70)
    print("API tests passed! ✓")
    print("=" * 70)
    
    return True


if __name__ == "__main__":
    # Parse arguments
    run_all = "--all" in sys.argv
    run_api = "--api" in sys.argv
    
    # Run basic test
    success = test_basic_config()
    
    # Run additional tests if requested
    if run_all and success:
        success = test_all_models()
    
    if run_api and success:
        success = test_api_calls()
    
    # Print usage hint
    if not run_all and not run_api:
        print("\n💡 Tip: Run with --all to test all models, or --api to test API calls")
    
    sys.exit(0 if success else 1)


