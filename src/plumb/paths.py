"""Path resolution for the Claude config directory and Plumb's own assets."""

from __future__ import annotations

import os
from pathlib import Path

# Everything Plumb owns lives under <config>/plumb/, except the compiled skills
# and agents, which must sit where Claude Code natively looks for them.
PLUMB_SUBDIR = "plumb"
SKILLS_SUBDIR = "skills"
AGENTS_SUBDIR = "agents"
RULES_SUBDIR = "plumb/rules"
HOOKS_SUBDIR = "plumb/hooks"

MEMORY_FILE = "CLAUDE.md"
BLOCK_BEGIN = "<!-- plumb:begin -->"
BLOCK_END = "<!-- plumb:end -->"


def claude_config_dir() -> Path:
    """Resolve Claude Code's config directory.

    Honours ``CLAUDE_CONFIG_DIR`` and fails closed when it is set but unusable.
    Quietly falling back to ``~/.claude`` would write into the user's personal
    profile at exactly the moment they were trying to target a different one.
    """
    env = os.environ.get("CLAUDE_CONFIG_DIR")
    if env is None:
        return Path.home() / ".claude"

    if not env.strip():
        raise ValueError("CLAUDE_CONFIG_DIR is set but empty — unset it to use the default ~/.claude")

    path = Path(env).expanduser()
    if not path.is_absolute():
        raise ValueError(f"CLAUDE_CONFIG_DIR must be an absolute path, got: {env}")
    return path


def assets_dir() -> Path:
    """Directory holding the shipped skills, rules, agents and hooks."""
    return Path(__file__).resolve().parent / "assets"


def settings_path(config_dir: Path) -> Path:
    return config_dir / "settings.json"


def memory_path(config_dir: Path) -> Path:
    return config_dir / MEMORY_FILE
