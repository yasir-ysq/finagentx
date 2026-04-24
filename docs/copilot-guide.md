# GitHub Copilot AI Assistant Guide

This guide explains how the FinAgentX project is configured to work with **GitHub Copilot** in VS Code. If you've used Windsurf Cascade or Claude Code, this will feel familiar — the concepts map directly.

> **Note:** This project supports multiple AI coding assistants. Developers can use **GitHub Copilot**, **Windsurf Cascade**, or **Anthropic Claude Code** — all are configured with identical project rules and commands. See `docs/ai-coding-assistants.md` for the full picture.

---

## Quick Reference

| What you want | How to do it |
|---|---|
| Always-on project rules | Edit `.github/copilot-instructions.md` |
| Reusable multi-step task | Add a prompt file in `.github/copilot/prompts/` |
| Teach Copilot a new capability | Add a Skill in `.github/skills/` |
| Run a prompt | Type `#prompt-name` in Copilot Chat |

---

## 1. `.github/copilot-instructions.md` — Project Rules (Always On)

**File:** `.github/copilot-instructions.md`

This is the closest equivalent to Claude Code's `CLAUDE.md` and Windsurf's `.windsurfrules`. It contains project-wide instructions that Copilot reads **automatically on every chat interaction** — you never need to reference it explicitly.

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

### When to edit `.github/copilot-instructions.md`

- You add a new architectural pattern or convention
- You add a new package, service, or integration
- You want to prevent Copilot from making a common mistake
- You change tooling (e.g., switch from Ruff to something else)

> **Important:** When editing this file, also update `.windsurfrules` and `CLAUDE.md` to keep them in sync (and vice versa). The content should be identical except for tool-specific headers.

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

## 6. What Copilot Doesn't Have

Unlike Windsurf, GitHub Copilot does **not** have:

- **Persistent memory** — no cross-conversation memory database. The instructions file is the only way to carry context. (Windsurf has Cascade Memories; Claude Code has learned context.)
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
- Claude Code command: `.claude/commands/<name>.md`

---

## Summary

```
.github/
  copilot-instructions.md                # Always-on project rules
  copilot/
    prompts/                             # Task playbooks (#prompt-name)
      new-api-endpoint.prompt.md         # #new-api-endpoint
      new-connector.prompt.md            # #new-connector
      release.prompt.md                  # #release
      db-migration.prompt.md             # #db-migration
  skills/                                # Agent Skills (SKILL.md capability bundles)
    (project-specific skills go here)
```

- **`copilot-instructions.md`** → What Copilot should always know
- **Prompt files** → What Copilot should do when asked
- **Skills** → What Copilot can learn to do (reusable capabilities)

> **Keeping in sync:** When editing instructions or prompts, also update the Windsurf (`.windsurfrules`, `.windsurf/workflows/`) and Claude Code (`CLAUDE.md`, `.claude/commands/`) equivalents. See `docs/ai-coding-assistants.md` for details.
