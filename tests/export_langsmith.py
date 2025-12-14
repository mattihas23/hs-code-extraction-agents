from langsmith import Client
import pandas as pd
from datetime import datetime, timedelta
import os
from pathlib import Path
import sys
from dotenv import load_dotenv
import asyncio
import statistics

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

#import the directories

from src.utils.paths import ENV_FILE, EVAL_DIR, DATA_DIR, LS_JAPAN, LS_EU
#from src.agents.Japan_agent_chapter_6_4_4 import main
#from src.agents.EU_agent_download import main
from src.agents.JP_Reflection import main
load_dotenv(dotenv_path=ENV_FILE)


# LangSmith Client initialisieren
client = Client(api_key=os.getenv("LANGCHAIN_API_KEY"))


#define the project name
Project_name = LS_JAPAN
llm = "gemini-flash"
version_of_the_agent = "jp_agent_v2"
run_agents = True

# LLM Pricing (pro 1 Million Tokens)
LLM_PRICING = {
    # Anthropic Claude
    "haiku": {                     #claude-haiku-3.5
        "input": 0.80,    # $1/1M tokens
        "output": 4.00    # $5/1M tokens
    },
    "claude-sonnet-4": {
        "input": 3.00,    # $3/1M tokens
        "output": 15.00   # $15/1M tokens
    },
    "claude-opus-4": {
        "input": 15.00,   # $15/1M tokens
        "output": 75.00   # $75/1M tokens
    },
    
    # OpenAI
    "gpt-4o": {
        "input": 2.50,    # $2.50/1M tokens
        "output": 10.00   # $10/1M tokens
    },
    "gpt-4o-mini": {
        "input": 0.15,    # $0.15/1M tokens haiku pendent
        "output": 0.60    # $0.60/1M tokens
    },
    "gpt-3.5-turbo": {
        "input": 0.50,    # $0.50/1M tokens
        "output": 1.50    # $1.50/1M tokens
    },
    "gemini-flash": {
    "input": 0.1,           #haiku pendent
    "output": 0.4
  }
}

#run the agent 10 times in a row
#only run agents if rung_agents = True



if run_agents:
    for i in range(12): 
        print(f"Run {i+1}/12")
        main()  


#export the last x runs of the ai agent form langsmith

# Filter runs by tags
filter_tags = [
    f"model:{llm}",
    version_of_the_agent
]

runs = list(client.list_runs(
    project_name=Project_name,
    is_root=True,
    limit=12,
    filter=f'and(has(tags, "{filter_tags[0]}"), has(tags, "{filter_tags[1]}"))'
))

print(f"Filtered runs by tags: {filter_tags}")
print(f"Found {len(runs)} runs matching criteria\n")


# Daten aus allen Runs sammeln
prompt_tokens_list = []
completion_tokens_list = []
total_tokens_list = []
latency_list = []
cost_list = []
successful_runs = 0

pricing = LLM_PRICING[llm]

for run in runs:
    # Tokens
    prompt_tok = run.prompt_tokens if hasattr(run, 'prompt_tokens') else 0
    completion_tok = run.completion_tokens if hasattr(run, 'completion_tokens') else 0
    total_tok = run.total_tokens if hasattr(run, 'total_tokens') else (prompt_tok + completion_tok)
    
    prompt_tokens_list.append(prompt_tok)
    completion_tokens_list.append(completion_tok)
    total_tokens_list.append(total_tok)
    
    # Check if run was successful (has output and no error)
    if hasattr(run, 'status') and run.status == 'success':
        successful_runs += 1
    elif hasattr(run, 'error') and run.error is None and completion_tok > 0:
        successful_runs += 1
    elif completion_tok > 0:  # Has output tokens = likely successful
        successful_runs += 1
    
    # Latency
    if run.start_time and run.end_time:
        lat = (run.end_time - run.start_time).total_seconds()
        latency_list.append(lat)
    
    # Kosten
    input_cost = (prompt_tok / 1_000_000) * pricing["input"]
    output_cost = (completion_tok / 1_000_000) * pricing["output"]
    total_cost = input_cost + output_cost
    cost_list.append(total_cost)

# Statistiken berechnen
print(f"=== Statistiken über {len(runs)} Runs ===\n")

print(f"Success Rate:")
print(f"  Successful Runs: {successful_runs}/{len(runs)}")
print(f"  Success Rate: {(successful_runs/len(runs))*100:.1f}%\n")

print(f"Input Tokens:")
print(f"  Mittelwert: {statistics.mean(prompt_tokens_list):.0f} ± {statistics.stdev(prompt_tokens_list):.0f}")
print(f"  Median: {statistics.median(prompt_tokens_list):.0f}")
print(f"  Range: {min(prompt_tokens_list)} - {max(prompt_tokens_list)}\n")

print(f"Output Tokens:")
print(f"  Mittelwert: {statistics.mean(completion_tokens_list):.0f} ± {statistics.stdev(completion_tokens_list):.0f}")
print(f"  Median: {statistics.median(completion_tokens_list):.0f}")
print(f"  Range: {min(completion_tokens_list)} - {max(completion_tokens_list)}\n")

print(f"Total Tokens:")
print(f"  Mittelwert: {statistics.mean(total_tokens_list):.0f} ± {statistics.stdev(total_tokens_list):.0f}")
print(f"  Median: {statistics.median(total_tokens_list):.0f}")
print(f"  Range: {min(total_tokens_list)} - {max(total_tokens_list)}\n")

print(f"Latency (Sekunden):")
print(f"  Mittelwert: {statistics.mean(latency_list):.2f} ± {statistics.stdev(latency_list):.2f}")
print(f"  Median: {statistics.median(latency_list):.2f}")
print(f"  Range: {min(latency_list):.2f} - {max(latency_list):.2f}\n")

print(f"Kosten (USD):")
print(f"  Average Cost per Run: ${statistics.mean(cost_list):.6f} ± ${statistics.stdev(cost_list):.6f}")
print(f"  Median per Run: ${statistics.median(cost_list):.6f}")
print(f"  Total ({len(runs)} Runs): ${sum(cost_list):.6f}")
print(f"  Projected Cost per 100 Runs: ${statistics.mean(cost_list)*100:.4f} ± ${statistics.stdev(cost_list)*100:.4f}")
print(f"  Range: ${min(cost_list):.6f} - ${max(cost_list):.6f}")

