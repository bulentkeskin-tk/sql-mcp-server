@echo off
echo ========================================
echo SQL Server MCP Server - Quick Setup
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.10 or higher
    pause
    exit /b 1
)

echo Step 1: Installing Python dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

echo.
echo Step 2: Setting up configuration...
if not exist config.json (
    copy config.json.example config.json
    echo Created config.json from example
    echo.
    echo *** IMPORTANT ***
    echo Please edit config.json with your SQL Server connection details
    echo before running the server!
    echo.
) else (
    echo config.json already exists, skipping...
)

echo.
echo ========================================
echo Setup Complete!
echo ========================================
echo.
echo Next steps:
echo 1. Edit config.json with your SQL Server connection string
echo 2. Run: python server.py
echo.
echo For more information, see README.md
echo.
pause
