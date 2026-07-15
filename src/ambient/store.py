"""JSON persistence for generation history and prompt library."""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


_CONFIG_DIR = Path.home() / ".config" / "prompt-ambient"


def _ensure_dir() -> Path:
    _CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    return _CONFIG_DIR


def _load(name: str) -> list[dict[str, Any]]:
    path = _ensure_dir() / name
    if not path.exists():
        return []
    with open(path) as f:
        return json.load(f)


def _save(name: str, data: list[dict[str, Any]]) -> None:
    path = _ensure_dir() / name
    with open(path, "w") as f:
        json.dump(data, f, indent=2, default=str)


def add_history(prompt: str, duration: int, file_path: str, duration_sec: float) -> dict[str, Any]:
    entry = {
        "id": str(uuid.uuid4()),
        "prompt": prompt,
        "duration": duration,
        "file_path": file_path,
        "duration_sec": duration_sec,
        "created": datetime.now(timezone.utc).isoformat(),
        "favorite": False,
    }
    history = _load("history.json")
    history.insert(0, entry)
    _save("history.json", history)
    return entry


def get_history(limit: int = 50) -> list[dict[str, Any]]:
    return _load("history.json")[:limit]


def toggle_favorite(entry_id: str) -> dict[str, Any] | None:
    history = _load("history.json")
    for entry in history:
        if entry["id"] == entry_id:
            entry["favorite"] = not entry["favorite"]
            _save("history.json", history)
            library = _load("library.json")
            if entry["favorite"]:
                lib_entry = {k: v for k, v in entry.items() if k in ("id", "prompt", "duration", "created")}
                lib_entry["tags"] = []
                if not any(l["id"] == entry_id for l in library):
                    library.insert(0, lib_entry)
            else:
                library[:] = [l for l in library if l["id"] != entry_id]
            _save("library.json", library)
            return entry
    return None


def get_library() -> list[dict[str, Any]]:
    return _load("library.json")


def add_to_library(prompt: str, duration: int = 30, tags: list[str] | None = None) -> dict[str, Any]:
    entry = {
        "id": str(uuid.uuid4()),
        "prompt": prompt,
        "duration": duration,
        "created": datetime.now(timezone.utc).isoformat(),
        "tags": tags or [],
    }
    library = _load("library.json")
    library.insert(0, entry)
    _save("library.json", library)
    return entry


def remove_from_library(entry_id: str) -> bool:
    library = _load("library.json")
    before = len(library)
    library[:] = [l for l in library if l["id"] != entry_id]
    if len(library) != before:
        _save("library.json", library)
        history = _load("history.json")
        for entry in history:
            if entry["id"] == entry_id:
                entry["favorite"] = False
                break
        _save("history.json", history)
        return True
    return False


def clear_history() -> None:
    path = _ensure_dir() / "history.json"
    if path.exists():
        path.unlink()
