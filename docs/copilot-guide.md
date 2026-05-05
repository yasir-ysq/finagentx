# GitHub Copilot AI Assistant Guide

This guide explains how the FinAgentX project is configured to work with **GitHub Copilot** in VS Code. If you've used Windsurf Cascade or Claude Code, this will feel familiar — the concepts map directly.

> **Note:** This project supports multiple AI coding assistants. Developers can use **GitHub Copilot**, **Windsurf Cascade**, or **Anthropic Claude Code** — all are configured with identical project rules and commands. See `docs/ai-coding-assistants.md` for the full picture.

---

## Quick Reference

| What you want | How to do it |
|---|---|
| Always-on project rules | Edit `AGENTS.md` (`.github/copilot-instructions.md` is a symlink) |
| Reusable multi-step task | Add a prompt file in `.github/copilot/prompts/` |
| Teach Copilot a new capability | Add a Skill in `.agents/skills/` |
| Run a prompt | Type `#prompt-name` in Copilot Chat |

---

## 1. `AGENTS.md` — Project Rules (Always On)

**File:** `AGENTS.md` (repo root) — `.github/copilot-instructions.md` is a **symlink** to `AGENTS.md`.

`AGENTS.md` is the **single source of truth** for project rules, shared across all AI coding tools. Copilot reads `.github/copilot-instructions.md` automatically on every chat interaction, and because it's a symlink to `AGENTS.md`, the content is always in sync with Claude Code (`CLAUDE.md` → symlink) and Windsurf (`.windsurfrules` → symlink).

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
| Copilot | `.github/copilot-instructions.md` → `AGENTS.md` | Every chat interaction |
| Claude Code | `CLAUDE.md` → `AGENTS.md` | Every session |
| Windsurf | `.windsurfrules` → `AGENTS.md` | Every conversation |

### When to edit `AGENTS.md`

- You add a new architectural pattern or convention
- You add a new package, service, or integration
- You want to prevent Copilot from making a common mistake
- You change tooling (e.g., switch from Ruff to something else)

> **Note:** Edit `AGENTS.md` directly — never replace the symlinks with separate files.

---

## 2. Prompt Files — Reusable Task Playbooks

**Directory:** `.github/copilot/prompts/`

Prompt files are step-by-step instructions that Copilot follows when you reference them in chat. They're the equivalent of Windsurf workflows and Claude Code custom slash commands. (Copilot also supports **Agent Skills** — richer, auto-discovered `SKILL.md` bundles — which are the equivalent of Claude Code's Skills and Windsurf's Cascade Skills. See the Skills section below.)

### Available Prompts

| Prompt | File | Purpose |
|---|---|---|
| `#new-api-endpoint` | `.github/copilot/prompts/new-api-endpoint.prompt.md` | Scaffold a new FastAPI route with schemas, auth, tests |
| `#new-connector` | `.github/copilot/prompts/new-connector.prompt.md` | Add a new external integration (Slack, OneDrive, etc.) |
| `#release` | `.github/copilot/prompts/release.prompt.md` | Prepare a release: version bump, changelog, release notes |
| `#db-migration` | `.github/copilot/prompts/db-migration.prompt.md` | Generate and apply an Alembic migration |

### How to use

Reference the prompt in Copilot Chat using `#`:

```
#new-api-endpoint
```

Copilot will read the prompt file and follow the steps interactively — asking you questions, writing code, and suggesting commands to run.

### Prompt file format

Each prompt is a Markdown file with YAML frontmatter:

```markdown
---
description: Short description shown when browsing prompts
mode: agent
---

# Title

## Steps

1. **Step one** — what Copilot should do
2. **Step two** — next action
...
```

Key frontmatter fields:
- **`description`** — shown when browsing available prompts
- **`mode`** — set to `agent` for multi-step agentic tasks (can also use `edit` or `ask`)

---

## 3. Prompt Files vs Makefile — What's the Difference?

### Makefile = deterministic shell commands

```makefile
db-migrate:
    $(RUN) alembic upgrade head
```

- Runs the **same commands every time**
- No intelligence — if it fails, you debug manually
- Great for: build, lint, test, deploy — anything repeatable and static

### Prompt file = AI-guided procedure

```markdown
1. Determine if the migration is for API or connectors
2. Verify the model changes have correct schema
3. Generate the migration
4. Review the generated file for correctness
5. Apply the migration
```

- Copilot **adapts** to your situation (asks questions, reads code, makes decisions)
- Can **write code** between steps (e.g., fix the model before generating the migration)
- Can **recover from errors** (read output, diagnose, retry)
- Great for: multi-step tasks that require judgment, code generation, or context awareness

### Rule of thumb

| Use a... | When... |
|---|---|
| **Makefile target** | The steps are fixed shell commands that don't change |
| **Prompt file** | The task requires reading code, making decisions, or generating new code |

They complement each other — prompt files often **call** Make targets as part of their steps.

---

## 4. VS Code Settings for Copilot

To enable the custom instructions file, ensure this setting is enabled in your VS Code settings (it's on by default in recent versions):

```json
{
  "github.copilot.chat.codeGeneration.useInstructionFiles": true
}
```

No additional configuration is needed — Copilot automatically discovers `.github/copilot-instructions.md` and the prompt files.

---

## 5. Skills — Reusable Capability Bundles

**Skills** are richer than prompt files: each Skill is a folder containing a `SKILL.md` (YAML frontmatter + instructions) plus optional scripts, templates, and reference assets. Unlike prompts (which you invoke explicitly), Skills are **auto-discovered** by the AI when a task matches the Skill's `description`.

All major tools implement the **[Agent Skills standard](https://agentskills.io)**, so a single `SKILL.md` is portable across Claude Code, GitHub Copilot, and Windsurf Cascade.

### Canonical location

```
.agents/skills/<skill-name>/
  SKILL.md                    # Required — main instructions (YAML frontmatter + body)
  templates/                  # Optional — file templates
  references/                 # Optional — reference documentation
  scripts/                    # Optional — scripts the agent can execute
```

All tools automatically scan `.agents/skills/`. Tool-native paths (`.github/skills/`, `.claude/skills/`, `.windsurf/skills/`) also work but are **not needed** — use `.agents/skills/` to avoid duplication.

### Skills vs Prompts / Commands

| Use a... | When... |
|---|---|
| **Prompt / Command** | You have a specific multi-step task you want to invoke explicitly (e.g., `#new-api-endpoint`) |
| **Skill** | You want the AI to auto-apply a reusable capability (with templates, examples, or scripts) whenever the task matches |

---

## 6. What Copilot Doesn't Have

Unlike Windsurf and Claude Code, GitHub Copilot does **not** have:

- **Persistent memory** — no cross-conversation memory database. The instructions file (via `AGENTS.md` symlink) is the only way to carry context.
- **Auto-run commands** — Copilot suggests terminal commands but doesn't execute them automatically (no equivalent of Windsurf's `// turbo` annotation).

---

## 7. Creating New Prompts

To add a new prompt:

1. Create a file: `.github/copilot/prompts/<name>.prompt.md`
2. Add YAML frontmatter with `description` and `mode`
3. Write clear, numbered steps for Copilot to follow
4. Reference it in chat: `#<name>`

### Tips for good prompts

- **Be specific** about file paths, patterns to follow, and conventions
- **Reference existing files** as examples (e.g., "follow the pattern in `src/api/routes/documents.py`")
- **Include verification steps** (lint, test, build) at the end
- **Don't duplicate Makefile** — if a step is just a shell command, tell Copilot to suggest the Make target instead

### Also update the other tools

When adding a new prompt, create the matching files for the other AI assistants:
- Windsurf workflow: `.windsurf/workflows/<name>.md`
- Agent Skill: `.agents/skills/<name>/SKILL.md` (used by Claude Code)

> **Note:** For project rules, no syncing is needed — `.github/copilot-instructions.md` is a symlink to `AGENTS.md`.

---

## Summary

```
AGENTS.md                                # Single source of truth for project rules
.github/
  copilot-instructions.md                # symlink → ../AGENTS.md
  copilot/
    prompts/                             # Task playbooks (#prompt-name)
      new-api-endpoint.prompt.md         # #new-api-endpoint
      new-connector.prompt.md            # #new-connector
      release.prompt.md                  # #release
      db-migration.prompt.md             # #db-migration
.agents/skills/                          # Agent Skills (cross-agent, auto-discovered)
```

- **`AGENTS.md`** → What Copilot should always know (via `.github/copilot-instructions.md` symlink)
- **Prompt files** → What Copilot should do when asked
- **Skills** → What Copilot can learn to do (in `.agents/skills/`)

> **Keeping in sync:** Project rules are automatic (symlinks). When editing prompts, also update the Windsurf workflows (`.windsurf/workflows/`) and Agent Skills (`.agents/skills/`, used by Claude Code). See `docs/ai-coding-assistants.md` for details.
