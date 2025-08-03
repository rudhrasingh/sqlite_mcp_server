# server.py
import sqlite3
from fastmcp import FastMCP
from database import init_db
import asyncio

mcp = FastMCP("SQLite MCP Server 🚀")

def get_db():
    return sqlite3.connect("company.db")

async def execute_query(query: str, parameters: tuple = None) -> list:
    """Execute a SQL query and return the results as a list of dictionaries"""
    with get_db() as db:
        db.row_factory = sqlite3.Row
        cursor = db.execute(query, parameters or ())
        return [dict(row) for row in cursor.fetchall()]

# Initialize the database
asyncio.run(init_db())



@mcp.tool
async def execute_sql_query(query: str, parameters: list = None) -> list:
    """Execute a custom SQL query in the database
    
    Args:
        query: The SQL query to execute
        parameters: Optional list of parameters for the query
    
    Returns:
        List of results from the query
    """
    try:
        return await execute_query(query, parameters)
    except Exception as e:
        return [{"error": f"Query execution failed: {str(e)}"}]

async def startup():
    """Initialize the database on startup"""
    await init_db()
    print("Database initialized!")

if __name__ == "__main__":
    # Initialize database before starting the server
    asyncio.run(startup())
    mcp.run()