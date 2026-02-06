@echo off
REM Load Testing Runner Script for Windows
REM Runs various load test scenarios for AI Code Analyzer

setlocal enabledelayedexpansion

REM Configuration
if "%LOAD_TEST_HOST%"=="" set LOAD_TEST_HOST=http://localhost:8000
set RESULTS_DIR=results
set TIMESTAMP=%date:~-4%%date:~-10,2%%date:~-7,2%_%time:~0,2%%time:~3,2%%time:~6,2%
set TIMESTAMP=%TIMESTAMP: =0%

REM Create results directory
if not exist "%RESULTS_DIR%" mkdir "%RESULTS_DIR%"

REM Function to print colored output (limited in batch)
echo ==========================================
echo AI Code Analyzer - Load Testing
echo ==========================================
echo Host: %LOAD_TEST_HOST%
echo Results directory: %RESULTS_DIR%
echo ==========================================
echo.

REM Check if backend is running
echo [INFO] Checking if backend is running at %LOAD_TEST_HOST%...
curl -s -f "%LOAD_TEST_HOST%/docs" >nul 2>&1
if %errorlevel% equ 0 (
    echo [SUCCESS] Backend is running
) else (
    echo [ERROR] Backend is not running at %LOAD_TEST_HOST%
    echo [INFO] Start the backend with: cd backend ^&^& uvicorn main:app --reload
    exit /b 1
)

REM Check if test data exists
echo [INFO] Checking test data...
if not exist "test_data\*.zip" (
    echo [WARNING] Test data not found. Generating...
    python generate_test_data.py
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to generate test data
        exit /b 1
    )
    echo [SUCCESS] Test data generated
) else (
    echo [SUCCESS] Test data exists
)

REM Parse command line argument
set TEST_TYPE=%1
if "%TEST_TYPE%"=="" set TEST_TYPE=help

if "%TEST_TYPE%"=="help" goto :show_usage
if "%TEST_TYPE%"=="-h" goto :show_usage
if "%TEST_TYPE%"=="--help" goto :show_usage

if "%TEST_TYPE%"=="concurrent" goto :run_concurrent
if "%TEST_TYPE%"=="large_projects" goto :run_large_projects
if "%TEST_TYPE%"=="sustained" goto :run_sustained
if "%TEST_TYPE%"=="spike" goto :run_spike
if "%TEST_TYPE%"=="all" goto :run_all

echo [ERROR] Unknown test type: %TEST_TYPE%
goto :show_usage

:run_concurrent
echo.
echo ==========================================
echo Test: Concurrent Analysis Requests
echo ==========================================
echo.
set OUTPUT_PREFIX=%RESULTS_DIR%\concurrent_%TIMESTAMP%
locust -f locustfile_concurrent.py --host=%LOAD_TEST_HOST% --users 50 --spawn-rate 5 --run-time 10m --headless --html=%OUTPUT_PREFIX%.html --csv=%OUTPUT_PREFIX% --loglevel INFO
if %errorlevel% equ 0 (
    echo [SUCCESS] Concurrent test completed
    echo [INFO] Results saved to: %OUTPUT_PREFIX%.html
) else (
    echo [ERROR] Concurrent test failed
    exit /b 1
)
goto :generate_summary

:run_large_projects
echo.
echo ==========================================
echo Test: Large Project Handling
echo ==========================================
echo.
set OUTPUT_PREFIX=%RESULTS_DIR%\large_projects_%TIMESTAMP%
locust -f locustfile_large_projects.py --host=%LOAD_TEST_HOST% --users 10 --spawn-rate 2 --run-time 10m --headless --html=%OUTPUT_PREFIX%.html --csv=%OUTPUT_PREFIX% --loglevel INFO
if %errorlevel% equ 0 (
    echo [SUCCESS] Large projects test completed
    echo [INFO] Results saved to: %OUTPUT_PREFIX%.html
) else (
    echo [ERROR] Large projects test failed
    exit /b 1
)
goto :generate_summary

:run_sustained
echo.
echo ==========================================
echo Test: Sustained Load
echo ==========================================
echo [WARNING] This test runs for 30 minutes
echo.
set OUTPUT_PREFIX=%RESULTS_DIR%\sustained_%TIMESTAMP%
locust -f locustfile_sustained.py --host=%LOAD_TEST_HOST% --users 20 --spawn-rate 2 --run-time 30m --headless --html=%OUTPUT_PREFIX%.html --csv=%OUTPUT_PREFIX% --loglevel INFO
if %errorlevel% equ 0 (
    echo [SUCCESS] Sustained test completed
    echo [INFO] Results saved to: %OUTPUT_PREFIX%.html
) else (
    echo [ERROR] Sustained test failed
    exit /b 1
)
goto :generate_summary

:run_spike
echo.
echo ==========================================
echo Test: Spike Testing
echo ==========================================
echo [INFO] Using custom load shape (see locustfile_spike.py)
echo.
set OUTPUT_PREFIX=%RESULTS_DIR%\spike_%TIMESTAMP%
locust -f locustfile_spike.py --host=%LOAD_TEST_HOST% --headless --html=%OUTPUT_PREFIX%.html --csv=%OUTPUT_PREFIX% --loglevel INFO
if %errorlevel% equ 0 (
    echo [SUCCESS] Spike test completed
    echo [INFO] Results saved to: %OUTPUT_PREFIX%.html
) else (
    echo [ERROR] Spike test failed
    exit /b 1
)
goto :generate_summary

:run_all
echo [INFO] Running all load tests...
call :run_concurrent
echo.
call :run_large_projects
echo.
call :run_spike
echo.
echo [WARNING] Skipping sustained test (30 minutes). Run separately if needed.
goto :generate_summary

:generate_summary
echo.
echo ==========================================
echo Generating Summary Report
echo ==========================================
set SUMMARY_FILE=%RESULTS_DIR%\summary_%TIMESTAMP%.txt
(
    echo Load Testing Summary
    echo ====================
    echo.
    echo Timestamp: %date% %time%
    echo Host: %LOAD_TEST_HOST%
    echo.
    echo Test Results:
    echo -------------
    dir /b "%RESULTS_DIR%\*_%TIMESTAMP%.html"
    echo.
    echo CSV Results:
    echo ------------
    dir /b "%RESULTS_DIR%\*_%TIMESTAMP%_stats.csv"
) > "%SUMMARY_FILE%"
echo [SUCCESS] Summary saved to: %SUMMARY_FILE%
type "%SUMMARY_FILE%"
echo.
echo ==========================================
echo Load Testing Complete!
echo ==========================================
goto :eof

:show_usage
echo.
echo Usage: %~nx0 [OPTION]
echo.
echo Run load tests for AI Code Analyzer
echo.
echo Options:
echo     concurrent      Run concurrent analysis requests test
echo     large_projects  Run large project handling test
echo     sustained       Run sustained load test (30 minutes)
echo     spike           Run spike testing
echo     all             Run all tests sequentially
echo     help            Show this help message
echo.
echo Environment Variables:
echo     LOAD_TEST_HOST  Backend host URL (default: http://localhost:8000)
echo.
echo Examples:
echo     %~nx0 concurrent
echo     %~nx0 all
echo     set LOAD_TEST_HOST=http://staging.example.com:8000 ^&^& %~nx0 concurrent
echo.
exit /b 0
