#!/usr/bin/env python3
"""
MCP Server for SQL Server
Provides tools for interacting with SQL Server databases through MCP protocol.
"""

import asyncio
import json
import logging
import os
import sys
from typing import Any, Optional

import httpx
import pyodbc
from mcp.server import Server
from mcp.types import Tool, TextContent, ImageContent, EmbeddedResource

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class SQLServerMCPServer:
    """MCP Server for SQL Server operations."""
    
    def __init__(self, connection_string: str, connection_timeout: int = 30, query_timeout: int = 60, 
                 dbdocs_api_url: Optional[str] = None, database_name: Optional[str] = None):
        """
        Initialize the SQL Server MCP Server.
        
        Args:
            connection_string: SQL Server connection string
            connection_timeout: Timeout for establishing connection (seconds)
            query_timeout: Timeout for query execution (seconds)
            dbdocs_api_url: Optional URL to dbDocs API for enhanced table metadata
            database_name: Database name for API calls (extracted from connection string if not provided)
        """
        self.connection_string = connection_string
        self.connection_timeout = connection_timeout
        self.query_timeout = query_timeout
        self.dbdocs_api_url = dbdocs_api_url
        self.database_name = database_name or self._extract_database_name(connection_string)
        self.server = Server("sql-mcp-server")
        self._setup_handlers()
        
    def _get_connection(self) -> pyodbc.Connection:
        """Create and return a database connection."""
        try:
            conn = pyodbc.connect(
                self.connection_string,
                timeout=self.connection_timeout
            )
            conn.timeout = self.query_timeout
            return conn
        except pyodbc.Error as e:
            logger.error(f"Failed to connect to database: {e}")
            raise
    
    def _extract_database_name(self, connection_string: str) -> Optional[str]:
        """Extract database name from connection string."""
        try:
            for part in connection_string.split(';'):
                if part.strip().upper().startswith('DATABASE='):
                    return part.split('=', 1)[1].strip()
        except Exception:
            pass
        return None
    
    def _setup_handlers(self):
        """Set up MCP protocol handlers."""
        
        @self.server.list_tools()
        async def list_tools() -> list[Tool]:
            """List available tools."""
            return [
                Tool(
                    name="search_tables",
                    description="Search for tables and their columns in the database. "
                               "You can search by table name pattern and/or column name pattern. "
                               "Use SQL LIKE syntax with % wildcards (e.g., 'user%' for tables starting with 'user'). "
                               "Returns matching tables with their schema, columns, and data types.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "table_pattern": {
                                "type": "string",
                                "description": "SQL LIKE pattern to match table names (e.g., 'user%', '%order%'). Use % as wildcard. Leave empty to match all tables."
                            },
                            "column_pattern": {
                                "type": "string",
                                "description": "SQL LIKE pattern to match column names (e.g., 'id%', '%name%'). Use % as wildcard. Leave empty to match all columns."
                            },
                            "schema_name": {
                                "type": "string",
                                "description": "Filter by schema name (e.g., 'dbo'). Leave empty to search all schemas.",
                                "default": ""
                            }
                        },
                        "required": []
                    }
                ),
                Tool(
                    name="execute_select",
                    description="Execute a SELECT query on the database and return the results. "
                               "Only SELECT statements are allowed for safety. "
                               "Results are returned as JSON with column names and row data. "
                               "Use this to retrieve data from tables.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "The SELECT SQL query to execute. Must be a valid SELECT statement."
                            },
                            "max_rows": {
                                "type": "integer",
                                "description": "Maximum number of rows to return (default: 1000, max: 10000)",
                                "default": 1000,
                                "minimum": 1,
                                "maximum": 10000
                            }
                        },
                        "required": ["query"]
                    }
                ),
                Tool(
                    name="get_table_info",
                    description="Get detailed information about a specific table including columns, "
                               "data types, nullable status, primary keys, and foreign keys. "
                               "Useful for understanding table structure before querying.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "table_name": {
                                "type": "string",
                                "description": "Name of the table to get information about"
                            },
                            "schema_name": {
                                "type": "string",
                                "description": "Schema name (default: 'dbo')",
                                "default": "dbo"
                            }
                        },
                        "required": ["table_name"]
                    }
                )
            ]
        
        @self.server.call_tool()
        async def call_tool(name: str, arguments: Any) -> list[TextContent]:
            """Handle tool calls."""
            try:
                if name == "search_tables":
                    result = await self._search_tables(arguments)
                elif name == "execute_select":
                    result = await self._execute_select(arguments)
                elif name == "get_table_info":
                    result = await self._get_table_info(arguments)
                else:
                    raise ValueError(f"Unknown tool: {name}")
                
                return [TextContent(type="text", text=json.dumps(result, indent=2))]
            
            except Exception as e:
                logger.error(f"Error executing tool {name}: {e}")
                error_result = {
                    "error": str(e),
                    "tool": name
                }
                return [TextContent(type="text", text=json.dumps(error_result, indent=2))]
    
    async def _search_tables(self, arguments: dict) -> dict:
        """Search for tables and columns."""
        table_pattern = arguments.get("table_pattern", "%")
        column_pattern = arguments.get("column_pattern", "%")
        schema_name = arguments.get("schema_name", "")
        
        # Default to % if empty
        if not table_pattern:
            table_pattern = "%"
        if not column_pattern:
            column_pattern = "%"
        
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._search_tables_sync, 
                                         table_pattern, column_pattern, schema_name)
    
    def _search_tables_sync(self, table_pattern: str, column_pattern: str, schema_name: str) -> dict:
        """Synchronous implementation of table search."""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            # Build query to search tables and columns
            query = """
                SELECT 
                    t.TABLE_SCHEMA,
                    t.TABLE_NAME,
                    c.COLUMN_NAME,
                    c.DATA_TYPE,
                    c.CHARACTER_MAXIMUM_LENGTH,
                    c.IS_NULLABLE,
                    c.COLUMN_DEFAULT,
                    c.ORDINAL_POSITION
                FROM INFORMATION_SCHEMA.TABLES t
                INNER JOIN INFORMATION_SCHEMA.COLUMNS c 
                    ON t.TABLE_SCHEMA = c.TABLE_SCHEMA 
                    AND t.TABLE_NAME = c.TABLE_NAME
                WHERE t.TABLE_TYPE = 'BASE TABLE'
                    AND t.TABLE_NAME LIKE ?
                    AND c.COLUMN_NAME LIKE ?
            """
            
            params = [table_pattern, column_pattern]
            
            if schema_name:
                query += " AND t.TABLE_SCHEMA = ?"
                params.append(schema_name)
            
            query += " ORDER BY t.TABLE_SCHEMA, t.TABLE_NAME, c.ORDINAL_POSITION"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            # Organize results by table
            tables = {}
            for row in rows:
                schema = row.TABLE_SCHEMA
                table = row.TABLE_NAME
                key = f"{schema}.{table}"
                
                if key not in tables:
                    tables[key] = {
                        "schema": schema,
                        "table": table,
                        "columns": []
                    }
                
                column_info = {
                    "name": row.COLUMN_NAME,
                    "data_type": row.DATA_TYPE,
                    "max_length": row.CHARACTER_MAXIMUM_LENGTH,
                    "nullable": row.IS_NULLABLE == "YES",
                    "default": row.COLUMN_DEFAULT,
                    "position": row.ORDINAL_POSITION
                }
                tables[key]["columns"].append(column_info)
            
            return {
                "tables": list(tables.values()),
                "count": len(tables)
            }
        
        finally:
            cursor.close()
            conn.close()
    
    async def _execute_select(self, arguments: dict) -> dict:
        """Execute a SELECT query."""
        query = arguments.get("query", "").strip()
        max_rows = arguments.get("max_rows", 1000)
        
        # Validate that it's a SELECT query
        if not query.upper().startswith("SELECT"):
            raise ValueError("Only SELECT queries are allowed")
        
        # Check for potentially dangerous keywords
        dangerous_keywords = ["DROP", "DELETE", "INSERT", "UPDATE", "ALTER", "CREATE", "TRUNCATE", "EXEC"]
        query_upper = query.upper()
        for keyword in dangerous_keywords:
            if keyword in query_upper:
                raise ValueError(f"Query contains forbidden keyword: {keyword}")
        
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._execute_select_sync, query, max_rows)
    
    def _execute_select_sync(self, query: str, max_rows: int) -> dict:
        """Synchronous implementation of SELECT execution."""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            # Add TOP clause if not present to limit results
            query_upper = query.upper()
            if "TOP" not in query_upper.split("FROM")[0]:
                # Simple approach: add TOP after SELECT
                parts = query.split(None, 1)  # Split on first whitespace
                if len(parts) == 2 and parts[0].upper() == "SELECT":
                    query = f"SELECT TOP {max_rows} {parts[1]}"
            
            cursor.execute(query)
            
            # Get column names
            columns = [column[0] for column in cursor.description]
            
            # Fetch results
            rows = cursor.fetchmany(max_rows)
            
            # Convert to list of dictionaries
            results = []
            for row in rows:
                row_dict = {}
                for i, value in enumerate(row):
                    # Convert non-serializable types
                    if value is None:
                        row_dict[columns[i]] = None
                    elif isinstance(value, (bytes, bytearray)):
                        row_dict[columns[i]] = value.hex()
                    else:
                        row_dict[columns[i]] = str(value) if not isinstance(value, (int, float, bool, str)) else value
                results.append(row_dict)
            
            return {
                "columns": columns,
                "rows": results,
                "row_count": len(results),
                "query": query
            }
        
        finally:
            cursor.close()
            conn.close()
    
    async def _get_table_info(self, arguments: dict) -> dict:
        """Get detailed information about a specific table."""
        table_name = arguments.get("table_name")
        schema_name = arguments.get("schema_name", "dbo")
        
        if not table_name:
            raise ValueError("table_name is required")
        
        # Try to get enhanced info from API first
        api_data = None
        if self.dbdocs_api_url and self.database_name:
            try:
                api_data = await self._fetch_table_info_from_api(schema_name, table_name)
            except Exception as e:
                logger.warning(f"Failed to fetch from dbDocs API: {e}. Falling back to SQL Server metadata.")
        
        # Get SQL Server metadata
        loop = asyncio.get_event_loop()
        sql_data = await loop.run_in_executor(None, self._get_table_info_sync, 
                                             table_name, schema_name)
        
        # Merge API data with SQL data if available
        if api_data:
            return self._merge_table_info(sql_data, api_data)
        
        return sql_data
    
    def _get_table_info_sync(self, table_name: str, schema_name: str) -> dict:
        """Synchronous implementation of get table info."""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            # Get column information
            column_query = """
                SELECT 
                    COLUMN_NAME,
                    DATA_TYPE,
                    CHARACTER_MAXIMUM_LENGTH,
                    NUMERIC_PRECISION,
                    NUMERIC_SCALE,
                    IS_NULLABLE,
                    COLUMN_DEFAULT,
                    ORDINAL_POSITION
                FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_SCHEMA = ? AND TABLE_NAME = ?
                ORDER BY ORDINAL_POSITION
            """
            cursor.execute(column_query, [schema_name, table_name])
            column_rows = cursor.fetchall()
            
            if not column_rows:
                return {
                    "error": f"Table {schema_name}.{table_name} not found"
                }
            
            columns = []
            for row in column_rows:
                col_info = {
                    "name": row.COLUMN_NAME,
                    "data_type": row.DATA_TYPE,
                    "max_length": row.CHARACTER_MAXIMUM_LENGTH,
                    "numeric_precision": row.NUMERIC_PRECISION,
                    "numeric_scale": row.NUMERIC_SCALE,
                    "nullable": row.IS_NULLABLE == "YES",
                    "default": row.COLUMN_DEFAULT,
                    "position": row.ORDINAL_POSITION
                }
                columns.append(col_info)
            
            # Get primary key information
            pk_query = """
                SELECT c.COLUMN_NAME
                FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS tc
                JOIN INFORMATION_SCHEMA.CONSTRAINT_COLUMN_USAGE c 
                    ON tc.CONSTRAINT_NAME = c.CONSTRAINT_NAME 
                    AND tc.TABLE_SCHEMA = c.TABLE_SCHEMA
                WHERE tc.TABLE_SCHEMA = ? 
                    AND tc.TABLE_NAME = ? 
                    AND tc.CONSTRAINT_TYPE = 'PRIMARY KEY'
            """
            cursor.execute(pk_query, [schema_name, table_name])
            pk_rows = cursor.fetchall()
            primary_keys = [row.COLUMN_NAME for row in pk_rows]
            
            # Get foreign key information
            fk_query = """
                SELECT 
                    fk.name AS FK_NAME,
                    c.name AS COLUMN_NAME,
                    ref_schema.name AS REFERENCED_SCHEMA,
                    ref_table.name AS REFERENCED_TABLE,
                    ref_col.name AS REFERENCED_COLUMN
                FROM sys.foreign_keys fk
                INNER JOIN sys.foreign_key_columns fkc ON fk.object_id = fkc.constraint_object_id
                INNER JOIN sys.tables t ON fk.parent_object_id = t.object_id
                INNER JOIN sys.schemas s ON t.schema_id = s.schema_id
                INNER JOIN sys.columns c ON fkc.parent_object_id = c.object_id AND fkc.parent_column_id = c.column_id
                INNER JOIN sys.tables ref_table ON fkc.referenced_object_id = ref_table.object_id
                INNER JOIN sys.schemas ref_schema ON ref_table.schema_id = ref_schema.schema_id
                INNER JOIN sys.columns ref_col ON fkc.referenced_object_id = ref_col.object_id AND fkc.referenced_column_id = ref_col.column_id
                WHERE s.name = ? AND t.name = ?
            """
            cursor.execute(fk_query, [schema_name, table_name])
            fk_rows = cursor.fetchall()
            
            foreign_keys = []
            for row in fk_rows:
                fk_info = {
                    "constraint_name": row.FK_NAME,
                    "column": row.COLUMN_NAME,
                    "referenced_schema": row.REFERENCED_SCHEMA,
                    "referenced_table": row.REFERENCED_TABLE,
                    "referenced_column": row.REFERENCED_COLUMN
                }
                foreign_keys.append(fk_info)
            
            return {
                "schema": schema_name,
                "table": table_name,
                "columns": columns,
                "primary_keys": primary_keys,
                "foreign_keys": foreign_keys,
                "column_count": len(columns)
            }
        
        finally:
            cursor.close()
            conn.close()
    
    async def _fetch_table_info_from_api(self, schema_name: str, table_name: str) -> Optional[dict]:
        """Fetch enhanced table information from dbDocs API."""
        url = f"{self.dbdocs_api_url}/v1/dbDocs/{self.database_name}/tables/{table_name}"
        
        # Request JSON response from API
        headers = {"Accept": "application/json"}
        
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, headers=headers)
            response.raise_for_status()
            
            # Get the response text first for debugging
            content = response.text
            
            # Try to parse as JSON
            try:
                return response.json()
            except Exception as e:
                # Log the first 200 chars of response for debugging
                logger.warning(f"API returned non-JSON response: {content[:200]}")
                raise ValueError(f"Invalid JSON response from API: {str(e)}")
    
    def _merge_table_info(self, sql_data: dict, api_data: dict) -> dict:
        """Merge SQL Server metadata with API-provided enhanced information."""
        if "error" in sql_data:
            return sql_data
        
        # Create a map of API columns by name for quick lookup
        api_columns_map = {}
        if "Columns" in api_data:
            for col in api_data["Columns"]:
                api_columns_map[col["Name"]] = col
        
        # Enhance SQL columns with API data (descriptions, references)
        enhanced_columns = []
        for sql_col in sql_data.get("columns", []):
            col_name = sql_col["name"]
            api_col = api_columns_map.get(col_name, {})
            
            enhanced_col = sql_col.copy()
            
            # Add description if available
            if api_col.get("Description"):
                enhanced_col["description"] = api_col["Description"]
            
            # Add reference information
            if api_col.get("RefersTo"):
                enhanced_col["refers_to"] = api_col["RefersTo"]
            
            # Add if it's a primary key (from API)
            if api_col.get("Primary") == "YES":
                enhanced_col["is_primary_key"] = True
            
            enhanced_columns.append(enhanced_col)
        
        # Build the result with enhanced information
        result = {
            "schema": sql_data["schema"],
            "table": sql_data["table"],
            "columns": enhanced_columns,
            "primary_keys": sql_data["primary_keys"],
            "foreign_keys": sql_data["foreign_keys"],
            "column_count": len(enhanced_columns)
        }
        
        # Add SQL usage examples if available
        if "SQLs" in api_data and api_data["SQLs"]:
            result["usage_examples"] = []
            for sql_example in api_data["SQLs"][:5]:  # Limit to 5 examples
                example = {
                    "file": sql_example.get("FilePath", ""),
                    "line": sql_example.get("LineNumber", 0),
                    "type": sql_example.get("SQLType", ""),
                    "fields_used": sql_example.get("Fields", ""),
                    "sql": sql_example.get("FormattedSQLCode", sql_example.get("SQLCode", ""))
                }
                # Clean up the SQL a bit
                if len(example["sql"]) > 500:
                    example["sql"] = example["sql"][:500] + "..."
                result["usage_examples"].append(example)
        
        # Add child tables (tables that reference this table)
        if "Children" in api_data and api_data["Children"]:
            result["referenced_by"] = [
                {
                    "table": child["TableName"],
                    "column": child["FieldName"]
                }
                for child in api_data["Children"]
            ]
        
        return result
    
    async def run(self):
        """Run the MCP server."""
        from mcp.server.stdio import stdio_server
        
        async with stdio_server() as (read_stream, write_stream):
            logger.info("SQL Server MCP Server started")
            await self.server.run(
                read_stream,
                write_stream,
                self.server.create_initialization_options()
            )


def load_config(config_path: str = "config.json") -> dict:
    """Load configuration from JSON file."""
    # If relative path, look in the script's directory
    if not os.path.isabs(config_path):
        script_dir = os.path.dirname(os.path.abspath(__file__))
        config_path = os.path.join(script_dir, config_path)
    
    if not os.path.exists(config_path):
        logger.error(f"Configuration file not found: {config_path}")
        logger.info("Please create a config.json file. See config.json.example for reference.")
        sys.exit(1)
    
    with open(config_path, 'r') as f:
        return json.load(f)


async def main():
    """Main entry point."""
    # Load configuration
    config = load_config()
    
    # Create and run server
    server = SQLServerMCPServer(
        connection_string=config["connection_string"],
        connection_timeout=config.get("connection_timeout", 30),
        query_timeout=config.get("query_timeout", 60),
        dbdocs_api_url=config.get("dbdocs_api_url"),
        database_name=config.get("database_name")
    )
    
    await server.run()


if __name__ == "__main__":
    asyncio.run(main())
