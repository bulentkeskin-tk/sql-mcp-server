#!/usr/bin/env python3
"""
Test the enhanced get_table_info with API integration.
"""

import asyncio
import json
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from server import SQLServerMCPServer, load_config


async def test_table_info():
    """Test getting table info with API enhancement."""
    print("="*60)
    print("Testing Enhanced Table Info")
    print("="*60)
    
    config = load_config()
    
    server = SQLServerMCPServer(
        connection_string=config["connection_string"],
        connection_timeout=config.get("connection_timeout", 30),
        query_timeout=config.get("query_timeout", 60),
        dbdocs_api_url=config.get("dbdocs_api_url"),
        database_name=config.get("database_name")
    )
    
    # Test with a known table
    table_name = "Chat_Users"
    schema_name = "dbo"
    
    print(f"\nFetching info for table: {schema_name}.{table_name}")
    print("-"*60)
    
    try:
        result = await server._get_table_info({
            "table_name": table_name,
            "schema_name": schema_name
        })
        
        print(f"\n✓ Successfully retrieved table information")
        print(f"  Columns: {result.get('column_count', 0)}")
        print(f"  Primary Keys: {', '.join(result.get('primary_keys', []))}")
        
        # Check for API enhancements
        columns_with_desc = [c for c in result.get('columns', []) if 'description' in c]
        print(f"  Columns with descriptions: {len(columns_with_desc)}")
        
        if 'usage_examples' in result:
            print(f"  SQL usage examples: {len(result['usage_examples'])}")
            print("\n  Example queries from codebase:")
            for i, example in enumerate(result['usage_examples'][:3], 1):
                print(f"    {i}. {example['file']} (line {example['line']})")
                print(f"       Fields: {example['fields_used']}")
        
        if 'referenced_by' in result:
            print(f"\n  Referenced by {len(result['referenced_by'])} child tables:")
            for ref in result['referenced_by'][:5]:
                print(f"    - {ref['table']}.{ref['column']}")
        
        # Show a sample column with description
        if columns_with_desc:
            print("\n  Sample column with description:")
            col = columns_with_desc[0]
            print(f"    {col['name']} ({col['data_type']})")
            print(f"    Description: {col.get('description')}")
            if 'refers_to' in col:
                print(f"    References: {col['refers_to']}")
        
        print("\n" + "="*60)
        print("✓ Test passed!")
        print("="*60)
        
        return True
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(test_table_info())
    sys.exit(0 if success else 1)
