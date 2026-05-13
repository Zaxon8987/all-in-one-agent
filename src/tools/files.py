from __future__ import annotations
import os
from pathlib import Path
from src.tools.base import Tool, ToolResult


WORKSPACE = Path.cwd()


def _safe_path(path: str) -> Path | None:
    resolved = (WORKSPACE / path).resolve()
    try:
        resolved.relative_to(WORKSPACE)
    except ValueError:
        return None
    return resolved


class ReadFile(Tool):
    name = "read_file"
    description = "Read the contents of a file. Only files within the workspace directory are allowed."
    input_schema = {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Relative path to the file"},
            "offset": {"type": "integer", "description": "Line number to start from (1-indexed)"},
            "limit": {"type": "integer", "description": "Max lines to read"},
        },
        "required": ["path"],
    }

    async def run(self, path: str, offset: int | None = None, limit: int | None = None, **kwargs) -> ToolResult:
        fp = _safe_path(path)
        if not fp:
            return ToolResult(success=False, error="Access denied: path outside workspace")
        if not fp.exists():
            return ToolResult(success=False, error=f"File not found: {path}")
        try:
            text = fp.read_text(encoding="utf-8")
            lines = text.splitlines(keepends=True)
            start = (offset - 1) if offset and offset > 0 else 0
            end = start + limit if limit else len(lines)
            result = "".join(lines[start:end])
            total = len(lines)
            return ToolResult(success=True, data={
                "content": result,
                "total_lines": total,
                "start_line": start + 1,
                "end_line": min(end, total),
            })
        except Exception as e:
            return ToolResult(success=False, error=str(e))


class WriteFile(Tool):
    name = "write_file"
    description = "Write content to a file. Creates parent directories if needed. Only files within the workspace directory are allowed."
    input_schema = {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Relative path to the file"},
            "content": {"type": "string", "description": "Content to write"},
        },
        "required": ["path", "content"],
    }

    async def run(self, path: str, content: str, **kwargs) -> ToolResult:
        fp = _safe_path(path)
        if not fp:
            return ToolResult(success=False, error="Access denied: path outside workspace")
        try:
            fp.parent.mkdir(parents=True, exist_ok=True)
            fp.write_text(content, encoding="utf-8")
            return ToolResult(success=True, data=f"Written {len(content)} bytes to {path}")
        except Exception as e:
            return ToolResult(success=False, error=str(e))


class ListFiles(Tool):
    name = "list_files"
    description = "List files and directories in a path."
    input_schema = {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Directory path (relative)", "default": "."},
            "pattern": {"type": "string", "description": "Optional glob pattern to filter"},
        },
    }

    async def run(self, path: str = ".", pattern: str | None = None, **kwargs) -> ToolResult:
        fp = _safe_path(path)
        if not fp:
            return ToolResult(success=False, error="Access denied: path outside workspace")
        if not fp.is_dir():
            return ToolResult(success=False, error=f"Not a directory: {path}")
        try:
            entries = []
            for child in sorted(fp.iterdir()):
                if pattern and not child.match(pattern):
                    continue
                name = child.name + "/" if child.is_dir() else child.name
                entries.append(name)
            return ToolResult(success=True, data=entries)
        except Exception as e:
            return ToolResult(success=False, error=str(e))
