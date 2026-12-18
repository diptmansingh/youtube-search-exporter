@echo off
chcp 65001 >nul
title YouTube Search Exporter - Build Tool

REM CRITICAL: Switch to the folder where this .bat file is located
cd /d "%~dp0"

echo ==========================================
echo  YouTube Search Exporter - Build to .exe
echo ==========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    echo.
    echo Please install Python 3.9+ from https://python.org
    echo IMPORTANT: During installation, check "Add Python to PATH"
    echo.
    pause
    exit /b 1
)

echo [OK] Python found.
python --version
echo.

REM Check if pip is available
python -m pip --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] pip is not found. Please reinstall Python and check "Add Python to PATH"
    pause
    exit /b 1
)

echo [OK] pip found.
echo.

REM Install / upgrade requirements
echo [1/4] Installing required packages...
python -m pip install -r requirements_pyqt.txt
if errorlevel 1 (
    echo [ERROR] Failed to install requirements. Check your internet connection.
    pause
    exit /b 1
)
echo.

REM Install pyinstaller if not present
echo [2/4] Checking PyInstaller...
python -m PyInstaller --version >nul 2>&1
if errorlevel 1 (
    echo PyInstaller not found. Installing now...
    python -m pip install pyinstaller
    if errorlevel 1 (
        echo [ERROR] Failed to install PyInstaller.
        pause
        exit /b 1
    )
) else (
    echo [OK] PyInstaller already installed.
)
echo.

REM Clean old build files
echo [3/4] Cleaning old build files...
if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"
if exist "YouTubeSearchExporter.spec" del "YouTubeSearchExporter.spec"
echo [OK] Cleaned.
echo.

REM Build the executable
echo [4/4] Building executable... This may take 2-5 minutes.
echo.

python -m PyInstaller --onefile --windowed --name "YouTubeSearchExporter" --clean youtube_search_exporter_pyqt.py

if errorlevel 1 (
    echo.
    echo [ERROR] Build failed. See error messages above.
    pause
    exit /b 1
)

echo.
echo ==========================================
echo  BUILD SUCCESSFUL!
echo ==========================================
echo.
echo Your executable is here:
echo   dist\YouTubeSearchExporter.exe
echo.
echo You can now share this .exe file with others.
echo They do NOT need Python installed.
echo.
pause