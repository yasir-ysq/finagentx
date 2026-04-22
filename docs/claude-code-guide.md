# Claude Code AI Assistant Guide

This guide explains how the FinAgentX project is configured to work with **Anthropic Claude Code** (the agentic AI coding tool). If you've used Windsurf Cascade with `.windsurfrules` / workflows, this will feel familiar — the concepts map directly.

> **Note:** This project supports multiple AI coding assistants. See `docs/ai-assistants.md` for the full picture. Both Claude Code and Windsurf specs are kept in sync.

---

## Quick Reference

| What you want | How to do it |
|---|---|
| Always-on project rules | Edit `CLAUDE.md` |
| Reusable multi-step task | Add a command in `.claude/commands/` |
| Run a custom command | Type `/project:command-name` in Claude Code |

---

## 1. `CLAUDE.md` — Project Rules (Always On)

**File:** `CLAUDE.md` (repo root)

Claude Code reads this file **automatically at the start of every session**. It contains the same project conventions as Windsurf's `.windsurfrules` — architecture boundaries, code style, database rules, secrets patterns, and anti-patterns.

### What's in ours

- Architecture boundaries (API vs connectors vs shared)
- Code style conventions (Python 3.12+, Ruff, pydantic-settings)
- Database schema rules (`finagentx` schema for API, `connectors` schema for connectors)
- Secrets management patterns (`*_FILE` convention)
- Docker and Make conventions
- Testing requirements
- Anti-patterns to avoid (no cross-package imports, no `datetime.utcnow()`, etc.)

### How it compares to Windsurf

| | Claude Code (`CLAUDE.md`) | Windsurf (`.windsurfrules`) |
|---|---|---|
| **Location** | `CLAUDE.md` at repo root | `.windsurfrules` at repo root |
| **Format** | Markdown, free-form | Markdown, free-form |
| **Loaded** | Automatically every session | Automatically every conversation |
| **Scope** | Per-project (also supports `~/.claude/CLAUDE.md` for global) | Per-workspace |
| **Purpose** | Identical — teach the AI your conventions |

### When to edit `CLAUDE.md`

- You add a new architectural pattern or convention
- You add a new package, service, or integration
- You want to prevent Claude from making a common mistake
- You change tooling (e.g., switch from Ruff to something else)

> **Important:** When editing `CLAUDE.md`, also update `.windsurfrules` to keep them in sync (and vice versa). The content should be identical except for tool-specific headers.

---

## 2. Custom Commands — Reusable Task Playbooks

**Directory:** `.claude/commands/`

Custom commands are step-by-step instructions that Claude Code follows when you invoke them with `/project:command-name`. They're the equivalent of Windsurf workflows.

### Available Commands

| Command | File | Purpose |
|---|---|---|
| `/project:new-api-endpoint` | `.claude/commands/new-api-endpoint.md` | Scaffold a new FastAPI route with schemas, auth, tests |
| `/project:new-connector` | `.claude/commands/new-connector.md` | Add a new external integration (Slack, OneDrive, etc.) |
| `/project:release` | `.claude/commands/release.md` | Prepare a release: version bump, changelog, release notes |
| `/project:db-migration` | `.claude/commands/db-migration.md` | Generate and apply an Alembic migration |

### How to use

Type the command in Claude Code:

```
/project:new-api-endpoint
```

Claude will read the command file and follow the steps interactively — asking you questions, writing code, and running commands.

### Command format

Each command is a Markdown file in `.claude/commands/`:

```markdown
# Title

Description of what this command does.

## Steps

1. **Step one** — what Claude should do
2. **Step two** — next action
...
```

Unlike Windsurf workflows, Claude Code commands do not use YAML frontmatter. The filename becomes the command name.

---

## 3. Custom Commands vs Makefile — What's the Difference?

### Makefile = deterministic shell commands

```makefile
db-migrate:
    $(RUN) alembic upgrade head
```

- Runs the **same commands every time**
- No intelligence — if it fails, you debug manually
- Great for: build, lint, test, deploy — anything repeatable and static

### Custom Command = AI-guided procedure

```markdown
1. Determine if the migration is for API or connectors
2. Verify the model changes have correct schema
3. Generate the migration
4. Review the generated file for correctness
5. Apply the migration
```

- Claude **adapts** to your situation (asks questions, reads code, makes decisions)
- Can **write code** between steps (e.g., fix the model before generating the migration)
- Can **recover from errors** (read output, diagnose, retry)
- Great for: multi-step tasks that require judgment, code generation, or context awareness

### Rule of thumb

| Use a... | When... |
|---|---|
| **Makefile target** | The steps are fixed shell commands that don't change |
| **Custom command** | The task requires reading code, making decisions, or generating new code |

They complement each other — custom commands often **call** Make targets as part of their steps.

---

## 4. Creating New Commands

To add a new custom command:

1. Create a file: `.claude/commands/<command-name>.md`
2. Write a title, description, and numbered steps for Claude to follow
3. Use the command: `/project:<command-name>`

### Tips for good commands

- **Be specific** about file paths, patterns to follow, and conventions
- **Reference existing files** as examples (e.g., "follow the pattern in `src/api/routes/documents.py`")
- **Include verification steps** (lint, test, build) at the end
- **Don't duplicate Makefile** — if a step is just a shell command, tell Claude to run the Make target instead

### Also update the Windsurf equivalent

When adding a new command, create the matching Windsurf workflow in `.windsurf/workflows/<command-name>.md` to keep both tools in sync. The step content should be identical; only the file format differs (Windsurf uses YAML frontmatter).

---

## Summary

```
CLAUDE.md                               # Always-on project rules (like .windsurfrules)
.claude/
  commands/
    new-api-endpoint.md                  # /project:new-api-endpoint
    new-connector.md                     # /project:new-connector
    release.md                           # /project:release
    db-migration.md                      # /project:db-migration
```

- **`CLAUDE.md`** → What Claude should always know
- **Custom commands** → What Claude should do when asked
