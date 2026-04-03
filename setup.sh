#!/bin/bash

echo "========================================"
echo "SQL Server MCP Server - Quick Setup"
echo "========================================"
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed"
    echo "Please install Python 3.10 or higher"
    exit 1
fi

echo "Step 1: Installing Python dependencies..."
pip3 install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "ERROR: Failed to install dependencies"
    exit 1
fi

echo ""
echo "Step 2: Setting up configuration..."
if [ ! -f config.json ]; then
    cp config.json.example config.json
    echo "Created config.json from example"
    echo ""
    echo "*** IMPORTANT ***"
    echo "Please edit config.json with your SQL Server connection details"
    echo "before running the server!"
    echo ""
else
    echo "config.json already exists, skipping..."
fi

echo ""
echo "========================================"
echo "Setup Complete!"
echo "========================================"
echo ""
echo "Next steps:"
echo "1. Edit config.json with your SQL Server connection string"
echo "2. Run: python3 server.py"
echo ""
echo "For more information, see README.md"
echo ""
