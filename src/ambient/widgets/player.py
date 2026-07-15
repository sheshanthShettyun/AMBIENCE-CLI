"""Player widget — compact waveform, minimal controls."""

from __future__ import annotations

import threading
import time

import numpy as np
import sounddevice as sd
from textual.message import Message
from textual.reactive import reactive
from textual.widgets import Static


def _waveform_chars(audio: np.ndarray, width: int) -> str:
    if len(audio) == 0 or width < 2:
        return ""
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    samples = np.abs(audio)
    bins = np.array_split(samples, width)
    heights = np.array([b.mean() for b in bins])
    mx = heights.max()
    if mx > 0:
        heights /= mx
    heights = np.clip(heights, 0, 1)
    chars = ["▁", "▂", "▃", "▄", "▅", "▆", "▇", "█"]
    idx = (heights * (len(chars) - 1)).astype(int)
    return "".join(chars[i] for i in idx)


def _format_time(seconds: float) -> str:
    m, s = divmod(int(seconds), 60)
    return f"{m}:{s:02d}"


class PlayerWidget(Static):
    class PlaybackStopped(Message):
        pass

    position: float = reactive(0.0)
    duration: float = reactive(0.0)
    playing: bool = reactive(False)

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._audio: np.ndarray = np.array([], dtype=np.float32)
        self._sample_rate: int = 48000
        self._lock = threading.RLock()
        self._play_thread: threading.Thread | None = None
        self._stop_event = threading.Event()

    def load(self, audio: np.ndarray, sample_rate: int) -> None:
        with self._lock:
            self._stop_playback()
            if audio.ndim == 1:
                audio = audio[:, None]
            self._audio = audio.astype(np.float32)
            self._sample_rate = sample_rate
            self.position = 0.0
            self.duration = len(audio) / sample_rate
        self.refresh()

    def _stop_playback(self) -> None:
        self._stop_event.set()
        if self._play_thread and self._play_thread.is_alive():
            self._play_thread.join(timeout=3)
        self._stop_event.clear()
        self._play_thread = None
        self.playing = False

    def play(self) -> None:
        with self._lock:
            if self.playing or len(self._audio) == 0:
                return
            self.playing = True
            self._stop_event.clear()
            self._play_thread = threading.Thread(target=self._run, daemon=True)
            self._play_thread.start()

    def pause(self) -> None:
        with self._lock:
            self._stop_playback()

    def stop(self) -> None:
        with self._lock:
            self._stop_playback()
            self.position = 0.0

    def toggle(self) -> None:
        if self.playing:
            self.pause()
        else:
            self.play()

    def seek(self, seconds: float) -> None:
        with self._lock:
            was = self.playing
            self._stop_playback()
            self.position = max(0.0, min(seconds, self.duration - 0.1))
            if was:
                self.play()

    def _run(self) -> None:
        with self._lock:
            audio = self._audio.copy()
            sr = self._sample_rate
            offset = self.position
        start = int(offset * sr)
        chunk = audio[start:]

        def callback(outdata, frames, _time_info, status):
            nonlocal chunk
            if status:
                return
            n = min(frames, len(chunk))
            if n == 0:
                raise sd.CallbackStop
            outdata[:n] = chunk[:n]
            if outdata.shape[1] != chunk.shape[1]:
                outdata[:n, : chunk.shape[1]] = chunk[:n]
                outdata[:n, chunk.shape[1] :] = 0
            chunk = chunk[n:]
            self.position = (start + n) / sr

        try:
            with sd.OutputStream(
                samplerate=sr,
                channels=audio.shape[1],
                callback=callback,
                blocksize=1024,
            ):
                while len(chunk) > 0 and not self._stop_event.is_set():
                    time.sleep(0.05)
        except Exception:
            pass
        self.call_from_thread(self._on_playback_done)

    def _on_playback_done(self) -> None:
        with self._lock:
            self.playing = False
        self.post_message(self.PlaybackStopped())

    def on_mount(self) -> None:
        self.set_interval(1 / 15, self._refresh_position)

    def _refresh_position(self) -> None:
        if self.playing:
            self.refresh()

    def render(self) -> str:
        w = max(self.size.width - 2, 20) if self.size else 40
        has = len(self._audio) > 0
        if not has:
            return " [dim]no audio loaded[/dim]"
        wave = _waveform_chars(self._audio, w)
        frac = self.position / self.duration if self.duration > 0 else 0
        cur = int(frac * (w - 1))
        wave_line = wave[:cur] + "●" + wave[cur + 1:] if wave and cur < len(wave) else wave
        time_str = f"{_format_time(self.position)} / {_format_time(self.duration)}"
        status = "▶ Playing" if self.playing else "❚❚ Paused"
        return f" {wave_line}  {time_str}\n {status}"

    def _on_key(self, event) -> None:
        if event.key == "space":
            self.toggle()
            event.prevent_default()
        elif event.key == "left":
            self.seek(self.position - 5)
            event.prevent_default()
        elif event.key == "right":
            self.seek(self.position + 5)
            event.prevent_default()
        elif event.key == "s":
            self.stop()
            event.prevent_default()
