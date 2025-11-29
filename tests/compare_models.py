"""
Multi-Model Comparison Script
------------------------------
Führt Benchmarks für mehrere Modelle durch und erstellt Vergleichs-Report

Usage:
    python tests/compare_models.py
    python tests/compare_models.py --runs 5 --models haiku sonnet gpt-4o-mini
"""

import sys
import os
import argparse
import json
from pathlib import Path
from datetime import datetime
import pandas as pd

# Add project root to path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.utils.paths import EVAL_DIR
from config.llm_config import MODELS


def load_benchmark_results(model: str, timestamp: str = None) -> dict:
    """Lädt die neuesten Benchmark-Ergebnisse für ein Modell"""
    
    if timestamp:
        filename = f"benchmark_{model}_{timestamp}.json"
        filepath = EVAL_DIR / filename
    else:
        # Finde neueste Datei für dieses Modell
        pattern = f"benchmark_{model}_*.json"
        files = list(EVAL_DIR.glob(pattern))
        if not files:
            return None
        filepath = max(files, key=lambda p: p.stat().st_mtime)
    
    if not filepath.exists():
        return None
    
    with open(filepath, 'r') as f:
        return json.load(f)


def create_comparison_table(results: dict) -> pd.DataFrame:
    """Erstellt Vergleichstabelle aus Benchmark-Ergebnissen"""
    
    rows = []
    for model, data in results.items():
        if not data:
            continue
        
        row = {
            'Model': model,
            'Provider': data.get('provider', '').upper(),
            'Success Rate': f"{data.get('success_rate', 0):.1f}%",
            'Avg Latency': f"{data.get('latency', {}).get('avg', 0):.2f}s",
            'Avg Input Tokens': f"{data.get('tokens', {}).get('avg_input', 0):,.0f}",
            'Avg Output Tokens': f"{data.get('tokens', {}).get('avg_output', 0):,.0f}",
            'Total Cost': f"${data.get('cost', {}).get('total', 0):.4f}",
            'Cost per Run': f"${data.get('cost', {}).get('per_run', 0):.5f}",
            'Rows/Run': f"{data.get('data', {}).get('avg_rows', 0):.0f}",
            'Runs/Hour': f"{data.get('throughput', {}).get('runs_per_hour', 0):.1f}"
        }
        rows.append(row)
    
    return pd.DataFrame(rows)


def print_comparison_report(df: pd.DataFrame):
    """Gibt einen formatierten Vergleichsreport aus"""
    
    print("\n" + "=" * 100)
    print("MODEL COMPARISON REPORT")
    print("=" * 100)
    print(f"\nGenerated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Models compared: {len(df)}")
    
    print("\n" + df.to_string(index=False))
    
    # Rankings
    print("\n" + "=" * 100)
    print("RANKINGS")
    print("=" * 100)
    
    # Fastest
    df_sorted = df.copy()
    df_sorted['Latency_num'] = df_sorted['Avg Latency'].str.replace('s', '').astype(float)
    fastest = df_sorted.nsmallest(3, 'Latency_num')
    print("\n🏃 Fastest (by latency):")
    for i, row in enumerate(fastest.itertuples(), 1):
        print(f"  {i}. {row.Model:15} - {row._3}")
    
    # Most Cost-Effective
    df_sorted['Cost_num'] = df_sorted['Cost per Run'].str.replace('$', '').astype(float)
    cheapest = df_sorted.nsmallest(3, 'Cost_num')
    print("\n💰 Most Cost-Effective (per run):")
    for i, row in enumerate(cheapest.itertuples(), 1):
        print(f"  {i}. {row.Model:15} - {row._8}")
    
    # Best Throughput
    df_sorted['Throughput_num'] = df_sorted['Runs/Hour'].astype(float)
    best_throughput = df_sorted.nlargest(3, 'Throughput_num')
    print("\n🚀 Best Throughput (runs/hour):")
    for i, row in enumerate(best_throughput.itertuples(), 1):
        print(f"  {i}. {row.Model:15} - {row._10}")
    
    print("\n" + "=" * 100)


def generate_comparison_html(df: pd.DataFrame, output_file: Path):
    """Generiert HTML Comparison Report"""
    
    html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Model Comparison Report</title>
    <style>
        body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 40px; background: #f5f5f5; }}
        .container {{ max-width: 1400px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        h1 {{ color: #333; border-bottom: 3px solid #2196F3; padding-bottom: 10px; }}
        h2 {{ color: #555; margin-top: 30px; border-bottom: 2px solid #ddd; padding-bottom: 8px; }}
        table {{ width: 100%; border-collapse: collapse; margin: 20px 0; font-size: 14px; }}
        th, td {{ padding: 12px 8px; text-align: left; border-bottom: 1px solid #ddd; }}
        th {{ background: #2196F3; color: white; font-weight: 600; }}
        tr:hover {{ background: #f5f5f5; }}
        .best {{ background: #4CAF50; color: white; font-weight: bold; }}
        .rank {{ display: inline-block; margin: 10px 0; padding: 10px 20px; background: #f9f9f9; border-radius: 5px; border-left: 4px solid #2196F3; }}
        .footer {{ margin-top: 30px; padding-top: 20px; border-top: 1px solid #ddd; color: #666; font-size: 12px; text-align: center; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🔬 Model Comparison Report</h1>
        <p><strong>Generated:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        <p><strong>Models Compared:</strong> {len(df)}</p>
        
        <h2>📊 Complete Comparison</h2>
        {df.to_html(index=False, border=0)}
        
        <h2>🏆 Rankings</h2>
        
        <h3>🏃 Fastest Models (by latency)</h3>
"""
    
    # Add rankings
    df_sorted = df.copy()
    df_sorted['Latency_num'] = df_sorted['Avg Latency'].str.replace('s', '').astype(float)
    fastest = df_sorted.nsmallest(3, 'Latency_num')
    
    for i, row in enumerate(fastest.itertuples(), 1):
        html += f'<div class="rank">{i}. <strong>{row.Model}</strong> - {row._3}</div>\n'
    
    df_sorted['Cost_num'] = df_sorted['Cost per Run'].str.replace('$', '').astype(float)
    cheapest = df_sorted.nsmallest(3, 'Cost_num')
    
    html += '<h3>💰 Most Cost-Effective</h3>\n'
    for i, row in enumerate(cheapest.itertuples(), 1):
        html += f'<div class="rank">{i}. <strong>{row.Model}</strong> - {row._8}</div>\n'
    
    html += """
        <div class="footer">
            Generated by Japan Agent Benchmark Comparison Tool
        </div>
    </div>
</body>
</html>
    """
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html)


def main():
    parser = argparse.ArgumentParser(description='Compare multiple model benchmarks')
    parser.add_argument(
        '--models',
        nargs='+',
        default=['haiku', 'sonnet', 'gpt-4o-mini'],
        help='Models to compare'
    )
    parser.add_argument(
        '--runs',
        type=int,
        default=5,
        help='Number of runs per model'
    )
    parser.add_argument(
        '--run-benchmarks',
        action='store_true',
        help='Run benchmarks before comparing'
    )
    parser.add_argument(
        '--html',
        action='store_true',
        help='Generate HTML comparison report'
    )
    
    args = parser.parse_args()
    
    print("\n" + "=" * 100)
    print("MULTI-MODEL COMPARISON")
    print("=" * 100)
    
    # Run benchmarks if requested
    if args.run_benchmarks:
        print(f"\nRunning benchmarks for {len(args.models)} models...")
        print(f"Runs per model: {args.runs}")
        
        import subprocess
        
        for model in args.models:
            print(f"\n{'─' * 100}")
            print(f"Benchmarking: {model}")
            print(f"{'─' * 100}")
            
            cmd = [
                'python',
                'tests/test_japan_agent_benchmark_advanced.py',
                '--runs', str(args.runs),
                '--model', model,
                '--json'
            ]
            
            try:
                subprocess.run(cmd, check=True)
                print(f"✓ {model} completed")
            except subprocess.CalledProcessError as e:
                print(f"✗ {model} failed: {e}")
            
            # Pause zwischen Modellen
            if model != args.models[-1]:
                print("\n⏸️  Waiting 10 seconds...")
                import time
                time.sleep(10)
    
    # Load and compare results
    print("\n" + "─" * 100)
    print("Loading benchmark results...")
    
    results = {}
    for model in args.models:
        data = load_benchmark_results(model)
        if data:
            results[model] = data
            print(f"  ✓ Loaded: {model}")
        else:
            print(f"  ✗ Not found: {model} (run benchmark first)")
    
    if not results:
        print("\n❌ No benchmark results found!")
        print("Run benchmarks first with --run-benchmarks flag")
        sys.exit(1)
    
    # Create comparison
    df = create_comparison_table(results)
    
    # Print report
    print_comparison_report(df)
    
    # Save CSV
    EVAL_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_file = EVAL_DIR / f"model_comparison_{timestamp}.csv"
    df.to_csv(csv_file, index=False)
    print(f"\n💾 CSV saved to: {csv_file}")
    
    # Generate HTML if requested
    if args.html:
        html_file = EVAL_DIR / f"model_comparison_{timestamp}.html"
        generate_comparison_html(df, html_file)
        print(f"💾 HTML report saved to: {html_file}")
    
    print("\n✅ Comparison completed!")


if __name__ == "__main__":
    main()

