from __future__ import annotations
import asyncio
import os
import subprocess
import shlex
from src.tools.base import Tool, ToolResult


DENIED_COMMANDS = ["rm -rf /", "rm -rf ~", "mkfs", "dd if=", ":(){ :|:& };:"]


class RunCommand(Tool):
    name = "run_command"
    description = "Run a shell command and capture its output. Use for code execution, git operations, build tools."
    input_schema = {
        "type": "object",
        "properties": {
            "command": {"type": "string", "description": "The shell command to run"},
            "timeout": {"type": "integer", "description": "Timeout in seconds (max 120)", "default": 30},
            "workdir": {"type": "string", "description": "Working directory (relative to workspace)"},
        },
        "required": ["command"],
    }

    async def run(self, command: str, timeout: int = 30, workdir: str | None = None, **kwargs) -> ToolResult:
        for denied in DENIED_COMMANDS:
            if denied in command:
                return ToolResult(success=False, error=f"Command denied for safety: contains '{denied.split()[0]}'")
        cwd = None
        if workdir:
            from pathlib import Path
            resolved = (Path.cwd() / workdir).resolve()
            try:
                resolved.relative_to(Path.cwd())
            except ValueError:
                return ToolResult(success=False, error="Access denied: working directory outside workspace")
            cwd = str(resolved)
        try:
            proc = await asyncio.create_subprocess_shell(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=cwd,
                env=os.environ.copy(),
                shell=True,
            )
            try:
                stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            except asyncio.TimeoutError:
                proc.kill()
                return ToolResult(success=False, error=f"Command timed out after {timeout}s")
            out = stdout.decode(errors="replace")
            err = stderr.decode(errors="replace")
            result = {"return_code": proc.returncode, "stdout": out, "stderr": err}
            if proc.returncode != 0:
                result["error"] = err[:1000] if err else f"Exit code {proc.returncode}"
                return ToolResult(success=False, data=result)
            return ToolResult(success=True, data=result)
        except Exception as e:
            return ToolResult(success=False, error=str(e))
