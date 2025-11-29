# LLM Model Comparison & Cost Overview

## Quick Reference

| Provider | Best Overall | Best Budget | Best Speed |
|----------|--------------|-------------|------------|
| **Claude** | `sonnet` | `haiku` | `haiku` |
| **OpenAI** | `gpt-4o` | `gpt-3.5-turbo` | `gpt-4o-mini` |
| **Google** | `gemini-pro` | `gemini-flash-8b` | `gemini-flash` |

## Detaillierter Vergleich

### Claude (Anthropic)

#### Haiku (`haiku`)
- **Speed**: ⚡⚡⚡⚡⚡ (Sehr schnell)
- **Quality**: ⭐⭐⭐ (Gut)
- **Cost**: 💰 (Günstig)
- **Context**: 200K tokens
- **Best for**: Schnelle Datenextraktion, einfache Klassifikation, Batch-Processing
- **Pricing**: ~$0.25/1M input, ~$1.25/1M output

#### Sonnet (`sonnet`)
- **Speed**: ⚡⚡⚡⚡ (Schnell)
- **Quality**: ⭐⭐⭐⭐⭐ (Ausgezeichnet)
- **Cost**: 💰💰 (Moderat)
- **Context**: 200K tokens
- **Best for**: Code-Generierung, komplexe Analyse, Production-Tasks
- **Pricing**: ~$3/1M input, ~$15/1M output

#### Opus (`opus`)
- **Speed**: ⚡⚡ (Langsamer)
- **Quality**: ⭐⭐⭐⭐⭐⭐ (Beste)
- **Cost**: 💰💰💰💰 (Teuer)
- **Context**: 200K tokens
- **Best for**: Komplexe Reasoning, kritische Tasks, höchste Qualität
- **Pricing**: ~$15/1M input, ~$75/1M output

---

### OpenAI (ChatGPT)

#### GPT-4o (`gpt-4o`)
- **Speed**: ⚡⚡⚡⚡ (Schnell)
- **Quality**: ⭐⭐⭐⭐⭐ (Ausgezeichnet)
- **Cost**: 💰💰 (Moderat)
- **Context**: 128K tokens
- **Best for**: Vielseitige Tasks, Production, gute Balance
- **Pricing**: ~$2.50/1M input, ~$10/1M output
- **Features**: Vision, Function calling, JSON mode

#### GPT-4o-mini (`gpt-4o-mini`)
- **Speed**: ⚡⚡⚡⚡⚡ (Sehr schnell)
- **Quality**: ⭐⭐⭐⭐ (Sehr gut)
- **Cost**: 💰 (Günstig)
- **Context**: 128K tokens
- **Best for**: Schnelle Tasks, hoher Durchsatz, Development
- **Pricing**: ~$0.15/1M input, ~$0.60/1M output
- **Features**: Vision, Function calling

#### GPT-3.5-turbo (`gpt-3.5-turbo`)
- **Speed**: ⚡⚡⚡⚡⚡⚡ (Extrem schnell)
- **Quality**: ⭐⭐⭐ (Gut)
- **Cost**: 💰 (Sehr günstig)
- **Context**: 16K tokens
- **Best for**: Einfache Tasks, Prototyping, hoher Durchsatz
- **Pricing**: ~$0.50/1M input, ~$1.50/1M output

---

### Google (Gemini)

#### Gemini Pro (`gemini-pro`)
- **Speed**: ⚡⚡⚡⚡ (Schnell)
- **Quality**: ⭐⭐⭐⭐⭐ (Ausgezeichnet)
- **Cost**: 💰💰 (Moderat)
- **Context**: 2M tokens (!)
- **Best for**: Sehr lange Dokumente, große Context Windows
- **Pricing**: ~$1.25/1M input, ~$5/1M output
- **Features**: Riesiger Context, Multimodal

#### Gemini Flash (`gemini-flash`)
- **Speed**: ⚡⚡⚡⚡⚡ (Sehr schnell)
- **Quality**: ⭐⭐⭐⭐ (Sehr gut)
- **Cost**: 💰 (Günstig)
- **Context**: 1M tokens
- **Best for**: Schnelle Tasks mit großem Context
- **Pricing**: ~$0.075/1M input, ~$0.30/1M output

#### Gemini Flash 8B (`gemini-flash-8b`)
- **Speed**: ⚡⚡⚡⚡⚡⚡ (Extrem schnell)
- **Quality**: ⭐⭐⭐ (Gut)
- **Cost**: 💰 (Sehr günstig)
- **Context**: 1M tokens
- **Best for**: Sehr hoher Durchsatz, Batch-Processing
- **Pricing**: ~$0.0375/1M input, ~$0.15/1M output

---

## Use Case Empfehlungen

### Web Scraping & Data Extraction
**Best**: `haiku`, `gpt-4o-mini`, `gemini-flash`
- Schnell, günstig, ausreichend intelligent für strukturierte Daten

### Code Generation
**Best**: `sonnet`, `gpt-4o`
- Hohe Qualität, gute Reasoning-Fähigkeiten

### Lange Dokumente Analysieren
**Best**: `gemini-pro`, `gemini-flash`
- Riesige Context Windows (1-2M tokens)

### Prototyping & Testing
**Best**: `gpt-3.5-turbo`, `haiku`, `gemini-flash-8b`
- Sehr günstig, schnell genug für Tests

### Production (kritische Tasks)
**Best**: `sonnet`, `gpt-4o`, `gemini-pro`
- Beste Balance aus Qualität, Speed und Kosten

### Batch Processing (1000+ requests)
**Best**: `gemini-flash-8b`, `gpt-4o-mini`, `haiku`
- Minimale Kosten, hoher Durchsatz

---

## Kosten-Kalkulator (Beispiele)

### 1 Million Input Tokens + 250K Output Tokens

| Modell | Kosten | Rang |
|--------|--------|------|
| `gemini-flash-8b` | $0.08 | 💰 Günstigst |
| `gemini-flash` | $0.15 | 💰 |
| `gpt-4o-mini` | $0.30 | 💰 |
| `haiku` | $0.56 | 💰💰 |
| `gemini-pro` | $2.50 | 💰💰 |
| `gpt-4o` | $5.00 | 💰💰 |
| `sonnet` | $6.75 | 💰💰💰 |
| `opus` | $33.75 | 💰💰💰💰 |

### Typical Scraping Job (100 pages, 500K tokens input, 50K output)

| Modell | Kosten |
|--------|--------|
| `gemini-flash-8b` | $0.011 |
| `gemini-flash` | $0.053 |
| `gpt-4o-mini` | $0.105 |
| `haiku` | $0.188 |

---

## Feature Vergleich

| Feature | Claude | OpenAI | Gemini |
|---------|--------|--------|--------|
| **Vision/Images** | ✅ (Opus, Sonnet) | ✅ (GPT-4o, 4o-mini) | ✅ (Pro, Flash) |
| **Function Calling** | ✅ | ✅ | ✅ |
| **JSON Mode** | ✅ | ✅ | ✅ |
| **Max Context** | 200K | 128K | 2M |
| **Streaming** | ✅ | ✅ | ✅ |
| **System Prompts** | ✅ | ✅ | ✅ |

---

## Recommendations by Budget

### **Free Tier / Minimal Budget**
1. `gemini-flash-8b` - Bester Preis
2. `gpt-4o-mini` - Gutes Preis-Leistungs-Verhältnis
3. `gpt-3.5-turbo` - Bewährt, günstig

### **Medium Budget**
1. `haiku` - Schnell & zuverlässig
2. `gemini-flash` - Großer Context
3. `gpt-4o-mini` - Vielseitig

### **Production / High Quality**
1. `sonnet` - Beste Code-Qualität
2. `gpt-4o` - Vielseitigster
3. `gemini-pro` - Riesiger Context

---

## Migration Tips

### Von Claude zu OpenAI
```python
# Vorher
llm = get_llm("sonnet")

# Nachher (ähnliche Qualität)
llm = get_llm("gpt-4o")
```

### Von OpenAI zu Gemini
```python
# Vorher
llm = get_llm("gpt-4o-mini")

# Nachher (ähnliche Performance)
llm = get_llm("gemini-flash")
```

### Kosten optimieren
```python
# Entwicklung: günstiges Modell
llm_dev = get_llm("gemini-flash-8b")

# Production: qualitatives Modell
llm_prod = get_llm("sonnet")
```

---

**Letzte Aktualisierung**: November 2024  
**Preise**: Ungefähre Angaben, siehe offizielle Anbieter-Websites für aktuelle Preise

