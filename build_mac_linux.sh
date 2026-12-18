#!/bin/bash
set -e

cd "$(dirname "$0")"

echo "=========================================="
echo "YouTube Search Exporter - Build Script"
echo "=========================================="
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed."
    exit 1
fi

echo "[OK] Python 3 found: $(python3 --version)"

# Check pip
if ! python3 -m pip --version &> /dev/null; then
    echo "ERROR: pip is not installed for Python 3."
    exit 1
fi

echo "[1/4] Installing dependencies..."
python3 -m pip install -r requirements_pyqt.txt

echo ""
echo "[2/4] Checking PyInstaller..."
if ! python3 -m PyInstaller --version &> /dev/null; then
    echo "PyInstaller not found. Installing now..."
    python3 -m pip install pyinstaller
else
    echo "[OK] PyInstaller already installed."
fi

echo ""
echo "[3/4] Cleaning old build files..."
rm -rf build dist YouTubeSearchExporter.spec

echo ""
echo "[4/4] Building standalone executable..."
python3 -m PyInstaller --onefile --windowed --name "YouTubeSearchExporter" --clean youtube_search_exporter_pyqt.py

echo ""
echo "=========================================="
echo "Build complete!"
echo "Executable location: dist/YouTubeSearchExporter"
echo "=========================================="
