#!/usr/bin/env python3
"""Test that config.json can be found from any directory."""
import os
import sys

# Change to a different directory to test
original_dir = os.getcwd()
os.chdir('/')
print(f"Changed directory to: {os.getcwd()}")

# Add server directory to path and import
sys.path.insert(0, 'C:/repos_private/sql-mcp-server')
from server import load_config

try:
    config = load_config()
    print("✓ Config loaded successfully!")
    print(f"✓ Database: {config['connection_string'].split('Database=')[1].split(';')[0]}")
    print(f"✓ Server: {config['connection_string'].split('Server=')[1].split(';')[0]}")
    os.chdir(original_dir)
    sys.exit(0)
except Exception as e:
    print(f"✗ Failed to load config: {e}")
    os.chdir(original_dir)
    sys.exit(1)
