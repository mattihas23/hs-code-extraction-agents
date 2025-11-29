"""
LangSmith Cost Fetcher
----------------------
Ruft Kosten-Daten von LangSmith für vorhandene Runs ab

Usage:
    python tests/fetch_langsmith_costs.py --project japan-tariff-scraper-benchmark
    python tests/fetch_langsmith_costs.py --project my-project --limit 50
"""

import sys
import os
import argparse
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict
import pandas as pd
from dotenv import load_dotenv

# Add project root to path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.utils.paths import ENV_FILE, EVAL_DIR

# Load environment variables
load_dotenv(dotenv_path=ENV_FILE)

try:
    from langsmith import Client
    LANGSMITH_AVAILABLE = True
except ImportError:
    print("❌ Error: langsmith package not installed!")
    print("Install with: pip install langsmith")
    sys.exit(1)


def fetch_project_runs(project_name: str, limit: int = 100, days: int = 7) -> List[Dict]:
    """
    Ruft Runs von LangSmith für ein Projekt ab
    
    Args:
        project_name: LangSmith Projekt-Name
        limit: Max. Anzahl Runs
        days: Nur Runs der letzten N Tage
    
    Returns:
        Liste von Run-Daten
    """
    client = Client()
    
    # Calculate start date
    start_time = datetime.now() - timedelta(days=days)
    
    print(f"\n🔍 Fetching runs from LangSmith...")
    print(f"  Project: {project_name}")
    print(f"  Time range: Last {days} days")
    print(f"  Limit: {limit} runs")
    
    runs_data = []
    
    try:
        # Get runs from project
        runs = client.list_runs(
            project_name=project_name,
            start_time=start_time,
            limit=limit
        )
        
        for run in runs:
            # Skip non-root runs
            if run.parent_run_id:
                continue
            
            run_info = {
                'run_id': str(run.id),
                'name': run.name,
                'run_type': run.run_type,
                'start_time': run.start_time.isoformat() if run.start_time else None,
                'end_time': run.end_time.isoformat() if run.end_time else None,
                'status': run.status,
                'error': run.error if hasattr(run, 'error') else None,
                'input_tokens': 0,
                'output_tokens': 0,
                'total_tokens': 0,
                'prompt_cost': 0.0,
                'completion_cost': 0.0,
                'total_cost': 0.0,
                'latency': 0.0
            }
            
            # Calculate latency
            if run.start_time and run.end_time:
                run_info['latency'] = (run.end_time - run.start_time).total_seconds()
            
            # Fetch detailed data including costs
            try:
                detailed_run = client.read_run(run.id)
                
                # Get costs from run
                if hasattr(detailed_run, 'total_cost') and detailed_run.total_cost:
                    run_info['total_cost'] = float(detailed_run.total_cost)
                
                if hasattr(detailed_run, 'prompt_cost') and detailed_run.prompt_cost:
                    run_info['prompt_cost'] = float(detailed_run.prompt_cost)
                
                if hasattr(detailed_run, 'completion_cost') and detailed_run.completion_cost:
                    run_info['completion_cost'] = float(detailed_run.completion_cost)
                
                # Get tokens from child runs
                if hasattr(detailed_run, 'child_runs'):
                    for child in detailed_run.child_runs:
                        # Tokens
                        if hasattr(child, 'outputs') and child.outputs:
                            usage = child.outputs.get('usage_metadata', {})
                            run_info['input_tokens'] += usage.get('input_tokens', 0)
                            run_info['output_tokens'] += usage.get('output_tokens', 0)
                        
                        # Costs
                        if hasattr(child, 'total_cost') and child.total_cost:
                            run_info['total_cost'] += float(child.total_cost)
                        
                        if hasattr(child, 'prompt_cost') and child.prompt_cost:
                            run_info['prompt_cost'] += float(child.prompt_cost)
                        
                        if hasattr(child, 'completion_cost') and child.completion_cost:
                            run_info['completion_cost'] += float(child.completion_cost)
                
                run_info['total_tokens'] = run_info['input_tokens'] + run_info['output_tokens']
                
            except Exception as e:
                print(f"  ⚠️  Could not fetch detailed data for run {run.id}: {e}")
            
            runs_data.append(run_info)
        
        print(f"\n✓ Fetched {len(runs_data)} runs")
        
    except Exception as e:
        print(f"\n❌ Error fetching runs: {e}")
        return []
    
    return runs_data


def print_summary(runs_data: List[Dict]):
    """Gibt eine Zusammenfassung der Runs aus"""
    
    if not runs_data:
        print("\n⚠️  No runs found")
        return
    
    successful_runs = [r for r in runs_data if r['status'] == 'success']
    failed_runs = [r for r in runs_data if r['status'] != 'success']
    
    print("\n" + "=" * 90)
    print("LANGSMITH COST SUMMARY")
    print("=" * 90)
    
    print(f"\n📊 OVERVIEW:")
    print(f"  Total Runs:        {len(runs_data)}")
    print(f"  Successful:        {len(successful_runs)}")
    print(f"  Failed:            {len(failed_runs)}")
    print(f"  Success Rate:      {len(successful_runs)/len(runs_data)*100:.1f}%")
    
    if successful_runs:
        total_cost = sum(r['total_cost'] for r in successful_runs)
        avg_cost = total_cost / len(successful_runs)
        total_tokens = sum(r['total_tokens'] for r in successful_runs)
        avg_tokens = total_tokens / len(successful_runs)
        
        print(f"\n💰 COSTS (Successful Runs):")
        print(f"  Total Cost:        ${total_cost:.4f}")
        print(f"  Average per Run:   ${avg_cost:.5f}")
        print(f"  Min Cost:          ${min(r['total_cost'] for r in successful_runs):.5f}")
        print(f"  Max Cost:          ${max(r['total_cost'] for r in successful_runs):.5f}")
        
        print(f"\n🎯 TOKENS (Successful Runs):")
        print(f"  Total Tokens:      {total_tokens:,}")
        print(f"  Average per Run:   {avg_tokens:,.0f}")
        print(f"  Input Tokens:      {sum(r['input_tokens'] for r in successful_runs):,}")
        print(f"  Output Tokens:     {sum(r['output_tokens'] for r in successful_runs):,}")
        
        if any(r['latency'] > 0 for r in successful_runs):
            latencies = [r['latency'] for r in successful_runs if r['latency'] > 0]
            avg_latency = sum(latencies) / len(latencies)
            
            print(f"\n⏱️  LATENCY (Successful Runs):")
            print(f"  Average:           {avg_latency:.2f}s")
            print(f"  Min / Max:         {min(latencies):.2f}s / {max(latencies):.2f}s")
    
    print("\n" + "=" * 90)


def save_to_csv(runs_data: List[Dict], output_file: Path = None):
    """Speichert Run-Daten als CSV"""
    
    if not runs_data:
        return
    
    if output_file is None:
        EVAL_DIR.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = EVAL_DIR / f"langsmith_costs_{timestamp}.csv"
    
    df = pd.DataFrame(runs_data)
    
    # Sortiere nach Start-Zeit
    df = df.sort_values('start_time', ascending=False)
    
    df.to_csv(output_file, index=False)
    
    print(f"\n💾 Saved to: {output_file}")


def main():
    parser = argparse.ArgumentParser(
        description='Fetch cost data from LangSmith for analysis'
    )
    parser.add_argument(
        '--project',
        type=str,
        default='japan-tariff-scraper-benchmark',
        help='LangSmith project name'
    )
    parser.add_argument(
        '--limit',
        type=int,
        default=100,
        help='Maximum number of runs to fetch'
    )
    parser.add_argument(
        '--days',
        type=int,
        default=7,
        help='Fetch runs from last N days'
    )
    parser.add_argument(
        '--output',
        type=str,
        help='Output CSV file path'
    )
    
    args = parser.parse_args()
    
    # Check LangSmith API key
    if not os.environ.get("LANGCHAIN_API_KEY"):
        print("❌ Error: LANGCHAIN_API_KEY not found in environment!")
        print("Set it in your .env file:")
        print("  LANGCHAIN_API_KEY=lsv2_pt_...")
        sys.exit(1)
    
    print("\n" + "=" * 90)
    print("LANGSMITH COST FETCHER")
    print("=" * 90)
    
    # Fetch runs
    runs_data = fetch_project_runs(
        project_name=args.project,
        limit=args.limit,
        days=args.days
    )
    
    if not runs_data:
        print("\n⚠️  No runs found or error occurred")
        sys.exit(1)
    
    # Print summary
    print_summary(runs_data)
    
    # Save to CSV
    output_path = Path(args.output) if args.output else None
    save_to_csv(runs_data, output_path)
    
    print("\n✅ Done!")
    print(f"\n🔗 View detailed traces: https://smith.langchain.com/")


if __name__ == "__main__":
    main()

