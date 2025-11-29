"""
LLM Model Configuration
-----------------------
Zentrale Konfiguration für alle LLM-Modelle.
Einfach MODEL_NAME ändern, um das verwendete Modell zu wechseln.
"""

from langchain_anthropic import ChatAnthropic
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
import os


# ========================================
# MODELL-DEFINITIONEN
# ========================================

MODELS = {
    # ====== CLAUDE (Anthropic) ======
    "haiku": "claude-3-5-haiku-20241022",
    "sonnet": "claude-3-5-sonnet-20241022",
    "opus": "claude-3-opus-20240229",
    "haiku_old": "claude-3-haiku-20240307",
    "sonnet_old": "claude-3-sonnet-20240229",
    
    # ====== OPENAI (ChatGPT) ======
    "gpt-4o": "gpt-4o",                           # Neuestes GPT-4 Optimized
    "gpt-4o-mini": "gpt-4o-mini",                 # Schneller, günstiger GPT-4
    "gpt-4-turbo": "gpt-4-turbo-preview",         # GPT-4 Turbo
    "gpt-4": "gpt-4",                             # Standard GPT-4
    "gpt-3.5-turbo": "gpt-3.5-turbo",             # Schnell & günstig
    
    # ====== GOOGLE (Gemini) ======
    "gemini-pro": "gemini-1.5-pro",               # Beste Qualität
    "gemini-pro-vision": "gemini-1.5-pro-vision", # Mit Vision
    "gemini-flash": "gemini-1.5-flash",           # Schneller & günstiger
    "gemini-flash-8b": "gemini-1.5-flash-8b",     # Kleineres, schnelleres Modell
}

# Provider Mapping (automatische Erkennung)
MODEL_PROVIDERS = {
    "haiku": "anthropic",
    "sonnet": "anthropic",
    "opus": "anthropic",
    "haiku_old": "anthropic",
    "sonnet_old": "anthropic",
    "gpt-4o": "openai",
    "gpt-4o-mini": "openai",
    "gpt-4-turbo": "openai",
    "gpt-4": "openai",
    "gpt-3.5-turbo": "openai",
    "gemini-pro": "google",
    "gemini-pro-vision": "google",
    "gemini-flash": "google",
    "gemini-flash-8b": "google",
}


# ========================================
# AKTIVES MODELL (HIER ÄNDERN!)
# ========================================

# Wähle eines der Modelle aus:
# 
# CLAUDE:  "haiku" (schnell) | "sonnet" (balanced) | "opus" (beste Qualität)
# OPENAI:  "gpt-4o" (neuestes) | "gpt-4o-mini" (schnell) | "gpt-3.5-turbo" (günstig)
# GEMINI:  "gemini-pro" (beste) | "gemini-flash" (schnell) | "gemini-flash-8b" (kleinst)

ACTIVE_MODEL = "haiku"


# ========================================
# STANDARD-PARAMETER
# ========================================

DEFAULT_PARAMS = {
    "temperature": 0,
    "max_tokens": 2000,
}


# ========================================
# HELPER FUNCTIONS
# ========================================

def get_llm(
    model_name: str = None,
    temperature: float = None,
    max_tokens: int = None,
    **kwargs
):
    """
    Erstellt eine LangChain LLM Instanz (Claude, GPT, oder Gemini).
    
    Args:
        model_name: Modellname aus MODELS dict (z.B. "haiku", "gpt-4o", "gemini-pro")
                   Falls None, wird ACTIVE_MODEL verwendet
        temperature: Temperature-Wert (0-1). Falls None, wird DEFAULT verwendet
        max_tokens: Max tokens. Falls None, wird DEFAULT verwendet
        **kwargs: Zusätzliche Provider-spezifische Parameter
    
    Returns:
        ChatModel: Konfigurierte LLM-Instanz (ChatAnthropic, ChatOpenAI, oder ChatGoogleGenerativeAI)
    
    Example:
        >>> from config.llm_config import get_llm
        >>> llm = get_llm()  # Verwendet ACTIVE_MODEL
        >>> llm = get_llm("sonnet")  # Claude Sonnet
        >>> llm = get_llm("gpt-4o")  # OpenAI GPT-4o
        >>> llm = get_llm("gemini-pro")  # Google Gemini Pro
        >>> llm = get_llm("haiku", temperature=0.5, max_tokens=1000)
    """
    # Wähle Modell
    if model_name is None:
        model_name = ACTIVE_MODEL
    
    model_id = MODELS.get(model_name)
    if model_id is None:
        raise ValueError(
            f"Unknown model '{model_name}'. "
            f"Available models: {list(MODELS.keys())}"
        )
    
    provider = MODEL_PROVIDERS.get(model_name)
    if provider is None:
        raise ValueError(f"Unknown provider for model '{model_name}'")
    
    # Setze gemeinsame Parameter
    temp = temperature if temperature is not None else DEFAULT_PARAMS["temperature"]
    tokens = max_tokens if max_tokens is not None else DEFAULT_PARAMS["max_tokens"]
    
    # ====== ANTHROPIC (Claude) ======
    if provider == "anthropic":
        params = {
            "model": model_id,
            "anthropic_api_key": os.environ.get("ANTHROPIC_API_KEY"),
            "temperature": temp,
            "max_tokens": tokens,
            **kwargs
        }
        return ChatAnthropic(**params)
    
    # ====== OPENAI (ChatGPT) ======
    elif provider == "openai":
        params = {
            "model": model_id,
            "openai_api_key": os.environ.get("OPENAI_API_KEY"),
            "temperature": temp,
            "max_tokens": tokens,
            **kwargs
        }
        return ChatOpenAI(**params)
    
    # ====== GOOGLE (Gemini) ======
    elif provider == "google":
        params = {
            "model": model_id,
            "google_api_key": os.environ.get("GOOGLE_API_KEY"),
            "temperature": temp,
            "max_output_tokens": tokens,  # Google verwendet anderen Parameter-Namen
            **kwargs
        }
        return ChatGoogleGenerativeAI(**params)
    
    else:
        raise ValueError(f"Unsupported provider: {provider}")


def get_model_id(model_name: str = None) -> str:
    """
    Gibt die volle Modell-ID zurück.
    
    Args:
        model_name: Modellname (z.B. "haiku"). Falls None, wird ACTIVE_MODEL verwendet
    
    Returns:
        str: Volle Modell-ID (z.B. "claude-3-5-haiku-20241022")
    """
    if model_name is None:
        model_name = ACTIVE_MODEL
    
    model_id = MODELS.get(model_name)
    if model_id is None:
        raise ValueError(
            f"Unknown model '{model_name}'. "
            f"Available models: {list(MODELS.keys())}"
        )
    
    return model_id


# ========================================
# QUICK ACCESS (für backwards compatibility)
# ========================================

# Direkter Zugriff auf aktives Modell
CURRENT_MODEL_ID = MODELS[ACTIVE_MODEL]
CURRENT_TEMPERATURE = DEFAULT_PARAMS["temperature"]
CURRENT_MAX_TOKENS = DEFAULT_PARAMS["max_tokens"]


if __name__ == "__main__":
    # Test
    print("=" * 70)
    print("LLM Configuration Overview")
    print("=" * 70)
    print(f"\n✓ Active Model: {ACTIVE_MODEL}")
    print(f"  Model ID: {CURRENT_MODEL_ID}")
    print(f"  Provider: {MODEL_PROVIDERS[ACTIVE_MODEL].upper()}")
    print(f"  Temperature: {CURRENT_TEMPERATURE}")
    print(f"  Max Tokens: {CURRENT_MAX_TOKENS}")
    
    print(f"\n{'=' * 70}")
    print("Available Models by Provider:")
    print("=" * 70)
    
    # Gruppiere nach Provider
    from collections import defaultdict
    models_by_provider = defaultdict(list)
    for name, model_id in MODELS.items():
        provider = MODEL_PROVIDERS[name]
        models_by_provider[provider].append((name, model_id))
    
    # Zeige gruppiert an
    for provider in ["anthropic", "openai", "google"]:
        if provider in models_by_provider:
            print(f"\n{provider.upper()}:")
            for name, model_id in models_by_provider[provider]:
                marker = "→" if name == ACTIVE_MODEL else " "
                print(f"  {marker} {name:20} : {model_id}")
    
    print(f"\n{'=' * 70}")
    
    # API Key Check
    print("\nAPI Keys Status:")
    print(f"  ANTHROPIC_API_KEY: {'✓ Set' if os.environ.get('ANTHROPIC_API_KEY') else '✗ Missing'}")
    print(f"  OPENAI_API_KEY:    {'✓ Set' if os.environ.get('OPENAI_API_KEY') else '✗ Missing'}")
    print(f"  GOOGLE_API_KEY:    {'✓ Set' if os.environ.get('GOOGLE_API_KEY') else '✗ Missing'}")
    print("=" * 70)


