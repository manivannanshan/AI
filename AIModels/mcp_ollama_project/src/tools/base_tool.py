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
