"""
Find bundled resources in both dev runs and PyInstaller builds.
"""

import os
import sys


def get_resource_path(relative_path: str) -> str:
    """Absolute path to a bundled resource (PyInstaller's _MEIPASS when frozen, else the repo root)."""
    base_path = getattr(sys, '_MEIPASS', None)
    if not base_path:
        base_path = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base_path, relative_path)
