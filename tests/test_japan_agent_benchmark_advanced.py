"""
Advanced Benchmark Test für Japan Agent mit LangSmith API Integration
----------------------------------------------------------------------
Erweiterte Version die Token-Daten direkt von LangSmith abruft

Features:
- Vollständiges Token-Tracking über LangSmith API
- Detaillierte Kosten-Berechnung
- Performance-Metriken pro Node
- Export zu JSON, CSV und HTML Report

Usage:
    python tests/test_japan_agent_benchmark_advanced.py --runs 10
    python tests/test_japan_agent_benchmark_advanced.py --runs 5 --model sonnet --html
"""

import sys
import os
import time
import argparse
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional
import pandas as pd
from dotenv import load_dotenv

# Add project root to path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.agents.Japan_agent_chapter_6_4_4 import create_scraper_graph, ScraperState
from src.utils.paths import ENV_FILE, EVAL_DIR, DATA_DIR, JAPAN_URL, LS_JAPAN
from config.llm_config import get_llm, MODELS, MODEL_PROVIDERS

# Load environment variables
load_dotenv(dotenv_path=ENV_FILE)

# Configure LangSmith
os.environ["LANGCHAIN_TRACING_V2"] = "true"
os.environ["LANGCHAIN_PROJECT"] = f"{LS_JAPAN}-benchmark"


# LangSmith API Integration (optional)
try:
    from langsmith import Client
    LANGSMITH_AVAILABLE = True
except ImportError:
    LANGSMITH_AVAILABLE = False
    print("⚠️  langsmith package not installed. Token tracking will be limited.")
    print("   Install with: pip install langsmith")


class AdvancedBenchmarkStats:
    """Erweiterte Benchmark-Statistiken mit LangSmith Integration"""
    
    def __init__(self, model: str):
        self.model = model
        self.provider = MODEL_PROVIDERS.get(model, "unknown")
        self.runs: List[Dict[str, Any]] = []
        self.start_time = None
        self.end_time = None
        self.langsmith_client = None
        
        # Initialize LangSmith client
        if LANGSMITH_AVAILABLE and os.environ.get("LANGCHAIN_API_KEY"):
            try:
                self.langsmith_client = Client()
                print("✓ LangSmith client initialized")
            except Exception as e:
                print(f"⚠️  Could not initialize LangSmith client: {e}")
    
    def add_run(self, run_data: Dict[str, Any]):
        """Fügt einen Lauf hinzu"""
        self.runs.append(run_data)
    
    def fetch_langsmith_data(self, run_id: str) -> Optional[Dict[str, Any]]:
        """
        Ruft detaillierte Daten von LangSmith ab (inkl. Kosten!)
        
        Args:
            run_id: LangSmith Run ID
        
        Returns:
            Dict mit Token-Daten, Kosten und Metriken
        """
        if not self.langsmith_client:
            return None
        
        try:
            run = self.langsmith_client.read_run(run_id)
            
            # Extrahiere Token-Informationen
            token_data = {
                'input_tokens': 0,
                'output_tokens': 0,
                'total_tokens': 0,
                'total_cost': 0.0,
                'input_cost': 0.0,
                'output_cost': 0.0,
                'latency': 0,
                'successful': run.status == 'success'
            }
            
            # Summiere Tokens und Kosten über alle Sub-Runs
            if hasattr(run, 'child_runs'):
                for child in run.child_runs:
                    # Token Usage
                    if hasattr(child, 'outputs') and child.outputs:
                        usage = child.outputs.get('usage_metadata', {})
                        token_data['input_tokens'] += usage.get('input_tokens', 0)
                        token_data['output_tokens'] += usage.get('output_tokens', 0)
                    
                    # Cost Data (direkt von LangSmith!)
                    if hasattr(child, 'total_cost') and child.total_cost:
                        token_data['total_cost'] += float(child.total_cost)
                    
                    if hasattr(child, 'prompt_cost') and child.prompt_cost:
                        token_data['input_cost'] += float(child.prompt_cost)
                    
                    if hasattr(child, 'completion_cost') and child.completion_cost:
                        token_data['output_cost'] += float(child.completion_cost)
            
            # Auch Parent-Run checken
            if hasattr(run, 'total_cost') and run.total_cost:
                token_data['total_cost'] += float(run.total_cost)
            
            if hasattr(run, 'prompt_cost') and run.prompt_cost:
                token_data['input_cost'] += float(run.prompt_cost)
            
            if hasattr(run, 'completion_cost') and run.completion_cost:
                token_data['output_cost'] += float(run.completion_cost)
            
            # Berechne Total Tokens
            token_data['total_tokens'] = token_data['input_tokens'] + token_data['output_tokens']
            
            # Latency
            if hasattr(run, 'end_time') and hasattr(run, 'start_time'):
                if run.end_time and run.start_time:
                    token_data['latency'] = (run.end_time - run.start_time).total_seconds()
            
            return token_data
            
        except Exception as e:
            print(f"  ⚠️  Could not fetch LangSmith data: {e}")
            return None
    
    def calculate_statistics(self) -> Dict[str, Any]:
        """Berechnet umfassende Statistiken"""
        if not self.runs:
            return {}
        
        successful_runs = [r for r in self.runs if r['success']]
        failed_runs = [r for r in self.runs if not r['success']]
        
        stats = {
            'model': self.model,
            'provider': self.provider,
            'total_runs': len(self.runs),
            'successful_runs': len(successful_runs),
            'failed_runs': len(failed_runs),
            'success_rate': len(successful_runs) / len(self.runs) * 100 if self.runs else 0,
            'total_duration': self.end_time - self.start_time if self.end_time and self.start_time else 0,
            'timestamp': datetime.now().isoformat(),
        }
        
        if successful_runs:
            # Latency Statistics
            latencies = [r['latency'] for r in successful_runs if r.get('latency')]
            if latencies:
                stats['latency'] = {
                    'avg': sum(latencies) / len(latencies),
                    'min': min(latencies),
                    'max': max(latencies),
                    'median': sorted(latencies)[len(latencies) // 2],
                    'per_run': stats['total_duration'] / len(successful_runs)
                }
            
            # Token Statistics
            input_tokens = [r.get('input_tokens', 0) for r in successful_runs if r.get('input_tokens')]
            output_tokens = [r.get('output_tokens', 0) for r in successful_runs if r.get('output_tokens')]
            
            if input_tokens:
                stats['tokens'] = {
                    'avg_input': sum(input_tokens) / len(input_tokens),
                    'avg_output': sum(output_tokens) / len(output_tokens) if output_tokens else 0,
                    'total_input': sum(input_tokens),
                    'total_output': sum(output_tokens) if output_tokens else 0,
                    'total': sum(input_tokens) + sum(output_tokens) if output_tokens else sum(input_tokens)
                }
                
                # Cost Calculation - prefer LangSmith data, fallback to manual calculation
                langsmith_costs = [r.get('total_cost', 0) for r in successful_runs if r.get('total_cost')]
                
                if langsmith_costs and sum(langsmith_costs) > 0:
                    # Use actual costs from LangSmith
                    input_costs = [r.get('input_cost', 0) for r in successful_runs]
                    output_costs = [r.get('output_cost', 0) for r in successful_runs]
                    
                    stats['cost'] = {
                        'input': sum(input_costs),
                        'output': sum(output_costs),
                        'total': sum(langsmith_costs),
                        'per_run': sum(langsmith_costs) / len(successful_runs),
                        'source': 'langsmith'  # Kennzeichnung der Quelle
                    }
                else:
                    # Fallback: Manual calculation
                    stats['cost'] = self._calculate_cost(stats['tokens'])
                    stats['cost']['source'] = 'estimated'
            
            # Data extraction statistics
            rows_extracted = [r.get('rows_extracted', 0) for r in successful_runs]
            if rows_extracted:
                stats['data'] = {
                    'avg_rows': sum(rows_extracted) / len(rows_extracted),
                    'total_rows': sum(rows_extracted),
                    'min_rows': min(rows_extracted),
                    'max_rows': max(rows_extracted)
                }
            
            # Throughput
            if stats.get('latency'):
                avg_latency = stats['latency']['avg']
                if avg_latency > 0:
                    stats['throughput'] = {
                        'runs_per_hour': 3600 / avg_latency,
                        'rows_per_hour': (stats['data']['avg_rows'] / avg_latency * 3600) if stats.get('data') else 0
                    }
        
        return stats
    
    def _calculate_cost(self, tokens: Dict[str, float]) -> Dict[str, float]:
        """
        Berechnet Kosten basierend auf Provider und Modell
        
        Pricing (per 1M tokens):
        - Claude Haiku: $0.25 input, $1.25 output
        - Claude Sonnet: $3 input, $15 output
        - Claude Opus: $15 input, $75 output
        - GPT-4o: $2.50 input, $10 output
        - GPT-4o-mini: $0.15 input, $0.60 output
        - GPT-3.5-turbo: $0.50 input, $1.50 output
        - Gemini Pro: $1.25 input, $5 output
        - Gemini Flash: $0.075 input, $0.30 output
        - Gemini Flash 8B: $0.0375 input, $0.15 output
        """
        pricing = {
            'haiku': (0.25, 1.25),
            'sonnet': (3.00, 15.00),
            'opus': (15.00, 75.00),
            'gpt-4o': (2.50, 10.00),
            'gpt-4o-mini': (0.15, 0.60),
            'gpt-4-turbo': (10.00, 30.00),
            'gpt-4': (30.00, 60.00),
            'gpt-3.5-turbo': (0.50, 1.50),
            'gemini-pro': (1.25, 5.00),
            'gemini-flash': (0.075, 0.30),
            'gemini-flash-8b': (0.0375, 0.15),
        }
        
        input_price, output_price = pricing.get(self.model, (1.00, 3.00))
        
        input_cost = tokens['total_input'] * input_price / 1_000_000
        output_cost = tokens['total_output'] * output_price / 1_000_000
        
        return {
            'input': input_cost,
            'output': output_cost,
            'total': input_cost + output_cost,
            'per_run': (input_cost + output_cost) / self.runs.__len__() if self.runs else 0
        }
    
    def print_summary(self):
        """Gibt eine formatierte Zusammenfassung aus"""
        stats = self.calculate_statistics()
        
        print("\n" + "=" * 90)
        print("ADVANCED BENCHMARK RESULTS - Japan Agent")
        print("=" * 90)
        
        # Configuration
        print(f"\n⚙️  CONFIGURATION:")
        print(f"  Model:             {stats['model']}")
        print(f"  Provider:          {stats['provider'].upper()}")
        print(f"  Project:           {os.environ.get('LANGCHAIN_PROJECT')}")
        
        # Overall Statistics
        print(f"\n📊 OVERALL STATISTICS:")
        print(f"  Total Runs:        {stats['total_runs']}")
        print(f"  Successful:        {stats['successful_runs']} ✓")
        print(f"  Failed:            {stats['failed_runs']} ✗")
        print(f"  Success Rate:      {stats['success_rate']:.1f}%")
        print(f"  Total Duration:    {stats['total_duration']:.2f}s ({stats['total_duration']/60:.1f}min)")
        
        # Latency Statistics
        if stats.get('latency'):
            lat = stats['latency']
            print(f"\n⏱️  LATENCY STATISTICS:")
            print(f"  Average:           {lat['avg']:.2f}s")
            print(f"  Median:            {lat['median']:.2f}s")
            print(f"  Min / Max:         {lat['min']:.2f}s / {lat['max']:.2f}s")
            print(f"  Per Run (total):   {lat['per_run']:.2f}s")
        
        # Token Statistics
        if stats.get('tokens'):
            tok = stats['tokens']
            print(f"\n🎯 TOKEN USAGE:")
            print(f"  Avg Input:         {tok['avg_input']:>10,.0f} tokens/run")
            print(f"  Avg Output:        {tok['avg_output']:>10,.0f} tokens/run")
            print(f"  Total Input:       {tok['total_input']:>10,} tokens")
            print(f"  Total Output:      {tok['total_output']:>10,} tokens")
            print(f"  Grand Total:       {tok['total']:>10,} tokens")
        
        # Cost Statistics
        if stats.get('cost'):
            cost = stats['cost']
            cost_source = cost.get('source', 'unknown')
            source_label = "✓ LangSmith" if cost_source == 'langsmith' else "⚠️  Estimated"
            
            print(f"\n💰 COST ANALYSIS ({stats['model']}) [{source_label}]:")
            print(f"  Input Cost:        ${cost['input']:>8.4f}")
            print(f"  Output Cost:       ${cost['output']:>8.4f}")
            print(f"  Total Cost:        ${cost['total']:>8.4f}")
            print(f"  Cost per Run:      ${cost['per_run']:>8.4f}")
            
            if cost_source == 'langsmith':
                print(f"  Source:            Direct from LangSmith API ✓")
            else:
                print(f"  Source:            Estimated (install langsmith for accurate costs)")
        
        # Data Extraction
        if stats.get('data'):
            data = stats['data']
            print(f"\n📦 DATA EXTRACTION:")
            print(f"  Avg Rows/Run:      {data['avg_rows']:>10.0f}")
            print(f"  Total Rows:        {data['total_rows']:>10,}")
            print(f"  Min / Max:         {data['min_rows']} / {data['max_rows']}")
        
        # Throughput
        if stats.get('throughput'):
            tp = stats['throughput']
            print(f"\n🚀 THROUGHPUT:")
            print(f"  Runs/Hour:         {tp['runs_per_hour']:>10.1f}")
            if tp.get('rows_per_hour'):
                print(f"  Rows/Hour:         {tp['rows_per_hour']:>10,.0f}")
        
        # Failed Runs
        failed_runs = [r for r in self.runs if not r['success']]
        if failed_runs:
            print(f"\n❌ FAILED RUNS:")
            for run in failed_runs:
                error_msg = run.get('error', 'Unknown')[:70]
                print(f"  Run #{run['run_number']:>2}: {error_msg}")
        
        print("\n" + "=" * 90)
    
    def save_to_json(self, filename: str = None) -> Path:
        """Speichert vollständige Statistiken als JSON"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"benchmark_{self.model}_{timestamp}.json"
        
        EVAL_DIR.mkdir(parents=True, exist_ok=True)
        filepath = EVAL_DIR / filename
        
        stats = self.calculate_statistics()
        stats['runs'] = self.runs  # Include individual runs
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(stats, f, indent=2, default=str)
        
        print(f"\n💾 JSON saved to: {filepath}")
        return filepath
    
    def save_to_csv(self, filename: str = None) -> Path:
        """Speichert Run-Daten als CSV"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"benchmark_{self.model}_{timestamp}.csv"
        
        EVAL_DIR.mkdir(parents=True, exist_ok=True)
        filepath = EVAL_DIR / filename
        
        df = pd.DataFrame(self.runs)
        df.to_csv(filepath, index=False)
        
        print(f"💾 CSV saved to: {filepath}")
        return filepath
    
    def generate_html_report(self, filename: str = None) -> Path:
        """Generiert einen HTML-Report"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"benchmark_{self.model}_{timestamp}.html"
        
        EVAL_DIR.mkdir(parents=True, exist_ok=True)
        filepath = EVAL_DIR / filename
        
        stats = self.calculate_statistics()
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Benchmark Report - {stats['model']}</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }}
        .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        h1 {{ color: #333; border-bottom: 3px solid #4CAF50; padding-bottom: 10px; }}
        h2 {{ color: #555; margin-top: 30px; border-bottom: 2px solid #ddd; padding-bottom: 8px; }}
        .metric {{ display: inline-block; margin: 15px 20px; padding: 15px 25px; background: #f9f9f9; border-radius: 5px; border-left: 4px solid #4CAF50; }}
        .metric-label {{ font-size: 12px; color: #666; text-transform: uppercase; }}
        .metric-value {{ font-size: 24px; font-weight: bold; color: #333; }}
        .success {{ color: #4CAF50; }}
        .fail {{ color: #f44336; }}
        table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }}
        th {{ background: #4CAF50; color: white; }}
        tr:hover {{ background: #f5f5f5; }}
        .footer {{ margin-top: 30px; padding-top: 20px; border-top: 1px solid #ddd; color: #666; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🚀 Japan Agent Benchmark Report</h1>
        <p><strong>Model:</strong> {stats['model']} ({stats['provider'].upper()})</p>
        <p><strong>Generated:</strong> {stats['timestamp']}</p>
        
        <h2>📊 Summary</h2>
        <div class="metric">
            <div class="metric-label">Total Runs</div>
            <div class="metric-value">{stats['total_runs']}</div>
        </div>
        <div class="metric">
            <div class="metric-label">Success Rate</div>
            <div class="metric-value success">{stats['success_rate']:.1f}%</div>
        </div>
        """
        
        if stats.get('latency'):
            html += f"""
        <div class="metric">
            <div class="metric-label">Avg Latency</div>
            <div class="metric-value">{stats['latency']['avg']:.2f}s</div>
        </div>
            """
        
        if stats.get('cost'):
            html += f"""
        <div class="metric">
            <div class="metric-label">Total Cost</div>
            <div class="metric-value">${stats['cost']['total']:.4f}</div>
        </div>
            """
        
        # Runs Table
        html += """
        <h2>📋 Individual Runs</h2>
        <table>
            <tr>
                <th>#</th>
                <th>Success</th>
                <th>Latency (s)</th>
                <th>Input Tokens</th>
                <th>Output Tokens</th>
                <th>Rows Extracted</th>
            </tr>
        """
        
        for run in self.runs:
            status = "✓" if run['success'] else "✗"
            status_class = "success" if run['success'] else "fail"
            html += f"""
            <tr>
                <td>{run['run_number']}</td>
                <td class="{status_class}">{status}</td>
                <td>{run.get('latency', 0):.2f}</td>
                <td>{run.get('input_tokens', 0):,}</td>
                <td>{run.get('output_tokens', 0):,}</td>
                <td>{run.get('rows_extracted', 0)}</td>
            </tr>
            """
        
        html += """
        </table>
        <div class="footer">
            Generated by Japan Agent Benchmark Suite
        </div>
    </div>
</body>
</html>
        """
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html)
        
        print(f"💾 HTML report saved to: {filepath}")
        return filepath


def run_single_test(run_number: int, model: str, stats: AdvancedBenchmarkStats) -> Dict[str, Any]:
    """Führt einen einzelnen Test durch"""
    print(f"\n{'─' * 90}")
    print(f"Run #{run_number} (Model: {model})")
    print(f"{'─' * 90}")
    
    result = {
        'run_number': run_number,
        'model': model,
        'timestamp': datetime.now().isoformat(),
        'success': False,
        'latency': 0,
        'input_tokens': 0,
        'output_tokens': 0,
        'total_cost': 0.0,
        'input_cost': 0.0,
        'output_cost': 0.0,
        'rows_extracted': 0,
        'error': None,
        'langsmith_run_id': None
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
        
        # Invoke mit config um Run ID zu bekommen
        from langchain_core.runnables import RunnableConfig
        config = RunnableConfig()
        
        final_state = app.invoke(initial_state, config=config)
        end_time = time.time()
        
        result['latency'] = end_time - start_time
        
        # Versuche Run ID zu bekommen
        if hasattr(config, 'run_id'):
            result['langsmith_run_id'] = str(config.run_id)
        
        if final_state.get("error"):
            result['error'] = final_state['error']
            print(f"  ✗ Error: {final_state['error']}")
        else:
            result['success'] = True
            extracted_data = final_state.get('extracted_tariff_data', [])
            result['rows_extracted'] = len(extracted_data)
            
            print(f"  ✓ Success!")
            print(f"  ⏱️  Latency: {result['latency']:.2f}s")
            print(f"  📦 Rows: {result['rows_extracted']}")
        
        # Versuche LangSmith-Daten abzurufen (inkl. Kosten!)
        if result['langsmith_run_id'] and stats.langsmith_client:
            print(f"  🔍 Fetching data from LangSmith...")
            time.sleep(2)  # Kurze Pause, damit LangSmith Zeit hat, Daten zu verarbeiten
            
            langsmith_data = stats.fetch_langsmith_data(result['langsmith_run_id'])
            if langsmith_data:
                result['input_tokens'] = langsmith_data.get('input_tokens', 0)
                result['output_tokens'] = langsmith_data.get('output_tokens', 0)
                result['total_cost'] = langsmith_data.get('total_cost', 0.0)
                result['input_cost'] = langsmith_data.get('input_cost', 0.0)
                result['output_cost'] = langsmith_data.get('output_cost', 0.0)
                
                print(f"  💰 Cost: ${result['total_cost']:.5f} (from LangSmith)")
                print(f"  🎯 Tokens: {result['input_tokens']:,} input, {result['output_tokens']:,} output")
            else:
                print(f"  ⚠️  Could not fetch LangSmith data")
        else:
            print(f"  💡 Token/Cost data will be available in LangSmith dashboard")
        
    except Exception as e:
        result['error'] = str(e)
        print(f"  ✗ Exception: {str(e)[:100]}")
    
    return result


def run_benchmark(num_runs: int, model: str, generate_html: bool = False) -> AdvancedBenchmarkStats:
    """Führt Benchmark durch"""
    print("\n" + "=" * 90)
    print("ADVANCED JAPAN AGENT BENCHMARK")
    print("=" * 90)
    print(f"\nConfiguration:")
    print(f"  Runs:      {num_runs}")
    print(f"  Model:     {model}")
    print(f"  Provider:  {MODEL_PROVIDERS.get(model, 'unknown').upper()}")
    print(f"  Project:   {os.environ.get('LANGCHAIN_PROJECT')}")
    
    stats = AdvancedBenchmarkStats(model)
    stats.start_time = time.time()
    
    for i in range(1, num_runs + 1):
        run_result = run_single_test(i, model, stats)
        stats.add_run(run_result)
        
        if i < num_runs:
            wait_time = 5
            print(f"\n⏸️  Waiting {wait_time}s before next run...")
            time.sleep(wait_time)
    
    stats.end_time = time.time()
    
    return stats


def main():
    parser = argparse.ArgumentParser(
        description='Advanced benchmark for Japan Agent with LangSmith integration'
    )
    parser.add_argument('--runs', type=int, default=10, help='Number of runs')
    parser.add_argument('--model', type=str, default='haiku', choices=list(MODELS.keys()))
    parser.add_argument('--html', action='store_true', help='Generate HTML report')
    parser.add_argument('--json', action='store_true', help='Save JSON output')
    
    args = parser.parse_args()
    
    # Check API keys
    if not os.environ.get("ANTHROPIC_API_KEY") and not os.environ.get("OPENAI_API_KEY"):
        print("❌ Error: No API keys found!")
        sys.exit(1)
    
    if not os.environ.get("LANGCHAIN_API_KEY"):
        print("⚠️  Warning: LANGCHAIN_API_KEY not set. Token tracking will be limited.")
    
    try:
        stats = run_benchmark(args.runs, args.model, args.html)
        
        stats.print_summary()
        stats.save_to_csv()
        
        if args.json:
            stats.save_to_json()
        
        if args.html:
            stats.generate_html_report()
        
        if os.environ.get("LANGCHAIN_TRACING_V2") == "true":
            print(f"\n🔗 View traces: https://smith.langchain.com/")
        
        print("\n✅ Benchmark completed!")
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Benchmark failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

