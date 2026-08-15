"""Plumb — an evidence-first toolkit for Claude Code.

Public surface is deliberately small; everything else is an implementation detail
of the CLI.
"""

from .installer import __version__

__all__ = ["__version__"]
