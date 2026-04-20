@echo off
title Invoice Generator Pro
color 1F
setlocal
cd /d "%~dp0"

echo.
echo  ============================================
echo    Invoice Generator Pro
echo  ============================================
echo.

:: ── Guard: venv must exist ────────────────────────────────────────────────────
if not exist "venv\Scripts\activate.bat" (
    echo  [ERROR] Setup not found.
    echo.
    echo  Please double-click install.bat first, then try again.
    echo.
    pause
    exit /b 1
)

:: ── Activate the virtual environment ─────────────────────────────────────────
call venv\Scripts\activate.bat

:: ── Quick repair: reinstall if a package is missing ──────────────────────────
python -c "import streamlit, reportlab, openpyxl, pandas" >nul 2>&1
if %errorlevel% neq 0 (
    echo  [INFO] Repairing missing packages - please wait...
    pip install -r requirements.txt --quiet
    if %errorlevel% neq 0 (
        echo  [ERROR] Could not repair packages. Re-run install.bat.
        pause
        exit /b 1
    )
    echo  [OK] Repair done.
    echo.
)

echo  [INFO] Starting app...
echo.
echo  -------------------------------------------------------
echo   WAIT for the line:  "Local URL: http://localhost:8501"
echo   Then open your browser and go to:
echo.
echo       http://localhost:8501
echo.
echo   To stop the app: close this window or press Ctrl+C
echo  -------------------------------------------------------
echo.

:: ── Launch (keep this window open so errors are visible) ─────────────────────
python -m streamlit run app/main.py ^
    --server.port 8501 ^
    --browser.gatherUsageStats false ^
    --server.fileWatcherType none ^
    --server.headless true

echo.
echo  -------------------------------------------------------
echo   App has stopped. If you saw an error above, run:
echo     diagnose.bat   for a step-by-step check.
echo  -------------------------------------------------------
echo.
call venv\Scripts\deactivate.bat >nul 2>&1
endlocal
pause
