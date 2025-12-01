"""
Einfaches Benchmark für Japan Agent
------------------------------------
Führt den Japan Agent mehrfach aus und erstellt:
- Benchmark-Statistiken (Latency, Tokens, Kosten)
- Excel-Datei mit HS-Codes (nur einmal am Ende)
- Eine zentrale CSV-Datei mit allen Ergebnissen

Usage:
    python tests/benchmark_japan_agent.py
    python tests/benchmark_japan_agent.py --runs 5
    python tests/benchmark_japan_agent.py --runs 10 --model sonnet
"""

import sys
import os
import time
import argparse
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any
import pandas as pd
from dotenv import load_dotenv

# Add project root to path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.agents.Japan_agent_chapter_6_4_4 import create_scraper_graph, ScraperState
from src.utils.paths import ENV_FILE, EVAL_DIR, DATA_DIR, JAPAN_URL, LS_JAPAN
from config.llm_config import MODELS, MODEL_PROVIDERS

# Load environment variables
load_dotenv(dotenv_path=ENV_FILE)

# Configure LangSmith
os.environ["LANGCHAIN_TRACING_V2"] = "true"
os.environ["LANGCHAIN_PROJECT"] = f"{LS_JAPAN}-benchmark"

# LangSmith Client (optional)
try:
    from langsmith import Client
    LANGSMITH_AVAILABLE = True
except ImportError:
    LANGSMITH_AVAILABLE = False


def run_single_test(run_number: int, model: str, langsmith_client=None) -> Dict[str, Any]:
    """
    Führt einen einzelnen Test durch
    
    Returns:
        Dict mit Ergebnissen inkl. extracted_data
    """
    print(f"\n{'='*80}")
    print(f"Run #{run_number}")
    print(f"{'='*80}")
    
    result = {
        'run_number': run_number,
        'model': model,
        'timestamp': datetime.now().isoformat(),
        'success': False,
        'latency': 0,
        'input_tokens': 0,
        'output_tokens': 0,
        'total_cost': 0.0,
        'rows_extracted': 0,
        'tariff_year': 0,
        'tariff_month': 0,
        'tariff_day': 0,
        'tariff_link': '',
        'error': None,
        'extracted_data': []  # Für Excel-Export
    }
    
    initial_state: ScraperState = {
        "url": JAPAN_URL,
        "driver": None,
        "html_content": "",
        "tariff_link": "",
        "tariff_year": 0,
        "tariff_month": 0,
        "tariff_day": 0,
        "tariff_html": "",
        "tables": [],
        "subset_tables": [],
        "error": ""
    }
    
    try:
        app = create_scraper_graph()
        
        start_time = time.time()
        
        # Run mit Config für LangSmith Tracking
        from langchain_core.runnables import RunnableConfig
        config = RunnableConfig()
        
        final_state = app.invoke(initial_state, config=config)
        end_time = time.time()
        
        result['latency'] = end_time - start_time
        
        # Extract data from final state
        result['tariff_year'] = final_state.get('tariff_year', 0)
        result['tariff_month'] = final_state.get('tariff_month', 0)
        result['tariff_day'] = final_state.get('tariff_day', 0)
        result['tariff_link'] = final_state.get('tariff_link', '')
        
        if final_state.get("error"):
            result['error'] = final_state['error']
            print(f"  ✗ Error: {final_state['error']}")
        else:
            result['success'] = True
            extracted_data = final_state.get('extracted_tariff_data', [])
            result['rows_extracted'] = len(extracted_data)
            result['extracted_data'] = extracted_data  # Speichere für Excel
            
            print(f"  ✓ Success!")
            print(f"  ⏱️  Latency: {result['latency']:.2f}s")
            print(f"  📦 Rows extracted: {result['rows_extracted']}")
            print(f"  📅 Tariff Date: {result['tariff_year']}-{result['tariff_month']:02d}-{result['tariff_day']:02d}")
        
        # Versuche LangSmith-Daten zu holen (Tokens & Kosten)
        if hasattr(config, 'run_id') and langsmith_client:
            run_id = str(config.run_id)
            print(f"  🔍 Fetching tokens & costs from LangSmith...")
            time.sleep(2)  # Warte kurz
            
            try:
                run_data = langsmith_client.read_run(run_id)
                
                # Sammle Tokens und Kosten
                input_tokens = 0
                output_tokens = 0
                total_cost = 0.0
                
                # Check parent run
                if hasattr(run_data, 'total_cost') and run_data.total_cost:
                    total_cost += float(run_data.total_cost)
                
                # Check child runs
                if hasattr(run_data, 'child_runs'):
                    for child in run_data.child_runs:
                        # Tokens
                        if hasattr(child, 'outputs') and child.outputs:
                            usage = child.outputs.get('usage_metadata', {})
                            input_tokens += usage.get('input_tokens', 0)
                            output_tokens += usage.get('output_tokens', 0)
                        
                        # Costs
                        if hasattr(child, 'total_cost') and child.total_cost:
                            total_cost += float(child.total_cost)
                
                result['input_tokens'] = input_tokens
                result['output_tokens'] = output_tokens
                result['total_cost'] = total_cost
                
                print(f"  🎯 Tokens: {input_tokens:,} input, {output_tokens:,} output")
                print(f"  💰 Cost: ${total_cost:.5f}")
                
            except Exception as e:
                print(f"  ⚠️  Could not fetch LangSmith data: {e}")
        
    except Exception as e:
        result['error'] = str(e)
        print(f"  ✗ Exception: {str(e)[:100]}")
    
    return result


def print_summary(runs: List[Dict], model: str):
    """Gibt Zusammenfassung aus"""
    
    successful_runs = [r for r in runs if r['success']]
    
    print("\n" + "="*80)
    print("BENCHMARK RESULTS")
    print("="*80)
    
    print(f"\n📊 OVERALL:")
    print(f"  Model:             {model}")
    print(f"  Total Runs:        {len(runs)}")
    print(f"  Successful:        {len(successful_runs)} ✓")
    print(f"  Failed:            {len(runs) - len(successful_runs)} ✗")
    print(f"  Success Rate:      {len(successful_runs)/len(runs)*100:.1f}%")
    
    if successful_runs:
        latencies = [r['latency'] for r in successful_runs]
        print(f"\n⏱️  LATENCY:")
        print(f"  Average:           {sum(latencies)/len(latencies):.2f}s")
        print(f"  Min / Max:         {min(latencies):.2f}s / {max(latencies):.2f}s")
        
        # Tokens
        input_tokens = [r['input_tokens'] for r in successful_runs if r.get('input_tokens')]
        output_tokens = [r['output_tokens'] for r in successful_runs if r.get('output_tokens')]
        
        if input_tokens:
            print(f"\n🎯 TOKENS:")
            print(f"  Avg Input:         {sum(input_tokens)/len(input_tokens):,.0f}")
            print(f"  Avg Output:        {sum(output_tokens)/len(output_tokens):,.0f}")
            print(f"  Total Input:       {sum(input_tokens):,}")
            print(f"  Total Output:      {sum(output_tokens):,}")
        
        # Costs
        costs = [r['total_cost'] for r in successful_runs if r.get('total_cost', 0) > 0]
        if costs:
            print(f"\n💰 COSTS:")
            print(f"  Total:             ${sum(costs):.4f}")
            print(f"  Average per Run:   ${sum(costs)/len(costs):.5f}")
            print(f"  Min / Max:         ${min(costs):.5f} / ${max(costs):.5f}")
        
        # Data
        rows = [r['rows_extracted'] for r in successful_runs]
        print(f"\n📦 DATA EXTRACTION:")
        print(f"  Avg Rows/Run:      {sum(rows)/len(rows):.0f}")
        print(f"  Total Rows:        {sum(rows):,}")
    
    print("\n" + "="*80)


def save_results(runs: List[Dict], model: str) -> tuple[Path, Path]:
    """
    Speichert Ergebnisse
    
    Returns:
        (benchmark_csv_path, excel_data_path)
    """
    EVAL_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # 1. Benchmark CSV (alle Runs)
    benchmark_file = EVAL_DIR / f"benchmark_{model}_{timestamp}.csv"
    
    # Prepare data (ohne extracted_data)
    csv_data = []
    for run in runs:
        row = {k: v for k, v in run.items() if k != 'extracted_data'}
        csv_data.append(row)
    
    df_benchmark = pd.DataFrame(csv_data)
    df_benchmark.to_csv(benchmark_file, index=False)
    print(f"\n💾 Benchmark saved: {benchmark_file}")
    
    # 2. Excel mit HS-Codes (nur von erfolgreichem Run)
    excel_file = None
    successful_runs = [r for r in runs if r['success'] and r.get('extracted_data')]
    
    if successful_runs:
        # Nimm den Run mit den meisten Daten
        best_run = max(successful_runs, key=lambda r: len(r['extracted_data']))
        
        if best_run['extracted_data']:
            # Erstelle DataFrame
            df_tariff = pd.DataFrame(best_run['extracted_data'])
            
            # Spaltenreihenfolge
            if not df_tariff.empty:
                column_order = ['date', 'category', 'col_1', 'col_2', 'col_3', 'source_url']
                df_tariff = df_tariff[column_order]
                
                # Filename mit Datum
                year = best_run['tariff_year']
                month = best_run['tariff_month']
                day = best_run['tariff_day']
                
                excel_file = EVAL_DIR / f"jp_tariff_data_{year}-{month:02d}-{day:02d}_{timestamp}.xlsx"
                df_tariff.to_excel(excel_file, index=False)
                
                print(f"💾 HS Codes saved: {excel_file}")
                print(f"   Rows: {len(df_tariff)}")
                print(f"   Breakdown:")
                print(df_tariff['category'].value_counts().to_string())
    
    return benchmark_file, excel_file


def main():
    parser = argparse.ArgumentParser(description='Simple Japan Agent Benchmark')
    parser.add_argument('--runs', type=int, default=10, help='Number of runs (default: 10)')
    parser.add_argument('--model', type=str, default='haiku', choices=list(MODELS.keys()))
    
    args = parser.parse_args()
    
    # Check API keys
    if not os.environ.get("ANTHROPIC_API_KEY") and not os.environ.get("OPENAI_API_KEY"):
        print("❌ Error: No API keys found!")
        sys.exit(1)
    
    # Initialize LangSmith client
    langsmith_client = None
    if LANGSMITH_AVAILABLE and os.environ.get("LANGCHAIN_API_KEY"):
        try:
            langsmith_client = Client()
            print("✓ LangSmith tracking enabled")
        except:
            print("⚠️  LangSmith client could not be initialized")
    else:
        print("⚠️  LangSmith not available (install: pip install langsmith)")
    
    # Header
    print("\n" + "="*80)
    print("JAPAN AGENT BENCHMARK")
    print("="*80)
    print(f"\nConfiguration:")
    print(f"  Runs:      {args.runs}")
    print(f"  Model:     {args.model}")
    print(f"  Provider:  {MODEL_PROVIDERS.get(args.model, 'unknown').upper()}")
    print(f"  Project:   {os.environ.get('LANGCHAIN_PROJECT')}")
    
    # Run benchmarks
    runs = []
    start_time = time.time()
    
    for i in range(1, args.runs + 1):
        result = run_single_test(i, args.model, langsmith_client)
        runs.append(result)
        
        # Pause zwischen Runs
        if i < args.runs:
            wait_time = 5
            print(f"\n⏸️  Waiting {wait_time}s...")
            time.sleep(wait_time)
    
    end_time = time.time()
    
    print(f"\n⏱️  Total Duration: {end_time - start_time:.2f}s ({(end_time - start_time)/60:.1f}min)")
    
    # Print summary
    print_summary(runs, args.model)
    
    # Save results
    benchmark_file, excel_file = save_results(runs, args.model)
    
    # LangSmith link
    if os.environ.get("LANGCHAIN_TRACING_V2") == "true":
        print(f"\n🔗 View traces: https://smith.langchain.com/")
        print(f"   Project: {os.environ.get('LANGCHAIN_PROJECT')}")
    
    print("\n✅ Benchmark completed!")
    print(f"\n📁 Files created:")
    print(f"   - Benchmark: {benchmark_file}")
    if excel_file:
        print(f"   - HS Codes:  {excel_file}")


if __name__ == "__main__":
    main()

