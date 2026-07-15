"""Generation queue widget — compact status icons."""

from __future__ import annotations

from enum import Enum
from typing import Any

from textual.message import Message
from textual.widgets import Static


STATUS_ICONS = {
    "queued": "○",
    "generating": "◐",
    "done": "✓",
    "failed": "✕",
    "cancelled": "○",
}


class JobStatus(Enum):
    QUEUED = "queued"
    GENERATING = "generating"
    DONE = "done"
    FAILED = "failed"
    CANCELLED = "cancelled"


class QueueWidget(Static):
    class ItemSelected(Message):
        def __init__(self, job_id: str) -> None:
            self.job_id = job_id
            super().__init__()

    class ItemCancelled(Message):
        def __init__(self, job_id: str) -> None:
            self.job_id = job_id
            super().__init__()

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._jobs: list[dict[str, Any]] = []
        self._selected: int = 0
        self._focused: bool = False

    def add_job(self, prompt: str, duration: int) -> str:
        job_id = str(id(prompt + str(duration)))
        self._jobs.append({
            "id": job_id,
            "prompt": prompt,
            "duration": duration,
            "status": JobStatus.QUEUED,
            "progress": 0.0,
            "error": None,
        })
        self._selected = len(self._jobs) - 1
        self.refresh()
        return job_id

    def update_progress(self, job_id: str, progress: float, status: JobStatus | None = None) -> None:
        for job in self._jobs:
            if job["id"] == job_id:
                job["progress"] = progress
                if status:
                    job["status"] = status
                break
        self.refresh()

    def remove_job(self, job_id: str) -> None:
        self._jobs[:] = [j for j in self._jobs if j["id"] != job_id]
        self._selected = min(self._selected, len(self._jobs) - 1) if self._jobs else 0
        self.refresh()

    def _draw_bar(self, frac: float, width: int) -> str:
        filled = int(frac * width)
        return f"{'█' * filled}{'░' * (width - filled)}"

    def render(self) -> str:
        if not self._jobs:
            return ""
        w = max(self.size.width - 4, 10) if self.size else 40
        lines = []
        for i, job in enumerate(self._jobs):
            sel = "▸" if i == self._selected and self._focused else " "
            icon = STATUS_ICONS.get(job["status"].value, "○")
            prompt = job["prompt"][: w - 12]
            if job["status"] in (JobStatus.QUEUED, JobStatus.GENERATING):
                bar = self._draw_bar(job["progress"], max(w - len(prompt) - 14, 4))
                lines.append(f" {sel}{icon} {prompt}  {bar}")
            else:
                lines.append(f" {sel}{icon} {prompt}")
        return "\n".join(lines)

    def select_next(self) -> None:
        if self._jobs:
            self._selected = (self._selected + 1) % len(self._jobs)
            self.refresh()

    def select_prev(self) -> None:
        if self._jobs:
            self._selected = (self._selected - 1) % len(self._jobs)
            self.refresh()

    def selected_job(self) -> dict[str, Any] | None:
        if self._jobs and 0 <= self._selected < len(self._jobs):
            return self._jobs[self._selected]
        return None

    def cancel_selected(self) -> None:
        job = self.selected_job()
        if job and job["status"] in (JobStatus.QUEUED, JobStatus.GENERATING):
            job["status"] = JobStatus.CANCELLED
            self.refresh()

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
            job = self.selected_job()
            if job and job["status"] == JobStatus.DONE:
                self.post_message(self.ItemSelected(job["id"]))
            event.prevent_default()
        elif event.key == "delete":
            self.cancel_selected()
            event.prevent_default()
