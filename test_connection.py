#!/usr/bin/env python3
"""
Test script to verify SQL Server connection and basic functionality.
Run this before using the MCP server to ensure everything is configured correctly.
"""

import json
import sys
import pyodbc


def load_config():
    """Load configuration from config.json."""
    try:
        with open('config.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print("❌ ERROR: config.json not found")
        print("   Please create config.json from config.json.example")
        return None
    except json.JSONDecodeError as e:
        print(f"❌ ERROR: Invalid JSON in config.json: {e}")
        return None


def test_connection(connection_string, timeout):
    """Test database connection."""
    print("\n" + "="*50)
    print("Testing SQL Server Connection...")
    print("="*50)
    
    try:
        print(f"Connection timeout: {timeout} seconds")
        print("Attempting to connect...")
        
        conn = pyodbc.connect(connection_string, timeout=timeout)
        
        print("✓ Connection successful!")
        
        # Get server info
        cursor = conn.cursor()
        cursor.execute("SELECT @@VERSION as version")
        version = cursor.fetchone()[0]
        
        print("\nServer Information:")
        print("-" * 50)
        print(version.split('\n')[0])  # First line of version info
        
        # Get database name
        cursor.execute("SELECT DB_NAME() as dbname")
        dbname = cursor.fetchone()[0]
        print(f"Database: {dbname}")
        
        cursor.close()
        conn.close()
        
        return True
        
    except pyodbc.Error as e:
        print(f"❌ Connection failed: {e}")
        return False


def test_table_search(connection_string):
    """Test searching for tables."""
    print("\n" + "="*50)
    print("Testing Table Search...")
    print("="*50)
    
    try:
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        
        # Get first 5 tables
        query = """
            SELECT TOP 5
                TABLE_SCHEMA,
                TABLE_NAME,
                TABLE_TYPE
            FROM INFORMATION_SCHEMA.TABLES
            WHERE TABLE_TYPE = 'BASE TABLE'
            ORDER BY TABLE_SCHEMA, TABLE_NAME
        """
        
        cursor.execute(query)
        rows = cursor.fetchall()
        
        if rows:
            print(f"✓ Found {len(rows)} tables (showing first 5):")
            print("-" * 50)
            for row in rows:
                print(f"  {row.TABLE_SCHEMA}.{row.TABLE_NAME}")
        else:
            print("⚠ No tables found in database")
        
        cursor.close()
        conn.close()
        
        return True
        
    except pyodbc.Error as e:
        print(f"❌ Table search failed: {e}")
        return False


def test_column_query(connection_string):
    """Test querying column information."""
    print("\n" + "="*50)
    print("Testing Column Query...")
    print("="*50)
    
    try:
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        
        # Get columns from first table
        query = """
            SELECT TOP 1 TABLE_SCHEMA, TABLE_NAME
            FROM INFORMATION_SCHEMA.TABLES
            WHERE TABLE_TYPE = 'BASE TABLE'
            ORDER BY TABLE_SCHEMA, TABLE_NAME
        """
        
        cursor.execute(query)
        table_row = cursor.fetchone()
        
        if not table_row:
            print("⚠ No tables available for testing")
            cursor.close()
            conn.close()
            return True
        
        schema = table_row.TABLE_SCHEMA
        table = table_row.TABLE_NAME
        
        print(f"Testing with table: {schema}.{table}")
        
        # Get columns
        col_query = """
            SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = ? AND TABLE_NAME = ?
            ORDER BY ORDINAL_POSITION
        """
        
        cursor.execute(col_query, [schema, table])
        columns = cursor.fetchall()
        
        if columns:
            print(f"✓ Found {len(columns)} columns:")
            print("-" * 50)
            for col in columns[:5]:  # Show first 5
                nullable = "NULL" if col.IS_NULLABLE == "YES" else "NOT NULL"
                print(f"  {col.COLUMN_NAME:30} {col.DATA_TYPE:15} {nullable}")
            if len(columns) > 5:
                print(f"  ... and {len(columns) - 5} more")
        
        cursor.close()
        conn.close()
        
        return True
        
    except pyodbc.Error as e:
        print(f"❌ Column query failed: {e}")
        return False


def test_select_query(connection_string):
    """Test executing a SELECT query."""
    print("\n" + "="*50)
    print("Testing SELECT Query...")
    print("="*50)
    
    try:
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        
        # Simple query that should work on any SQL Server
        query = "SELECT 'Hello' as greeting, 123 as number, GETDATE() as current_time"
        
        cursor.execute(query)
        row = cursor.fetchone()
        
        print("✓ Query executed successfully:")
        print("-" * 50)
        print(f"  Greeting: {row.greeting}")
        print(f"  Number: {row.number}")
        print(f"  Current Time: {row.current_time}")
        
        cursor.close()
        conn.close()
        
        return True
        
    except pyodbc.Error as e:
        print(f"❌ SELECT query failed: {e}")
        return False


def check_odbc_drivers():
    """List available ODBC drivers."""
    print("\n" + "="*50)
    print("Available ODBC Drivers...")
    print("="*50)
    
    drivers = [d for d in pyodbc.drivers() if 'SQL Server' in d]
    
    if drivers:
        print("✓ Found SQL Server ODBC drivers:")
        print("-" * 50)
        for driver in drivers:
            print(f"  • {driver}")
    else:
        print("⚠ No SQL Server ODBC drivers found")
        print("  Please install ODBC Driver for SQL Server")
        print("  Download: https://docs.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server")


def main():
    """Run all tests."""
    print("\n" + "="*60)
    print(" SQL Server MCP Server - Connection Test")
    print("="*60)
    
    # Check ODBC drivers
    check_odbc_drivers()
    
    # Load configuration
    config = load_config()
    if not config:
        sys.exit(1)
    
    connection_string = config.get('connection_string')
    if not connection_string:
        print("❌ ERROR: 'connection_string' not found in config.json")
        sys.exit(1)
    
    timeout = config.get('connection_timeout', 30)
    
    # Run tests
    tests = [
        ("Connection", lambda: test_connection(connection_string, timeout)),
        ("Table Search", lambda: test_table_search(connection_string)),
        ("Column Query", lambda: test_column_query(connection_string)),
        ("SELECT Query", lambda: test_select_query(connection_string)),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ Unexpected error in {test_name}: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "="*60)
    print(" Test Summary")
    print("="*60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✓ PASS" if result else "❌ FAIL"
        print(f"{status:10} {test_name}")
    
    print("-" * 60)
    print(f"Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! Your MCP server is ready to use.")
        print("\nNext steps:")
        print("1. Run: python server.py")
        print("2. Configure your MCP client (see README.md)")
        return 0
    else:
        print("\n⚠ Some tests failed. Please fix the issues before using the server.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
