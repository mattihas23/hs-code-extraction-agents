# LLM Configuration

Zentrale Konfiguration für **Claude**, **ChatGPT (OpenAI)**, und **Gemini (Google)** Modelle.

📚 **Weitere Ressourcen:**
- [MODEL_COMPARISON.md](MODEL_COMPARISON.md) - Detaillierter Modell-Vergleich mit Kosten
- [requirements_llm.txt](requirements_llm.txt) - Benötigte Dependencies
- [test_llm_config.py](test_llm_config.py) - Test-Suite

---

## Quick Start

### Modell ändern

Öffne `config/llm_config.py` und ändere die Variable `ACTIVE_MODEL`:

```python
# Claude Modelle
ACTIVE_MODEL = "haiku"          # Schnell & günstig
# ACTIVE_MODEL = "sonnet"       # Balanced
# ACTIVE_MODEL = "opus"         # Beste Qualität

# OpenAI Modelle
# ACTIVE_MODEL = "gpt-4o"       # Neuestes GPT-4
# ACTIVE_MODEL = "gpt-4o-mini"  # Schnell & günstig
# ACTIVE_MODEL = "gpt-3.5-turbo" # Sehr schnell

# Google Gemini Modelle
# ACTIVE_MODEL = "gemini-pro"   # Beste Qualität
# ACTIVE_MODEL = "gemini-flash" # Schnell & günstig
```

### Verwendung in Agents

#### Methode 1: Einfach (verwendet aktives Modell)

```python
from config.llm_config import get_llm

# Verwendet ACTIVE_MODEL mit Standard-Parametern
llm = get_llm()
```

#### Methode 2: Mit benutzerdefinierten Parametern

```python
from config.llm_config import get_llm

# Überschreibe spezifische Parameter
llm = get_llm(max_tokens=4000, temperature=0.5)
```

#### Methode 3: Anderes Modell verwenden

```python
from config.llm_config import get_llm

# Verwende ein anderes Modell als das aktive
llm = get_llm("sonnet")
llm = get_llm("opus", max_tokens=4000)
```

## Verfügbare Modelle

### Claude (Anthropic)
| Name | Modell-ID | Eigenschaften |
|------|-----------|---------------|
| `haiku` | claude-3-5-haiku-20241022 | Schnell, günstig, gut für einfache Tasks |
| `sonnet` | claude-3-5-sonnet-20241022 | Balanced, gute Qualität |
| `opus` | claude-3-opus-20240229 | Beste Qualität, langsamer, teurer |

### OpenAI (ChatGPT)
| Name | Modell-ID | Eigenschaften |
|------|-----------|---------------|
| `gpt-4o` | gpt-4o | Neuestes GPT-4 Optimized, sehr gut |
| `gpt-4o-mini` | gpt-4o-mini | Schneller & günstiger als GPT-4o |
| `gpt-4-turbo` | gpt-4-turbo-preview | GPT-4 Turbo mit großem Context |
| `gpt-4` | gpt-4 | Standard GPT-4 |
| `gpt-3.5-turbo` | gpt-3.5-turbo | Sehr schnell & günstig |

### Google (Gemini)
| Name | Modell-ID | Eigenschaften |
|------|-----------|---------------|
| `gemini-pro` | gemini-1.5-pro | Beste Qualität, großer Context |
| `gemini-pro-vision` | gemini-1.5-pro-vision | Mit Vision/Bildverarbeitung |
| `gemini-flash` | gemini-1.5-flash | Schneller & günstiger |
| `gemini-flash-8b` | gemini-1.5-flash-8b | Kleineres, schnellstes Modell |

## Default-Parameter

```python
DEFAULT_PARAMS = {
    "temperature": 0,      # Deterministisch
    "max_tokens": 2000,    # Standard-Token-Limit
}
```

## Beispiele

### Japan Agent
```python
from config.llm_config import get_llm

# Node 2: Link extraction
llm = get_llm()  # Standard-Config

# Node 5: Kategorie-Filter (mehr Tokens)
llm = get_llm(max_tokens=2000)
```

### Eigene Agents - Multi-Provider
```python
from config.llm_config import get_llm, MODELS

# Zeige alle verfügbaren Modelle
print(f"Available models: {list(MODELS.keys())}")

# Claude für detaillierte Analyse
llm = get_llm("sonnet", temperature=0.3)

# GPT-4o für schnelle Responses
llm = get_llm("gpt-4o")

# Gemini für große Context Windows
llm = get_llm("gemini-pro", max_tokens=4000)

# Vergleich verschiedener Modelle
for model in ["haiku", "gpt-4o-mini", "gemini-flash"]:
    llm = get_llm(model)
    response = llm.invoke("Explain AI in one sentence")
    print(f"{model}: {response.content}")
```

## API Keys Setup

Füge die entsprechenden API Keys in deine `.env` Datei ein:

```bash
# Für Claude (Anthropic)
ANTHROPIC_API_KEY=sk-ant-...

# Für ChatGPT (OpenAI)
OPENAI_API_KEY=sk-proj-...

# Für Gemini (Google)
GOOGLE_API_KEY=AIza...
```

## Tipps & Best Practices

### Entwicklung vs. Produktion
1. **Für Entwicklung**: `haiku`, `gpt-4o-mini`, oder `gemini-flash` (schnell, günstig)
2. **Für Produktion**: `sonnet`, `gpt-4o`, oder `gemini-pro` (beste Qualität)
3. **Für Tests**: `gpt-3.5-turbo` oder `gemini-flash-8b` (sehr günstig)

### Provider-Auswahl
- **Claude**: Beste Code-Qualität, gute Reasoning-Fähigkeiten
- **GPT-4**: Vielseitig, große Community, gut dokumentiert
- **Gemini**: Sehr große Context Windows (bis zu 2M tokens bei Pro)

### Performance-Tipps
1. **Modell-Wechsel**: Nur `ACTIVE_MODEL` in `llm_config.py` ändern
2. **Task-spezifisch**: Nutze `get_llm("modell_name")` für verschiedene Tasks
3. **Batch-Processing**: Verwende günstigere Modelle für einfache Tasks
4. **A/B Testing**: Teste verschiedene Modelle mit gleichen Prompts


