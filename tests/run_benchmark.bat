@echo off
REM Quick Benchmark Runner für Japan Agent (Windows)
REM Usage: tests\run_benchmark.bat [runs] [model]

SET RUNS=%1
SET MODEL=%2

IF "%RUNS%"=="" SET RUNS=10
IF "%MODEL%"=="" SET MODEL=haiku

echo ==================================
echo Japan Agent Benchmark
echo ==================================
echo Runs:  %RUNS%
echo Model: %MODEL%
echo ==================================
echo.

python tests\test_japan_agent_benchmark_advanced.py --runs %RUNS% --model %MODEL% --html --json

echo.
echo ✅ Benchmark completed!
echo 📁 Check results in data\eval\

