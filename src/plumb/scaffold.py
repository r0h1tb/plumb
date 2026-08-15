"""Scaffold a new fragment-authored skill.

Generates a skill that compiles cleanly and passes lint on the first `plumb build`,
so the first thing a new author sees is a green build rather than a schema error.
"""

from __future__ import annotations

import json
from pathlib import Path

from .compiler import NAME_PATTERN

_BODY = """\
# /{name}

_One paragraph: what this skill does, and the shape of a run._

## When this applies

- _the case it is for_

## When it does not

- _the neighbouring case, and which skill owns it instead_
"""

_STEP = """\
## Step 1 — _name the step_

_What happens here. Write it as instructions to the agent, not as documentation
about the agent. "Read the failing test" beats "this step reads the failing test"._

**Done when:** _the observable that says this step finished._
"""


def new_skill(dest_dir: Path, name: str, description: str = "") -> Path:
    """Create ``dest_dir/name`` with a valid manifest, body and first step."""
    if not NAME_PATTERN.match(name):
        raise ValueError(f"skill name must be lowercase kebab-case, got {name!r}")

    skill_dir = Path(dest_dir) / name
    if skill_dir.exists():
        raise FileExistsError(f"{skill_dir} already exists")

    (skill_dir / "steps").mkdir(parents=True)

    manifest = {
        "schema": 1,
        "name": name,
        "description": description
        or (
            f"_What {name} does._ Use when _the trigger_. Not for _the neighbouring case_ "
            "— that is _the other skill_."
        ),
        "argument_hint": "<argument>",
        "user_invocable": True,
        "steps": [{"id": "01-first", "file": "steps/01-first.md"}],
    }

    (skill_dir / "skill.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (skill_dir / "body.md").write_text(_BODY.format(name=name), encoding="utf-8")
    (skill_dir / "steps" / "01-first.md").write_text(_STEP, encoding="utf-8")

    return skill_dir
