from __future__ import annotations
import json
import os
from typing import AsyncIterator
from src.tools.base import ToolRegistry

import httpx
from httpx_sse import aconnect_sse


class LLMError(Exception):
    pass


class LLMClient:
    def __init__(self, registry: ToolRegistry) -> None:
        self.registry = registry
        self.api_key = os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("OPENAI_API_KEY")
        self.provider = "anthropic" if os.environ.get("ANTHROPIC_API_KEY") else "openai"
        self.model = os.environ.get("AGENT_MODEL", "claude-sonnet-4-20250514")

    async def chat(self, messages: list[dict], stream: bool = True) -> AsyncIterator[str]:
        if self.provider == "anthropic":
            async for chunk in self._anthropic_chat(messages, stream):
                yield chunk
        else:
            async for chunk in self._openai_chat(messages, stream):
                yield chunk

    async def _anthropic_chat(self, messages: list[dict], stream: bool) -> AsyncIterator[str]:
        system = ""
        filtered = []
        for m in messages:
            if m["role"] == "system":
                system = m["content"]
            else:
                filtered.append(m)

        body = {
            "model": self.model,
            "max_tokens": 8192,
            "tools": self.registry.list_anthropic(),
            "messages": filtered,
        }
        if system:
            body["system"] = system

        async with httpx.AsyncClient(timeout=120) as client:
            if stream:
                async with aconnect_sse(
                    client, "POST", "https://api.anthropic.com/v1/messages",
                    headers=self._anthropic_headers(),
                    json=body,
                ) as event:
                    content_blocks: list[dict] = []
                    current_tool = None
                    async for sse in event.aiter_sse():
                        if sse.event == "content_block_start":
                            data = sse.json()
                            block = data.get("content_block", {})
                            if block.get("type") == "tool_use":
                                current_tool = {"id": block["id"], "name": block["name"], "input": ""}
                        elif sse.event == "content_block_delta":
                            data = sse.json()
                            delta = data.get("delta", {})
                            if delta.get("type") == "text_delta":
                                yield json.dumps({"type": "text", "text": delta["text"]}) + "\n"
                            elif delta.get("type") == "input_json_delta" and current_tool:
                                current_tool["input"] += delta.get("partial_json", "")
                        elif sse.event == "content_block_stop" and current_tool:
                            tool_input = json.loads(current_tool["input"]) if current_tool["input"].strip() else {}
                            result = await self.registry.call(current_tool["name"], **tool_input)
                            yield json.dumps({
                                "type": "tool_call",
                                "id": current_tool["id"],
                                "name": current_tool["name"],
                                "input": tool_input,
                                "result": result.to_dict(),
                            }) + "\n"
                            content_blocks.append({
                                "type": "tool_result",
                                "tool_use_id": current_tool["id"],
                                "content": json.dumps(result.to_dict()),
                            })
                            current_tool = None
                        elif sse.event == "message_stop":
                            break

                    if content_blocks:
                        filtered.append({"role": "user", "content": content_blocks})
                        async for chunk in self._anthropic_chat(filtered, stream=True):
                            yield chunk
            else:
                r = await client.post(
                    "https://api.anthropic.com/v1/messages",
                    headers=self._anthropic_headers(),
                    json=body,
                )
                data = r.json()
                if r.status_code != 200:
                    raise LLMError(f"Anthropic API error {r.status_code}: {data}")
                for block in data.get("content", []):
                    if block["type"] == "text":
                        yield json.dumps({"type": "text", "text": block["text"]}) + "\n"
                    elif block["type"] == "tool_use":
                        result = await self.registry.call(block["name"], **(block.get("input") or {}))
                        yield json.dumps({
                            "type": "tool_call",
                            "id": block["id"],
                            "name": block["name"],
                            "input": block.get("input"),
                            "result": result.to_dict(),
                        }) + "\n"

    async def _openai_chat(self, messages: list[dict], stream: bool) -> AsyncIterator[str]:
        body = {
            "model": self.model,
            "max_tokens": 8192,
            "tools": self.registry.list_openai(),
            "messages": messages,
        }
        async with httpx.AsyncClient(timeout=120) as client:
            r = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers=self._openai_headers(),
                json=body,
            )
            data = r.json()
            if r.status_code != 200:
                raise LLMError(f"OpenAI API error {r.status_code}: {data}")
            msg = data["choices"][0]["message"]
            if msg.get("content"):
                yield json.dumps({"type": "text", "text": msg["content"]}) + "\n"
            for tc in msg.get("tool_calls") or []:
                args = json.loads(tc["function"]["arguments"])
                result = await self.registry.call(tc["function"]["name"], **args)
                yield json.dumps({
                    "type": "tool_call",
                    "id": tc["id"],
                    "name": tc["function"]["name"],
                    "input": args,
                    "result": result.to_dict(),
                }) + "\n"

    def _anthropic_headers(self) -> dict:
        return {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }

    def _openai_headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "content-type": "application/json",
        }
