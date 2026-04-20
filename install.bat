@echo off
title Invoice Generator Pro - Setup
color 1F
setlocal EnableDelayedExpansion

echo.
echo  ================================================================
echo    Invoice Generator Pro — One-Time Setup
echo    Setting up a self-contained Python environment...
echo  ================================================================
echo.

:: ── Change to the folder where this .bat lives ────────────────────────────────
cd /d "%~dp0"

:: ── Step 1: Find Python ───────────────────────────────────────────────────────
echo  [1/4]  Looking for Python 3...

set PYTHON_CMD=
for %%P in (python python3 py) do (
    if "!PYTHON_CMD!"=="" (
        %%P --version >nul 2>&1
        if !errorlevel! == 0 (
            :: Make sure it's Python 3 (not Python 2)
            for /f "tokens=2 delims= " %%V in ('%%P --version 2^>^&1') do (
                set PY_VER=%%V
            )
            if "!PY_VER:~0,1!"=="3" (
                set PYTHON_CMD=%%P
                echo  [OK]   Found: %%P !PY_VER!
            )
        )
    )
)

if "!PYTHON_CMD!"=="" (
    echo.
    echo  [ERROR] Python 3 is not installed or not in PATH.
    echo.
    echo  Please install Python 3.9 or higher:
    echo    1. Visit:  https://www.python.org/downloads/
    echo    2. Download the latest Python 3.x Windows installer
    echo    3. Run the installer
    echo    4. IMPORTANT: Check the box "Add Python to PATH"
    echo    5. Click Install Now
    echo    6. Re-run this install.bat after installation
    echo.
    pause
    exit /b 1
)

echo.

:: ── Step 2: Create virtual environment ───────────────────────────────────────
echo  [2/4]  Setting up isolated Python environment (venv)...

if exist "venv\Scripts\python.exe" (
    echo  [OK]   Virtual environment already exists. Skipping creation.
) else (
    !PYTHON_CMD! -m venv venv
    if !errorlevel! neq 0 (
        echo  [ERROR] Failed to create virtual environment.
        echo  Try running this script as Administrator.
        pause
        exit /b 1
    )
    echo  [OK]   Virtual environment created in .\venv\
)

echo.

:: ── Step 3: Upgrade pip inside venv ──────────────────────────────────────────
echo  [3/4]  Upgrading pip inside the virtual environment...
venv\Scripts\python.exe -m pip install --upgrade pip --quiet
echo  [OK]   pip is up to date.
echo.

:: ── Step 4: Install all dependencies into venv ───────────────────────────────
echo  [4/4]  Installing Invoice Generator dependencies...
echo         (First-time install takes 2-5 minutes — please wait)
echo.

venv\Scripts\pip.exe install -r requirements.txt

if !errorlevel! neq 0 (
    echo.
    echo  [ERROR] Dependency installation failed.
    echo.
    echo  Possible causes:
    echo    - No internet connection
    echo    - Firewall / proxy blocking pip
    echo    - Disk space too low
    echo.
    echo  Try running this file again after fixing the issue.
    pause
    exit /b 1
)

echo.
echo  [OK]   All dependencies installed successfully.

:: ── Create desktop shortcut via VBScript (reliable, no PowerShell quirks) ────
echo.
echo  Creating desktop shortcut...

set VBS_FILE=%TEMP%\make_shortcut.vbs
set SC_PATH=%USERPROFILE%\Desktop\Invoice Generator Pro.lnk
set SC_TARGET=%~dp0launch.bat
set SC_DIR=%~dp0

(
echo Set oWS = WScript.CreateObject^("WScript.Shell"^)
echo sLinkFile = "%SC_PATH%"
echo Set oLink = oWS.CreateShortcut^(sLinkFile^)
echo oLink.TargetPath = "%SC_TARGET%"
echo oLink.WorkingDirectory = "%SC_DIR%"
echo oLink.Description = "Invoice Generator Pro"
echo oLink.WindowStyle = 1
echo oLink.Save
) > "%VBS_FILE%"

cscript //nologo "%VBS_FILE%"
del "%VBS_FILE%" >nul 2>&1

if exist "%USERPROFILE%\Desktop\Invoice Generator Pro.lnk" (
    echo  [OK]   Desktop shortcut created: "Invoice Generator Pro"
) else (
    echo  [NOTE] Shortcut could not be created automatically.
    echo         You can still launch the app by double-clicking launch.bat
)

echo.
echo  ================================================================
echo    Setup Complete!
echo.
echo    HOW TO START THE APP:
echo      • Double-click  "Invoice Generator Pro"  on your Desktop
echo                  OR
echo      • Double-click  launch.bat  in this folder
echo.
echo    The app will open in your web browser at:
echo      http://localhost:8501
echo  ================================================================
echo.

set /p OPEN="Launch Invoice Generator Pro now? (Y/N): "
if /i "!OPEN!"=="Y" (
    call "%~dp0launch.bat"
)
endlocal
pause
