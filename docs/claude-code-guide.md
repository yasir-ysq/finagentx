# Claude Code AI Assistant Guide

This guide explains how the FinAgentX project is configured to work with **Anthropic Claude Code** (the agentic AI coding tool). If you've used Windsurf Cascade or GitHub Copilot, this will feel familiar — the concepts map directly.

> **Note:** This project supports multiple AI coding assistants. See `docs/ai-coding-assistants.md` for the full picture. Claude Code, Windsurf, and GitHub Copilot specs are all kept in sync.

---

## Quick Reference

| What you want | How to do it |
|---|---|
| Always-on project rules | Edit `AGENTS.md` (`CLAUDE.md` is a symlink) |
| Reusable multi-step task | Add a skill in `.agents/skills/` |
| Run a skill | Type `/skill-name` in Claude Code |

---

## 1. `AGENTS.md` — Project Rules (Always On)

**File:** `AGENTS.md` (repo root) — `CLAUDE.md` is a **symlink** to `AGENTS.md`.

`AGENTS.md` is the **single source of truth** for project rules, shared across all AI coding tools. Claude Code reads `CLAUDE.md` automatically at the start of every session, and because it's a symlink to `AGENTS.md`, the content is always in sync with Windsurf (`.windsurfrules` → symlink) and Copilot (`.github/copilot-instructions.md` → symlink).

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
| Claude Code | `CLAUDE.md` → `AGENTS.md` | Every session |
| Windsurf | `.windsurfrules` → `AGENTS.md` | Every conversation |
| Copilot | `.github/copilot-instructions.md` → `AGENTS.md` | Every chat interaction |

### When to edit `AGENTS.md`

- You add a new architectural pattern or convention
- You add a new package, service, or integration
- You want to prevent Claude from making a common mistake
- You change tooling (e.g., switch from Ruff to something else)

> **Note:** Edit `AGENTS.md` directly — never replace the symlinks with separate files.

---

## 2. Skills as Commands — Reusable Task Playbooks

**Directory:** `.agents/skills/`

In Claude Code, skills serve as both auto-discovered capabilities **and** explicit slash commands. Each skill in `.agents/skills/<name>/SKILL.md` is invocable as `/name`. This replaced the older `.claude/commands/` approach.

### Available Skills

| Command | Skill | Purpose |
|---|---|---|
| `/new-api-endpoint` | `.agents/skills/new-api-endpoint/SKILL.md` | Scaffold a new FastAPI route with schemas, auth, tests |
| `/new-connector` | `.agents/skills/new-connector/SKILL.md` | Add a new external integration (Slack, OneDrive, etc.) |
| `/release` | `.agents/skills/release/SKILL.md` | Prepare a release: version bump, changelog, release notes |
| `/db-migration` | `.agents/skills/db-migration/SKILL.md` | Generate and apply an Alembic migration |

### How to use

Type the skill name as a slash command in Claude Code:

```
/db-migration
```

Claude will read the `SKILL.md` and follow the steps interactively — asking you questions, writing code, and running commands. Claude also auto-discovers skills based on their `description` frontmatter.

### Skill format

Each skill is a `SKILL.md` file with YAML frontmatter:

```markdown
---
name: my-skill
description: What this skill does and when to use it.
---

# Title

## Steps

1. **Step one** — what Claude should do
2. **Step two** — next action
...
```

Skills support additional frontmatter fields like `context: fork` (run in subagent), `disable-model-invocation: true` (user-invoked only), and `allowed-tools`.

---

## 3. Skills vs Makefile — What's the Difference?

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

## 4. Creating New Skills

To add a new skill:

1. Create a directory: `.agents/skills/<skill-name>/`
2. Write a `SKILL.md` with YAML frontmatter (`name`, `description`) and numbered steps
3. Use the skill: `/<skill-name>` in Claude Code

### Tips for good skills

- **Be specific** about file paths, patterns to follow, and conventions
- **Reference existing files** as examples (e.g., "follow the pattern in `src/api/routes/documents.py`")
- **Include verification steps** (lint, test, build) at the end
- **Don't duplicate Makefile** — if a step is just a shell command, tell Claude to run the Make target instead
- Add optional `templates/`, `references/`, or `scripts/` subdirectories for supporting files

### Also update the other tools

When adding a new skill, create the matching files for the other AI assistants:
- Windsurf workflow: `.windsurf/workflows/<skill-name>.md` (uses YAML frontmatter)
- Copilot prompt: `.github/copilot/prompts/<skill-name>.prompt.md` (uses YAML frontmatter with `mode: agent`)

The step content should be identical; only the file format and location differ.

> **Note:** For project rules, no syncing is needed — `CLAUDE.md` is a symlink to `AGENTS.md`.

---

## Summary

```
AGENTS.md                               # Single source of truth for project rules
CLAUDE.md                               # symlink → AGENTS.md
.agents/skills/                         # Agent Skills (cross-agent, auto-discovered + /slash-commands)
  db-migration/SKILL.md                  # /db-migration
  new-api-endpoint/SKILL.md              # /new-api-endpoint
  new-connector/SKILL.md                 # /new-connector
  release/SKILL.md                       # /release
```

- **`AGENTS.md`** → What Claude should always know (via `CLAUDE.md` symlink)
- **Skills** → What Claude should do when asked (`/skill-name`) or auto-discovers
