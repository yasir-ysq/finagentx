# Windsurf AI Assistant Guide

This guide explains how the FinAgentX project is configured to work with **Windsurf Cascade** (the AI coding assistant built into the IDE). If you've used Anthropic's Claude Code or GitHub Copilot, this will feel familiar — Cascade supports the same concepts (project rules, task playbooks, and `SKILL.md` Agent Skills), just with Windsurf-specific locations.

> **Note:** This project supports multiple AI coding assistants. Developers can use **Windsurf Cascade**, **Anthropic Claude Code**, or **GitHub Copilot** — all are configured with identical project rules and commands. See `docs/ai-coding-assistants.md` for the full picture, or `docs/claude-code-guide.md` / `docs/copilot-guide.md` if you prefer another tool.

---

## Quick Reference

| What you want | How to do it |
|---|---|
| Always-on project rules | Edit `.windsurfrules` |
| Reusable multi-step task | Add a workflow in `.windsurf/workflows/` |
| Teach Cascade a new capability | Add a Skill in `.windsurf/skills/` |
| Save context across chats | Cascade memories (automatic) |
| Run a workflow | Type `/slash-command` in chat |

---

## 1. `.windsurfrules` — Project Rules (Always On)

**File:** `.windsurfrules` (repo root)

This is the closest equivalent to Claude Code's `CLAUDE.md`. It contains project-wide instructions that Cascade reads **automatically on every conversation** — you never need to reference it explicitly.

### What's in ours

- Architecture boundaries (API vs connectors vs shared)
- Code style conventions (Python 3.12+, Ruff, pydantic-settings)
- Database schema rules (`finagentx` schema for API, `connectors` schema for connectors)
- Secrets management patterns (`*_FILE` convention)
- Docker and Make conventions
- Testing requirements
- Anti-patterns to avoid (no cross-package imports, no `datetime.utcnow()`, etc.)

### How it compares to other tools

| | Copilot (`.github/copilot-instructions.md`) | Claude Code (`CLAUDE.md`) | Windsurf (`.windsurfrules`) |
|---|---|---|---|
| **Location** | `.github/copilot-instructions.md` | `CLAUDE.md` at repo root | `.windsurfrules` at repo root |
| **Format** | Markdown, free-form | Markdown, free-form | Markdown, free-form |
| **Loaded** | Automatically every chat interaction | Automatically every session | Automatically every conversation |
| **Scope** | Per-repository | Per-project (also supports `~/.claude/CLAUDE.md` for global) | Per-workspace |
| **Purpose** | Identical — teach the AI your conventions |

**Note:** Claude Code supports `~/.claude/CLAUDE.md` for global user-level rules. Windsurf provides **Cascade Memories** — persistent context stored in a database that carries across all projects and conversations automatically. GitHub Copilot has no persistent memory beyond the instructions file.

### When to edit `.windsurfrules`

- You add a new architectural pattern or convention
- You add a new package, service, or integration
- You want to prevent Cascade from making a common mistake
- You change tooling (e.g., switch from Ruff to something else)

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

**Skills** are richer than prompt files / workflows / custom commands: each Skill is a folder containing a `SKILL.md` (YAML frontmatter + instructions) plus optional scripts, templates, and reference assets. Unlike prompts/workflows/commands (which you invoke explicitly), Skills are **auto-discovered** by the AI when a task matches the Skill's `description`.

All three tools implement the same open [**Agent Skills** standard](https://agentskills.io), so a `SKILL.md` bundle authored for one tool is portable across the others.

### How Skills compare across tools

| | Copilot | Claude Code | Windsurf Cascade |
|---|---|---|---|
| **Workspace path** | `.github/skills/<name>/SKILL.md` | `.claude/skills/<name>/SKILL.md` | `.windsurf/skills/<name>/SKILL.md` |
| **Global path** | `~/.copilot/skills/<name>/SKILL.md` | `~/.claude/skills/<name>/SKILL.md` | `~/.codeium/windsurf/skills/<name>/SKILL.md` |
| **Cross-agent path** | `.agents/skills/<name>/SKILL.md` | `.agents/skills/<name>/SKILL.md` | `.agents/skills/<name>/SKILL.md` |
| **Invocation** | Auto-discovered from `description` | Auto-discovered from `description` | Auto-discovered from `description` |
| **Managed via** | `/skills` in chat or `chat.agentSkillsLocations` setting | Built-in (project/personal dirs) | Built-in (project/personal dirs); also reads `.claude/skills/` when enabled |

### Skill directory structure

```
<skills-dir>/<skill-name>/
  SKILL.md                    # Required — main instructions (YAML frontmatter + body)
  templates/                  # Optional — file templates
  examples/                   # Optional — example outputs
  scripts/                    # Optional — scripts the agent can execute
  reference.md                # Optional — detailed reference documentation
```

### Skills vs Prompts / Workflows / Commands

| Use a... | When... |
|---|---|
| **Prompt / Workflow / Command** | You have a specific multi-step task you want to invoke explicitly (e.g., `/new-api-endpoint`) |
| **Skill** | You want the AI to auto-apply a reusable capability (with templates, examples, or scripts) whenever the task matches |

> **Note:** This project currently uses prompts/workflows/commands for its task playbooks. Skills can be added as needed for more complex capabilities — and because they follow the open standard, a single `SKILL.md` bundle works across Copilot, Claude Code, and Windsurf.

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
3. Write clear, numbered steps for Cascade to follow
4. Use the slash command: `/<command-name>`

### Tips for good workflows

- **Be specific** about file paths, patterns to follow, and conventions
- **Reference existing files** as examples (e.g., "follow the pattern in `src/api/routes/documents.py`")
- **Include verification steps** (lint, test, build) at the end
- **Don't duplicate Makefile** — if a step is just a shell command, tell Cascade to run the Make target instead

---

## Summary

```
.windsurfrules                          # Always-on project rules (like CLAUDE.md)
.windsurf/
  workflows/                            # Task playbooks (slash commands)
    new-api-endpoint.md                 # /new-api-endpoint
    new-connector.md                    # /new-connector
    release.md                          # /release
    db-migration.md                     # /db-migration
  skills/                               # Cascade Skills (SKILL.md capability bundles)
    (project-specific skills go here)
```

- **`.windsurfrules`** → What Cascade should always know
- **Workflows** → What Cascade should do when asked
- **Skills** → What Cascade can learn to do (reusable capabilities)
- **Memories** → What Cascade remembers from past conversations

> **Keeping in sync:** When editing `.windsurfrules` or workflows, also update the Claude Code equivalents (`CLAUDE.md` and `.claude/commands/`) and GitHub Copilot equivalents (`.github/copilot-instructions.md` and `.github/copilot/prompts/`). See `docs/ai-coding-assistants.md` for details.
