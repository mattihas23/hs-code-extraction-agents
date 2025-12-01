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

REM Einfaches Benchmark (mit Excel-Export)
python tests\benchmark_japan_agent.py --runs %RUNS% --model %MODEL%

echo.
echo ✅ Benchmark completed!
echo 📁 Check results in data\eval\

