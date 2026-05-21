# Windsurf AI Assistant Guide

This guide explains how the FinAgentX project is configured to work with **Windsurf Cascade** (the AI coding assistant built into the IDE). If you've used Anthropic's Claude Code or GitHub Copilot, this will feel familiar — Cascade supports the same concepts (project rules, task playbooks, and Agent Skills).

> **Note:** This project supports multiple AI coding assistants. Developers can use **Windsurf Cascade**, **Anthropic Claude Code**, or **GitHub Copilot** — all are configured with identical project rules and commands. See `docs/ai-coding-assistants.md` for the full picture, or `docs/claude-code-guide.md` / `docs/copilot-guide.md` if you prefer another tool.

---

## Quick Reference

| What you want | How to do it |
|---|---|
| Always-on project rules | Edit `AGENTS.md` (`.windsurfrules` is a symlink) |
| Reusable multi-step task | Add a workflow in `.windsurf/workflows/` |
| Teach Cascade a new capability | Add a Skill in `.agents/skills/` |
| Save context across chats | Cascade memories (automatic) |
| Run a workflow | Type `/slash-command` in chat |

---

## 1. `AGENTS.md` — Project Rules (Always On)

**File:** `AGENTS.md` (repo root) — `.windsurfrules` is a **symlink** to `AGENTS.md`.

`AGENTS.md` is the **single source of truth** for project rules, shared across all AI coding tools. Cascade reads `.windsurfrules` automatically on every conversation, and because it's a symlink to `AGENTS.md`, the content is always in sync with Claude Code (`CLAUDE.md` → symlink) and Copilot (`.github/copilot-instructions.md` → symlink).

### What's in ours

- Architecture boundaries (API vs connectors vs shared)
- Code style conventions (Python 3.12+, Ruff, pydantic-settings)
- Database schema rules (`finagentx` schema for API, `connectors` schema for connectors)
- Secrets management patterns (`*_FILE` convention)
- Docker and Make conventions
- Testing requirements
- Anti-patterns to avoid (no cross-package imports, no `datetime.utcnow()`, etc.)

### How it compares to other tools

All tools read the same `AGENTS.md` content via symlinks:

| Tool | Symlink | Loaded |
|---|---|---|
| Windsurf | `.windsurfrules` → `AGENTS.md` | Every conversation |
| Claude Code | `CLAUDE.md` → `AGENTS.md` | Every session |
| Copilot | `.github/copilot-instructions.md` → `AGENTS.md` | Every chat interaction |

### When to edit `AGENTS.md`

- You add a new architectural pattern or convention
- You add a new package, service, or integration
- You want to prevent Cascade from making a common mistake
- You change tooling (e.g., switch from Ruff to something else)

> **Note:** Edit `AGENTS.md` directly — never replace the symlinks with separate files.

---

## 2. Workflows — Reusable Task Playbooks

**Directory:** `.windsurf/workflows/`

Workflows are step-by-step instructions that Cascade follows when you invoke a **slash command**. They're the closest equivalent to Claude Code's **custom slash commands** (`.claude/commands/`).

> **Terminology note:** Workflows map to Claude Code *commands* and Copilot *prompt files* — user-invoked playbooks. For the auto-discovered, capability-bundle equivalent, see the **Skills** section below.

### Available Workflows

| Slash Command | File | Purpose |
|---|---|---|
| `/new-api-endpoint` | `.windsurf/workflows/new-api-endpoint.md` | Scaffold a new FastAPI route with schemas, auth, tests |
| `/new-connector` | `.windsurf/workflows/new-connector.md` | Add a new external integration (Slack, OneDrive, etc.) |
| `/release` | `.windsurf/workflows/release.md` | Prepare a release: version bump, changelog, release notes |
| `/db-migration` | `.windsurf/workflows/db-migration.md` | Generate and apply an Alembic migration |

### How to use

Type the slash command in the Windsurf chat panel:

```
/new-api-endpoint
```

Cascade will read the workflow file and follow the steps interactively — asking you questions, writing code, and telling you which commands to run.

### Workflow format

Each workflow is a Markdown file with YAML frontmatter:

```markdown
---
description: Short description shown in the slash command list
---

# Title

## Steps

1. **Step one** — what Cascade should do
2. **Step two** — next action
...
```

### Turbo annotation

Add `// turbo` above a step to let Cascade auto-run that command without asking for permission:

```markdown
2. Install dependencies
// turbo
3. Run the linter
```

Step 3 would auto-execute; step 2 would still require your approval.

---

## 3. Skills — Reusable Capability Bundles

**Skills** are richer than workflows: each Skill is a folder containing a `SKILL.md` (YAML frontmatter + instructions) plus optional scripts, templates, and reference assets. Unlike workflows (which you invoke explicitly), Skills are **auto-discovered** by the AI when a task matches the Skill's `description`.

All major tools implement the **[Agent Skills standard](https://agentskills.io)**, so a single `SKILL.md` is portable across Claude Code, GitHub Copilot, and Windsurf Cascade.

### Canonical location

```
.agents/skills/<skill-name>/
  SKILL.md                    # Required — main instructions (YAML frontmatter + body)
  templates/                  # Optional — file templates
  references/                 # Optional — reference documentation
  scripts/                    # Optional — scripts the agent can execute
```

All tools automatically scan `.agents/skills/`. Tool-native paths (`.windsurf/skills/`, `.claude/skills/`, `.github/skills/`) also work but are **not needed** — use `.agents/skills/` to avoid duplication.

### Skills vs Workflows / Commands

| Use a... | When... |
|---|---|
| **Workflow / Command** | You have a specific multi-step task you want to invoke explicitly (e.g., `/new-api-endpoint`) |
| **Skill** | You want the AI to auto-apply a reusable capability (with templates, examples, or scripts) whenever the task matches |

---

## 4. Workflows vs Makefile — What's the Difference?

This is a common question since both encode "how to do X." They serve different purposes:

### Makefile = deterministic shell commands

```makefile
db-migrate:
    $(RUN) alembic upgrade head
```

- Runs the **same commands every time**
- No intelligence — if it fails, you debug manually
- Great for: build, lint, test, deploy — anything repeatable and static

### Workflow = AI-guided procedure

```markdown
1. Determine if the migration is for API or connectors
2. Verify the model changes have correct schema
3. Generate the migration
4. Review the generated file for correctness
5. Apply the migration
```

- Cascade **adapts** to your situation (asks questions, reads code, makes decisions)
- Can **write code** between steps (e.g., fix the model before generating the migration)
- Can **recover from errors** (read output, diagnose, retry)
- Great for: multi-step tasks that require judgment, code generation, or context awareness

### Rule of thumb

| Use a... | When... |
|---|---|
| **Makefile target** | The steps are fixed shell commands that don't change |
| **Workflow** | The task requires reading code, making decisions, or generating new code |

They complement each other — workflows often **call** Make targets as part of their steps.

---

## 5. Cascade Memories — Persistent Context

Unlike `.windsurfrules` (which you edit manually), Cascade also maintains a **memory database** that persists across conversations. Memories are created automatically when Cascade learns something important about your project, or you can explicitly ask:

> "Remember that we always use service accounts for production connectors"

Memories are retrieved automatically in future conversations when relevant. You don't need to manage them — but you can ask Cascade to show, update, or delete them.

This is similar to Claude Code's learned context, but more structured — each memory is tagged, titled, and associated with a workspace.

---

## 6. Creating New Workflows

To add a new workflow:

1. Create a file: `.windsurf/workflows/<command-name>.md`
2. Add YAML frontmatter with a `description`
3. Write a thin wrapper that delegates to the Agent Skill (avoids content duplication)
4. Use the slash command: `/<command-name>`

### Thin wrapper pattern (recommended)

Rather than duplicating the full skill content, workflows should delegate to the matching Agent Skill. This keeps instructions in one place (`.agents/skills/`):

```markdown
---
description: Short description shown in the slash command list
---

This workflow invokes the <skill-name> Agent Skill to <purpose>.

Steps:

1. Invoke the <skill-name> skill using the skill tool. The skill will guide you through:
   - Step summary 1
   - Step summary 2
   - ...
```

### Tips for good workflows

- **Delegate to skills** — keep the real instructions in `.agents/skills/<name>/SKILL.md`
- **Reference existing files** as examples (e.g., "follow the pattern in `src/api/routes/documents.py`")
- **Include verification steps** (lint, test, build) at the end
- **Don't duplicate Makefile** — if a step is just a shell command, tell Cascade to run the Make target instead

---

## Summary

```
AGENTS.md                               # Single source of truth for project rules
.windsurfrules                          # symlink → AGENTS.md
.agents/skills/                         # Agent Skills (cross-agent, auto-discovered)
.windsurf/
  workflows/                            # Task playbooks (slash commands)
    new-api-endpoint.md                 # /new-api-endpoint
    new-connector.md                    # /new-connector
    release.md                          # /release
    db-migration.md                     # /db-migration
```

- **`AGENTS.md`** → What Cascade should always know (via `.windsurfrules` symlink)
- **Workflows** → What Cascade should do when asked
- **Skills** → What Cascade can learn to do (in `.agents/skills/`)
- **Memories** → What Cascade remembers from past conversations

> **Keeping in sync:** Project rules are automatic (symlinks). When editing workflows, also update the skills in `.agents/skills/` (used by Claude Code) and GitHub Copilot equivalents (`.github/copilot/prompts/`). See `docs/ai-coding-assistants.md` for details.
