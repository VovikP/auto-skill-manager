# auto-skill-manager

A Claude skill that automatically discovers, installs, and activates the right skills for any task — without manual steps.

## What it does

1. **Scans** all installed skills (`/mnt/skills/public/`, `/mnt/skills/user/`, `/mnt/skills/examples/`)
2. **Analyzes** the current task — file types, domain, tools mentioned
3. **Matches** requirements to skills (Word doc → `docx`, PDF → `pdf`, codebase → graphify)
4. **Searches** GitHub / PyPI / npm if a skill is missing
5. **Installs** automatically via `uv`, `pipx`, `curl`
6. **Executes** the task using the loaded skill
7. **Persists** setup with git hooks so future sessions need nothing

## Triggers

Say any of these and the skill activates:

- `"do it automatically"`
- `"зроби сам"` / `"автоматично"` / `"без ручної роботи"`
- `"set up everything"` / `"configure tools"` / `"install what's needed"`
- Starting a new project and needing tools configured

## Install

### Option A — Install `.skill` file in Claude.ai

Download `auto-skill-manager.skill` and install via **Settings → Skills → Install from file**.

### Option B — Manual (Claude Code)

```bash
mkdir -p ~/.claude/skills/auto-skill-manager/
curl -fsSL https://raw.githubusercontent.com/vpostnov/auto-skill-manager/main/SKILL.md \
  > ~/.claude/skills/auto-skill-manager/SKILL.md
```

## How it works

### Skill scanning (Step 1)

Uses a Python snippet to read frontmatter from all installed skills in one pass — always live, never stale:

```python
import os, re
skill_dirs = ["/mnt/skills/public", "/mnt/skills/user", "/mnt/skills/examples"]
for base in skill_dirs:
    for name in os.listdir(base):
        skill_md = os.path.join(base, name, "SKILL.md")
        # reads description from YAML frontmatter
```

### Search order for missing skills (Step 4)

1. GitHub (`claude code skill <topic> SKILL.md site:github.com`)
2. PyPI via web search → `uv tool install`
3. npm → `npm install -g`
4. Fallback: informs user, proceeds without a dedicated skill

### Persistence (Step 7)

For graphify and project-scoped tools, installs git hooks automatically:

```bash
graphify hook install
graphify global add graphify-out/graph.json --as <project-name>
```

## Output format

```
✓ Skills already present: docx, pdf-reading, xlsx
✓ Installed new: graphify 0.8.49 → hooks registered, graph built
✓ Task completed: extracted PDF data into Q2-sales.xlsx
```

## Compatibility

Works with Claude Code, Claude.ai (Cowork), and any Claude interface that supports skills.

## License

MIT
