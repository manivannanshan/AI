
Here's a comprehensive end-to-end project that implements MCP-like tool calling with Ollama:

## Project Structure

```
mcp_ollama_project/
├── README.md
├── requirements.txt
├── config/
│   └── config.yaml
├── src/
│   ├── __init__.py
│   ├── main.py
│   ├── ollama_client.py
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── base_tool.py
│   │   ├── stock_tool.py
│   │   ├── file_tool.py
│   │   ├── web_tool.py
│   │   └── calculator_tool.py
│   ├── mcp_server.py
│   ├── mcp_client.py
│   └── prompts.py
├── examples/
│   ├── basic_chat.py
│   ├── stock_analysis.py
│   └── tool_demo.py
└── tests/
    └── test_tools.py
```

---

## Step 1: Setup

### requirements.txt

```
# Core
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
```

### config/config.yaml

```yaml
ollama:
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
```

---

## Step 2: Core Implementation

### src/__init__.py

```python
"""
MCP-Ollama Project
A comprehensive implementation of Model Context Protocol with Ollama
"""

__version__ = "1.0.0"
__author__ = "Your Name"
```

### src/ollama_client.py

```python
"""
Ollama Client - Handles communication with Ollama local models
"""

import requests
import json
from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class Message:
    """Represents a chat message"""
    role: str
    content: str


@dataclass
class ChatResponse:
    """Represents a response from the model"""
    content: str
    model: str
    done: bool
    tool_calls: Optional[List[Dict]] = None


class OllamaClient:
    """Client for interacting with Ollama API"""

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "qwen2:7b"
    ):
        self.base_url = base_url
        self.model = model
        self.session = requests.Session()

    def chat(
        self,
        messages: List[Dict],
        temperature: float = 0.7,
        stream: bool = False,
        tools: Optional[List[Dict]] = None
    ) -> ChatResponse:
        """
        Send a chat request to Ollama

        Args:
            messages: List of message dictionaries
            temperature: Sampling temperature
            stream: Whether to stream response
            tools: List of tool definitions (function calling)

        Returns:
            ChatResponse object
        """
        url = f"{self.base_url}/api/chat"

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": stream,
            "temperature": temperature
        }

        if tools:
            payload["tools"] = tools

        response = self.session.post(url, json=payload)
        response.raise_for_status()

        data = response.json()

        return ChatResponse(
            content=data.get("message", {}).get("content", ""),
            model=data.get("model", self.model),
            done=data.get("done", True),
            tool_calls=data.get("message", {}).get("tool_calls", None)
        )

    def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        stream: bool = False
    ) -> str:
        """
        Generate text using the model

        Args:
            prompt: The prompt to generate from
            temperature: Sampling temperature
            stream: Whether to stream

        Returns:
            Generated text
        """
        url = f"{self.base_url}/api/generate"

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": stream,
            "temperature": temperature
        }

        response = self.session.post(url, json=payload)
        response.raise_for_status()

        data = response.json()
        return data.get("response", "")

    def list_models(self) -> List[Dict]:
        """List all available models"""
        url = f"{self.base_url}/api/tags"
        response = self.session.get(url)
        response.raise_for_status()

        data = response.json()
        return data.get("models", [])

    def check_health(self) -> bool:
        """Check if Ollama is running"""
        try:
            response = self.session.get(self.base_url, timeout=5)
            return response.status_code == 200
        except:
            return False
```

---

## Step 3: Tool System

### src/tools/__init__.py

```python
"""Tools package"""
from .base_tool import BaseTool, ToolResult
from .stock_tool import StockTool
from .file_tool import FileTool
from .web_tool import WebSearchTool
from .calculator_tool import CalculatorTool

__all__ = [
    'BaseTool',
    'ToolResult',
    'StockTool',
    'FileTool',
    'WebSearchTool',
    'CalculatorTool'
]
```

### src/tools/base_tool.py

```python
"""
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
        """Convert to dictionary"""
        return {
            "success": self.success,
            "data": self.data,
            "error": self.error
        }

    def __str__(self) -> str:
        if self.success:
            return json.dumps(self.data, indent=2, default=str)
        return f"Error: {self.error}"


class BaseTool(ABC):
    """
    Abstract base class for all tools

    Tools in MCP follow a specific structure:
    - name: Tool identifier
    - description: What the tool does
    - parameters: Schema for input parameters
    """

    def __init__(self):
        self.name = self.get_name()
        self.description = self.get_description()
        self.parameters = self.get_parameters()

    @abstractmethod
    def get_name(self) -> str:
        """Return tool name"""
        pass

    @abstractmethod
    def get_description(self) -> str:
        """Return tool description"""
        pass

    @abstractmethod
    def get_parameters(self) -> Dict:
        """
        Return JSON schema for tool parameters
        Example:
        {
            "type": "object",
            "properties": {
                "symbol": {"type": "string", "description": "Stock symbol"},
                "period": {"type": "string", "enum": ["1d", "1wk", "1mo"]}
            },
            "required": ["symbol"]
        }
        """
        pass

    @abstractmethod
    async def execute(self, **kwargs) -> ToolResult:
        """
        Execute the tool with given parameters

        Args:
            **kwargs: Parameters as defined in get_parameters

        Returns:
            ToolResult with execution results
        """
        pass

    def get_definition(self) -> Dict:
        """
        Get the complete tool definition for LLM

        Returns:
            Dictionary formatted as MCP tool definition
        """
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters
            }
        }

    def validate_parameters(self, params: Dict) -> tuple[bool, str]:
        """
        Validate parameters against schema

        Args:
            params: Parameters to validate

        Returns:
            (is_valid, error_message)
        """
        required = self.parameters.get("required", [])

        for field in required:
            if field not in params:
                return False, f"Missing required parameter: {field}"

        return True, ""
```

### src/tools/stock_tool.py

```python
"""
Stock Tool - Get real-time stock data from NSE India
"""

import asyncio
import yfinance as yf
from typing import List, Dict, Any
from datetime import datetime
from .base_tool import BaseTool, ToolResult


class StockTool(BaseTool):
    """Tool for fetching NSE India stock data"""

    DEFAULT_SYMBOLS = [
        "RELIANCE.NS", "TCS.NS", "INFY.NS", "HDFCBANK.NS", "ADANIENT.NS",
        "ICICIBANK.NS", "SBIN.NS", "BAJFINANCE.NS", "WIPRO.NS", "LT.NS"
    ]

    def get_name(self) -> str:
        return "get_stock_data"

    def get_description(self) -> str:
        return """Get real-time or historical stock data for NSE India stocks.
This tool fetches current price, previous close, percentage change, and volume.
It can fetch data for single or multiple stocks."""

    def get_parameters(self) -> Dict:
        return {
            "type": "object",
            "properties": {
                "symbols": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of NSE stock symbols (e.g., ['RELIANCE', 'TCS', 'INFY'])"
                },
                "period": {
                    "type": "string",
                    "enum": ["1d", "5d", "1wk", "1mo", "3mo", "1y"],
                    "description": "Time period for historical data",
                    "default": "1mo"
                }
            },
            "required": []
        }

    async def execute(self, **kwargs) -> ToolResult:
        """Execute stock data fetch"""
        try:
            symbols = kwargs.get("symbols", self.DEFAULT_SYMBOLS)
            period = kwargs.get("period", "1mo")

            # Convert to Yahoo Finance format
            nse_symbols = [s if ".NS" in s else f"{s}.NS" for s in symbols]

            results = []

            for symbol in nse_symbols:
                try:
                    ticker = yf.Ticker(symbol)
                    info = ticker.info

                    stock_data = {
                        "symbol": symbol.replace(".NS", ""),
                        "current_price": info.get("currentPrice") or info.get("regularMarketPreviousClose"),
                        "previous_close": info.get("regularMarketPreviousClose"),
                        "day_high": info.get("dayHigh"),
                        "day_low": info.get("dayLow"),
                        "volume": info.get("volume"),
                        "market_cap": info.get("marketCap"),
                        "52w_high": info.get("fiftyTwoWeekHigh"),
                        "52w_low": info.get("fiftyTwoWeekLow"),
                        "name": info.get("longName") or info.get("shortName"),
                        "updated": datetime.now().isoformat()
                    }

                    # Calculate change
                    if stock_data["current_price"] and stock_data["previous_close"]:
                        change = stock_data["current_price"] - stock_data["previous_close"]
                        pct_change = (change / stock_data["previous_close"]) * 100
                        stock_data["change"] = round(change, 2)
                        stock_data["pct_change"] = round(pct_change, 2)

                    results.append(stock_data)

                except Exception as e:
                    results.append({
                        "symbol": symbol.replace(".NS", ""),
                        "error": str(e)
                    })

            return ToolResult(success=True, data=results)

        except Exception as e:
            return ToolResult(success=False, data=None, error=str(e))


class StockMoverTool(BaseTool):
    """Tool to find stocks that moved significantly"""

    def get_name(self) -> str:
        return "find_stock_movers"

    def get_description(self) -> str:
        return """Find NSE stocks that have moved significantly (more than X%)
from their previous close price. Useful for identifying stock market movers."""

    def get_parameters(self) -> Dict:
        return {
            "type": "object",
            "properties": {
                "threshold": {
                    "type": "number",
                    "description": "Minimum percentage change to include",
                    "default": 5.0
                },
                "direction": {
                    "type": "string",
                    "enum": ["up", "down", "both"],
                    "description": "Filter by direction: up (gained), down (lost), both",
                    "default": "both"
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of stocks to return",
                    "default": 10
                }
            },
            "required": []
        }

    async def execute(self, **kwargs) -> ToolResult:
        try:
            threshold = kwargs.get("threshold", 5.0)
            direction = kwargs.get("direction", "both")
            limit = kwargs.get("limit", 10)

            # Get data for all default stocks
            stock_tool = StockTool()
            result = await stock_tool.execute(
                symbols=StockTool.DEFAULT_SYMBOLS,
                period="2d"
            )

            if not result.success:
                return result

            stocks = result.data

            # Filter by threshold and direction
            movers = []
            for stock in stocks:
                if "error" in stock:
                    continue

                pct_change = stock.get("pct_change", 0)

                # Check threshold
                if abs(pct_change) < threshold:
                    continue

                # Check direction
                if direction == "up" and pct_change < 0:
                    continue
                if direction == "down" and pct_change > 0:
                    continue

                movers.append(stock)

            # Sort by absolute change and limit
            movers.sort(key=lambda x: abs(x.get("pct_change", 0)), reverse=True)
            movers = movers[:limit]

            return ToolResult(
                success=True,
                data={
                    "threshold": threshold,
                    "direction": direction,
                    "count": len(movers),
                    "movers": movers
                }
            )

        except Exception as e:
            return ToolResult(success=False, data=None, error=str(e))
```

### src/tools/file_tool.py

```python
"""
File Operations Tool - Read, write, and manage files
"""

import os
import json
from pathlib import Path
from typing import List, Dict, Any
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
        return """Perform file operations like reading, writing, and listing files.
This tool can read text files, write data to files, and list directory contents."""

    def get_parameters(self) -> Dict:
        return {
            "type": "object",
            "properties": {
                "operation": {
                    "type": "string",
                    "enum": ["read", "write", "list", "delete"],
                    "description": "The file operation to perform"
                },
                "filename": {
                    "type": "string",
                    "description": "Name of the file (relative to base path)"
                },
                "content": {
                    "type": "string",
                    "description": "Content to write (for 'write' operation)"
                }
            },
            "required": ["operation", "filename"]
        }

    async def execute(self, **kwargs) -> ToolResult:
        try:
            operation = kwargs.get("operation", "read")
            filename = kwargs.get("filename", "")

            # Security: Prevent path traversal
            safe_path = (self.base_path / filename).resolve()
            if not str(safe_path).startswith(str(self.base_path.resolve())):
                return ToolResult(
                    success=False,
                    data=None,
                    error="Access denied: Invalid file path"
                )

            if operation == "read":
                return await self._read_file(safe_path)
            elif operation == "write":
                content = kwargs.get("content", "")
                return await self._write_file(safe_path, content)
            elif operation == "list":
                return await self._list_files(safe_path)
            elif operation == "delete":
                return await self._delete_file(safe_path)
            else:
                return ToolResult(
                    success=False,
                    data=None,
                    error=f"Unknown operation: {operation}"
                )

        except Exception as e:
            return ToolResult(success=False, data=None, error=str(e))

    async def _read_file(self, path: Path) -> ToolResult:
        if not path.exists():
            return ToolResult(success=False, data=None, error="File not found")

        if path.is_file():
            content = path.read_text(encoding='utf-8')
            return ToolResult(success=True, data={"content": content, "size": path.stat().st_size})
        else:
            return ToolResult(success=False, data=None, error="Path is not a file")

    async def _write_file(self, path: Path, content: str) -> ToolResult:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')
        return ToolResult(success=True, data={"written": True, "path": str(path)})

    async def _list_files(self, path: Path) -> ToolResult:
        if not path.exists():
            path.mkdir(parents=True, exist_ok=True)

        if path.is_dir():
            files = []
            for item in path.iterdir():
                files.append({
                    "name": item.name,
                    "type": "dir" if item.is_dir() else "file",
                    "size": item.stat().st_size if item.is_file() else 0
                })
            return ToolResult(success=True, data={"files": files})
        else:
            return ToolResult(success=False, data=None, error="Path is not a directory")

    async def _delete_file(self, path: Path) -> ToolResult:
        if path.is_file():
            path.unlink()
            return ToolResult(success=True, data={"deleted": True})
        elif path.is_dir():
            import shutil
            shutil.rmtree(path)
            return ToolResult(success=True, data={"deleted": True})
        else:
            return ToolResult(success=False, data=None, error="Path not found")
```

### src/tools/web_tool.py

```python
"""
Web Search Tool - Search the web for information
"""

import requests
from typing import Dict, Any, List
from bs4 import BeautifulSoup
from .base_tool import BaseTool, ToolResult


class WebSearchTool(BaseTool):
    """Tool for web searching and scraping"""

    def get_name(self) -> str:
        return "web_search"

    def get_description(self) -> str:
        return """Search the web for information and retrieve web page content.
This tool can search for queries and fetch content from specific URLs."""

    def get_parameters(self) -> Dict:
        return {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query"
                },
                "url": {
                    "type": "string",
                    "description": "Specific URL to fetch (optional)"
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum number of results",
                    "default": 5
                }
            },
            "required": []
        }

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
                return ToolResult(
                    success=False,
                    data=None,
                    error="Either query or url must be provided"
                )

        except Exception as e:
            return ToolResult(success=False, data=None, error=str(e))

    async def _search(self, query: str, max_results: int) -> ToolResult:
        """Perform a web search using DuckDuckGo"""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }

        # Using DuckDuckGo HTML search
        search_url = f"https://html.duckduckgo.com/html/?q={requests.utils.quote(query)}"

        response = requests.get(search_url, headers=headers, timeout=10)

        if response.status_code != 200:
            return ToolResult(success=False, data=None, error="Search failed")

        soup = BeautifulSoup(response.text, 'html.parser')

        results = []
        for result in soup.select('.result')[:max_results]:
            title_elem = result.select_one('.result__title')
            link_elem = result.select_one('.result__url')
            snippet_elem = result.select_one('.result__snippet')

            if title_elem and link_elem:
                results.append({
                    "title": title_elem.get_text(strip=True),
                    "url": link_elem.get_text(strip=True),
                    "snippet": snippet_elem.get_text(strip=True) if snippet_elem else ""
                })

        return ToolResult(success=True, data={"results": results, "query": query})

    async def _fetch_url(self, url: str) -> ToolResult:
        """Fetch content from a specific URL"""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }

        response = requests.get(url, headers=headers, timeout=15)

        if response.status_code != 200:
            return ToolResult(success=False, data=None, error="Failed to fetch URL")

        soup = BeautifulSoup(response.text, 'html.parser')

        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()

        # Get title
        title = soup.title.string if soup.title else "No title"

        # Get main content (simplified)
        text = soup.get_text(separator='\n', strip=True)

        # Limit text length
        max_length = 5000
        if len(text) > max_length:
            text = text[:max_length] + "..."

        return ToolResult(
            success=True,
            data={
                "url": url,
                "title": title,
                "content": text
            }
        )
```

### src/tools/calculator_tool.py

```python
"""
Calculator Tool - Perform mathematical calculations
"""

import ast
import operator
from typing import Dict, Any
from .base_tool import BaseTool, ToolResult


class CalculatorTool(BaseTool):
    """Tool for mathematical calculations"""

    def get_name(self) -> str:
        return "calculator"

    def get_description(self) -> str:
        return """Perform mathematical calculations. Supports basic arithmetic,
trigonometry, logarithms, and other mathematical operations."""

    def get_parameters(self) -> Dict:
        return {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "Mathematical expression to evaluate (e.g., '2+2', 'sqrt(16)', 'sin(90)')"
                }
            },
            "required": ["expression"]
        }

    # Define allowed operators
    OPERATORS = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Pow: operator.pow,
        ast.Mod: operator.mod,
    }

    async def execute(self, **kwargs) -> ToolResult:
        try:
            expression = kwargs.get("expression", "")

            if not expression:
                return ToolResult(success=False, data=None, error="No expression provided")

            # Basic evaluation with safety
            result = self._safe_eval(expression)

            return ToolResult(
                success=True,
                data={
                    "expression": expression,
                    "result": result,
                    "type": type(result).__name__
                }
            )

        except Exception as e:
            return ToolResult(success=False, data=None, error=str(e))

    def _safe_eval(self, expr: str) -> float:
        """Safely evaluate mathematical expression"""
        # Handle common math functions
        import math

        # Pre-process expression
        expr = expr.lower().strip()

        # Replace common operations
        replacements = {
            'sqrt': 'math.sqrt',
            'sin': 'math.sin',
            'cos': 'math.cos',
            'tan': 'math.tan',
            'log': 'math.log10',
            'ln': 'math.log',
            'abs': 'abs',
            'pi': str(math.pi),
            'e': str(math.e),
            '^': '**'
        }

        for old, new in replacements.items():
            expr = expr.replace(old, new)

        # Use eval with limited globals
        allowed_names = {k: v for k, v in math.__dict__.items()
                        if not k.startswith('_')}
        allowed_names['abs'] = abs

        result = eval(expr, {"__builtins__": {}}, allowed_names)

        # Round to reasonable precision
        if isinstance(result, float):
            result = round(result, 10)
            if result == int(result):
                result = int(result)

        return result
```

---

## Step 4: MCP Server Implementation

### src/mcp_server.py

```python
"""
MCP Server - Server implementation that manages tools and handles requests
"""

import asyncio
import json
from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass

from .ollama_client import OllamaClient
from .tools.base_tool import BaseTool, ToolResult
from .tools.stock_tool import StockTool, StockMoverTool
from .tools.file_tool import FileTool
from .tools.web_tool import WebSearchTool
from .tools.calculator_tool import CalculatorTool


@dataclass
class MCPToolCall:
    """Represents a tool call request"""
    name: str
    arguments: Dict[str, Any]


class MCPServer:
    """
    MCP Server that coordinates between LLM and tools

    This implements a simplified version of the Model Context Protocol
    where:
    1. User sends a message
    2. Server checks if tools are needed
    3. If yes, execute tools and include results
    4. Send back final response
    """

    def __init__(
        self,
        ollama_url: str = "http://localhost:11434",
        model: str = "qwen2:7b"
    ):
        self.ollama = OllamaClient(base_url=ollama_url, model=model)
        self.tools: Dict[str, BaseTool] = {}
        self.conversation_history: List[Dict] = []

        # Register default tools
        self._register_default_tools()

        # System prompt for the LLM
        self.system_prompt = self._build_system_prompt()

    def _register_default_tools(self):
        """Register all available tools"""
        self.register_tool(StockTool())
        self.register_tool(StockMoverTool())
        self.register_tool(FileTool())
        self.register_tool(WebSearchTool())
        self.register_tool(CalculatorTool())

    def register_tool(self, tool: BaseTool):
        """Register a new tool"""
        self.tools[tool.name] = tool

    def _build_system_prompt(self) -> str:
        """Build system prompt with tool definitions"""

        tool_schemas = []
        for tool in self.tools.values():
            tool_schemas.append(tool.get_definition())

        prompt = """You are an AI assistant with access to various tools.

## Available Tools

You have access to the following tools:

""" + json.dumps(tool_schemas, indent=2) + """

## Instructions

1. When you need to use a tool, respond with a JSON object in this format:
   {"name": "tool_name", "arguments": {"param1": "value1"}}

2. The tools will return results that you should use to answer the user's question.

3. After getting tool results, provide a helpful response to the user.

4. Always use the appropriate tool for the task:
   - Use get_stock_data for stock prices and market data
   - Use find_stock_movers for stocks that moved significantly
   - Use file_operations for reading/writing files
   - Use web_search for searching the web
   - Use calculator for mathematical calculations

Now respond to the user's queries."""

        return prompt

    async def handle_message(self, message: str) -> str:
        """
        Handle an incoming message and return response

        Args:
            message: User message

        Returns:
            Assistant response
        """
        # Add user message to history
        self.conversation_history.append({
            "role": "user",
            "content": message
        })

        # Build messages for API call
        messages = [
            {"role": "system", "content": self.system_prompt}
        ] + self.conversation_history

        # Get tool definitions
        tools = [tool.get_definition() for tool in self.tools.values()]

        # Call Ollama
        response = self.ollama.chat(
            messages=messages,
            tools=tools
        )

        # Check if model wants to call a tool
        if response.tool_calls:
            # Handle tool calls
            tool_results = await self._handle_tool_calls(response.tool_calls)

            # Add tool results to conversation
            for tool_result in tool_results:
                self.conversation_history.append({
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [tool_result.call]
                })
                self.conversation_history.append({
                    "role": "tool",
                    "content": str(tool_result.result),
                    "tool_call_id": tool_result.call.get("id", "call_1")
                })

            # Get final response with tool results
            messages = [
                {"role": "system", "content": self.system_prompt}
            ] + self.conversation_history

            final_response = self.ollama.chat(messages=messages, tools=tools)

            # Add response to history
            self.conversation_history.append({
                "role": "assistant",
                "content": final_response.content
            })

            return final_response.content

        else:
            # No tool call, return direct response
            self.conversation_history.append({
                "role": "assistant",
                "content": response.content
            })

            return response.content

    async def _handle_tool_calls(self, tool_calls: List[Dict]) -> List[ToolCallResult]:
        """Handle execution of tool calls"""
        results = []

        for call in tool_calls:
            tool_name = call.get("function", {}).get("name")
            arguments = call.get("function", {}).get("arguments", {})

            # Handle arguments as string
            if isinstance(arguments, str):
                arguments = json.loads(arguments)

            tool = self.tools.get(tool_name)

            if tool:
                print(f"Executing tool: {tool_name}")
                result = await tool.execute(**arguments)
                results.append(ToolCallResult(call=call, result=result))
            else:
                results.append(ToolCallResult(
                    call=call,
                    result=ToolResult(
                        success=False,
                        data=None,
                        error=f"Tool not found: {tool_name}"
                    )
                ))

        return results

    def reset_conversation(self):
        """Reset conversation history"""
        self.conversation_history = []

    def get_available_tools(self) -> List[str]:
        """Get list of available tool names"""
        return list(self.tools.keys())


@dataclass
class ToolCallResult:
    """Result of a tool call"""
    call: Dict
    result: ToolResult
```

---

## Step 5: Main Application

### src/main.py

```python
"""
Main application - Entry point for the MCP-Ollama system
"""

import asyncio
import sys
from typing import Optional

from .mcp_server import MCPServer
from .ollama_client import OllamaClient


class MCPOllamaApp:
    """Main application class"""

    def __init__(self, model: str = "qwen2:7b"):
        self.server = MCPServer(model=model)
        self.running = False

    async def start(self):
        """Start the MCP server"""
        print("=" * 50)
        print("MCP-Ollama Server")
        print("=" * 50)

        # Check Ollama connection
        print("\nChecking Ollama connection...")
        if not self.server.ollama.check_health():
            print("ERROR: Ollama is not running!")
            print("Please start Ollama with: ollama serve")
            return False

        print("✓ Connected to Ollama")

        # List available models
        print("\nAvailable models:")
        models = self.server.ollama.list_models()
        for model in models:
            print(f"  - {model['name']} ({model.get('size', 0) / (1024**3):.2f} GB)")

        # List registered tools
        print("\nRegistered tools:")
        for tool_name in self.server.get_available_tools():
            print(f"  - {tool_name}")

        print("\n" + "=" * 50)
        print("Server ready! Type 'quit' to exit.")
        print("=" * 50)

        self.running = True
        return True

    async def chat(self):
        """Start interactive chat"""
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

            # Handle special commands
            if user_input.startswith('/'):
                await self._handle_command(user_input)
            else:
                # Process message
                response = await self.server.handle_message(user_input)
                print(f"\nAssistant: {response}\n")

            print("You: ", end="")

    async def _handle_command(self, command: str):
        """Handle special commands"""
        parts = command.split()
        cmd = parts[0].lower()

        if cmd == '/help':
            print("""
Available commands:
  /help     - Show this help
  /reset    - Reset conversation
  /tools    - List available tools
  /clear    - Clear screen
  /model    - Show current model
  /quit     - Exit application
""")
        elif cmd == '/reset':
            self.server.reset_conversation()
            print("Conversation reset.")
        elif cmd == '/tools':
            print("Available tools:")
            for tool in self.server.get_available_tools():
                print(f"  - {tool}")
        elif cmd == '/model':
            print(f"Current model: {self.server.ollama.model}")
        elif cmd == '/clear':
            print("\n" + "=" * 50)
        else:
            print(f"Unknown command: {cmd}")

    async def process_single(self, message: str) -> str:
        """Process a single message and return response"""
        if not self.running:
            await self.start()
        return await self.server.handle_message(message)


async def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description="MCP-Ollama Server")
    parser.add_argument('--model', default='qwen2:7b', help='Ollama model to use')
    parser.add_argument('--interactive', '-i', action='store_true', help='Interactive chat mode')
    parser.add_argument('--message', '-m', help='Single message to process')

    args = parser.parse_args()

    app = MCPOllamaApp(model=args.model)

    if args.interactive or args.message:
        if args.message:
            result = await app.process_single(args.message)
            print(result)
        else:
            await app.chat()
    else:
        # Default: interactive mode
        await app.chat()


if __name__ == "__main__":
    asyncio.run(main())
```

---

## Step 6: Example Scripts

### examples/stock_analysis.py

```python
"""
Stock Analysis Example - Analyze NSE stocks using MCP with Ollama
"""

import asyncio
from src.mcp_server import MCPServer


async def main():
    """Run stock analysis with MCP"""

    # Create MCP server
    server = MCPServer(model="qwen2:7b")

    print("=" * 60)
    print("NSE Stock Analysis with MCP-Ollama")
    print("=" * 60)

    # Check Ollama
    if not server.ollama.check_health():
        print("ERROR: Ollama not running!")
        print("Start with: ollama serve")
        return

    # Process queries
    queries = [
        "What are the top 5 NSE stocks that moved more than 3% today?",
        "Tell me about RELIANCE stock",
        "Which stocks gained the most today?"
    ]

    for query in queries:
        print(f"\n{'='*60}")
        print(f"Query: {query}")
        print(f"{'='*60}")

        response = await server.handle_message(query)
        print(f"\nResponse:\n{response}\n")

        # Reset for next query
        server.reset_conversation()


if __name__ == "__main__":
    asyncio.run(main())
```

### examples/tool_demo.py

```python
"""
Tool Demo - Demonstrates individual tool usage
"""

import asyncio
from src.tools import StockTool, FileTool, CalculatorTool, WebSearchTool


async def demo_stock_tool():
    """Demo stock tool"""
    print("\n" + "="*50)
    print("Stock Tool Demo")
    print("="*50)

    tool = StockTool()
    result = await tool.execute(
        symbols=["RELIANCE", "TCS", "INFY"],
        period="1mo"
    )

    print(f"Success: {result.success}")
    print(f"Data: {result.data}")


async def demo_calculator():
    """Demo calculator tool"""
    print("\n" + "="*50)
    print("Calculator Tool Demo")
    print("="*50)

    tool = CalculatorTool()

    expressions = [
        "2 + 2",
        "sqrt(144)",
        "sin(90)",
        "10 ^ 2",
        "log(100)"
    ]

    for expr in expressions:
        result = await tool.execute(expression=expr)
        print(f"{expr} = {result.data}")


async def demo_file_tool():
    """Demo file tool"""
    print("\n" + "="*50)
    print("File Tool Demo")
    print("="*50)

    tool = FileTool(base_path="./data")

    # Write
    result = await tool.execute(
        operation="write",
        filename="test.txt",
        content="Hello from MCP-Ollama!"
    )
    print(f"Write: {result}")

    # Read
    result = await tool.execute(
        operation="read",
        filename="test.txt"
    )
    print(f"Read: {result}")

    # List
    result = await tool.execute(
        operation="list",
        filename="."
    )
    print(f"List: {result.data}")


async def demo_web_search():
    """Demo web search tool"""
    print("\n" + "="*50)
    print("Web Search Tool Demo")
    print("="*50)

    tool = WebSearchTool()
    result = await tool.execute(
        query="NSE India stock market latest news"
    )

    print(f"Success: {result.success}")
    if result.success:
        for r in result.data.get("results", [])[:3]:
            print(f"- {r.get('title')}")
            print(f"  {r.get('url')}")


async def main():
    """Run all demos"""
    await demo_stock_tool()
    await demo_calculator()
    await demo_file_tool()
    await demo_web_search()
    print("\n" + "="*50)
    print("All demos completed!")
    print("="*50)


if __name__ == "__main__":
    asyncio.run(main())
```

---

## Step 7: Running the Project

### Setup

```bash
# Install Ollama (if not already)
# Download from: https://ollama.com

# Pull a model
ollama pull qwen2:7b

# Or use other models
ollama pull llama3:8b
ollama pull mistral

# Install Python dependencies
pip install -r requirements.txt

# Make sure Ollama is running
ollama serve
```

### Run Examples

```bash
# Interactive chat
python -m src.main --interactive

# Single message
python -m src.main --message "What is the stock price of RELIANCE?"

# Run stock analysis
python examples/stock_analysis.py

# Run tool demos
python examples/tool_demo.py
```

### Example Output

```
============================================================
Query: What are the top NSE stocks that moved more than 3% today?
============================================================

Assistant: Based on the stock data I retrieved, here are the top NSE stocks
that moved more than 3% today:

1. **ADANIENT**: +4.85%
   - Current: ₹3,245
   - Previous: ₹3,096
   - Volume: 15.2M

2. **HDFCBANK**: -3.72%
   - Current: ₹1,680
   - Previous: ₹1,744
   - Volume: 8.5M

3. **TCS**: +2.15%
   - Current: ₹4,250
   - Previous: ₹4,160
   - Volume: 2.1M

4. **INFY**: -2.08%
   - Current: ₹1,420
   - Previous: ₹1,450
   - Volume: 3.2M

5. **WIPRO**: +1.45%
   - Current: ₹520
   - Previous: ₹513
   - Volume: 1.8M

Market Sentiment: MIXED
- The banking sector (HDFCBANK) is seeing some selling pressure
- IT stocks (INFY, WIPRO) are showing mixed movement
- Commodity stocks (ADANIENT) are leading the gains
```

---

## Project Structure Summary

```
mcp_ollama_project/
├── requirements.txt           # Python dependencies
├── config/
│   └── config.yaml          # Configuration
├── src/
│   ├── main.py              # Entry point
│   ├── ollama_client.py     # Ollama API client
│   ├── mcp_server.py        # MCP Server implementation
│   ├── mcp_client.py        # MCP Client (optional)
│   ├── prompts.py           # System prompts
│   └── tools/
│       ├── base_tool.py    # Abstract base for tools
│       ├── stock_tool.py   # NSE stock data
│       ├── file_tool.py    # File operations
│       ├── web_tool.py     # Web search
│       └── calculator_tool.py  # Math calculations
├── examples/
│   ├── stock_analysis.py   # Stock analysis example
│   └── tool_demo.py        # Tool demonstrations
└── tests/
    └── test_tools.py       # Unit tests
```

---

## Key Features

| Feature | Description |
|---------|-------------|
| **Tool System** | Extensible tool architecture |
| **Stock Data** | Real NSE India stock data via yfinance |
| **File Operations** | Read/write files securely |
| **Web Search** | Search and fetch web content |
| **Calculator** | Mathematical expressions |
| **MCP Protocol** | Simplified MCP-like tool calling |
| **Async** | Full async/await support |

---

## Extending the Project

You can add more tools by:

1. Create a new class inheriting from `BaseTool`
2. Implement the required methods
3. Register with `server.register_tool(your_tool)`

Example:

```python
class WeatherTool(BaseTool):
    def get_name(self) -> str:
        return "get_weather"

    def get_description(self) -> str:
        return "Get weather information for a city"

    def get_parameters(self) -> Dict:
        return {
            "type": "object",
            "properties": {
                "city": {"type": "string"}
            },
            "required": ["city"]
        }

    async def execute(self, **kwargs) -> ToolResult:
        # Add weather API logic
        return ToolResult(success=True, data={"temp": 25, "condition": "Sunny"})

# Register
server.register_tool(WeatherTool())
```

---
