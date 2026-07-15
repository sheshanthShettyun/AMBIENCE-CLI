"""Music generation via ACE-Step subprocess bridge."""
from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path
from typing import Callable

import numpy as np
import soundfile as sf

ACE_STEP_DIR = Path(__file__).resolve().parent.parent.parent.parent / "ACE-Step-1.5"
ACE_STEP_RUNNER = ACE_STEP_DIR / "acestep" / "run_generate.py"
ACE_STEP_PYTHON = ACE_STEP_DIR / ".venv" / "bin" / "python"


def generate(
    prompt: str,
    duration: int = 30,
    model_name: str = "",
    device: str = "auto",
    progress_callback: Callable[[str], None] | None = None,
) -> tuple[int, np.ndarray]:
    """Generate music from a text prompt using ACE-Step as a subprocess.

    Args:
        prompt: Text description of the music to generate.
        duration: Length in seconds.
        model_name: Optional model variant name.
        device: Compute device (auto, cpu, cuda).
        progress_callback: Called with status messages during generation.

    Returns:
        Tuple of (sample_rate, audio_array).
    """
    if not ACE_STEP_RUNNER.exists():
        raise RuntimeError(
            f"ACE-Step runner not found at {ACE_STEP_RUNNER}. "
            "Run: git clone https://github.com/ACE-Step/ACE-Step-1.5.git"
        )

    if progress_callback:
        progress_callback("starting ACE-Step server (model load may take 1-3 min)...")

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        out_path = tmp.name

    try:
        proc = subprocess.Popen(
            [
                str(ACE_STEP_PYTHON),
                str(ACE_STEP_RUNNER),
                "--prompt", prompt,
                "--duration", str(duration),
                "--device", device,
                "--output", out_path,
            ],
            cwd=str(ACE_STEP_DIR),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )

        stderr_lines: list[str] = []
        if not proc.stderr:
            raise RuntimeError("failed to open stderr pipe")

        for line in iter(proc.stderr.readline, ""):
            stderr_lines.append(line)
            if progress_callback:
                stripped = line.strip()
                if stripped:
                    progress_callback(stripped[:120])

        rc = proc.wait()
        if rc != 0:
            err = "".join(stderr_lines[-15:]) if stderr_lines else "(no stderr)"
            raise RuntimeError(f"ACE-Step failed (exit {rc}):\n{err}")

        if not os.path.exists(out_path):
            raise RuntimeError("ACE-Step did not produce an output file")

        audio, sr = sf.read(out_path)
        if progress_callback:
            progress_callback("done")
        return sr, audio

    finally:
        try:
            os.unlink(out_path)
        except OSError:
            pass
