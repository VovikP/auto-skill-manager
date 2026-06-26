---
name: auto-skill-manager
description: Automatically discovers, installs, and activates the right skills for any task — without the user doing anything manually. Use this skill whenever the user says "do it automatically", "set up everything", "зроби сам", "автоматично", "без ручної роботи", "configure tools", "install what's needed", or starts a new project and needs tools configured. Also triggers when the user opens a new codebase, asks to "run without manual steps", or when Claude detects a task that has a matching skill not currently loaded. This skill eliminates all manual skill management. If unsure whether to trigger, trigger anyway — it's always safe to scan and report.
---

# Auto Skill Manager

Discovers which skills are needed for the current task, checks what's already installed, finds and installs missing ones, and activates them — all without asking the user to run anything manually.

---

## Step 1 — Scan All Available Skills

Run this Python snippet to build a full skill index in one pass:

```python
import os, re

skill_dirs = ["/mnt/skills/public", "/mnt/skills/user", "/mnt/skills/examples"]
skills = []

for base in skill_dirs:
    if not os.path.exists(base):
        continue
    for name in os.listdir(base):
        skill_md = os.path.join(base, name, "SKILL.md")
        if not os.path.exists(skill_md):
            continue
        with open(skill_md) as f:
            content = f.read()
        match = re.search(r'^description:\s*(.+?)(?=\n\w|\n---)', content, re.MULTILINE | re.DOTALL)
        desc = match.group(1).strip().strip('"').replace('\n', ' ') if match else ""
        skills.append({"name": name, "base": base, "description": desc, "path": skill_md})

for s in skills:
    print(f"{s['name']} | {s['description'][:120]}")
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
```bash
mkdir -p /mnt/skills/user/<skill-name>/
curl -fsSL <raw_github_url>/SKILL.md > /mnt/skills/user/<skill-name>/SKILL.md
# Download references/ or scripts/ if the repo has them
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
# For graphify (codebase knowledge graph):
graphify hook install                           # auto-rebuild on git commit/checkout
graphify global add graphify-out/graph.json --as <project-name>   # cross-project graph

# For any project-scoped skill:
<tool> install --project     # writes to .claude/ — commits with the repo
```

Note: `graphify watch <path>` requires a persistent background process — use it only if the user has a dedicated terminal or runs it via a process manager (e.g. systemd, PM2, tmux).

---

## Reporting Format

After completing, summarize in 3–5 lines:

```
✓ Skills already present: docx, pdf-reading, xlsx
✓ Installed new: graphify 0.8.49 → hooks registered, graph built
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
