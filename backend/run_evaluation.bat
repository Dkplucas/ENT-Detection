@echo off
REM Evaluation script for pediatric ENT health classifier (Windows)
REM Usage: run_evaluation.bat

setlocal enabledelayedexpansion

echo ================================
echo Pediatric ENT Classifier Evaluation
echo ================================
echo.

REM Check if ANTHROPIC_API_KEY is set
if "%ANTHROPIC_API_KEY%"=="" (
    echo WARNING: ANTHROPIC_API_KEY not set
    echo Please set it before running:
    echo   set ANTHROPIC_API_KEY=your_key_here
    echo.
)

REM Check if dataset exists
if not exist "evaluation_dataset.csv" (
    echo ERROR: evaluation_dataset.csv not found
    echo Please create the evaluation dataset first
    exit /b 1
)

REM Check and install spaCy model
python -c "import spacy; spacy.load('en_core_web_sm')" 2>nul
if errorlevel 1 (
    echo Installing spaCy model...
    python -m spacy download en_core_web_sm
)

echo Running evaluation...
echo.

REM Run evaluation
python evaluation.py

if errorlevel 1 (
    echo.
    echo WARNING: Evaluation completed with issues
    echo Check evaluation_results.json for details
    exit /b 1
) else (
    echo.
    echo SUCCESS: Evaluation completed
    echo Results saved to evaluation_results.json
    exit /b 0
)
