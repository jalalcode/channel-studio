#!/usr/bin/env python3
"""Package a skill folder into dist/<name>.zip after checking its SKILL.md front matter.

    python package_skill.py                     # packages epub-book-creator
    python package_skill.py path/to/skill-dir

The zip holds one top-level folder named after the skill, the layout expected by claude.ai
(Settings > Capabilities > Skills > Upload), the Claude API, and by copying into the skills
folder of Claude Code, Gemini CLI, Qwen Code, Codex and other agents.
"""
import re
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKIP_DIRS = {"__pycache__", ".git", "dist", "node_modules"}
SKIP_SUFFIX = {".pyc", ".epub"}


def check(skill: Path) -> str:
    text = (skill / "SKILL.md").read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        sys.exit("SKILL.md must start with a --- front matter block")
    fm = dict(re.findall(r"^(\w[\w-]*):\s*(.*)$", m.group(1), re.M))
    name, desc = fm.get("name", ""), fm.get("description", "")
    problems = []
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
        problems.append("name: lowercase letters, digits and hyphens, at most 64 characters")
    if name != skill.name:
        problems.append(f"name '{name}' should match the folder name '{skill.name}'")
    if not desc or len(desc) > 1024:
        problems.append(f"description: required, at most 1024 characters (now {len(desc)})")
    if "<" in desc or ">" in desc:
        problems.append("description: no angle brackets")
    if len(text.splitlines()) > 500:
        problems.append("SKILL.md: keep it under 500 lines; move details to references/")
    if problems:
        sys.exit("SKILL.md problems:\n  " + "\n  ".join(problems))
    print(f"SKILL.md ok: name={name}, description {len(desc)}/1024 chars, {len(text.splitlines())} lines")
    return name


def main():
    skill = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE / "epub-book-creator"
    name = check(skill)
    out = HERE / "dist" / f"{name}.zip"
    out.parent.mkdir(exist_ok=True)
    count = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(skill.rglob("*")):
            rel = f.relative_to(skill)
            if f.is_dir() or SKIP_DIRS & set(rel.parts) or f.suffix in SKIP_SUFFIX:
                continue
            if rel.parts[0] == "templates" and f.name == "cover.jpg":
                continue
            z.write(f, f"{name}/{rel.as_posix()}")
            count += 1
    print(f"{out}  ({count} files, {out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
