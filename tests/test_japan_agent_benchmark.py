"""
Benchmark Test für Japan Agent mit LangSmith Tracking
------------------------------------------------------
Führt den Japan Agent mehrfach aus und berechnet:
- Durchschnittliche Latency
- Token-Verbrauch (Input/Output)
- Success Rate
- Fehleranalyse

Usage:
    python tests/test_japan_agent_benchmark.py
    python tests/test_japan_agent_benchmark.py --runs 5
    python tests/test_japan_agent_benchmark.py --runs 10 --model sonnet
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
from config.llm_config import get_llm, MODELS

# Load environment variables
load_dotenv(dotenv_path=ENV_FILE)

# Configure LangSmith
os.environ["LANGCHAIN_TRACING_V2"] = "true"
os.environ["LANGCHAIN_PROJECT"] = f"{LS_JAPAN}-benchmark"


class BenchmarkStats:
    """Sammelt und berechnet Benchmark-Statistiken"""
    
    def __init__(self):
        self.runs: List[Dict[str, Any]] = []
        self.start_time = None
        self.end_time = None
    
    def add_run(self, run_data: Dict[str, Any]):
        """Fügt einen Lauf hinzu"""
        self.runs.append(run_data)
    
    def calculate_statistics(self) -> Dict[str, Any]:
        """Berechnet Durchschnitts-Statistiken"""
        if not self.runs:
            return {}
        
        successful_runs = [r for r in self.runs if r['success']]
        failed_runs = [r for r in self.runs if not r['success']]
        
        stats = {
            'total_runs': len(self.runs),
            'successful_runs': len(successful_runs),
            'failed_runs': len(failed_runs),
            'success_rate': len(successful_runs) / len(self.runs) * 100,
            'total_duration': self.end_time - self.start_time if self.end_time else 0,
        }
        
        if successful_runs:
            # Latency Statistics
            latencies = [r['latency'] for r in successful_runs]
            stats['avg_latency'] = sum(latencies) / len(latencies)
            stats['min_latency'] = min(latencies)
            stats['max_latency'] = max(latencies)
            
            # Token Statistics (wenn verfügbar)
            input_tokens = [r.get('input_tokens', 0) for r in successful_runs if r.get('input_tokens')]
            output_tokens = [r.get('output_tokens', 0) for r in successful_runs if r.get('output_tokens')]
            
            if input_tokens:
                stats['avg_input_tokens'] = sum(input_tokens) / len(input_tokens)
                stats['total_input_tokens'] = sum(input_tokens)
            
            if output_tokens:
                stats['avg_output_tokens'] = sum(output_tokens) / len(output_tokens)
                stats['total_output_tokens'] = sum(output_tokens)
            
            # Data extraction statistics
            rows_extracted = [r.get('rows_extracted', 0) for r in successful_runs]
            if rows_extracted:
                stats['avg_rows_extracted'] = sum(rows_extracted) / len(rows_extracted)
                stats['total_rows_extracted'] = sum(rows_extracted)
        
        return stats
    
    def print_summary(self):
        """Gibt eine formatierte Zusammenfassung aus"""
        stats = self.calculate_statistics()
        
        print("\n" + "=" * 80)
        print("BENCHMARK RESULTS - Japan Agent")
        print("=" * 80)
        
        # Overall Statistics
        print(f"\n📊 OVERALL STATISTICS:")
        print(f"  Total Runs:        {stats['total_runs']}")
        print(f"  Successful:        {stats['successful_runs']} ✓")
        print(f"  Failed:            {stats['failed_runs']} ✗")
        print(f"  Success Rate:      {stats['success_rate']:.1f}%")
        print(f"  Total Duration:    {stats['total_duration']:.2f}s")
        
        # Latency Statistics
        if stats.get('avg_latency'):
            print(f"\n⏱️  LATENCY STATISTICS:")
            print(f"  Average:           {stats['avg_latency']:.2f}s")
            print(f"  Minimum:           {stats['min_latency']:.2f}s")
            print(f"  Maximum:           {stats['max_latency']:.2f}s")
            print(f"  Per Run:           {stats['total_duration'] / stats['total_runs']:.2f}s")
        
        # Token Statistics
        if stats.get('avg_input_tokens'):
            print(f"\n🎯 TOKEN USAGE:")
            print(f"  Avg Input Tokens:  {stats['avg_input_tokens']:.0f}")
            print(f"  Avg Output Tokens: {stats.get('avg_output_tokens', 0):.0f}")
            print(f"  Total Input:       {stats.get('total_input_tokens', 0):,}")
            print(f"  Total Output:      {stats.get('total_output_tokens', 0):,}")
            
            # Cost estimation (using Haiku pricing as default)
            input_cost = stats.get('total_input_tokens', 0) * 0.25 / 1_000_000
            output_cost = stats.get('total_output_tokens', 0) * 1.25 / 1_000_000
            total_cost = input_cost + output_cost
            print(f"\n💰 ESTIMATED COST (Haiku pricing):")
            print(f"  Input Cost:        ${input_cost:.4f}")
            print(f"  Output Cost:       ${output_cost:.4f}")
            print(f"  Total Cost:        ${total_cost:.4f}")
        
        # Data Extraction Statistics
        if stats.get('avg_rows_extracted'):
            print(f"\n📦 DATA EXTRACTION:")
            print(f"  Avg Rows/Run:      {stats['avg_rows_extracted']:.0f}")
            print(f"  Total Rows:        {stats.get('total_rows_extracted', 0)}")
        
        # Failed Runs Details
        failed_runs = [r for r in self.runs if not r['success']]
        if failed_runs:
            print(f"\n❌ FAILED RUNS DETAILS:")
            for i, run in enumerate(failed_runs, 1):
                print(f"  Run #{run['run_number']}: {run.get('error', 'Unknown error')[:60]}")
        
        print("\n" + "=" * 80)
    
    def save_to_csv(self, filename: str = None):
        """Speichert Ergebnisse als CSV"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"japan_agent_benchmark_{timestamp}.csv"
        
        # Erstelle EVAL_DIR falls nicht vorhanden
        EVAL_DIR.mkdir(parents=True, exist_ok=True)
        
        filepath = EVAL_DIR / filename
        
        # Konvertiere zu DataFrame
        df = pd.DataFrame(self.runs)
        df.to_csv(filepath, index=False)
        
        print(f"\n💾 Results saved to: {filepath}")
        return filepath


def run_single_test(run_number: int, model: str = "haiku") -> Dict[str, Any]:
    """
    Führt einen einzelnen Test-Lauf durch
    
    Args:
        run_number: Lauf-Nummer
        model: Modell-Name aus config.llm_config
    
    Returns:
        Dict mit Ergebnissen
    """
    print(f"\n{'─' * 80}")
    print(f"Run #{run_number} (Model: {model})")
    print(f"{'─' * 80}")
    
    result = {
        'run_number': run_number,
        'model': model,
        'timestamp': datetime.now().isoformat(),
        'success': False,
        'latency': 0,
        'input_tokens': 0,
        'output_tokens': 0,
        'rows_extracted': 0,
        'error': None
    }
    
    # Initial State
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
        # Erstelle Graph
        app = create_scraper_graph()
        
        # Starte Timer
        start_time = time.time()
        
        # Führe aus
        print("Starting agent execution...")
        final_state = app.invoke(initial_state)
        
        # Stoppe Timer
        end_time = time.time()
        latency = end_time - start_time
        
        result['latency'] = latency
        
        # Check für Fehler
        if final_state.get("error"):
            result['error'] = final_state['error']
            print(f"  ✗ Error: {final_state['error']}")
        else:
            result['success'] = True
            
            # Extrahiere Daten
            extracted_data = final_state.get('extracted_tariff_data', [])
            result['rows_extracted'] = len(extracted_data)
            
            print(f"  ✓ Success!")
            print(f"  ⏱️  Latency: {latency:.2f}s")
            print(f"  📦 Rows extracted: {result['rows_extracted']}")
        
        # Hinweis: Token-Counts müssen von LangSmith abgerufen werden
        # Das würde eine zusätzliche API-Abfrage erfordern
        print(f"  💡 Token usage will be tracked in LangSmith")
        
    except Exception as e:
        result['error'] = str(e)
        print(f"  ✗ Exception: {str(e)[:100]}")
    
    return result


def run_benchmark(num_runs: int = 10, model: str = "haiku") -> BenchmarkStats:
    """
    Führt mehrere Benchmark-Läufe durch
    
    Args:
        num_runs: Anzahl der Läufe
        model: Modell-Name
    
    Returns:
        BenchmarkStats Objekt mit Ergebnissen
    """
    print("\n" + "=" * 80)
    print("JAPAN AGENT BENCHMARK TEST")
    print("=" * 80)
    print(f"\nConfiguration:")
    print(f"  Number of runs: {num_runs}")
    print(f"  Model: {model}")
    print(f"  LangSmith Project: {os.environ.get('LANGCHAIN_PROJECT')}")
    print(f"  URL: {JAPAN_URL}")
    
    stats = BenchmarkStats()
    stats.start_time = time.time()
    
    # Führe Läufe durch
    for i in range(1, num_runs + 1):
        run_result = run_single_test(i, model)
        stats.add_run(run_result)
        
        # Kurze Pause zwischen Läufen (um Rate Limits zu vermeiden)
        if i < num_runs:
            print(f"\n⏸️  Waiting 5 seconds before next run...")
            time.sleep(5)
    
    stats.end_time = time.time()
    
    return stats


def main():
    """Hauptfunktion"""
    parser = argparse.ArgumentParser(
        description='Benchmark test for Japan Agent with LangSmith tracking'
    )
    parser.add_argument(
        '--runs',
        type=int,
        default=10,
        help='Number of runs (default: 10)'
    )
    parser.add_argument(
        '--model',
        type=str,
        default='haiku',
        choices=list(MODELS.keys()),
        help=f'Model to use (choices: {", ".join(MODELS.keys())})'
    )
    parser.add_argument(
        '--output',
        type=str,
        default=None,
        help='Output CSV filename (default: auto-generated)'
    )
    
    args = parser.parse_args()
    
    # Check API Keys
    if not os.environ.get("ANTHROPIC_API_KEY") and not os.environ.get("OPENAI_API_KEY"):
        print("❌ Error: No API keys found!")
        print("Please set ANTHROPIC_API_KEY or OPENAI_API_KEY in your .env file")
        sys.exit(1)
    
    # Check LangSmith
    if not os.environ.get("LANGCHAIN_API_KEY"):
        print("⚠️  Warning: LANGCHAIN_API_KEY not found")
        print("LangSmith tracking will be disabled")
        os.environ["LANGCHAIN_TRACING_V2"] = "false"
    
    # Run benchmark
    try:
        stats = run_benchmark(num_runs=args.runs, model=args.model)
        
        # Print summary
        stats.print_summary()
        
        # Save results
        stats.save_to_csv(args.output)
        
        # LangSmith Link
        if os.environ.get("LANGCHAIN_TRACING_V2") == "true":
            print(f"\n🔗 View detailed traces in LangSmith:")
            print(f"   https://smith.langchain.com/")
            print(f"   Project: {os.environ.get('LANGCHAIN_PROJECT')}")
        
        print("\n✅ Benchmark completed successfully!")
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Benchmark interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Benchmark failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

