"""Rule files and the on-demand index that points at them.

Most agent toolkits ship "standards" by pasting all of them into always-on
context. Twelve languages you do not use are then billed on every single turn.

Plumb writes the standards to disk and puts a *table* in ``CLAUDE.md`` instead:
one row per rule, naming the file and the condition under which it is worth
reading. The table costs a few hundred tokens; the rules cost nothing until they
are relevant. Claude reads a rule the same way a new teammate would — when the
work touches it.

Rule frontmatter is deliberately tiny::

    ---
    title: Python
    when: editing Python files (*.py)
    ---

``title`` names it, ``when`` is prose Claude can act on. There is no glob engine
here on purpose: the agent already knows what file it is about to edit, and a
sentence generalises better than a pattern list.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

INDEX_HEADING = "## Plumb — standards index"


@dataclass
class Rule:
    slug: str
    title: str
    when: str
    path: str


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Split ``---`` delimited frontmatter from a markdown body.

    Intentionally minimal — flat ``key: value`` pairs only. A rule that needs
    nested YAML is a rule that is doing too much.
    """
    if not text.startswith("---"):
        return {}, text

    lines = text.split("\n")
    end = None
    for i, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            end = i
            break
    if end is None:
        return {}, text

    meta: dict[str, str] = {}
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, _, value = line.partition(":")
        if _:
            meta[key.strip()] = value.strip().strip("\"'")

    return meta, "\n".join(lines[end + 1 :]).lstrip("\n")


def load_rules(rules_dir: Path, display_root: str = "~/.claude") -> list[Rule]:
    """Read every rule in ``rules_dir``, sorted by title.

    ``display_root`` is how the install directory should be written in the index
    Claude reads. It must match where the files actually landed — a hardcoded
    ``~/.claude`` sends every lookup to a path that does not exist whenever
    ``CLAUDE_CONFIG_DIR`` is set.
    """
    rules: list[Rule] = []
    if not rules_dir.is_dir():
        return rules

    for path in sorted(rules_dir.glob("*.md")):
        meta, _body = parse_frontmatter(path.read_text(encoding="utf-8"))
        slug = path.stem
        rules.append(
            Rule(
                slug=slug,
                title=meta.get("title", slug.replace("-", " ").title()),
                when=meta.get("when", "always"),
                path=f"{display_root}/plumb/rules/{path.name}",
            )
        )

    always = [r for r in rules if r.when.strip().lower() == "always"]
    conditional = sorted((r for r in rules if r not in always), key=lambda r: r.title)
    return always + conditional


def build_index_block(rules_dir: Path, display_root: str = "~/.claude") -> str:
    """Render the managed ``CLAUDE.md`` block for the given rules."""
    rules = load_rules(rules_dir, display_root)
    if not rules:
        return f"{INDEX_HEADING}\n\n_No rules installed._"

    lines = [
        INDEX_HEADING,
        "",
        "Standards live on disk, not in this file. Read one **when its condition matches**",
        "the work in front of you — reading all of them wastes the context you need for code.",
        "",
        "| Read this | When |",
        "| --- | --- |",
    ]

    for rule in rules:
        lines.append(f"| `{rule.path}` | {rule.when} |")

    lines += [
        "",
        "Rules describe how this user wants code written. A rule and an explicit instruction",
        "in the conversation can conflict; when they do, the instruction wins and the",
        "divergence is worth one sentence, not a debate.",
    ]
    return "\n".join(lines)
