# All-in-One AI Agent

An autonomous AI agent that researches topics, writes code, and manages tasks — all from the terminal.

## Features

- **Web Research** — searches the web, fetches pages, synthesizes findings
- **Code Assistant** — reads/writes files, runs commands, builds projects
- **Task Management** — creates, tracks, and completes personal tasks
- **Persistent Memory** — remembers conversation history across sessions
- **Provider-Agnostic** — works with Claude (Anthropic) or GPT (OpenAI)

## Quick Start

```bash
cp .env.example .env
# Add your API key to .env
python3 agent.py "research the latest trends in AI agents"
```

## Usage

```bash
# Interactive mode
python3 agent.py

# Single prompt
python3 agent.py "search for top tech skills in 2026 and save a report"
python3 agent.py "create a python script that fetches weather data"
```

## Configuration

Edit `.env`:

```
ANTHROPIC_API_KEY=sk-ant-...      # Claude (recommended)
# OPENAI_API_KEY=sk-...           # Alternative
# FIRECRAWL_API_KEY=fc-...        # Optional: better web search
AGENT_MODEL=claude-sonnet-4-20250514
```

## Tools

| Tool | Description |
|------|-------------|
| `web_search` | Search the web for current information |
| `read_file` | Read files within the workspace |
| `write_file` | Write/create files |
| `list_files` | List directory contents |
| `run_command` | Execute shell commands |
| `task_manager` | Create, list, complete tasks |

## Project Structure

```
agent/
├── agent.py              # CLI entry point
├── pyproject.toml         # Project config
├── requirements.txt       # Dependencies
├── .env.example           # Environment template
├── src/
│   ├── agent.py           # Agent orchestration loop
│   ├── llm.py             # LLM client (Claude + OpenAI)
│   ├── memory.py          # Persistent memory store
│   └── tools/
│       ├── base.py        # Tool abstractions
│       ├── search.py      # Web search & fetch
│       ├── files.py       # File operations
│       ├── code.py        # Command execution
│       └── tasks.py       # Task management
└── agent_data/            # Created on first run
    ├── memory.json
    └── tasks.json
```
