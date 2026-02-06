@echo off
REM Run Performance Benchmarks for AI Code Analyzer
REM
REM Usage:
REM   run_benchmarks.bat              # Quick benchmark
REM   run_benchmarks.bat --full       # Full benchmark
REM   run_benchmarks.bat --generate   # Generate datasets first

setlocal enabledelayedexpansion

echo ================================
echo AI Code Analyzer - Performance Benchmarking
echo ================================
echo.

REM Get script directory
set "SCRIPT_DIR=%~dp0"
set "BACKEND_DIR=%SCRIPT_DIR%.."

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    exit /b 1
)

REM Check if virtual environment exists
if not exist "%BACKEND_DIR%\venv" (
    echo Warning: Virtual environment not found
    echo Creating virtual environment...
    python -m venv "%BACKEND_DIR%\venv"
)

REM Activate virtual environment
echo Activating virtual environment...
call "%BACKEND_DIR%\venv\Scripts\activate.bat"

REM Install dependencies if needed
python -c "import pytest" >nul 2>&1
if errorlevel 1 (
    echo Installing dependencies...
    pip install -r "%BACKEND_DIR%\requirements.txt" >nul
)

REM Parse arguments
set "MODE=quick"
set "GENERATE_DATASETS=false"

:parse_args
if "%~1"=="" goto end_parse_args
if "%~1"=="--full" (
    set "MODE=full"
    shift
    goto parse_args
)
if "%~1"=="--quick" (
    set "MODE=quick"
    shift
    goto parse_args
)
if "%~1"=="--generate" (
    set "GENERATE_DATASETS=true"
    shift
    goto parse_args
)
shift
goto parse_args
:end_parse_args

REM Generate datasets if requested
if "%GENERATE_DATASETS%"=="true" (
    echo Step 1: Generating Test Datasets
    echo ================================
    python "%SCRIPT_DIR%\generate_benchmark_datasets.py" --size medium
    echo.
)

REM Run benchmarks
echo Step 2: Running Performance Benchmarks
echo ================================

if "%MODE%"=="full" (
    echo Running FULL benchmark...
    python "%SCRIPT_DIR%\performance_benchmark.py" --full
) else (
    echo Running QUICK benchmark...
    python "%SCRIPT_DIR%\performance_benchmark.py" --quick
)

echo.
echo ================================
echo Benchmarking Complete!
echo ================================
echo.
echo Results saved in: benchmark_results\
echo.

REM Check if results directory exists and show latest result
if exist "%BACKEND_DIR%\benchmark_results" (
    for /f "delims=" %%i in ('dir /b /o-d "%BACKEND_DIR%\benchmark_results\*.json" 2^>nul') do (
        set "LATEST_RESULT=%%i"
        goto found_result
    )
    :found_result
    if defined LATEST_RESULT (
        echo Latest result: !LATEST_RESULT!
        echo.
    )
)

echo To view detailed results:
echo   type benchmark_results\benchmark_results_*.json
echo.

endlocal
