from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path
from src.tools.base import Tool, ToolResult


DATA_DIR = Path.cwd() / "agent_data"
TASKS_FILE = DATA_DIR / "tasks.json"


def _load_tasks() -> list[dict]:
    if TASKS_FILE.exists():
        return json.loads(TASKS_FILE.read_text())
    return []


def _save_tasks(tasks: list[dict]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    TASKS_FILE.write_text(json.dumps(tasks, indent=2))


class TaskManager(Tool):
    name = "task_manager"
    description = "Manage personal tasks: create, list, update, complete, or delete tasks. Each task has a title, description, and status."
    input_schema = {
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "enum": ["create", "list", "update", "complete", "delete"],
                "description": "Action to perform",
            },
            "task_id": {"type": "integer", "description": "Task ID (required for update/complete/delete)"},
            "title": {"type": "string", "description": "Task title (required for create, optional for update)"},
            "description": {"type": "string", "description": "Task description"},
        },
        "required": ["action"],
    }

    async def run(self, action: str, task_id: int | None = None, title: str | None = None, description: str | None = None, **kwargs) -> ToolResult:
        tasks = _load_tasks()
        now = datetime.now(timezone.utc).isoformat()

        if action == "create":
            if not title:
                return ToolResult(success=False, error="title is required for create")
            tid = max([t["id"] for t in tasks], default=0) + 1
            tasks.append({
                "id": tid,
                "title": title,
                "description": description or "",
                "status": "pending",
                "created_at": now,
            })
            _save_tasks(tasks)
            return ToolResult(success=True, data={"id": tid, "title": title, "status": "pending"})

        if action == "list":
            status_filter = kwargs.get("status")
            if status_filter:
                filtered = [t for t in tasks if t["status"] == status_filter]
            else:
                filtered = tasks
            return ToolResult(success=True, data=filtered)

        if task_id is None:
            return ToolResult(success=False, error="task_id required")

        task = next((t for t in tasks if t["id"] == task_id), None)
        if not task:
            return ToolResult(success=False, error=f"Task #{task_id} not found")

        if action == "complete":
            task["status"] = "completed"
            task["completed_at"] = now
            _save_tasks(tasks)
            return ToolResult(success=True, data={"id": task_id, "status": "completed"})

        if action == "update":
            if title:
                task["title"] = title
            if description is not None:
                task["description"] = description
            task["updated_at"] = now
            _save_tasks(tasks)
            return ToolResult(success=True, data={"id": task_id, "title": task["title"]})

        if action == "delete":
            tasks.remove(task)
            _save_tasks(tasks)
            return ToolResult(success=True, data=f"Deleted task #{task_id}")

        return ToolResult(success=False, error=f"Unknown action: {action}")
