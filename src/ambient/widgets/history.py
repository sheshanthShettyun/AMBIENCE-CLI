"""History widget — recent generations, select to fill prompt."""

from __future__ import annotations

from typing import Any

from textual.message import Message
from textual.widgets import Static

from .. import store


class HistoryWidget(Static):
    class PromptSelected(Message):
        def __init__(self, prompt: str, duration: int) -> None:
            self.prompt = prompt
            self.duration = duration
            super().__init__()

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._items: list[dict[str, Any]] = []
        self._selected: int = 0
        self._focused: bool = False

    def refresh_items(self) -> None:
        self._items = store.get_history(50)
        self._selected = min(self._selected, len(self._items) - 1) if self._items else 0
        self.refresh()

    def render(self) -> str:
        w = max(self.size.width - 4, 10) if self.size else 40
        if not self._items:
            return " [dim]history is empty — generated prompts will appear here[/dim]"

        lines = []
        for i, entry in enumerate(self._items):
            sel = "▸" if i == self._selected and self._focused else " "
            heart = "♥" if entry.get("favorite") else " "
            prompt = entry["prompt"][: w - 8]
            lines.append(f" {sel}{heart} {prompt}")
        return "\n".join(lines)

    def select_next(self) -> None:
        if self._items:
            self._selected = (self._selected + 1) % len(self._items)
            self.refresh()

    def select_prev(self) -> None:
        if self._items:
            self._selected = (self._selected - 1) % len(self._items)
            self.refresh()

    def activate_selected(self) -> dict[str, Any] | None:
        if self._items and 0 <= self._selected < len(self._items):
            item = self._items[self._selected]
            self.post_message(self.PromptSelected(item["prompt"], item.get("duration", 30)))
            return item
        return None

    def toggle_favorite_selected(self) -> None:
        if self._items and 0 <= self._selected < len(self._items):
            item = self._items[self._selected]
            store.toggle_favorite(item["id"])
            self.refresh_items()

    def set_focus(self, focused: bool) -> None:
        self._focused = focused
        self.refresh()

    def _on_key(self, event) -> None:
        if event.key == "up":
            self.select_prev()
            event.prevent_default()
        elif event.key == "down":
            self.select_next()
            event.prevent_default()
        elif event.key == "enter":
            self.activate_selected()
            event.prevent_default()
        elif event.key == "f":
            self.toggle_favorite_selected()
            event.prevent_default()
        elif event.key == "delete":
            if self._items and 0 <= self._selected < len(self._items):
                store.remove_from_library(self._items[self._selected]["id"])
                self.refresh_items()
            event.prevent_default()
