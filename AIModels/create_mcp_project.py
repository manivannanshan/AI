
import os

# ===== SET YOUR PROJECT PATH HERE =====
PROJECT_PATH = r"C:\Users\maniv\workspace\AI\AIModels\mcp_ollama_project"
# =======================================

def write_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Created: {path}")

def create_project():
    print(f"Creating project at: {PROJECT_PATH}\n")
    print("=" * 50)

    # Create all directories
    for folder in ["config", "src", "src\\tools", "examples", "tests", "data"]:
        os.makedirs(f"{PROJECT_PATH}\\{folder}", exist_ok=True)

    # ============= requirements.txt =============
    write_file(f"{PROJECT_PATH}\\requirements.txt", """# Core
requests>=2.31.0
pyyaml>=6.0
python-dotenv>=1.0.0

# For stock data
yfinance>=0.2.36

# For web scraping
beautifulsoup4>=4.12.0
lxml>=4.9.0

# For better JSON handling
jsonpath-ng>=1.6.0

# For async operations
aiohttp>=3.9.0

# Testing
pytest>=7.4.0
pytest-asyncio>=0.21.0
""")

    # ============= config/config.yaml =============
    write_file(f"{PROJECT_PATH}\\config\\config.yaml", """ollama:
  base_url: "http://localhost:11434"
  default_model: "qwen2:7b"
  temperature: 0.7
  max_tokens: 2048

mcp:
  server_name: "Ollama MCP Server"
  version: "1.0.0"
  tools_enabled:
    - stock_data
    - file_operations
    - web_search
    - calculator

tools:
  stock:
    default_symbols:
      - "RELIANCE.NS"
      - "TCS.NS"
      - "INFY.NS"
      - "HDFCBANK.NS"
      - "ADANIENT.NS"

  file:
    allowed_extensions:
      - ".txt"
      - ".json"
      - ".csv"
      - ".py"
      - ".md"
    max_size_mb: 10
    base_path: "./data"

  web:
    timeout: 30
    user_agent: "Mozilla/5.0 (compatible; MCP-Ollama/1.0)"
""")

    # ============= src/__init__.py =============
    write_file(f"{PROJECT_PATH}\\src\\__init__.py", '''"""
MCP-Ollama Project
A comprehensive implementation of Model Context Protocol with Ollama
"""

__version__ = "1.0.0"
__author__ = "Your Name"
''')

    # ============= src/ollama_client.py =============
    write_file(f"{PROJECT_PATH}\\src\\ollama_client.py", '''"""
Ollama Client - Handles communication with Ollama local models
"""

import requests
from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class ChatResponse:
    """Represents a response from the model"""
    content: str
    model: str
    done: bool
    tool_calls: Optional[List[Dict]] = None


class OllamaClient:
    """Client for interacting with Ollama API"""

    def __init__(self, base_url: str = "http://localhost:11434", model: str = "qwen2:7b"):
        self.base_url = base_url
        self.model = model
        self.session = requests.Session()

    def chat(self, messages: List[Dict], temperature: float = 0.7, stream: bool = False, tools: Optional[List[Dict]] = None) -> ChatResponse:
        url = f"{self.base_url}/api/chat"
        payload = {"model": self.model, "messages": messages, "stream": stream, "temperature": temperature}
        if tools:
            payload["tools"] = tools
        response = self.session.post(url, json=payload)
        response.raise_for_status()
        data = response.json()
        return ChatResponse(content=data.get("message", {}).get("content", ""), model=data.get("model", self.model), done=data.get("done", True), tool_calls=data.get("message", {}).get("tool_calls",
None))

    def generate(self, prompt: str, temperature: float = 0.7, stream: bool = False) -> str:
        url = f"{self.base_url}/api/generate"
        payload = {"model": self.model, "prompt": prompt, "stream": stream, "temperature": temperature}
        response = self.session.post(url, json=payload)
        response.raise_for_status()
        return response.json().get("response", "")

    def list_models(self) -> List[Dict]:
        response = self.session.get(f"{self.base_url}/api/tags")
        response.raise_for_status()
        return response.json().get("models", [])

    def check_health(self) -> bool:
        try:
            response = self.session.get(self.base_url, timeout=5)
            return response.status_code == 200
        except:
            return False
''')

    # ============= src/tools/__init__.py =============
    write_file(f"{PROJECT_PATH}\\src\\tools\\__init__.py", '''"""Tools package"""
from .base_tool import BaseTool, ToolResult
from .stock_tool import StockTool, StockMoverTool
from .file_tool import FileTool
from .web_tool import WebSearchTool
from .calculator_tool import CalculatorTool

__all__ = ['BaseTool', 'ToolResult', 'StockTool', 'StockMoverTool', 'FileTool', 'WebSearchTool', 'CalculatorTool']
''')

    # ============= src/tools/base_tool.py =============
    write_file(f"{PROJECT_PATH}\\src\\tools\\base_tool.py", '''"""
Base Tool - Abstract base class for all MCP tools
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, Optional
import json


@dataclass
class ToolResult:
    """Result from tool execution"""
    success: bool
    data: Any
    error: Optional[str] = None

    def to_dict(self) -> Dict:
        return {"success": self.success, "data": self.data, "error": self.error}

    def __str__(self) -> str:
        if self.success:
            return json.dumps(self.data, indent=2, default=str)
        return f"Error: {self.error}"


class BaseTool(ABC):
    """Abstract base class for all tools"""

    def __init__(self):
        self.name = self.get_name()
        self.description = self.get_description()
        self.parameters = self.get_parameters()

    @abstractmethod
    def get_name(self) -> str:
        pass

    @abstractmethod
    def get_description(self) -> str:
        pass

    @abstractmethod
    def get_parameters(self) -> Dict:
        pass

    @abstractmethod
    async def execute(self, **kwargs) -> ToolResult:
        pass

    def get_definition(self) -> Dict:
        return {"type": "function", "function": {"name": self.name, "description": self.description, "parameters": self.parameters}}
''')

    # ============= src/tools/stock_tool.py =============
    write_file(f"{PROJECT_PATH}\\src\\tools\\stock_tool.py", '''"""
Stock Tool - Get real-time stock data from NSE India
"""

import yfinance as yf
from datetime import datetime
from .base_tool import BaseTool, ToolResult


class StockTool(BaseTool):
    """Tool for fetching NSE India stock data"""

    DEFAULT_SYMBOLS = ["RELIANCE.NS", "TCS.NS", "INFY.NS", "HDFCBANK.NS", "ADANIENT.NS", "ICICIBANK.NS", "SBIN.NS", "BAJFINANCE.NS", "WIPRO.NS", "LT.NS"]

    def get_name(self) -> str:
        return "get_stock_data"

    def get_description(self) -> str:
        return "Get real-time or historical stock data for NSE India stocks."

    def get_parameters(self) -> Dict:
        return {"type": "object", "properties": {"symbols": {"type": "array", "items": {"type": "string"}, "description": "List of NSE stock symbols"}, "period": {"type": "string", "enum": ["1d", "5d",
"1wk", "1mo", "3mo", "1y"], "description": "Time period", "default": "1mo"}}, "required": []}

    async def execute(self, **kwargs) -> ToolResult:
        try:
            symbols = kwargs.get("symbols", self.DEFAULT_SYMBOLS)
            period = kwargs.get("period", "1mo")
            nse_symbols = [s if ".NS" in s else f"{s}.NS" for s in symbols]
            results = []
            for symbol in nse_symbols:
                try:
                    ticker = yf.Ticker(symbol)
                    info = ticker.info
                    stock_data = {"symbol": symbol.replace(".NS", ""), "current_price": info.get("currentPrice") or info.get("regularMarketPreviousClose"), "previous_close":
info.get("regularMarketPreviousClose"), "day_high": info.get("dayHigh"), "day_low": info.get("dayLow"), "volume": info.get("volume"), "name": info.get("longName") or info.get("shortName"), "updated":
datetime.now().isoformat()}
                    if stock_data["current_price"] and stock_data["previous_close"]:
                        change = stock_data["current_price"] - stock_data["previous_close"]
                        pct_change = (change / stock_data["previous_close"]) * 100
                        stock_data["change"] = round(change, 2)
                        stock_data["pct_change"] = round(pct_change, 2)
                    results.append(stock_data)
                except Exception as e:
                    results.append({"symbol": symbol.replace(".NS", ""), "error": str(e)})
            return ToolResult(success=True, data=results)
        except Exception as e:
            return ToolResult(success=False, data=None, error=str(e))


class StockMoverTool(BaseTool):
    """Tool to find stocks that moved significantly"""

    def get_name(self) -> str:
        return "find_stock_movers"

    def get_description(self) -> str:
        return "Find NSE stocks that have moved significantly from their previous close price."

    def get_parameters(self) -> Dict:
        return {"type": "object", "properties": {"threshold": {"type": "number", "description": "Minimum percentage change", "default": 5.0}, "direction": {"type": "string", "enum": ["up", "down",
"both"], "description": "Filter by direction", "default": "both"}, "limit": {"type": "integer", "description": "Maximum stocks to return", "default": 10}}, "required": []}

    async def execute(self, **kwargs) -> ToolResult:
        try:
            threshold = kwargs.get("threshold", 5.0)
            direction = kwargs.get("direction", "both")
            limit = kwargs.get("limit", 10)
            stock_tool = StockTool()
            result = await stock_tool.execute(symbols=StockTool.DEFAULT_SYMBOLS, period="2d")
            if not result.success:
                return result
            movers = []
            for stock in result.data:
                if "error" in stock:
                    continue
                pct_change = stock.get("pct_change", 0)
                if abs(pct_change) < threshold:
                    continue
                if direction == "up" and pct_change < 0:
                    continue
                if direction == "down" and pct_change > 0:
                    continue
                movers.append(stock)
            movers.sort(key=lambda x: abs(x.get("pct_change", 0)), reverse=True)
            movers = movers[:limit]
            return ToolResult(success=True, data={"threshold": threshold, "direction": direction, "count": len(movers), "movers": movers})
        except Exception as e:
            return ToolResult(success=False, data=None, error=str(e))
''')

    # ============= src/tools/file_tool.py =============
    write_file(f"{PROJECT_PATH}\\src\\tools\\file_tool.py", '''"""
File Operations Tool - Read, write, and manage files
"""

from pathlib import Path
from .base_tool import BaseTool, ToolResult


class FileTool(BaseTool):
    """Tool for file operations"""

    def __init__(self, base_path: str = "./data"):
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        super().__init__()

    def get_name(self) -> str:
        return "file_operations"

    def get_description(self) -> str:
        return "Perform file operations like reading, writing, and listing files."

    def get_parameters(self) -> Dict:
        return {"type": "object", "properties": {"operation": {"type": "string", "enum": ["read", "write", "list", "delete"], "description": "The file operation to perform"}, "filename": {"type":
"string", "description": "Name of the file"}, "content": {"type": "string", "description": "Content to write"}}, "required": ["operation", "filename"]}

    async def execute(self, **kwargs) -> ToolResult:
        try:
            operation = kwargs.get("operation", "read")
            filename = kwargs.get("filename", "")
            safe_path = (self.base_path / filename).resolve()
            if not str(safe_path).startswith(str(self.base_path.resolve())):
                return ToolResult(success=False, data=None, error="Access denied: Invalid file path")
            if operation == "read":
                if not safe_path.exists():
                    return ToolResult(success=False, data=None, error="File not found")
                content = safe_path.read_text(encoding="utf-8")
                return ToolResult(success=True, data={"content": content, "size": safe_path.stat().st_size})
            elif operation == "write":
                content = kwargs.get("content", "")
                safe_path.parent.mkdir(parents=True, exist_ok=True)
                safe_path.write_text(content, encoding="utf-8")
                return ToolResult(success=True, data={"written": True, "path": str(safe_path)})
            elif operation == "list":
                if not safe_path.exists():
                    safe_path.mkdir(parents=True, exist_ok=True)
                files = [{"name": item.name, "type": "dir" if item.is_dir() else "file", "size": item.stat().st_size if item.is_file() else 0} for item in safe_path.iterdir()]
                return ToolResult(success=True, data={"files": files})
            elif operation == "delete":
                if safe_path.is_file():
                    safe_path.unlink()
                elif safe_path.is_dir():
                    import shutil
                    shutil.rmtree(safe_path)
                return ToolResult(success=True, data={"deleted": True})
            else:
                return ToolResult(success=False, data=None, error=f"Unknown operation: {operation}")
        except Exception as e:
            return ToolResult(success=False, data=None, error=str(e))
''')

    # ============= src/tools/web_tool.py =============
    write_file(f"{PROJECT_PATH}\\src\\tools\\web_tool.py", '''"""
Web Search Tool - Search the web for information
"""

import requests
from bs4 import BeautifulSoup
from .base_tool import BaseTool, ToolResult


class WebSearchTool(BaseTool):
    """Tool for web searching and scraping"""

    def get_name(self) -> str:
        return "web_search"

    def get_description(self) -> str:
        return "Search the web for information and retrieve web page content."

    def get_parameters(self) -> Dict:
        return {"type": "object", "properties": {"query": {"type": "string", "description": "Search query"}, "url": {"type": "string", "description": "Specific URL to fetch"}, "max_results": {"type":
"integer", "description": "Maximum results", "default": 5}}, "required": []}

    async def execute(self, **kwargs) -> ToolResult:
        try:
            query = kwargs.get("query")
            url = kwargs.get("url")
            max_results = kwargs.get("max_results", 5)
            if url:
                return await self._fetch_url(url)
            elif query:
                return await self._search(query, max_results)
            else:
                return ToolResult(success=False, data=None, error="Either query or url must be provided")
        except Exception as e:
            return ToolResult(success=False, data=None, error=str(e))

    async def _search(self, query: str, max_results: int) -> ToolResult:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        search_url = f"https://html.duckduckgo.com/html/?q={requests.utils.quote(query)}"
        response = requests.get(search_url, headers=headers, timeout=10)
        if response.status_code != 200:
            return ToolResult(success=False, data=None, error="Search failed")
        soup = BeautifulSoup(response.text, "html.parser")
        results = []
        for result in soup.select(".result")[:max_results]:
            title = result.select_one(".result__title")
            link = result.select_one(".result__url")
            snippet = result.select_one(".result__snippet")
            if title and link:
                results.append({"title": title.get_text(strip=True), "url": link.get_text(strip=True), "snippet": snippet.get_text(strip=True) if snippet else ""})
        return ToolResult(success=True, data={"results": results, "query": query})

    async def _fetch_url(self, url: str) -> ToolResult:
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(url, headers=headers, timeout=15)
        if response.status_code != 200:
            return ToolResult(success=False, data=None, error="Failed to fetch URL")
        soup = BeautifulSoup(response.text, "html.parser")
        for script in soup(["script", "style"]):
            script.decompose()
        title = soup.title.string if soup.title else "No title"
        text = soup.get_text(separator="\\n", strip=True)
        if len(text) > 5000:
            text = text[:5000] + "..."
        return ToolResult(success=True, data={"url": url, "title": title, "content": text})
''')

    # ============= src/tools/calculator_tool.py =============
    write_file(f"{PROJECT_PATH}\\src\\tools\\calculator_tool.py", '''"""
Calculator Tool - Perform mathematical calculations
"""

import math
from .base_tool import BaseTool, ToolResult


class CalculatorTool(BaseTool):
    """Tool for mathematical calculations"""

    def get_name(self) -> str:
        return "calculator"

    def get_description(self) -> str:
        return "Perform mathematical calculations. Supports arithmetic, trigonometry, logarithms."

    def get_parameters(self) -> Dict:
        return {"type": "object", "properties": {"expression": {"type": "string", "description": "Mathematical expression (e.g., '2+2', 'sqrt(16)', 'sin(90)')"}}, "required": ["expression"]}

    async def execute(self, **kwargs) -> ToolResult:
        try:
            expression = kwargs.get("expression", "")
            if not expression:
                return ToolResult(success=False, data=None, error="No expression provided")
            result = self._safe_eval(expression)
            return ToolResult(success=True, data={"expression": expression, "result": result, "type": type(result).__name__})
        except Exception as e:
            return ToolResult(success=False, data=None, error=str(e))

    def _safe_eval(self, expr: str) -> float:
        expr = expr.lower().strip()
        replacements = {"sqrt": "math.sqrt", "sin": "math.sin", "cos": "math.cos", "tan": "math.tan", "log": "math.log10", "ln": "math.log", "abs": "abs", "pi": str(math.pi), "e": str(math.e), "^": "**"}
        for old, new in replacements.items():
            expr = expr.replace(old, new)
        allowed_names = {k: v for k, v in math.__dict__.items() if not k.startswith("_")}
        allowed_names["abs"] = abs
        result = eval(expr, {"__builtins__": {}}, allowed_names)
        if isinstance(result, float):
            result = round(result, 10)
            if result == int(result):
                result = int(result)
        return result
''')

    # ============= src/mcp_server.py =============
    write_file(f"{PROJECT_PATH}\\src\\mcp_server.py", '''"""
MCP Server - Server implementation that manages tools and handles requests
"""

import json
from dataclasses import dataclass
from typing import List, Dict, Any
from .ollama_client import OllamaClient
from .tools.base_tool import BaseTool, ToolResult
from .tools.stock_tool import StockTool, StockMoverTool
from .tools.file_tool import FileTool
from .tools.web_tool import WebSearchTool
from .tools.calculator_tool import CalculatorTool


@dataclass
class ToolCallResult:
    call: Dict
    result: ToolResult


class MCPServer:
    """MCP Server that coordinates between LLM and tools"""

    def __init__(self, ollama_url: str = "http://localhost:11434", model: str = "qwen2:7b"):
        self.ollama = OllamaClient(base_url=ollama_url, model=model)
        self.tools: Dict[str, BaseTool] = {}
        self.conversation_history: List[Dict] = []
        self._register_default_tools()
        self.system_prompt = self._build_system_prompt()

    def _register_default_tools(self):
        self.register_tool(StockTool())
        self.register_tool(StockMoverTool())
        self.register_tool(FileTool())
        self.register_tool(WebSearchTool())
        self.register_tool(CalculatorTool())

    def register_tool(self, tool: BaseTool):
        self.tools[tool.name] = tool

    def _build_system_prompt(self) -> str:
        tool_schemas = [tool.get_definition() for tool in self.tools.values()]
        prompt = """You are an AI assistant with access to various tools.

## Available Tools

""" + json.dumps(tool_schemas, indent=2) + """

## Instructions

1. When you need to use a tool, respond with a JSON object in this format:
   {"name": "tool_name", "arguments": {"param1": "value1"}}

2. The tools will return results that you should use to answer the user's question.

3. After getting tool results, provide a helpful response.

4. Use tools appropriately:
   - get_stock_data for stock prices
   - find_stock_movers for stocks that moved significantly
   - file_operations for reading/writing files
   - web_search for searching the web
   - calculator for mathematical calculations

Now respond to the user's queries."""
        return prompt

    async def handle_message(self, message: str) -> str:
        self.conversation_history.append({"role": "user", "content": message})
        messages = [{"role": "system", "content": self.system_prompt}] + self.conversation_history
        tools = [tool.get_definition() for tool in self.tools.values()]
        response = self.ollama.chat(messages=messages, tools=tools)
        if response.tool_calls:
            tool_results = await self._handle_tool_calls(response.tool_calls)
            for tr in tool_results:
                self.conversation_history.append({"role": "assistant", "content": None, "tool_calls": [tr.call]})
                self.conversation_history.append({"role": "tool", "content": str(tr.result), "tool_call_id": tr.call.get("id", "call_1")})
            messages = [{"role": "system", "content": self.system_prompt}] + self.conversation_history
            final_response = self.ollama.chat(messages=messages, tools=tools)
            self.conversation_history.append({"role": "assistant", "content": final_response.content})
            return final_response.content
        else:
            self.conversation_history.append({"role": "assistant", "content": response.content})
            return response.content

    async def _handle_tool_calls(self, tool_calls: List[Dict]) -> List[ToolCallResult]:
        results = []
        for call in tool_calls:
            tool_name = call.get("function", {}).get("name")
            arguments = call.get("function", {}).get("arguments", {})
            if isinstance(arguments, str):
                arguments = json.loads(arguments)
            tool = self.tools.get(tool_name)
            if tool:
                print(f"Executing tool: {tool_name}")
                result = await tool.execute(**arguments)
                results.append(ToolCallResult(call=call, result=result))
            else:
                results.append(ToolCallResult(call=call, result=ToolResult(success=False, data=None, error=f"Tool not found: {tool_name}")))
        return results

    def reset_conversation(self):
        self.conversation_history = []

    def get_available_tools(self) -> List[str]:
        return list(self.tools.keys())
''')

    # ============= src/main.py =============
    write_file(f"{PROJECT_PATH}\\src\\main.py", '''"""
Main application - Entry point for the MCP-Ollama system
"""

import asyncio
import sys
from .mcp_server import MCPServer


class MCPOllamaApp:
    def __init__(self, model: str = "qwen2:7b"):
        self.server = MCPServer(model=model)
        self.running = False

    async def start(self):
        print("=" * 50)
        print("MCP-Ollama Server")
        print("=" * 50)
        print("\\nChecking Ollama connection...")
        if not self.server.ollama.check_health():
            print("ERROR: Ollama is not running!")
            print("Please start Ollama with: ollama serve")
            return False
        print("✓ Connected to Ollama")
        print("\\nAvailable models:")
        for model in self.server.ollama.list_models():
            print(f"  - {model['name']}")
        print("\\nRegistered tools:")
        for tool_name in self.server.get_available_tools():
            print(f"  - {tool_name}")
        print("\\n" + "=" * 50)
        print("Server ready! Type 'quit' to exit.")
        print("=" * 50)
        self.running = True
        return True

    async def chat(self):
        if not await self.start():
            return
        print("\\nYou: ", end="")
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
                print(f"\\nAssistant: {response}\\n")
            print("You: ", end="")

    async def _handle_command(self, command: str):
        cmd = command.split()[0].lower()
        if cmd == '/help':
            print("\\nCommands: /help, /reset, /tools, /model, /quit")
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
    parser.add_argument('--model', default='qwen2:7b', help='Ollama model to use')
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
''')

    # ============= examples/basic_chat.py =============
    write_file(f"{PROJECT_PATH}\\examples\\basic_chat.py", '''"""
Basic Chat Example - Simple interactive chat with MCP
"""

import asyncio
from src.mcp_server import MCPServer


async def main():
    server = MCPServer(model="qwen2:7b")
    print("=" * 50)
    print("Basic Chat with MCP-Ollama")
    print("=" * 50)
    if not server.ollama.check_health():
        print("ERROR: Ollama not running!")
        return
    messages = ["Hello! What can you do?", "Calculate 25 * 4 + 10", "What is the square root of 144?"]
    for msg in messages:
        print(f"\\nYou: {msg}")
        response = await server.handle_message(msg)
        print(f"Assistant: {response}")
        server.reset_conversation()


if __name__ == "__main__":
    asyncio.run(main())
''')

    # ============= examples/stock_analysis.py =============
    write_file(f"{PROJECT_PATH}\\examples\\stock_analysis.py", '''"""
Stock Analysis Example - Analyze NSE stocks using MCP with Ollama
"""

import asyncio
from src.mcp_server import MCPServer


async def main():
    server = MCPServer(model="qwen2:7b")
    print("=" * 60)
    print("NSE Stock Analysis with MCP-Ollama")
    print("=" * 60)
    if not server.ollama.check_health():
        print("ERROR: Ollama not running!")
        print("Start with: ollama serve")
        return
    queries = ["What are the top 5 NSE stocks that moved more than 3% today?", "Tell me about RELIANCE stock"]
    for query in queries:
        print(f"\\n{'='*60}")
        print(f"Query: {query}")
        print(f"{'='*60}")
        response = await server.handle_message(query)
        print(f"\\nResponse:\\n{response}\\n")
        server.reset_conversation()


if __name__ == "__main__":
    asyncio.run(main())
''')

    # ============= examples/tool_demo.py =============
    write_file(f"{PROJECT_PATH}\\examples\\tool_demo.py", '''"""
Tool Demo - Demonstrates individual tool usage
"""

import asyncio
from src.tools import StockTool, FileTool, CalculatorTool, WebSearchTool


async def demo_stock_tool():
    print("\\n" + "="*50)
    print("Stock Tool Demo")
    print("="*50)
    tool = StockTool()
    result = await tool.execute(symbols=["RELIANCE", "TCS", "INFY"], period="1mo")
    print(f"Success: {result.success}")
    if result.success and result.data:
        for stock in result.data[:3]:
            print(f"  {stock.get('symbol')}: {stock.get('current_price')}")


async def demo_calculator():
    print("\\n" + "="*50)
    print("Calculator Tool Demo")
    print("="*50)
    tool = CalculatorTool()
    expressions = ["2 + 2", "sqrt(144)", "10 ^ 2", "log(100)"]
    for expr in expressions:
        result = await tool.execute(expression=expr)
        if result.success:
            print(f"  {expr} = {result.data.get('result')}")


async def demo_file_tool():
    print("\\n" + "="*50)
    print("File Tool Demo")
    print("="*50)
    tool = FileTool(base_path=f"{PROJECT_PATH}\\data")
    result = await tool.execute(operation="write", filename="test.txt", content="Hello from MCP-Ollama!")
    print(f"Write: {result.success}")
    result = await tool.execute(operation="read", filename="test.txt")
    print(f"Read: {result.data}")


async def demo_web_search():
    print("\\n" + "="*50)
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
    print("\\n" + "="*50)
    print("All demos completed!")
    print("="*50)


if __name__ == "__main__":
    asyncio.run(main())
''')

    # ============= tests/test_tools.py =============
    write_file(f"{PROJECT_PATH}\\tests\\test_tools.py", '''"""
Unit tests for MCP tools
"""

import pytest
import asyncio
from src.tools import StockTool, FileTool, CalculatorTool


class TestCalculatorTool:
    @pytest.mark.asyncio
    async def test_basic_arithmetic(self):
        tool = CalculatorTool()
        result = await tool.execute(expression="2 + 2")
        assert result.success is True
        assert result.data["result"] == 4

    @pytest.mark.asyncio
    async def test_sqrt(self):
        tool = CalculatorTool()
        result = await tool.execute(expression="sqrt(144)")
        assert result.success is True
        assert result.data["result"] == 12


class TestFileTool:
    @pytest.mark.asyncio
    async def test_write_and_read(self):
        tool = FileTool(base_path=f"{PROJECT_PATH}\\test_data")
        write_result = await tool.execute(operation="write", filename="test.txt", content="Test")
        assert write_result.success is True
        read_result = await tool.execute(operation="read", filename="test.txt")
        assert read_result.success is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
''')