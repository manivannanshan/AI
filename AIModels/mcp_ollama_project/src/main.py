"""
Main application - Entry point for the MCP-Ollama system
"""

import asyncio
import sys
import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp_server import MCPServer


class MCPOllamaApp:
    def __init__(self, model: str = "llama3"):
        self.server = MCPServer(model=model)
        self.running = False

    async def start(self):
        print("=" * 50)
        print("MCP-Ollama Server")
        print("=" * 50)
        print("\nChecking Ollama connection...")
        if not self.server.ollama.check_health():
            print("ERROR: Ollama is not running!")
            print("Please start Ollama with: ollama serve")
            return False
        print("✓ Connected to Ollama")
        print("\nAvailable models:")
        for model in self.server.ollama.list_models():
            print(f"  - {model['name']}")
        print("\nRegistered tools:")
        for tool_name in self.server.get_available_tools():
            print(f"  - {tool_name}")
        print("\n" + "=" * 50)
        print("Server ready! Type 'quit' to exit.")
        print("=" * 50)
        self.running = True
        return True

    async def chat(self):
        if not await self.start():
            return
        print("\nYou: ", end="")
        for line in sys.stdin:
            user_input = line.strip()
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("Goodbye!")
                break
            if not user_input:
                print("You: ", end="")
                continue
            if user_input.startswith('/'):
                await self._handle_command(user_input)
            else:
                response = await self.server.handle_message(user_input)
                print(f"\nAssistant: {response}\n")
            print("You: ", end="")

    async def _handle_command(self, command: str):
        cmd = command.split()[0].lower()
        if cmd == '/help':
            print("\nCommands: /help, /reset, /tools, /model, /quit")
        elif cmd == '/reset':
            self.server.reset_conversation()
            print("Conversation reset.")
        elif cmd == '/tools':
            print("Available tools:")
            for tool in self.server.get_available_tools():
                print(f"  - {tool}")
        elif cmd == '/model':
            print(f"Current model: {self.server.ollama.model}")

    async def process_single(self, message: str) -> str:
        if not self.running:
            await self.start()
        return await self.server.handle_message(message)


async def main():
    import argparse
    parser = argparse.ArgumentParser(description="MCP-Ollama Server")
    parser.add_argument('--model', default='llama3', help='Ollama model to use')
    parser.add_argument('--interactive', '-i', action='store_true', help='Interactive chat mode')
    parser.add_argument('--message', '-m', help='Single message to process')
    args = parser.parse_args()
    app = MCPOllamaApp(model=args.model)
    if args.interactive:
        await app.chat()
    elif args.message:
        result = await app.process_single(args.message)
        print(result)
    else:
        await app.chat()


if __name__ == "__main__":
    asyncio.run(main())
