"""Tests for the parts that don't need the game.

Run them with: python -m unittest

They also run on systems other than Windows, where the modules that only
exist on Windows are replaced by empty ones.
"""

import ctypes
import mimetypes  # noqa: F401, has to be loaded before winreg is replaced
import sys
from unittest import mock

if sys.platform != "win32":
    class WinAPIError(Exception):
        "Stands in for the error that pymem raises."

    ctypes.windll = mock.MagicMock()
    winreg = mock.MagicMock()
    winreg.OpenKey.side_effect = FileNotFoundError
    sys.modules["winreg"] = winreg
    pymem = mock.MagicMock()
    pymem.exception.WinAPIError = WinAPIError
    sys.modules["pymem"] = pymem
    for name in ("exception", "memory", "process", "ressources"):
        sys.modules[f"pymem.{name}"] = getattr(pymem, name)
