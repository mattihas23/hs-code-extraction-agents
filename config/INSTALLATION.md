# Installation Guide - LLM Config

## 1. Dependencies installieren

### Alle Provider (empfohlen)
```bash
pip install -r config/requirements_llm.txt
```

### Nur einzelne Provider

#### Nur Claude (Anthropic)
```bash
pip install langchain-anthropic langchain langchain-core
```

#### Nur OpenAI (ChatGPT)
```bash
pip install langchain-openai langchain langchain-core
```

#### Nur Google (Gemini)
```bash
pip install langchain-google-genai langchain langchain-core
```

---

## 2. API Keys einrichten

### Methode 1: .env Datei (empfohlen)

Erstelle/editiere `.env` im Projekt-Root:

```bash
# Claude (Anthropic)
ANTHROPIC_API_KEY=sk-ant-api03-xxxxx

# OpenAI (ChatGPT)
OPENAI_API_KEY=sk-proj-xxxxx

# Google (Gemini)
GOOGLE_API_KEY=AIzaxxxxx
```

### Methode 2: Environment Variables

#### Windows (PowerShell)
```powershell
$env:ANTHROPIC_API_KEY="sk-ant-api03-xxxxx"
$env:OPENAI_API_KEY="sk-proj-xxxxx"
$env:GOOGLE_API_KEY="AIzaxxxxx"
```

#### macOS/Linux
```bash
export ANTHROPIC_API_KEY="sk-ant-api03-xxxxx"
export OPENAI_API_KEY="sk-proj-xxxxx"
export GOOGLE_API_KEY="AIzaxxxxx"
```

---

## 3. API Keys erhalten

### Claude (Anthropic)
1. Gehe zu: https://console.anthropic.com/
2. Registriere dich / Log in
3. Gehe zu "API Keys"
4. Erstelle neuen Key
5. Format: `sk-ant-api03-...`

### OpenAI (ChatGPT)
1. Gehe zu: https://platform.openai.com/
2. Registriere dich / Log in
3. Gehe zu "API Keys"
4. Erstelle neuen Key
5. Format: `sk-proj-...` oder `sk-...`

### Google (Gemini)
1. Gehe zu: https://aistudio.google.com/app/apikey
2. Log in mit Google Account
3. Erstelle neuen API Key
4. Format: `AIza...`

---

## 4. Installation testen

### Quick Test
```bash
cd config
python llm_config.py
```

**Erwartete Ausgabe:**
```
======================================================================
LLM Configuration Overview
======================================================================

✓ Active Model: haiku
  Model ID: claude-3-5-haiku-20241022
  Provider: ANTHROPIC
  Temperature: 0
  Max Tokens: 2000

======================================================================
Available Models by Provider:
======================================================================

ANTHROPIC:
  → haiku                : claude-3-5-haiku-20241022
    sonnet               : claude-3-5-sonnet-20241022
    ...

API Keys Status:
  ANTHROPIC_API_KEY: ✓ Set
  OPENAI_API_KEY:    ✓ Set
  GOOGLE_API_KEY:    ✓ Set
======================================================================
```

### Ausführlicher Test
```bash
cd config
python test_llm_config.py
```

### Alle Modelle testen
```bash
python test_llm_config.py --all
```

### API-Calls testen
```bash
python test_llm_config.py --api
```

---

## 5. Troubleshooting

### Problem: "ModuleNotFoundError: No module named 'langchain_anthropic'"

**Lösung:**
```bash
pip install langchain-anthropic
```

### Problem: "No API key found"

**Lösung:**
1. Stelle sicher, dass `.env` im Projekt-Root liegt
2. Überprüfe, ob die API Keys korrekt formatiert sind
3. Lade `.env` in deinem Code:
```python
from dotenv import load_dotenv
load_dotenv()
```

### Problem: "API call failed: Invalid API key"

**Lösung:**
1. Überprüfe, ob der API Key korrekt kopiert wurde (keine Leerzeichen)
2. Stelle sicher, dass der Key nicht abgelaufen ist
3. Überprüfe, ob du Guthaben auf dem Account hast

### Problem: "Rate limit exceeded"

**Lösung:**
1. Warte einige Minuten
2. Verwende ein günstigeres Modell für Tests
3. Implementiere Rate Limiting in deinem Code

### Problem: Gemini funktioniert nicht

**Häufige Ursache:** Der Parameter heißt `max_output_tokens` statt `max_tokens`

**Wird automatisch behandelt von `get_llm()`** ✓

---

## 6. Best Practices

### Development Setup
```python
# .env
ANTHROPIC_API_KEY=sk-ant-...  # Für Development
```

```python
# config/llm_config.py
ACTIVE_MODEL = "haiku"  # Günstiges Modell für Development
```

### Production Setup
```python
# .env
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-proj-...
GOOGLE_API_KEY=AIza...
```

```python
# config/llm_config.py
ACTIVE_MODEL = "sonnet"  # Qualitatives Modell für Production
```

### Testing Setup
```python
# Verwende verschiedene Modelle für A/B Testing
for model in ["haiku", "gpt-4o-mini", "gemini-flash"]:
    llm = get_llm(model)
    # ... run tests
```

---

## 7. Verifizierung

Nach erfolgreicher Installation solltest du folgendes können:

```python
from config.llm_config import get_llm

# Test 1: Aktives Modell laden
llm = get_llm()
print(f"✓ Loaded: {llm.model}")

# Test 2: Anderes Modell laden
llm = get_llm("gpt-4o")
print(f"✓ Loaded: {llm.model}")

# Test 3: API Call (wenn Key vorhanden)
from langchain_core.messages import HumanMessage
response = llm.invoke([HumanMessage(content="Say hello")])
print(f"✓ Response: {response.content}")
```

**Alles funktioniert?** 🎉 Du bist ready to go!

---

## Support

- **Bugs**: Öffne ein Issue
- **Fragen**: Siehe [README.md](README.md) und [MODEL_COMPARISON.md](MODEL_COMPARISON.md)
- **Updates**: Check die offiziellen Provider-Dokumentationen
  - Claude: https://docs.anthropic.com/
  - OpenAI: https://platform.openai.com/docs
  - Gemini: https://ai.google.dev/docs

