# Quick Start Guide

## 5-Minute Setup

### 1. Install Dependencies

**Windows:**
```batch
setup.bat
```

**Linux/macOS:**
```bash
chmod +x setup.sh
./setup.sh
```

Or manually:
```bash
pip install -r requirements.txt
```

### 2. Configure Connection

Edit `config.json`:
```json
{
  "connection_string": "Driver={ODBC Driver 17 for SQL Server};Server=localhost;Database=MyDB;UID=myuser;PWD=mypassword;",
  "connection_timeout": 30,
  "query_timeout": 60
}
```

### 3. Run the Server

```bash
python server.py
```

### 4. Use with Claude Desktop

Add to your Claude Desktop config file:

**Windows:** `%APPDATA%\Claude\claude_desktop_config.json`
**macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`
**Linux:** `~/.config/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "sql-server": {
      "command": "python",
      "args": ["C:\\repos_private\\sql-mcp-server\\server.py"],
      "cwd": "C:\\repos_private\\sql-mcp-server"
    }
  }
}
```

*Note: Adjust the path to match your installation directory*

### 5. Test It!

Ask Claude:
- "What tables are in the database?"
- "Show me the structure of the Users table"
- "Select the top 10 orders from the Orders table"

## Common Connection Strings

**Local SQL Server with Windows Auth:**
```
Driver={ODBC Driver 17 for SQL Server};Server=localhost;Database=MyDB;Trusted_Connection=yes;
```

**Local SQL Server Express:**
```
Driver={ODBC Driver 17 for SQL Server};Server=localhost\\SQLEXPRESS;Database=MyDB;Trusted_Connection=yes;
```

**Azure SQL Database:**
```
Driver={ODBC Driver 17 for SQL Server};Server=myserver.database.windows.net;Database=MyDB;UID=myuser;PWD=mypassword;Encrypt=yes;
```

## Troubleshooting

### Can't connect to database?
1. Check if SQL Server is running
2. Verify connection string is correct
3. Test with SQL Server Management Studio first
4. Check firewall settings

### ODBC Driver not found?
Download from: https://docs.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server

### Server not responding?
1. Check if server.py is running
2. Look for error messages in the console
3. Verify config.json exists and is valid JSON

## Available Tools

### search_tables
Find tables and columns by pattern:
```
"Search for all customer-related tables"
"Find all tables with an email column"
```

### execute_select
Run SELECT queries:
```
"Select all users created in 2024"
"Show me the top 100 orders by value"
```

### get_table_info
Get detailed table structure:
```
"What's the structure of the Orders table?"
"Show me the foreign keys for the Users table"
```

For more details, see [README.md](README.md)
