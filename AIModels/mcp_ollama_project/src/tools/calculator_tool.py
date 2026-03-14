"""
Calculator Tool - Perform mathematical calculations
"""

import math
from typing import Dict
import os
import sys

# Add src directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from base_tool import BaseTool, ToolResult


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
