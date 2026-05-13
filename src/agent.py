from __future__ import annotations
import json
import sys
from src.llm import LLMClient
from src.memory import Memory
from src.tools import ToolRegistry, default_toolkit


SYSTEM_PROMPT = """You are an all-in-one AI agent that helps users with:
1. **Research** - Search the web, fetch pages, synthesize information into reports
2. **Coding** - Read/write files, run commands, build projects
3. **Task management** - Create and track todos, notes, and personal tasks

Guidelines:
- Be concise and direct. Prefer action over explanation.
- When researching, search first, then synthesize findings.
- When coding, read existing code before making changes.
- Use the task_manager tool to keep track of ongoing work.
- Call tools when needed; don't just describe what you'd do.
- After completing a multi-step task, summarize what was done."""


class Agent:
    def __init__(self) -> None:
        self.registry = ToolRegistry()
        default_toolkit(self.registry)
        self.llm = LLMClient(self.registry)
        self.memory = Memory()
        self.messages: list[dict] = []

    def add_message(self, role: str, content: str) -> None:
        self.messages.append({"role": role, "content": content})

    def _build_messages(self, user_input: str) -> list[dict]:
        history = self.memory.get("_conversation", [])
        msgs = [{"role": "system", "content": SYSTEM_PROMPT}]
        for h in history[-6:]:
            msgs.append({"role": h["role"], "content": h["content"]})
        msgs.append({"role": "user", "content": user_input})
        return msgs

    async def run(self, user_input: str) -> None:
        self.messages = self._build_messages(user_input)

        turn = 0
        while turn < 15:
            turn += 1
            text_output: list[str] = []

            async for chunk in self.llm.chat(self.messages, stream=True):
                data = json.loads(chunk.strip())
                if data["type"] == "text":
                    text_output.append(data["text"])
                elif data["type"] == "tool_call":
                    name = data["name"]
                    result = data["result"]
                    status = "OK" if result["type"] == "success" else "FAIL"
                    text_output.append(f"\n[Tool: {name} -> {status}]")

            final = "".join(text_output)
            if final.strip():
                print(final)

            if "[Tool:" not in final:
                self.memory.add_message("user", user_input)
                self.memory.add_message("assistant", final)
                break
        else:
            print("\n[Agent reached max turns. Summarizing...]")
            self.memory.add_message("user", user_input)
            self.memory.add_message("assistant", "(completed, max turns reached)")
