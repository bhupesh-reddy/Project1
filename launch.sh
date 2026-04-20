#!/bin/bash
# launch.sh — macOS / Linux launcher using the project's self-contained venv

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo ""
echo " ============================================"
echo "  Invoice Generator Pro — Starting..."
echo " ============================================"
echo ""

VENV_PY="$SCRIPT_DIR/venv/bin/python"
VENV_STREAMLIT="$SCRIPT_DIR/venv/bin/streamlit"

# ── Check venv exists ─────────────────────────────────────────────────────────
if [[ ! -f "$VENV_PY" ]]; then
    echo " [ERROR] Virtual environment not found."
    echo ""
    echo " Please run  bash install.sh  first to set up the application."
    echo ""
    read -rp " Press Enter to exit..."
    exit 1
fi

# ── Quick repair if streamlit missing ─────────────────────────────────────────
if ! "$VENV_PY" -c "import streamlit" &>/dev/null; then
    echo " [INFO] Some packages are missing. Running quick repair..."
    "$SCRIPT_DIR/venv/bin/pip" install -r requirements.txt --quiet
fi

echo " [INFO] App starting at:  http://localhost:8501"
echo " Press Ctrl+C in this window to stop the app."
echo ""

# Open browser after a short delay
(sleep 3 && (open "http://localhost:8501" 2>/dev/null || \
             xdg-open "http://localhost:8501" 2>/dev/null)) &

# Launch Streamlit using the venv Python
"$VENV_PY" -m streamlit run app/main.py \
    --server.port 8501 \
    --server.headless false \
    --browser.gatherUsageStats false \
    --server.fileWatcherType none
