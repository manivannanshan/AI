"""
File Operations Tool - Read, write, and manage files
"""

from pathlib import Path
from typing import Dict
import os
import sys

# Add src directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from base_tool import BaseTool, ToolResult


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
