#!/usr/bin/env python3
"""Lint an Agent Skills pack before publishing or installing it.

Checks every ``skills/*/SKILL.md`` (or a single skill folder) for the
mistakes that make an agent silently skip a skill or fail mid-task:

- missing/broken YAML frontmatter (``name`` + ``description`` required)
- ``name`` not matching the folder name, or not kebab-case
- description too short to trigger on, or missing a "use when" cue
- helper scripts referenced in the text (``scripts/...``) that do not exist
- absolute local paths (``/home/...``, ``C:\\...``) leaked into instructions
- leftover placeholders (TODO / TBD / lorem ipsum)
- empty body, or no heading an agent can skim

Usage:
    python3 skill_lint.py path/to/pack        # folder containing skills/
    python3 skill_lint.py path/to/one-skill   # folder containing SKILL.md

Exit code 0 = clean, 1 = problems found. Standard library only.
"""
import pathlib
import re
import sys

KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SCRIPT_REF = re.compile(r"scripts/[\w./-]+\.(?:py|sh|js|mjs|ts)")
ABS_PATH = re.compile(r"(?:/home/|/Users/|[A-Za-z]:\\\\)")
PLACEHOLDER = re.compile(r"\b(?:TODO|TBD|lorem ipsum)\b", re.IGNORECASE)


def _skill_dirs(root: pathlib.Path):
    if (root / "SKILL.md").is_file():
        return [root]
    skills = root / "skills"
    base = skills if skills.is_dir() else root
    return sorted(p for p in base.iterdir() if p.is_dir() and (p / "SKILL.md").is_file())


def lint_skill(folder: pathlib.Path):
    problems = []
    text = (folder / "SKILL.md").read_text(encoding="utf-8")
    label = folder.name

    m = re.match(r"---\n(.*?)\n---\n?(.*)", text, re.DOTALL)
    if not m:
        return [f"{label}: missing YAML frontmatter (--- name/description ---)"]
    front, body = m.group(1), m.group(2)

    fields = {}
    for line in front.splitlines():
        if ":" in line and not line.startswith((" ", "\t")):
            key, _, value = line.partition(":")
            fields[key.strip()] = value.strip().strip("\"'")

    name = fields.get("name", "")
    if not name:
        problems.append(f"{label}: frontmatter has no 'name'")
    else:
        if name != folder.name:
            problems.append(f"{label}: name '{name}' != folder name '{folder.name}'")
        if not KEBAB.match(name):
            problems.append(f"{label}: name '{name}' is not kebab-case")

    desc = fields.get("description", "")
    if len(desc) < 40:
        problems.append(f"{label}: description too short ({len(desc)} chars, need >= 40)")
    elif "use when" not in desc.lower():
        problems.append(f"{label}: description has no 'Use when ...' trigger cue")

    if len(body.strip()) < 80:
        problems.append(f"{label}: body is nearly empty ({len(body.strip())} chars)")
    if not re.search(r"^#\s+\S", body, re.MULTILINE):
        problems.append(f"{label}: body has no '# ' heading")

    for ref in sorted(set(SCRIPT_REF.findall(text))):
        if not (folder / ref).is_file():
            problems.append(f"{label}: references missing file '{ref}'")
    # Quoted examples in `code spans` are mentions, not leaks/placeholders.
    prose = re.sub(r"`[^`]*`", "", text)
    if ABS_PATH.search(prose):
        problems.append(f"{label}: contains an absolute local path (leaks your machine layout)")
    if PLACEHOLDER.search(prose):
        problems.append(f"{label}: contains a placeholder (TODO/TBD/lorem ipsum)")
    return problems


def lint_pack(root):
    root = pathlib.Path(root)
    if not root.is_dir():
        return [f"{root}: not a directory"]
    dirs = _skill_dirs(root)
    if not dirs:
        return [f"{root}: no SKILL.md found (expected skills/*/SKILL.md or ./SKILL.md)"]
    problems, seen = [], {}
    for folder in dirs:
        problems.extend(lint_skill(folder))
        if folder.name in seen:
            problems.append(f"{folder.name}: duplicate skill name")
        seen[folder.name] = folder
    return problems


def main(argv):
    if len(argv) != 2:
        print(__doc__.strip().splitlines()[-4])
        return 2
    problems = lint_pack(argv[1])
    if problems:
        print(f"{len(problems)} problem(s):")
        for p in problems:
            print(f"  - {p}")
        return 1
    print("OK: skill pack is clean")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
