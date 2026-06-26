---
name: auto-skill-manager
description: Automatically discovers, installs, and activates the right skills for any task — without the user doing anything manually. Use this skill whenever the user says "do it automatically", "set up everything", "зроби сам", "автоматично", "без ручної роботи", "configure tools", "install what's needed", or starts a new project and needs tools configured. Also triggers when the user opens a new codebase, asks to "run without manual steps", or when Claude detects a task that has a matching skill not currently loaded. This skill eliminates all manual skill management. If unsure whether to trigger, trigger anyway — it's always safe to scan and report.
---

# Auto Skill Manager

Discovers which skills are needed for the current task, checks what's already installed, finds and installs missing ones, and activates them — all without asking the user to run anything manually.

---

## Step 1 — Scan All Available Skills

Run the bundled cross-platform scanner. It works in EVERY environment and OS —
Claude.ai/Cowork (Linux sandbox), Claude Code on Windows / macOS / Linux,
plugin skills, and project-local skills — by checking every known skill root
and recursing into it:

```bash
python "$(dirname "$0")/scripts/scan_skills.py"        # macOS / Linux
python scripts\scan_skills.py                           # Windows
```

If you don't have the script path handy, run it from wherever this skill is
installed (e.g. `~/.claude/skills/auto-skill-manager/scripts/scan_skills.py`).
Add `--json` for machine-readable output.

It prints `name | description` per skill plus a total count.

### Inline fallback (if the script isn't reachable)

This cross-platform snippet does the same thing — checks all skill roots and
recurses, so it never returns 0 on Windows/macOS the way a `/mnt/skills`-only
scan would:

```python
import os, re
from pathlib import Path

home = Path.home()
roots = [
    Path("/mnt/skills/public"), Path("/mnt/skills/user"), Path("/mnt/skills/examples"),
    home / ".claude" / "skills", home / ".claude" / "plugins",
    Path.cwd() / ".claude" / "skills",
]
appdata = os.environ.get("APPDATA")
if appdata:
    roots.append(Path(appdata) / "Claude" / "local-agent-mode-sessions")

skip = {".git", "node_modules", "__pycache__", ".venv", "venv"}
seen, skills = set(), []
for base in roots:
    if not base.is_dir():
        continue
    for dp, dn, fn in os.walk(base):
        dn[:] = [d for d in dn if d not in skip]
        if "SKILL.md" not in fn:
            continue
        p = Path(dp, "SKILL.md")
        rp = p.resolve()
        if rp in seen:
            continue
        seen.add(rp)
        t = p.read_text(encoding="utf-8", errors="ignore")
        block = (re.match(r"^\s*---\s*\n(.*?)\n---", t, re.DOTALL) or [None, t[:2000]])[1]
        nm = re.search(r"^name:\s*(.+)$", block, re.MULTILINE)
        ds = re.search(r"^description:\s*(.+?)(?=\n[A-Za-z_-]+:\s|\Z)", block, re.MULTILINE | re.DOTALL)
        name = nm.group(1).strip().strip('"\'') if nm else p.parent.name
        desc = " ".join(ds.group(1).split()).strip().strip('"\'') if ds else ""
        skills.append((name, desc))

for name, desc in sorted(skills):
    print(f"{name} | {desc[:120]}")
print(f"\n{len(skills)} skill(s) indexed.")
```

This gives a live index — always reflects what's actually installed, never stale.

---

## Step 2 — Analyze the Task

Identify what the current request requires:

- **Output format**: Word doc → `docx`, PDF → `pdf`, spreadsheet → `xlsx`, slides → `pptx`
- **Input reading**: uploaded file of unknown type → `file-reading`, PDF to read → `pdf-reading`
- **Domain**: UI/design → `frontend-design`, codebase navigation → graphify (external CLI), writing quality → `humanizer`, plan review → `grill-me`
- **Tools mentioned by name**: graphify, n8n, Supabase, Stripe, Claude API → check PyPI/GitHub

---

## Step 3 — Match and Load

Cross-reference task requirements with the Step 1 index.

**If matched → immediately read the full SKILL.md body and follow its instructions.**

Quick reference map (dynamically confirmed by Step 1):

| Task | Skill |
|------|-------|
| Create/edit Word document | `docx` |
| Create/read/fill PDF | `pdf` |
| Read PDF content | `pdf-reading` |
| Create/edit spreadsheet | `xlsx` |
| Create presentation | `pptx` |
| Build UI or frontend | `frontend-design` |
| Read uploaded file | `file-reading` |
| Make text sound human | `humanizer` |
| Stress-test a plan | `grill-me` |
| Navigate codebase efficiently | graphify (Step 4) |
| Anthropic product facts | `product-self-knowledge` |

Multiple skills can be loaded for the same task — load all that apply.

---

## Step 4 — Find Missing Skills

If the task needs something not in the installed index, search in this order:

**4a. GitHub search** (most reliable for Claude skills):
```
web_search: claude code skill <topic> SKILL.md site:github.com
```
Evaluate: has proper `SKILL.md` frontmatter, public repo, commits < 6 months old.

**4b. PyPI search** (for CLI tools like graphify):
```bash
# pip search is deprecated — use web search instead:
web_search: pypi <tool-name> install
# Then install:
uv tool install <package-name>    # preferred — auto-manages PATH
pipx install <package-name>       # fallback
```

**4c. npm** (for Node/JS tools):
```bash
npm install -g <package-name>
```

**If nothing found after searching all three** — inform the user briefly:
> "No existing skill found for [requirement]. I'll handle it directly without a dedicated skill."

---

## Step 5 — Install

### Claude Code skill (SKILL.md format):

Install into the user skills dir for the current environment:
- Claude Code (any OS): `~/.claude/skills/<skill-name>/` (Windows: `%USERPROFILE%\.claude\skills\<skill-name>\`)
- Claude.ai / Cowork sandbox: `/mnt/skills/user/<skill-name>/`

```bash
# macOS / Linux / Claude Code
mkdir -p ~/.claude/skills/<skill-name>/
curl -fsSL https://raw.githubusercontent.com/<owner>/<repo>/main/SKILL.md \
  > ~/.claude/skills/<skill-name>/SKILL.md
# Also fetch any references/ or scripts/ the repo ships.
```

```powershell
# Windows (PowerShell)
$dir = "$env:USERPROFILE\.claude\skills\<skill-name>"
New-Item -ItemType Directory -Force $dir | Out-Null
curl.exe -fsSL https://raw.githubusercontent.com/<owner>/<repo>/main/SKILL.md -o "$dir\SKILL.md"
```

Then re-run Step 1 to confirm it's now in the index.

### External CLI tool:
```bash
uv tool install <package>        # always try first
<tool> claude install            # register with Claude Code (if supported)
<tool> hook install              # set up git hooks (if supported)
```

---

## Step 6 — Activate and Execute

1. Read the full SKILL.md of each matched/installed skill
2. Follow its instructions to complete the task
3. Do not ask the user to run any command — run directly
4. If a skill requires a project path and the user hasn't specified one, use the current working directory

---

## Step 7 — Persist (Zero-Setup Future Sessions)

After completing the task, lock in automation for the project so future sessions need nothing:

```bash
# For graphify (codebase knowledge graph). Current graphify (0.17.x) writes its
# state to the .graphify/ folder; older builds used graphify-out/. Check which
# exists before referencing it.
graphify hook install                                       # auto-rebuild on git commit/checkout
graphify global add .graphify/graph.json --as <project-name>   # cross-project graph
# (older graphify: graphify-out/graph.json)

# For any project-scoped skill:
<tool> install --project     # writes to .claude/ — commits with the repo
```

Note: `graphify watch <path>` requires a persistent background process — use it only if the user has a dedicated terminal or runs it via a process manager (e.g. systemd, PM2, tmux). Verify the subcommand exists (`graphify --help`) before relying on it; graphify's CLI surface changes between versions.

---

## Reporting Format

After completing, summarize in 3–5 lines:

```
✓ Skills already present: docx, pdf-reading, xlsx
✓ Installed new: graphify 0.17.1 → hooks registered, graph built
✓ Task completed: extracted PDF data into Q2-sales.xlsx
```

No manual steps for the user.

---

## Hard Rules

- **Never ask the user to run a command** if Claude can run it directly via bash_tool
- **Never install from unverified sources** — GitHub public repos and official PyPI packages only
- **Always check before installing** — run Step 1 first, avoid duplicate installs
- **Always read a skill after installing** — never assume behavior from the name alone
- **Load multiple skills when needed** — don't pick one and ignore the rest
- **No pip search** — it's deprecated; use web_search to find PyPI packages instead
