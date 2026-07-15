"""Tests for the ACE-Step-backed ambient generator."""

from __future__ import annotations

import os
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np

from ambient import generator


class FakePopen:
    """Minimal stand-in for subprocess.Popen for testing."""

    def __init__(self, args, **kwargs):
        self.args = args
        self.returncode = 0
        self.stderr = MagicMock()
        self.stderr.readline.side_effect = [""]

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        pass

    def wait(self, timeout=None):
        return self.returncode


class TestGenerateWithAceStep(unittest.TestCase):
    """Regression tests for the ACE-Step subprocess bridge."""

    @patch.object(generator.sf, "read")
    @patch.object(os.path, "exists", return_value=True)
    @patch.object(generator.subprocess, "Popen", new=FakePopen)
    @patch.object(Path, "exists", return_value=True)
    def test_generate_invokes_ace_step_runner(self, _exists, _sf_exists, read_mock):
        """Generate should call the ACE-Step runner and return loaded WAV data."""
        read_mock.return_value = (np.array([0.1, -0.1], dtype=np.float32), 48000)

        sample_rate, audio = generator.generate(
            "misty dawn ambient pads",
            duration=12,
            device="cpu",
        )

        self.assertEqual(48000, sample_rate)
        np.testing.assert_allclose(np.array([0.1, -0.1], dtype=np.float32), audio)

    @patch.object(Path, "exists", return_value=False)
    def test_generate_fails_when_ace_python_missing(self, _exists):
        """Generate should report a clear setup error when ACE-Step is missing."""
        with self.assertRaisesRegex(RuntimeError, "ACE-Step runner not found"):
            generator.generate("rainy cafe", duration=10)

    @patch.object(generator.subprocess, "Popen")
    @patch.object(Path, "exists", return_value=True)
    def test_generate_fails_on_bad_exit(self, _exists, popen_mock):
        """Generate should raise when the subprocess exits non-zero."""
        fake = MagicMock()
        fake.stderr.readline.side_effect = ["ERROR: something broke\n", ""]
        fake.wait.return_value = 1
        popen_mock.return_value = fake

        with self.assertRaisesRegex(RuntimeError, "something broke"):
            generator.generate("test", duration=5)

    @patch.object(generator.subprocess, "Popen")
    @patch.object(Path, "exists", return_value=True)
    @patch.object(os.path, "exists", return_value=False)
    def test_generate_fails_no_output_file(self, _os_exists, _path_exists, popen_mock):
        """Generate should raise when no WAV file was produced."""
        fake = MagicMock()
        fake.stderr.readline.side_effect = [""]
        fake.wait.return_value = 0
        popen_mock.return_value = fake

        with self.assertRaisesRegex(RuntimeError, "did not produce an output file"):
            generator.generate("test", duration=5)


if __name__ == "__main__":
    unittest.main()
