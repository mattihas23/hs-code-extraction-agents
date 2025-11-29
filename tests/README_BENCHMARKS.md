# Japan Agent Benchmark Tests

Zwei Test-Suiten zum Benchmarking des Japan Agents mit LangSmith Integration.

## 📋 Übersicht

### 1. `test_japan_agent_benchmark.py` - Basic Benchmark
Einfache Version mit direkter Zeitmessung und Basis-Statistiken.

### 2. `test_japan_agent_benchmark_advanced.py` - Advanced Benchmark
Erweiterte Version mit LangSmith API Integration und detaillierten Reports.

---

## 🚀 Quick Start

### Basic Benchmark (10 Runs, Haiku Modell)
```bash
python tests/test_japan_agent_benchmark.py
```

### Custom Runs & Model
```bash
python tests/test_japan_agent_benchmark.py --runs 5 --model sonnet
```

### Advanced mit HTML Report
```bash
python tests/test_japan_agent_benchmark_advanced.py --runs 10 --html
```

---

## 📊 Features Comparison

| Feature | Basic | Advanced |
|---------|-------|----------|
| Latency Tracking | ✅ | ✅ |
| Success Rate | ✅ | ✅ |
| Data Extraction Stats | ✅ | ✅ |
| Token Usage | ⚠️ Manual | ✅ LangSmith API |
| Cost Calculation | ⚠️ Estimated | ✅ **Direct from LangSmith** 💰 |
| Real-time Cost Tracking | ❌ | ✅ Per Run |
| CSV Export | ✅ | ✅ |
| JSON Export | ❌ | ✅ |
| HTML Report | ❌ | ✅ |
| Throughput Metrics | ❌ | ✅ |
| Per-Node Analytics | ❌ | ✅ (with LangSmith) |

---

## 🔧 Installation

### Basis Requirements
```bash
pip install pandas selenium webdriver-manager langchain-anthropic
```

### Für Advanced Version (empfohlen)
```bash
pip install langsmith
```

---

## ⚙️ Configuration

### 1. Environment Variables (.env)

```bash
# Required: LLM API Keys
ANTHROPIC_API_KEY=sk-ant-...
# OR
OPENAI_API_KEY=sk-proj-...
# OR
GOOGLE_API_KEY=AIza...

# Optional: LangSmith Tracking
LANGCHAIN_API_KEY=lsv2_pt_...
LANGCHAIN_TRACING_V2=true
LANGCHAIN_PROJECT=japan-tariff-scraper-benchmark
```

### 2. Modell auswählen

Verfügbare Modelle aus `config/llm_config.py`:
- Claude: `haiku`, `sonnet`, `opus`
- OpenAI: `gpt-4o`, `gpt-4o-mini`, `gpt-3.5-turbo`
- Gemini: `gemini-pro`, `gemini-flash`, `gemini-flash-8b`

---

## 📖 Usage Examples

### Basic Benchmark

#### Standard (10 Runs, Haiku)
```bash
python tests/test_japan_agent_benchmark.py
```

#### Custom Configuration
```bash
# 5 Runs mit Sonnet
python tests/test_japan_agent_benchmark.py --runs 5 --model sonnet

# 3 Runs mit GPT-4o
python tests/test_japan_agent_benchmark.py --runs 3 --model gpt-4o

# Custom Output Filename
python tests/test_japan_agent_benchmark.py --runs 10 --output my_benchmark.csv
```

### Advanced Benchmark

#### Mit allen Features
```bash
python tests/test_japan_agent_benchmark_advanced.py --runs 10 --html --json
```

#### Verschiedene Modelle testen
```bash
# Claude Sonnet
python tests/test_japan_agent_benchmark_advanced.py --runs 5 --model sonnet --html

# OpenAI GPT-4o-mini
python tests/test_japan_agent_benchmark_advanced.py --runs 5 --model gpt-4o-mini --html

# Gemini Flash
python tests/test_japan_agent_benchmark_advanced.py --runs 5 --model gemini-flash --html
```

#### Schneller Test (3 Runs)
```bash
python tests/test_japan_agent_benchmark_advanced.py --runs 3 --html
```

---

## 📈 Output Files

### Location
Alle Outputs werden in `data/eval/` gespeichert:

```
data/
└── eval/
    ├── benchmark_haiku_20241129_143022.csv      # CSV mit Run-Daten
    ├── benchmark_haiku_20241129_143022.json     # JSON mit vollständigen Stats
    └── benchmark_haiku_20241129_143022.html     # HTML Report
```

### CSV Format
```csv
run_number,model,timestamp,success,latency,input_tokens,output_tokens,rows_extracted,error
1,haiku,2024-11-29T14:30:22,True,45.32,12500,850,156,
2,haiku,2024-11-29T14:31:15,True,43.21,12300,820,152,
...
```

### JSON Structure
```json
{
  "model": "haiku",
  "provider": "anthropic",
  "total_runs": 10,
  "success_rate": 100.0,
  "latency": {
    "avg": 44.5,
    "min": 42.1,
    "max": 47.8
  },
  "tokens": {
    "avg_input": 12400,
    "avg_output": 835,
    "total_input": 124000,
    "total_output": 8350
  },
  "cost": {
    "total": 0.0414,
    "per_run": 0.00414
  },
  "runs": [...]
}
```

---

## 📊 Interpreting Results

### Console Output Example

```
==================================================================================
ADVANCED BENCHMARK RESULTS - Japan Agent
==================================================================================

⚙️  CONFIGURATION:
  Model:             haiku
  Provider:          ANTHROPIC
  Project:           japan-tariff-scraper-benchmark

📊 OVERALL STATISTICS:
  Total Runs:        10
  Successful:        10 ✓
  Failed:            0 ✗
  Success Rate:      100.0%
  Total Duration:    445.23s (7.4min)

⏱️  LATENCY STATISTICS:
  Average:           44.52s
  Median:            44.30s
  Min / Max:         42.10s / 47.80s
  Per Run (total):   44.52s

🎯 TOKEN USAGE:
  Avg Input:         12,400 tokens/run
  Avg Output:          835 tokens/run
  Total Input:      124,000 tokens
  Total Output:       8,350 tokens
  Grand Total:      132,350 tokens

💰 COST ANALYSIS (haiku):
  Input Cost:        $0.0310
  Output Cost:       $0.0104
  Total Cost:        $0.0414
  Cost per Run:      $0.0041

📦 DATA EXTRACTION:
  Avg Rows/Run:          156
  Total Rows:          1,560
  Min / Max:         152 / 162

🚀 THROUGHPUT:
  Runs/Hour:            80.9
  Rows/Hour:        12,620

==================================================================================
```

### Key Metrics Explained

#### Latency
- **Average**: Durchschnittliche Zeit pro Run
- **Median**: Mittlerer Wert (aussagekräftiger bei Ausreißern)
- **Min/Max**: Schnellster/langsamster Run

#### Token Usage
- **Input Tokens**: Tokens die zum Model gesendet werden (Prompts + Context)
- **Output Tokens**: Tokens die das Model generiert (Antworten)
- **Total**: Summe aller Tokens

#### Cost
- Basiert auf aktuellen Provider-Preisen
- **Per Run**: Durchschnittliche Kosten pro einzelnem Run
- **Total**: Gesamtkosten für alle Runs

#### Throughput
- **Runs/Hour**: Wie viele Läufe pro Stunde möglich sind
- **Rows/Hour**: Wie viele Datenzeilen pro Stunde extrahiert werden können

---

## 🎯 Use Cases

### 1. Modell-Vergleich
```bash
# Teste verschiedene Modelle mit gleicher Config
for model in haiku sonnet gpt-4o-mini gemini-flash; do
    python tests/test_japan_agent_benchmark_advanced.py \
        --runs 5 \
        --model $model \
        --html
done
```

### 2. Performance Monitoring
Führe regelmäßig Benchmarks aus, um:
- Performance-Regression zu erkennen
- Optimierungen zu validieren
- Baseline-Metriken zu etablieren

### 3. Kosten-Optimierung
Vergleiche verschiedene Modelle um das beste Preis-Leistungs-Verhältnis zu finden:

```bash
# Günstigste Optionen testen
python tests/test_japan_agent_benchmark_advanced.py --runs 10 --model haiku --html
python tests/test_japan_agent_benchmark_advanced.py --runs 10 --model gpt-4o-mini --html
python tests/test_japan_agent_benchmark_advanced.py --runs 10 --model gemini-flash-8b --html
```

### 4. Load Testing
```bash
# Teste mit vielen Runs für Production-Readiness
python tests/test_japan_agent_benchmark_advanced.py --runs 50 --model haiku --html
```

---

## 🔍 LangSmith Integration

### Viewing Traces

Nach dem Benchmark kannst du detaillierte Traces in LangSmith ansehen:

1. Gehe zu https://smith.langchain.com/
2. Wähle dein Projekt: `japan-tariff-scraper-benchmark`
3. Analysiere:
   - Token-Verbrauch pro Node
   - **Echte Kosten pro Request** 💰
   - Latency pro LLM Call
   - Fehler und Warnings
   - Input/Output für jeden Step

### Automatisches Cost Tracking 💰

**NEU:** Das Advanced Benchmark-Skript holt Kosten **direkt von LangSmith**:

```python
# Kosten werden automatisch von LangSmith API abgerufen
result['total_cost'] = langsmith_data.get('total_cost', 0.0)
result['input_cost'] = langsmith_data.get('input_cost', 0.0)  
result['output_cost'] = langsmith_data.get('output_cost', 0.0)
```

**Output zeigt:**
```
💰 COST ANALYSIS (haiku) [✓ LangSmith]:
  Input Cost:        $0.0310
  Output Cost:       $0.0104
  Total Cost:        $0.0414
  Cost per Run:      $0.0041
  Source:            Direct from LangSmith API ✓
```

### Manuelles Cost Fetching

Für bereits gelaufene Benchmarks kannst du Kosten nachträglich abrufen:

```bash
# Hole Kosten für alle Runs der letzten 7 Tage
python tests/fetch_langsmith_costs.py --project japan-tariff-scraper-benchmark

# Custom Zeitraum und Limit
python tests/fetch_langsmith_costs.py --project my-project --days 30 --limit 200

# Speichere in custom CSV
python tests/fetch_langsmith_costs.py --output my_costs.csv
```

### Was LangSmith automatisch trackt:

- ✅ Input/Output Tokens für jeden LLM Call
- ✅ **Echte Kosten pro Request** (direkt vom Provider)
- ✅ Prompt Cost (Input)
- ✅ Completion Cost (Output)
- ✅ Latency per Node
- ✅ Success/Failure Status
- ✅ Complete execution traces
- ✅ Model-spezifische Pricing

---

## 💰 Cost Tracking Tools

### 1. Real-time Cost Tracking (Advanced Benchmark)

Das Advanced Benchmark holt automatisch Kosten von LangSmith:

```bash
python tests/test_japan_agent_benchmark_advanced.py --runs 10 --html
```

**Output während des Runs:**
```
Run #1 (Model: haiku)
──────────────────────────────────────────────────────────────────────────────
  ✓ Success!
  ⏱️  Latency: 44.52s
  📦 Rows: 156
  🔍 Fetching data from LangSmith...
  💰 Cost: $0.00414 (from LangSmith)
  🎯 Tokens: 12,400 input, 835 output
```

### 2. Batch Cost Analysis (für historische Daten)

```bash
# Analysiere alle Runs der letzten 7 Tage
python tests/fetch_langsmith_costs.py

# Letzte 30 Tage, max 200 Runs
python tests/fetch_langsmith_costs.py --days 30 --limit 200

# Anderes Projekt
python tests/fetch_langsmith_costs.py --project my-custom-project
```

**Output:**
```
==================================================================================
LANGSMITH COST SUMMARY
==================================================================================

📊 OVERVIEW:
  Total Runs:        50
  Successful:        48
  Success Rate:      96.0%

💰 COSTS (Successful Runs):
  Total Cost:        $0.1987
  Average per Run:   $0.00414
  Min Cost:          $0.00398
  Max Cost:          $0.00431

🎯 TOKENS (Successful Runs):
  Total Tokens:      636,800
  Average per Run:   13,267
  Input Tokens:      595,200
  Output Tokens:     41,600
```

### 3. Cost Comparison zwischen Modellen

```bash
# Vergleiche Kosten verschiedener Modelle
python tests/compare_models.py --run-benchmarks --runs 5 \
    --models haiku sonnet gpt-4o-mini gemini-flash --html
```

**Zeigt:**
- Cost per Run für jedes Modell
- Token-Effizienz
- Preis-Leistungs-Verhältnis
- HTML Report mit Rankings

---

## 🐛 Troubleshooting

### Problem: "No API key found"
**Lösung**: Stelle sicher, dass API Keys in `.env` gesetzt sind:
```bash
ANTHROPIC_API_KEY=sk-ant-...
```

### Problem: "langsmith package not installed"
**Lösung**: Installiere langsmith:
```bash
pip install langsmith
```

### Problem: Rate Limits
**Lösung**: 
- Reduziere `--runs`
- Erhöhe Wartezeit im Code (default: 5s)
- Verwende günstigere/schnellere Modelle

### Problem: Browser nicht gefunden
**Lösung**:
```bash
pip install --upgrade selenium webdriver-manager
```

### Problem: Timeout Errors
**Lösung**:
- Erhöhe Timeouts im Agent-Code
- Prüfe Internet-Verbindung
- Verwende robustere Error Handling

---

## 📈 Best Practices

### 1. Baseline erstellen
```bash
# Erstelle initiales Baseline
python tests/test_japan_agent_benchmark_advanced.py --runs 10 --model haiku --html
# Speichere die Ergebnisse als Baseline
```

### 2. Regelmäßige Tests
- Führe Benchmarks nach jedem größeren Update durch
- Vergleiche mit Baseline
- Dokumentiere Änderungen

### 3. Multi-Model Testing
```bash
# Teste alle wichtigen Modelle
for model in haiku sonnet gpt-4o gemini-pro; do
    python tests/test_japan_agent_benchmark_advanced.py \
        --runs 5 --model $model --html --json
done
```

### 4. CI/CD Integration
Integriere Benchmarks in deine CI/CD Pipeline:
```yaml
# .github/workflows/benchmark.yml
- name: Run Benchmark
  run: |
    python tests/test_japan_agent_benchmark_advanced.py --runs 3
```

---

## 🎓 Example Workflow

### Complete Model Comparison

```bash
#!/bin/bash
# benchmark_all_models.sh

RUNS=5

echo "Starting comprehensive benchmark..."

for model in haiku sonnet gpt-4o-mini gpt-4o gemini-flash gemini-pro; do
    echo ""
    echo "=========================================="
    echo "Testing model: $model"
    echo "=========================================="
    
    python tests/test_japan_agent_benchmark_advanced.py \
        --runs $RUNS \
        --model $model \
        --html \
        --json
    
    echo "Completed: $model"
    sleep 10  # Pause between models
done

echo ""
echo "All benchmarks completed!"
echo "Check results in data/eval/"
```

---

## 📚 Further Reading

- [LangSmith Documentation](https://docs.smith.langchain.com/)
- [LangChain Tracing Guide](https://python.langchain.com/docs/langsmith/walkthrough)
- [Model Comparison](../config/MODEL_COMPARISON.md)

---

## 💡 Tips

1. **Start Small**: Beginne mit `--runs 3` für schnelle Tests
2. **Use LangSmith**: Aktiviere LangSmith für detaillierte Insights
3. **Compare Models**: Teste verschiedene Modelle für deine Use Case
4. **Monitor Costs**: Behalte Token-Verbrauch und Kosten im Auge
5. **Save Results**: HTML Reports sind großartig für Präsentationen

---

**Last Updated**: November 2024  
**Maintainer**: AgenticAI Team

