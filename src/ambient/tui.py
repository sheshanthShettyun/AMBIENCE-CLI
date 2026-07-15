"""prompt-ambient TUI — lazygit-style layout."""

from __future__ import annotations

import asyncio
import uuid
from pathlib import Path
from typing import Any

from textual import on
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.reactive import reactive
from textual.widgets import Input, Static

from . import store
from .generator import generate
from .player import save
from .widgets.history import HistoryWidget
from .widgets.player import PlayerWidget
from .widgets.queue import QueueWidget, JobStatus

OUTPUT_DIR = Path.home() / ".cache" / "prompt-ambient" / "generated"
ACCENT = "#5EA1FF"

SPINNER_FRAMES = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]


class Separator(Static):
    def render(self) -> str:
        w = self.size.width if self.size else 80
        return "─" * w


class HeaderBar(Static):
    status: str = reactive("Idle")

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._spinner_idx = 0

    def on_mount(self) -> None:
        self.set_interval(0.1, self._tick_spinner)

    def _tick_spinner(self) -> None:
        if self.status == "Generating":
            self._spinner_idx = (self._spinner_idx + 1) % len(SPINNER_FRAMES)
            self.refresh()

    def render(self) -> str:
        w = self.size.width if self.size else 80
        status = self.status
        if status == "Generating":
            status = f"{SPINNER_FRAMES[self._spinner_idx]} Generating"
        left = "prompt-ambient"
        right = f" {status} "
        pad = w - len(left) - len(right)
        if pad < 1:
            pad = 1
        return f"[bold white]{left}[/bold white]{' ' * pad}{right}"


class StatusIcon(Static):
    status: str = reactive("")

    def render(self) -> str:
        return self.status


class AmbientTUI(App):
    TITLE = "prompt-ambient"

    CSS = f"""
    Screen {{ layout: vertical; }}

    HeaderBar {{
        height: 1; padding: 0 1; background: $surface;
    }}

    Separator {{
        height: 1; color: #333333;
    }}

    #now-playing-label {{
        height: 1; padding: 0 1; text-style: bold; color: {ACCENT};
    }}

    PlayerWidget {{
        height: 3; padding: 0 1; margin: 0 0;
    }}

    #queue-label, #history-label {{
        height: 1; padding: 0 1; text-style: bold; color: $text-disabled;
    }}

    #queue-label.focused, #history-label.focused {{
        color: {ACCENT};
    }}

    QueueWidget {{
        height: 4; padding: 0 1; overflow-y: auto;
    }}

    HistoryWidget {{
        height: 5; padding: 0 1; overflow-y: auto;
    }}

    #prompt-row {{
        height: 3; padding: 0 1;
    }}

    #prompt-label {{
        height: 1; color: $text-disabled; text-style: bold;
    }}

    #prompt-input {{
        height: 1; background: transparent;
        border: none; padding: 0;
    }}

    #prompt-input:focus {{
        background: transparent;
        color: $text;
    }}

    #footer {{
        height: 1; padding: 0 1;
        background: $surface; color: $text-disabled;
    }}
    """

    def __init__(self) -> None:
        super().__init__()
        self._generated_audio: dict[str, dict[str, Any]] = {}
        self._focus_targets: list[str] = ["queue", "history", "prompt-input"]
        self._focus_idx: int = 2

    def compose(self) -> ComposeResult:
        yield HeaderBar(id="header")
        yield Separator()
        yield Static("Now Playing", id="now-playing-label")
        yield PlayerWidget(id="player")
        yield Separator()
        yield Static("Queue", id="queue-label")
        yield QueueWidget(id="queue")
        yield Separator()
        yield Static("History", id="history-label")
        yield HistoryWidget(id="history")
        yield Separator()
        with Horizontal(id="prompt-row"):
            yield Input(placeholder="", id="prompt-input")
        yield Separator()
        yield Static(
            "TAB Panels  │  ↑↓ Navigate  │  Enter Generate  │  Space Play  │  F Favorite  │  Q Quit",
            id="footer",
        )

    def on_mount(self) -> None:
        self.query_one("#prompt-input", Input).focus()
        self._update_focus_labels()
        hw = self.query_one("#history", HistoryWidget)
        hw.refresh_items()

    @on(Input.Submitted, "#prompt-input")
    async def on_prompt(self, event: Input.Submitted) -> None:
        prompt = event.value.strip()
        if not prompt:
            return
        event.input.clear()
        asyncio.create_task(self._generate_from_prompt(prompt, 30))

    @on(HistoryWidget.PromptSelected)
    def on_history_selected(self, event: HistoryWidget.PromptSelected) -> None:
        inp = self.query_one("#prompt-input", Input)
        inp.value = event.prompt
        inp.focus()

    async def _generate_from_prompt(self, prompt: str, duration: int) -> None:
        queue = self.query_one("#queue", QueueWidget)
        header = self.query_one("#header", HeaderBar)
        player = self.query_one("#player", PlayerWidget)

        job_id = queue.add_job(prompt, duration)
        header.status = "Generating"

        def on_progress(msg: str) -> None:
            self.call_from_thread(header.__setattr__, "status", "Generating")

        try:
            loop = asyncio.get_running_loop()
            sr, audio = await loop.run_in_executor(
                None,
                lambda: generate(prompt, duration=duration, progress_callback=on_progress),
            )

            queue.update_progress(job_id, 1.0, JobStatus.DONE)
            header.status = "Idle"

            OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
            entry_id = str(uuid.uuid4())
            out_path = str(OUTPUT_DIR / f"{entry_id}.wav")
            save(audio, sr, out_path)

            self._generated_audio[job_id] = {"audio": audio, "sr": sr, "path": out_path}

            store.add_history(
                prompt=prompt,
                duration=duration,
                file_path=out_path,
                duration_sec=len(audio) / sr,
            )

            hw = self.query_one("#history", HistoryWidget)
            hw.refresh_items()

            player.load(audio, sr)
            player.play()
            header.status = "▶ Playing"

        except Exception as e:
            queue.update_progress(job_id, 0.0, JobStatus.FAILED)
            header.status = "Idle"

    @on(QueueWidget.ItemSelected)
    def on_queue_item_selected(self, event: QueueWidget.ItemSelected) -> None:
        data = self._generated_audio.get(event.job_id)
        if data:
            player = self.query_one("#player", PlayerWidget)
            header = self.query_one("#header", HeaderBar)
            player.load(data["audio"], data["sr"])
            player.play()
            header.status = "▶ Playing"

    @on(QueueWidget.ItemCancelled)
    def on_queue_cancelled(self) -> None:
        pass

    def _update_focus_labels(self) -> None:
        for i, tid in enumerate(self._focus_targets):
            label_id = tid.replace("-input", "").replace("queue", "queue-label").replace("history", "history-label")
            try:
                lbl = self.query_one(f"#{label_id}")
                if i == self._focus_idx:
                    lbl.classes = "focused"
                else:
                    lbl.classes = ""
            except Exception:
                pass
        qw = self.query_one("#queue", QueueWidget)
        hw = self.query_one("#history", HistoryWidget)
        qw.set_focus(self._focus_idx == 0)
        hw.set_focus(self._focus_idx == 1)

    def action_focus_next(self) -> None:
        self._focus_idx = (self._focus_idx + 1) % len(self._focus_targets)
        wid = self.query_one(f"#{self._focus_targets[self._focus_idx]}")
        if wid:
            wid.focus()
        self._update_focus_labels()

    def action_focus_prev(self) -> None:
        self._focus_idx = (self._focus_idx - 1) % len(self._focus_targets)
        wid = self.query_one(f"#{self._focus_targets[self._focus_idx]}")
        if wid:
            wid.focus()
        self._update_focus_labels()

    def action_generate(self) -> None:
        inp = self.query_one("#prompt-input", Input)
        val = inp.value.strip()
        if val:
            asyncio.create_task(self._generate_from_prompt(val, 30))
            inp.clear()

    def action_play_toggle(self) -> None:
        player = self.query_one("#player", PlayerWidget)
        player.toggle()
        header = self.query_one("#header", HeaderBar)
        header.status = "❚❚ Paused" if not player.playing else "▶ Playing"

    def action_quit_app(self) -> None:
        self.exit()

    def action_favorite(self) -> None:
        hw = self.query_one("#history", HistoryWidget)
        hw.toggle_favorite_selected()

    def action_search(self) -> None:
        self.query_one("#prompt-input", Input).focus()
        self._focus_idx = 2
        self._update_focus_labels()

    def action_cancel(self) -> None:
        self.query_one("#prompt-input", Input).focus()
        self._focus_idx = 2
        self._update_focus_labels()
