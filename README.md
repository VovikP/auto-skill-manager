# auto-skill-manager

**A Claude skill that auto-discovers, installs, and activates the right skills for any task — zero manual steps.**

Works in **Claude Code**, **Claude.ai (Cowork)**, and any Claude interface that supports skills.

---

Type `"зроби сам"`, `"do it automatically"`, or `"set up everything"` — and Claude handles the rest.

```
✓ Skills already present: docx, pdf-reading, xlsx
✓ Installed new: graphify 0.8.49 → hooks registered, graph built
✓ Task completed: extracted PDF data into Q2-sales.xlsx
```

No manual steps. No "please install X". Claude does it.

---

## Install

**Option A — `.skill` file (Claude.ai)**

Download [`auto-skill-manager.skill`](./auto-skill-manager.skill) → **Settings → Skills → Install from file**

**Option B — Claude Code (manual)**

```bash
mkdir -p ~/.claude/skills/auto-skill-manager/
curl -fsSL https://raw.githubusercontent.com/VovikP/auto-skill-manager/main/SKILL.md \
  > ~/.claude/skills/auto-skill-manager/SKILL.md
```

---

## Triggers

Say any of these and the skill activates automatically:

| Language | Phrase |
|----------|--------|
| English | `"do it automatically"`, `"set up everything"`, `"install what's needed"`, `"run without manual steps"` |
| Ukrainian | `"зроби сам"`, `"автоматично"`, `"без ручної роботи"` |
| Any | Starting a new project, opening a codebase, asking to configure tools |

> If unsure whether to trigger — it triggers anyway. Safe to run on every task.

---

## How it works

The skill runs a 7-step pipeline:

### 1. Scan — live skill inventory

Reads frontmatter from all installed skills in one Python pass. Always reflects what's actually installed, never guesses:

```python
import os, re
skill_dirs = ["/mnt/skills/public", "/mnt/skills/user", "/mnt/skills/examples"]
for base in skill_dirs:
    for name in os.listdir(base):
        skill_md = os.path.join(base, name, "SKILL.md")
        # reads description from YAML frontmatter → builds index
```

### 2. Analyze — task requirements

Identifies file types, domain, tools, and operation type from the user's request.

### 3. Match — skills to requirements

| Task | Skill loaded |
|------|-------------|
| Word document | `docx` |
| PDF create/fill | `pdf` |
| PDF read/extract | `pdf-reading` |
| Spreadsheet | `xlsx` |
| Presentation | `pptx` |
| UI / frontend | `frontend-design` |
| Uploaded file | `file-reading` |
| Human-sounding text | `humanizer` |
| Codebase navigation | graphify (external) |

Multiple skills loaded simultaneously when needed.

### 4. Search — find missing skills

If nothing in the index covers the requirement:

1. **GitHub** → `claude code skill <topic> SKILL.md site:github.com`
2. **PyPI** → web search → `uv tool install`
3. **npm** → `npm install -g`
4. **Fallback** → informs user, proceeds without a dedicated skill

### 5. Install — automatically

```bash
# Claude Code skill
mkdir -p /mnt/skills/user/<name>/
curl -fsSL <raw_github_url>/SKILL.md > /mnt/skills/user/<name>/SKILL.md

# External CLI tool
uv tool install <package>     # preferred — auto-manages PATH
<tool> claude install         # register with Claude Code
<tool> hook install           # git hooks for auto-rebuild
```

### 6. Execute — follow the skill's own instructions

Reads the full SKILL.md, follows its workflow, completes the task. Zero hand-off to the user.

### 7. Persist — zero setup next session

```bash
graphify hook install                           # rebuild on git commit
graphify global add graphify-out/graph.json --as <project>
<tool> install --project                        # writes to .claude/, commits with repo
```

---

## Output format

Every run ends with a 3–5 line summary:

```
✓ Skills already present: docx, pdf-reading, xlsx
✓ Installed new: graphify 0.8.49 → hooks registered, graph built
✓ Task completed: [what was done]
```

---

## Rules enforced by the skill

- Never asks the user to run a command if Claude can run it directly
- Never installs from unverified sources (GitHub public repos + official PyPI only)
- Always checks before installing — no duplicate installs
- Always reads a skill after installing — never assumes behavior from the name
- Loads multiple skills simultaneously when needed

---

## License

MIT
