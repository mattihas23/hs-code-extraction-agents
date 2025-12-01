#!/bin/bash
# Quick Benchmark Runner für Japan Agent
# Usage: ./tests/run_benchmark.sh [runs] [model]

RUNS=${1:-10}
MODEL=${2:-haiku}

echo "=================================="
echo "Japan Agent Benchmark"
echo "=================================="
echo "Runs:  $RUNS"
echo "Model: $MODEL"
echo "=================================="
echo ""

# Einfaches Benchmark (mit Excel-Export)
python tests/benchmark_japan_agent.py \
    --runs $RUNS \
    --model $MODEL

echo ""
echo "✅ Benchmark completed!"
echo "📁 Check results in data/eval/"

