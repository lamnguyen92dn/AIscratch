@echo off
REM Automated Memory Profiling Test Suite for Windows
REM This script runs comprehensive memory profiling and leak detection tests

setlocal enabledelayedexpansion

echo ==========================================
echo AI Code Analyzer - Memory Profiling Suite
echo ==========================================
echo.

REM Create output directory
set OUTPUT_DIR=profiling_results
if not exist "%OUTPUT_DIR%" mkdir "%OUTPUT_DIR%"

REM Track test results
set TESTS_PASSED=0
set TESTS_FAILED=0
set WARNINGS=0

REM Test 1: Profile Model Inference
echo Test 1: Profiling Model Inference
echo -----------------------------------
python scripts\memory_profiler.py --mode inference --output-dir "%OUTPUT_DIR%" 2>&1 | tee "%OUTPUT_DIR%\test1.log"

if %ERRORLEVEL% EQU 0 (
    echo   [PASS] Inference profiling completed
    set /a TESTS_PASSED+=1
) else (
    echo   [FAIL] Inference profiling failed
    set /a TESTS_FAILED+=1
)
echo.

REM Test 2: Detect Inference Memory Leaks
echo Test 2: Detecting Inference Memory Leaks
echo -----------------------------------------
python scripts\memory_leak_detector.py --mode inference --iterations 50 --output-dir "%OUTPUT_DIR%" 2>&1 | tee "%OUTPUT_DIR%\test2.log"

if %ERRORLEVEL% EQU 0 (
    echo   [PASS] Leak detection completed
    set /a TESTS_PASSED+=1
) else (
    echo   [FAIL] Leak detection failed
    set /a TESTS_FAILED+=1
)
echo.

REM Test 3: Profile Analysis (if sample project exists)
if exist "examples\sample_project" (
    echo Test 3: Profiling Project Analysis
    echo -----------------------------------
    python scripts\memory_profiler.py --mode analysis --project-path examples\sample_project --output-dir "%OUTPUT_DIR%" 2>&1 | tee "%OUTPUT_DIR%\test3.log"
    
    if %ERRORLEVEL% EQU 0 (
        echo   [PASS] Analysis profiling completed
        set /a TESTS_PASSED+=1
    ) else (
        echo   [FAIL] Analysis profiling failed
        set /a TESTS_FAILED+=1
    )
    echo.
    
    REM Test 4: Detect Analysis Memory Leaks
    echo Test 4: Detecting Analysis Memory Leaks
    echo ----------------------------------------
    python scripts\memory_leak_detector.py --mode analysis --iterations 50 --output-dir "%OUTPUT_DIR%" 2>&1 | tee "%OUTPUT_DIR%\test4.log"
    
    if %ERRORLEVEL% EQU 0 (
        echo   [PASS] Leak detection completed
        set /a TESTS_PASSED+=1
    ) else (
        echo   [FAIL] Leak detection failed
        set /a TESTS_FAILED+=1
    )
    echo.
) else (
    echo Test 3 ^& 4: Skipped (no sample project found)
    echo.
)

REM Test 5: Profile Training (short run)
echo Test 5: Profiling Model Training
echo ---------------------------------
python scripts\memory_profiler.py --mode training --epochs 3 --output-dir "%OUTPUT_DIR%" 2>&1 | tee "%OUTPUT_DIR%\test5.log"

if %ERRORLEVEL% EQU 0 (
    echo   [PASS] Training profiling completed
    set /a TESTS_PASSED+=1
) else (
    echo   [FAIL] Training profiling failed
    set /a TESTS_FAILED+=1
)
echo.

REM Summary
echo ==========================================
echo Test Summary
echo ==========================================
echo Tests Passed:  %TESTS_PASSED%
echo Tests Failed:  %TESTS_FAILED%
echo Warnings:      %WARNINGS%
echo.

echo Critical Checks:
echo ----------------

REM Check VRAM compliance
findstr /C:"Within 8GB limit: NO" "%OUTPUT_DIR%\memory_profile_*_summary.txt" >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [FAIL] VRAM exceeded 8GB limit
    echo   This violates Requirement 9.2
    set /a TESTS_FAILED+=1
) else (
    echo [PASS] All tests within 8GB VRAM limit (Requirement 9.2)
)

REM Check for memory leaks
findstr /C:"MEMORY LEAK DETECTED" "%OUTPUT_DIR%\memory_leak_report_*_summary.txt" >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [WARN] Memory leaks detected
    echo   Review leak reports for details
    set /a WARNINGS+=1
) else (
    echo [PASS] No memory leaks detected
)

echo.
echo Results saved to: %OUTPUT_DIR%\
echo.

REM Generate summary report
set SUMMARY_FILE=%OUTPUT_DIR%\profiling_test_summary.txt
(
    echo Memory Profiling Test Summary
    echo Generated: %DATE% %TIME%
    echo.
    echo Test Results:
    echo - Tests Passed: %TESTS_PASSED%
    echo - Tests Failed: %TESTS_FAILED%
    echo - Warnings: %WARNINGS%
    echo.
    echo Detailed reports available in: %OUTPUT_DIR%\
) > "%SUMMARY_FILE%"

echo Summary report: %SUMMARY_FILE%

REM Exit with appropriate code
if %TESTS_FAILED% GTR 0 (
    exit /b 1
) else (
    exit /b 0
)
