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

python tests/test_japan_agent_benchmark_advanced.py \
    --runs $RUNS \
    --model $MODEL \
    --html \
    --json

echo ""
echo "✅ Benchmark completed!"
echo "📁 Check results in data/eval/"

