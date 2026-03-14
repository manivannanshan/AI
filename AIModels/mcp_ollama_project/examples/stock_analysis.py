"""
Stock Analysis Example - Analyze NSE stocks using MCP with Ollama
"""

import asyncio
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.mcp_server import MCPServer


async def main():
    server = MCPServer(model="llama3:latest")
    print("=" * 60)
    print("NSE Stock Analysis with MCP-Ollama")
    print("=" * 60)
    if not server.ollama.check_health():
        print("ERROR: Ollama not running!")
        print("Start with: ollama serve")
        return
    queries = ["What are the top 5 NSE stocks that moved more than 3% today?", "Tell me about RELIANCE stock"]
    for query in queries:
        print(f"\n{'='*60}")
        print(f"Query: {query}")
        print(f"{'='*60}")
        response = await server.handle_message(query)
        print(f"\nResponse:\n{response}\n")
        server.reset_conversation()


if __name__ == "__main__":
    asyncio.run(main())
