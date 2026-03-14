"""
Tool Demo - Demonstrates individual tool usage
"""

import asyncio
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.tools import StockTool, FileTool, CalculatorTool, WebSearchTool


async def demo_stock_tool():
    print("\n" + "="*50)
    print("Stock Tool Demo")
    print("="*50)
    tool = StockTool()
    result = await tool.execute(symbols=["RELIANCE", "TCS", "INFY"], period="1mo")
    print(f"Success: {result.success}")
    if result.success and result.data:
        for stock in result.data[:3]:
            print(f"  {stock.get('symbol')}: {stock.get('current_price')}")


async def demo_calculator():
    print("\n" + "="*50)
    print("Calculator Tool Demo")
    print("="*50)
    tool = CalculatorTool()
    expressions = ["2 + 2", "sqrt(144)", "10 ^ 2", "log(100)"]
    for expr in expressions:
        result = await tool.execute(expression=expr)
        if result.success:
            print(f"  {expr} = {result.data.get('result')}")


async def demo_file_tool():
    print("\n" + "="*50)
    print("File Tool Demo")
    print("="*50)
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    tool = FileTool(base_path=f"{base_dir}\\data")
    result = await tool.execute(operation="write", filename="test.txt", content="Hello from MCP-Ollama!")
    print(f"Write: {result.success}")
    result = await tool.execute(operation="read", filename="test.txt")
    print(f"Read: {result.data}")


async def demo_web_search():
    print("\n" + "="*50)
    print("Web Search Tool Demo")
    print("="*50)
    tool = WebSearchTool()
    result = await tool.execute(query="NSE India stock market")
    print(f"Success: {result.success}")
    if result.success:
        for r in result.data.get("results", [])[:3]:
            print(f"  - {r.get('title')}")


async def main():
    await demo_stock_tool()
    await demo_calculator()
    await demo_file_tool()
    await demo_web_search()
    print("\n" + "="*50)
    print("All demos completed!")
    print("="*50)


if __name__ == "__main__":
    asyncio.run(main())
