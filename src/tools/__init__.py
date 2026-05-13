from src.tools.base import Tool, ToolResult, ToolRegistry
from src.tools.search import WebSearch
from src.tools.files import ReadFile, WriteFile, ListFiles
from src.tools.code import RunCommand
from src.tools.tasks import TaskManager

def default_toolkit(registry: ToolRegistry) -> None:
    registry.add(WebSearch())
    registry.add(ReadFile())
    registry.add(WriteFile())
    registry.add(ListFiles())
    registry.add(RunCommand())
    registry.add(TaskManager())

__all__ = ["Tool", "ToolResult", "ToolRegistry", "default_toolkit"]
