"""Audio playback and saving."""
import numpy as np
import sounddevice as sd
import soundfile as sf


def play(audio: np.ndarray, sample_rate: int) -> None:
    """Play audio array and block until complete."""
    sd.play(audio, sample_rate)
    sd.wait()


def save(audio: np.ndarray, sample_rate: int, path: str) -> None:
    """Save audio array to WAV file."""
    sf.write(path, audio, sample_rate)
