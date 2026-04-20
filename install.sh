#!/bin/bash
# install.sh — macOS / Linux: creates a self-contained venv and installs deps

set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo ""
echo " ================================================================"
echo "  Invoice Generator Pro — One-Time Setup"
echo "  Setting up a self-contained Python environment..."
echo " ================================================================"
echo ""

# ── Step 1: Find Python 3 ──────────────────────────────────────────────────────
echo " [1/4]  Looking for Python 3..."

PYTHON=""
for cmd in python3 python3.12 python3.11 python3.10 python3.9 python; do
    if command -v "$cmd" &>/dev/null; then
        VER=$("$cmd" -c "import sys; print(sys.version_info.major)" 2>/dev/null)
        if [[ "$VER" == "3" ]]; then
            PYTHON="$cmd"
            break
        fi
    fi
done

if [[ -z "$PYTHON" ]]; then
    echo ""
    echo " [ERROR] Python 3 not found."
    echo ""
    if [[ "$OSTYPE" == "darwin"* ]]; then
        echo " Install Python on macOS:"
        echo "   Option A (Homebrew):  brew install python3"
        echo "   Option B (Installer): https://www.python.org/downloads/macos/"
    else
        echo " Install Python on Linux:"
        echo "   Ubuntu/Debian:  sudo apt-get install python3 python3-venv python3-pip"
        echo "   Fedora/RHEL:    sudo dnf install python3"
    fi
    echo ""
    echo " Then re-run this script."
    exit 1
fi

echo " [OK]   Found: $PYTHON $($PYTHON --version)"
echo ""

# ── Step 2: Create virtual environment ────────────────────────────────────────
echo " [2/4]  Setting up isolated Python environment (venv)..."

if [[ -f "venv/bin/python" ]]; then
    echo " [OK]   Virtual environment already exists. Skipping."
else
    $PYTHON -m venv venv
    echo " [OK]   Virtual environment created in ./venv/"
fi

# Use the venv's pip and python from here on
VENV_PY="$SCRIPT_DIR/venv/bin/python"
VENV_PIP="$SCRIPT_DIR/venv/bin/pip"
echo ""

# ── Step 3: Upgrade pip inside venv ───────────────────────────────────────────
echo " [3/4]  Upgrading pip..."
"$VENV_PIP" install --upgrade pip --quiet
echo " [OK]   pip is up to date."
echo ""

# ── Step 4: Install all dependencies ──────────────────────────────────────────
echo " [4/4]  Installing Invoice Generator dependencies..."
echo "        (First-time install takes 2-5 minutes — please wait)"
echo ""

"$VENV_PIP" install -r requirements.txt

echo ""
echo " [OK]   All dependencies installed."

# ── Make launch.sh executable ─────────────────────────────────────────────────
chmod +x "$SCRIPT_DIR/launch.sh"

# ── Desktop launcher ──────────────────────────────────────────────────────────
echo ""
echo " Creating desktop launcher..."

if [[ "$OSTYPE" == "darwin"* ]]; then
    LAUNCHER="$HOME/Desktop/Invoice Generator Pro.command"
    cat > "$LAUNCHER" <<EOFC
#!/bin/bash
cd "$SCRIPT_DIR"
bash launch.sh
EOFC
    chmod +x "$LAUNCHER"
    echo " [OK]   Created: ~/Desktop/Invoice Generator Pro.command"
    echo "        Double-click it to start the app."
else
    DESKTOP="$HOME/Desktop"
    mkdir -p "$DESKTOP"
    LAUNCHER="$DESKTOP/invoice-generator.desktop"
    cat > "$LAUNCHER" <<EOFD
[Desktop Entry]
Version=1.0
Name=Invoice Generator Pro
Comment=Professional Invoice Generator for Indian Businesses
Exec=bash $SCRIPT_DIR/launch.sh
Icon=$SCRIPT_DIR/assets/icon.png
Terminal=true
Type=Application
Categories=Office;Finance;
EOFD
    chmod +x "$LAUNCHER"
    echo " [OK]   Created desktop shortcut."
fi

echo ""
echo " ================================================================"
echo "  Setup Complete!"
echo ""
echo "  HOW TO START THE APP:"
if [[ "$OSTYPE" == "darwin"* ]]; then
echo "    • Double-click 'Invoice Generator Pro.command' on your Desktop"
else
echo "    • Double-click 'invoice-generator.desktop' on your Desktop"
fi
echo "    • OR run:  bash launch.sh"
echo ""
echo "  The app opens in your browser at:  http://localhost:8501"
echo " ================================================================"
echo ""

read -rp " Launch Invoice Generator Pro now? (y/n): " LAUNCH
if [[ "$LAUNCH" =~ ^[Yy]$ ]]; then
    bash "$SCRIPT_DIR/launch.sh"
fi
