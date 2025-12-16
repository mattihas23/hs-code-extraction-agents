# Agentic AI - HS Code Extraction System

AI-powered agents for automated extraction of HS (Harmonized System) codes from customs tariff websites using LangGraph workflows and Vision AI.

## 🌍 Supported Countries

- **European Union (EU)** - Chapters 61, 62, 64, 65
- **Japan (JP)** - Footwear and apparel categories
- **Switzerland** - Customs tariff data
- **USA** - US customs data
- **Canada** - Canadian tariff data

## ✨ Key Features

- 🤖 **LangGraph Workflow Automation** - Multi-step agent workflows
- 👁️ **Vision AI** - PDF and image table extraction
- 🌐 **Multi-Country Support** - Extensible agent architecture
- 🔄 **Multiple LLM Models** - Claude Haiku, GPT-4o-mini, Gemini Flash
- 📊 **LangSmith Integration** - Workflow tracking and debugging
- ✅ **Data Validation** - Quality checks against validation datasets
- 🏷️ **Auto-Categorization** - Apparel, Footwear, Accessories

## 📋 Prerequisites

- Python 3.9+
- Chrome/Chromium browser
- Poppler (for PDF processing)
  - **Windows**: [Download Poppler](https://github.com/oschwartz10612/poppler-windows/releases/)
  - **Linux**: `sudo apt-get install poppler-utils`
  - **macOS**: `brew install poppler`

## 🚀 Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd AgenticAI_v
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables**
   
   Create a `.env` file in the root directory:
   ```env
   ANTHROPIC_API_KEY=your_anthropic_key
   OPENAI_API_KEY=your_openai_key
   GOOGLE_API_KEY=your_google_key
   LANGCHAIN_API_KEY=your_langsmith_key
   LANGCHAIN_TRACING_V2=true
   ```

4. **Set Poppler path** (Windows only)
   
   Update the `POPPLER_PATH` in agent files to your Poppler installation location.

## 📁 Project Structure

```
AgenticAI_v/
├── src/
│   ├── agents/              # Country-specific AI agents
│   │   ├── EU_agent_v1.py
│   │   ├── EU_agent_v2.py
│   │   ├── JP_agent_v1.py
│   │   ├── JP_agent_v2.py
│   │   ├── Switzerland_agent.py
│   │   └── USA_agent.py
│   │
│   ├── utils/               # Utility modules
│   │   ├── paths.py
│   │   ├── eu_validation.py
│   │   └── jp_validation.py
│   │
│   └── extract validation data/  # Data extraction scripts
│
├── config/                  # Configuration
│   └── llm_config.py
│
├── data/                    # Data storage
│   ├── eval/                # Evaluation runs
│   └── validation/          # Validation datasets
│
├── tests/                   # Testing suite
└── bin/                     # Binaries (ChromeDriver)
```

## 🎯 Usage

### Running EU Agent

```bash
python src/agents/EU_agent_v1.py
```

This will:
1. Navigate to EU tariff website
2. Download the latest tariff PDF
3. Extract tables from chapters 61, 62, 64, 65
4. Save results to `data/eval/eu_agent_v1_*.xlsx`

### Running Japan Agent

```bash
python src/agents/JP_agent_v1.py
```

This will:
1. Navigate to Japan customs website
2. Extract footwear tariff data
3. Categorize by product type
4. Save results to `data/eval/jp_agent_v1_*.xlsx`

### Data Validation

```bash
python src/utils/eu_validation.py
python src/utils/jp_validation.py
```

## 📊 Output Format

Excel files contain the following columns:

| Column | Description |
|--------|-------------|
| `date` | Extraction date (YYYY-MM-DD) |
| `category` | Product category (Apparel/Footwear/Accessories) |
| `HS_Code` | Harmonized System code (digits only) |
| `Description` | Product description |
| `Duty_rate` | Customs duty rate |
| `Unit` | Special measurement unit |
| `page` | Source PDF page number |

## 🔧 Configuration

### Agent Settings

Edit the following variables in each agent file:

```python
MODEL = "haiku"           # Options: haiku, gpt-4o-mini, gemini-flash
Eval_state = True         # True = save to eval/, False = save to data/
```

### LangSmith Project Names

Defined in `src/utils/paths.py`:
- `LS_EU` - EU agent project
- `LS_JAPAN` - Japan agent project

## 🧪 Testing

Run LangSmith export test:
```bash
python tests/export_langsmith.py
```

Run LLM speed benchmarks:
```bash
python tests/ollama_test_llm_speed.py
```

## 📝 Agent Versions

### EU Agents
- **EU_agent_v1.py** - Production version with Vision AI
- **EU_agent_v2.py** - Enhanced version
- **EU_agent_draft_1/2.py** - Development drafts

### Japan Agents
- **JP_agent_v1.py** - Production version
- **JP_agent_v2.py** - Enhanced version with reflection

## 🛠️ Workflow Visualization

Agents automatically generate workflow diagrams:
- `data/customs_mermaid.png` - Japan workflow
- `data/jp_reflection.png` - Japan v2 workflow

## ⚙️ Models Supported

- **Claude 3.5 Haiku** (Anthropic) - Fast, cost-effective
- **GPT-4o-mini** (OpenAI) - Balanced performance
- **Gemini Flash** (Google) - High-speed processing

## 📌 Notes

- EU agent processes chapters: **61, 62, 64, 65**
  - 61: Knitted/crocheted apparel
  - 62: Non-knitted apparel
  - 64: Footwear
  - 65: Headgear/accessories

- Output files are timestamped: `{country}_agent_v{version}_{model}_{timestamp}.xlsx`

- Evaluation mode (`Eval_state=True`) saves outputs to `data/eval/`

## 🤝 Contributing

This is a specialized customs tariff extraction system. For modifications, please ensure:
- LangSmith tracking is properly configured
- Validation datasets are updated
- Agent naming conventions are followed

## 📄 License

[Add your license information here]

## 🐛 Troubleshooting

### Common Issues

**PDF Download fails**
- Check if ChromeDriver version matches Chrome browser
- Verify download directory permissions

**Vision AI errors**
- Ensure API keys are correctly set in `.env`
- Check rate limits for your API plan

**Poppler not found**
- Set `POPPLER_PATH` to your Poppler bin directory
- Verify Poppler installation

---

**Last Updated**: December 2024

