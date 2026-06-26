#!/usr/bin/env python3
"""
Cross-platform skill scanner for auto-skill-manager.

Builds a live index of every installed Claude skill by reading the YAML
frontmatter of each SKILL.md. Works in ALL Claude environments and operating
systems:

  - Claude.ai / Cowork sandbox (Linux):  /mnt/skills/{public,user,examples}
  - Claude Code (Windows / macOS / Linux): ~/.claude/skills, ~/.claude/plugins
  - Project-local skills:                  ./.claude/skills
  - Windows agent-mode plugin sessions:    %APPDATA%/Claude/local-agent-mode-sessions

Pure standard library. No dependencies. Python 3.8+.

Usage:
    python scan_skills.py            # human-readable "name | description"
    python scan_skills.py --json     # machine-readable JSON array
"""
from __future__ import annotations

import os
import re
import sys
import json
from pathlib import Path

# Directory names we never descend into (perf + noise).
_SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv",
             "dist", "build", ".cache", "cache"}

# Cap how deep we recurse under each root (plugin trees can be deep).
_MAX_DEPTH = 8


def candidate_roots():
    """Return the list of skill-base directories that exist on this machine."""
    roots = []

    # 1. Claude.ai / Cowork sandbox (Linux mount points).
    for p in ("/mnt/skills/public", "/mnt/skills/user", "/mnt/skills/examples"):
        roots.append(Path(p))

    # 2. Claude Code user-level skills + plugins (any OS, via home dir).
    home = Path.home()
    roots.append(home / ".claude" / "skills")
    roots.append(home / ".claude" / "plugins")

    # 3. Project-local skills (current working directory).
    roots.append(Path.cwd() / ".claude" / "skills")

    # 4. Windows agent-mode plugin sessions.
    appdata = os.environ.get("APPDATA")
    if appdata:
        roots.append(Path(appdata) / "Claude" / "local-agent-mode-sessions")
    # macOS Application Support fallback.
    roots.append(home / "Library" / "Application Support" / "Claude" / "skills")

    # Keep only existing dirs, de-duplicated by resolved path.
    seen, out = set(), []
    for r in roots:
        try:
            if r.is_dir():
                rp = r.resolve()
                if rp not in seen:
                    seen.add(rp)
                    out.append(r)
        except (OSError, RuntimeError):
            continue
    return out


def _iter_skill_md(root):
    """Yield SKILL.md paths under root, bounded depth, skipping noise dirs."""
    root_depth = len(root.parts)
    for dirpath, dirnames, filenames in os.walk(root):
        # prune skip dirs in place
        dirnames[:] = [d for d in dirnames if d not in _SKIP_DIRS]
        # depth guard
        if len(Path(dirpath).parts) - root_depth > _MAX_DEPTH:
            dirnames[:] = []
            continue
        for fn in filenames:
            if fn == "SKILL.md":
                yield Path(dirpath) / fn


def _frontmatter(text):
    """Extract (name, description) from a SKILL.md's YAML frontmatter."""
    name = None
    desc = ""
    # Frontmatter block: leading --- ... ---
    fm = re.match(r"^\s*---\s*\n(.*?)\n---\s*\n", text, re.DOTALL)
    block = fm.group(1) if fm else text[:2000]
    m = re.search(r"^name:\s*(.+?)\s*$", block, re.MULTILINE)
    if m:
        name = m.group(1).strip().strip('"').strip("'")
    m = re.search(r"^description:\s*(.+?)(?=\n[A-Za-z_-]+:\s|\Z)", block,
                  re.MULTILINE | re.DOTALL)
    if m:
        desc = " ".join(m.group(1).split()).strip().strip('"').strip("'")
    return name, desc


def scan():
    """Return a de-duplicated list of {name, description, path} dicts."""
    results = []
    seen_paths = set()
    for root in candidate_roots():
        for skill_md in _iter_skill_md(root):
            try:
                rp = skill_md.resolve()
            except (OSError, RuntimeError):
                rp = skill_md
            if rp in seen_paths:
                continue
            seen_paths.add(rp)
            try:
                text = skill_md.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            name, desc = _frontmatter(text)
            results.append({
                "name": name or skill_md.parent.name,
                "description": desc,
                "path": str(skill_md),
            })
    results.sort(key=lambda s: s["name"].lower())
    return results


def main():
    skills = scan()
    if "--json" in sys.argv:
        print(json.dumps(skills, ensure_ascii=False, indent=2))
        return
    if not skills:
        print("(no skills found — checked Cowork, ~/.claude, project, and OS paths)")
        return
    for s in skills:
        d = s["description"][:120]
        print(f"{s['name']} | {d}")
    print(f"\n{len(skills)} skill(s) indexed.")


if __name__ == "__main__":
    main()
