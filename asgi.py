"""Vercel entrypoint shim.

Vercel's Python entrypoint detection needs a top-level module file; the
real application lives in src.duesoon.api.app. Root app.py is legacy
Odysseus and must never be used as the entrypoint.
"""

from src.duesoon.api.app import app

__all__ = ["app"]
