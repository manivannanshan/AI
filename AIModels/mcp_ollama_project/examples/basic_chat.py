"""
Basic Chat Example - Simple interactive chat with MCP
"""

import asyncio
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.mcp_server import MCPServer


async def main():
    server = MCPServer(model="llama3")
    print("=" * 50)
    print("Basic Chat with MCP-Ollama")
    print("=" * 50)
    if not server.ollama.check_health():
        print("ERROR: Ollama not running!")
        return
    messages = ["Hello! What can you do?", "Calculate 25 * 4 + 10", "What is the square root of 144?"]
    for msg in messages:
        print(f"\nYou: {msg}")
        response = await server.handle_message(msg)
        print(f"Assistant: {response}")
        server.reset_conversation()


if __name__ == "__main__":
    asyncio.run(main())
