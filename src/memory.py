from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DATA_DIR = Path.cwd() / "agent_data"
MEMORY_FILE = DATA_DIR / "memory.json"


class Memory:
    def __init__(self) -> None:
        self._store: dict[str, Any] = {}
        self._load()

    def _load(self) -> None:
        if MEMORY_FILE.exists():
            raw = MEMORY_FILE.read_text()
            self._store = json.loads(raw) if raw.strip() else {}

    def _save(self) -> None:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        MEMORY_FILE.write_text(json.dumps(self._store, indent=2))

    def get(self, key: str, default: Any = None) -> Any:
        return self._store.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self._store[key] = value
        self._save()

    def delete(self, key: str) -> None:
        self._store.pop(key, None)
        self._save()

    def all(self) -> dict[str, Any]:
        return dict(self._store)

    def add_message(self, role: str, content: str) -> None:
        msgs = self._store.setdefault("_conversation", [])
        msgs.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        self._save()

    def get_conversation(self, limit: int = 10) -> list[dict]:
        msgs = self._store.get("_conversation", [])
        return msgs[-limit:] if limit else msgs
