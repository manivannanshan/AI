"""
Unit tests for MCP tools
"""

import pytest
import asyncio
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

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
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        tool = FileTool(base_path=f"{base_dir}\\test_data")
        write_result = await tool.execute(operation="write", filename="test.txt", content="Test")
        assert write_result.success is True
        read_result = await tool.execute(operation="read", filename="test.txt")
        assert read_result.success is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
