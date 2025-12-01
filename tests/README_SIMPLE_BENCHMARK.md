# Einfaches Japan Agent Benchmark

Ein vereinfachtes Benchmark-Tool das **genau das macht** was du brauchst:
- ✅ Läuft den Agent mehrmals
- ✅ Erstellt **eine Excel-Datei** mit HS-Codes (am Ende)
- ✅ Erstellt **eine CSV-Datei** mit Benchmark-Statistiken
- ✅ Trackt Tokens und Kosten von LangSmith

---

## 🚀 Quick Start

### Standard (10 Runs, Haiku Modell)
```bash
python tests/benchmark_japan_agent.py
```

### Custom
```bash
# 5 Runs
python tests/benchmark_japan_agent.py --runs 5

# Anderes Modell
python tests/benchmark_japan_agent.py --runs 10 --model sonnet
```

### Mit Helper-Skript (Windows)
```bash
tests\run_benchmark.bat 10 haiku
```

### Mit Helper-Skript (Linux/Mac)
```bash
./tests/run_benchmark.sh 10 haiku
```

---

## 📊 Was wird erstellt

### 1. Benchmark CSV (Eine Datei)
```
data/eval/benchmark_haiku_20241129_143022.csv
```

Enthält alle Runs mit:
- Latency
- Tokens (Input/Output)
- Kosten
- Success/Fail Status
- Rows Extracted

### 2. Excel mit HS-Codes (Eine Datei)
```
data/eval/jp_tariff_data_2024-11-29_143022.xlsx
```

Enthält die extrahierten Tariff-Daten:
- Date
- Category (FOOTWEAR, APPAREL, ACCESSORIES)
- col_1, col_2, col_3 (HS-Code Daten)
- source_url

**Die Excel-Datei wird nur EINMAL am Ende erstellt** (vom besten Run).

---

## 📈 Output Beispiel

```
================================================================================
JAPAN AGENT BENCHMARK
================================================================================

Configuration:
  Runs:      10
  Model:     haiku
  Provider:  ANTHROPIC
  Project:   japan-tariff-scraper-benchmark

================================================================================
Run #1
================================================================================
  ✓ Success!
  ⏱️  Latency: 44.52s
  📦 Rows extracted: 156
  📅 Tariff Date: 2024-11-29
  🔍 Fetching tokens & costs from LangSmith...
  🎯 Tokens: 12,400 input, 835 output
  💰 Cost: $0.00414

⏸️  Waiting 5s...

[... weitere Runs ...]

⏱️  Total Duration: 445.23s (7.4min)

================================================================================
BENCHMARK RESULTS
================================================================================

📊 OVERALL:
  Model:             haiku
  Total Runs:        10
  Successful:        10 ✓
  Failed:            0 ✗
  Success Rate:      100.0%

⏱️  LATENCY:
  Average:           44.52s
  Min / Max:         42.10s / 47.80s

🎯 TOKENS:
  Avg Input:         12,400
  Avg Output:        835
  Total Input:       124,000
  Total Output:      8,350

💰 COSTS:
  Total:             $0.0414
  Average per Run:   $0.00414
  Min / Max:         $0.00398 / $0.00431

📦 DATA EXTRACTION:
  Avg Rows/Run:      156
  Total Rows:        1,560

================================================================================

💾 Benchmark saved: data/eval/benchmark_haiku_20241129_143022.csv
💾 HS Codes saved: data/eval/jp_tariff_data_2024-11-29_143022.xlsx
   Rows: 156
   Breakdown:
FOOTWEAR      89
APPAREL       45
ACCESSORIES   22

🔗 View traces: https://smith.langchain.com/
   Project: japan-tariff-scraper-benchmark

✅ Benchmark completed!

📁 Files created:
   - Benchmark: data/eval/benchmark_haiku_20241129_143022.csv
   - HS Codes:  data/eval/jp_tariff_data_2024-11-29_143022.xlsx
```

---

## 💡 Features

### ✅ Was es macht:
1. Läuft den Agent X-mal (default: 10)
2. Sammelt pro Run:
   - Latency
   - Tokens (von LangSmith)
   - Kosten (von LangSmith)
   - Extrahierte Daten
3. Erstellt **eine Benchmark-CSV** mit allen Runs
4. Erstellt **eine Excel-Datei** mit HS-Codes (vom besten Run)

### ✅ Vorteile:
- ⚡ Einfach zu bedienen
- 📊 Eine CSV für Statistiken
- 📦 Eine Excel für HS-Codes
- 💰 Echte Kosten von LangSmith
- 🎯 Echte Tokens von LangSmith
- 🔗 LangSmith Tracking integriert

---

## 🔧 Setup

### Requirements
```bash
pip install pandas selenium webdriver-manager langchain-anthropic langsmith openpyxl
```

### Environment Variables (.env)
```bash
# LLM API Key (mindestens einer)
ANTHROPIC_API_KEY=sk-ant-...
# oder
OPENAI_API_KEY=sk-proj-...
# oder
GOOGLE_API_KEY=AIza...

# LangSmith (für Token & Cost Tracking)
LANGCHAIN_API_KEY=lsv2_pt_...
LANGCHAIN_TRACING_V2=true
```

---

## 🆚 Unterschied zu anderen Benchmark-Skripten

| Feature | `benchmark_japan_agent.py` | `test_japan_agent_benchmark_advanced.py` |
|---------|---------------------------|------------------------------------------|
| Excel mit HS-Codes | ✅ Eine Datei | ❌ Keine |
| Benchmark CSV | ✅ Eine Datei | ✅ Eine Datei |
| JSON Export | ❌ | ✅ |
| HTML Report | ❌ | ✅ |
| Komplexität | ⭐ Einfach | ⭐⭐⭐ Komplex |
| **Empfohlen für** | **Standard-Use** | Advanced Analytics |

---

## 📝 Beispiel-Workflow

```bash
# 1. Quick Test (3 Runs)
python tests/benchmark_japan_agent.py --runs 3

# 2. Standard Benchmark (10 Runs)
python tests/benchmark_japan_agent.py

# 3. Ausführlicher Test (20 Runs, Sonnet)
python tests/benchmark_japan_agent.py --runs 20 --model sonnet

# 4. Check Ergebnisse
ls data/eval/
```

---

## 🎯 Wichtige Hinweise

### Excel-Datei Logik:
- **Es wird nur EINE Excel-Datei erstellt** am Ende
- Die Excel enthält die Daten vom **besten Run** (meiste Rows)
- Alle Runs werden im Benchmark CSV gespeichert

### Tokens & Kosten:
- Werden von LangSmith API abgerufen
- Falls LangSmith nicht verfügbar: Werte bleiben 0
- Install `langsmith` für vollständiges Tracking

### Wartezeit zwischen Runs:
- Default: 5 Sekunden
- Verhindert Rate Limits
- Gibt LangSmith Zeit, Daten zu verarbeiten

---

## ✅ Das ist dein Main-Benchmark-Tool!

Einfach, übersichtlich, macht genau was es soll:
- ✅ Multiple Runs für Statistiken
- ✅ Eine Excel-Datei mit HS-Codes
- ✅ Eine CSV mit Benchmark-Daten
- ✅ Echte Tokens & Kosten von LangSmith

**Empfehlung**: Verwende dieses Skript für deine Standard-Benchmarks!

