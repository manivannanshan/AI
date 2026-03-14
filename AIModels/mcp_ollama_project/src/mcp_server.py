"""
MCP Server - Server implementation that manages tools and handles requests
"""

import json
import os
import sys
from dataclasses import dataclass
from typing import List, Dict, Any

# Add src directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ollama_client import OllamaClient
from tools.base_tool import BaseTool, ToolResult
from tools.stock_tool import StockTool, StockMoverTool
from tools.file_tool import FileTool
from tools.web_tool import WebSearchTool
from tools.calculator_tool import CalculatorTool


@dataclass
class ToolCallResult:
    call: Dict
    result: ToolResult


class MCPServer:
    """MCP Server that coordinates between LLM and tools"""

    def __init__(self, ollama_url: str = "http://localhost:11434", model: str = "llama3"):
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

    async def handle_message(self, message: str, use_tools: bool = False) -> str:
        self.conversation_history.append({"role": "user", "content": message})
        messages = [{"role": "system", "content": self.system_prompt}] + self.conversation_history
        
        if use_tools:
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
        else:
            # Simple chat without tools
            response = self.ollama.chat(messages=messages)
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
