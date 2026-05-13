#!/usr/bin/env python3
from __future__ import annotations
import asyncio
import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv

load_dotenv()


def check_api_key() -> bool:
    has_anthropic = bool(os.environ.get("ANTHROPIC_API_KEY"))
    has_openai = bool(os.environ.get("OPENAI_API_KEY"))
    if not has_anthropic and not has_openai:
        print("Error: No API key found.")
        print("Set ANTHROPIC_API_KEY or OPENAI_API_KEY in .env file")
        sys.exit(1)
    return True


async def interactive() -> None:
    from src.agent import Agent

    agent = Agent()
    print("All-in-One Agent ready. Type 'exit' to quit.\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not user_input:
            continue
        if user_input.lower() in ("exit", "quit"):
            break

        print()
        await agent.run(user_input)
        print()


async def single_prompt(prompt: str) -> None:
    from src.agent import Agent

    agent = Agent()
    await agent.run(prompt)


def main() -> None:
    check_api_key()
    prompt = " ".join(sys.argv[1:])
    if prompt:
        asyncio.run(single_prompt(prompt))
    else:
        asyncio.run(interactive())


if __name__ == "__main__":
    main()
