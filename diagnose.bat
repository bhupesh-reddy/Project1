@echo off
title Invoice Generator Pro - Diagnostics
color 0E
setlocal
cd /d "%~dp0"

echo.
echo  ============================================================
echo    INVOICE GENERATOR PRO - DIAGNOSTIC TOOL
echo    Run this to find out why the app won't start.
echo  ============================================================
echo.

:: ── Check venv ───────────────────────────────────────────────────────────────
echo  [CHECK 1]  Virtual environment...
if not exist "venv\Scripts\activate.bat" (
    echo  FAIL - venv not found. Run install.bat first.
    goto :end
)
echo  OK

call venv\Scripts\activate.bat

:: ── Python version ────────────────────────────────────────────────────────────
echo.
echo  [CHECK 2]  Python version...
python --version
if %errorlevel% neq 0 (
    echo  FAIL - Python not working inside venv.
    goto :end
)

:: ── Streamlit installed ───────────────────────────────────────────────────────
echo.
echo  [CHECK 3]  Streamlit installed...
python -c "import streamlit; print('  Streamlit', streamlit.__version__, '- OK')"
if %errorlevel% neq 0 (
    echo  FAIL - Streamlit not found. Re-run install.bat.
    goto :end
)

:: ── ReportLab installed ───────────────────────────────────────────────────────
echo.
echo  [CHECK 4]  ReportLab installed...
python -c "import reportlab; print('  ReportLab', reportlab.Version, '- OK')"
if %errorlevel% neq 0 (
    echo  FAIL - reportlab missing.
    pip install reportlab --quiet
    echo  Installed reportlab. Re-run this script.
    goto :end
)

:: ── openpyxl / pandas installed ──────────────────────────────────────────────
echo.
echo  [CHECK 5]  openpyxl + pandas...
python -c "import openpyxl, pandas; print('  openpyxl + pandas - OK')"
if %errorlevel% neq 0 (
    echo  FAIL - openpyxl or pandas missing.
    pip install openpyxl pandas --quiet
    echo  Installed. Re-run this script.
    goto :end
)

:: ── Core app imports ──────────────────────────────────────────────────────────
echo.
echo  [CHECK 6]  App core modules (config, tax, pdf)...
python -c "import sys; sys.path.insert(0,'app'); from core.config import load_settings; from core.tax_engine import amount_to_words; from core.pdf_generator import generate_business_invoice; print('  All core modules - OK')"
if %errorlevel% neq 0 (
    echo.
    echo  FAIL - one of the core modules has an import error.
    echo  See the Python error above for the exact line.
    goto :end
)

:: ── Port 8501 available ───────────────────────────────────────────────────────
echo.
echo  [CHECK 7]  Port 8501 availability...
netstat -an | find "8501" | find "LISTENING" >nul 2>&1
if %errorlevel% == 0 (
    echo  WARNING - port 8501 is already in use by another process.
    echo  Close that process, or change the port in launch.bat.
) else (
    echo  OK - port 8501 is free.
)

:: ── Test app startup ──────────────────────────────────────────────────────────
echo.
echo  ============================================================
echo  [CHECK 8]  Starting Streamlit now (watch for errors below)
echo             When you see "Local URL: http://localhost:8501"
echo             open that URL in your browser manually.
echo             Press Ctrl+C here to stop.
echo  ============================================================
echo.

python -m streamlit run app/main.py --server.port 8501 --browser.gatherUsageStats false --server.fileWatcherType none

:end
echo.
call venv\Scripts\deactivate.bat >nul 2>&1
endlocal
echo  Diagnostic complete. Press any key to close.
pause >nul
