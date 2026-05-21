# GitHub Copilot AI Assistant Guide

This guide explains how the FinAgentX project is configured to work with **GitHub Copilot** in VS Code. If you've used Windsurf Cascade or Claude Code, this will feel familiar — the concepts map directly.

> **Note:** This project supports multiple AI coding assistants. Developers can use **GitHub Copilot**, **Windsurf Cascade**, or **Anthropic Claude Code** — all are configured with identical project rules and commands. See `docs/ai-coding-assistants.md` for the full picture.

---

## Quick Reference

| What you want | How to do it |
|---|---|
| Always-on project rules | Edit `AGENTS.md` (`.github/copilot-instructions.md` is a symlink) |
| Reusable multi-step task | Add a Skill in `.agents/skills/` (auto-discovered) |
| Teach Copilot a new capability | Add a Skill in `.agents/skills/` |
| Invoke a skill | Copilot auto-discovers skills when the task matches |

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

## 2. Skills as Commands — Auto-Discovered Task Playbooks

**Directory:** `.agents/skills/`

GitHub Copilot auto-discovers Agent Skills from `.agents/skills/` and makes them available as commands. This means **no separate `.github/copilot/prompts/` directory is needed** — the skills serve as both capability bundles and invokable task playbooks.

### Available Skills (auto-discovered)

| Skill | File | Purpose |
|---|---|---|
| `new-api-endpoint` | `.agents/skills/new-api-endpoint/SKILL.md` | Scaffold a new FastAPI route with schemas, auth, tests |
| `new-connector` | `.agents/skills/new-connector/SKILL.md` | Add a new external integration (Slack, OneDrive, etc.) |
| `release` | `.agents/skills/release/SKILL.md` | Prepare a release: version bump, changelog, release notes |
| `db-migration` | `.agents/skills/db-migration/SKILL.md` | Generate and apply an Alembic migration |

### How it works

Copilot reads the `description` field in each `SKILL.md` frontmatter and invokes the skill when:
- A task matches the skill's description (auto-discovery)
- You explicitly ask for a task matching the skill name

### Skill format

Each skill is a directory with a `SKILL.md` file:

```markdown
---
name: skill-name
description: When to use this skill
---

# Skill Title

## Steps

1. **Step one** — what Copilot should do
2. **Step two** — next action
...
```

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

### Skill = AI-guided procedure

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
| **Skill** | The task requires reading code, making decisions, or generating new code |

They complement each other — skills often **call** Make targets as part of their steps.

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

## 5. Additional Notes on Skills

For more details on the Agent Skills standard, skill directory structure, and how skills work across tools, see `docs/ai-coding-assistants.md`.

All tools automatically scan `.agents/skills/`. Tool-native paths (`.github/skills/`, `.claude/skills/`, `.windsurf/skills/`) also work but are **not needed** — use `.agents/skills/` to avoid duplication.

---

## 6. What Copilot Doesn't Have

Unlike Windsurf and Claude Code, GitHub Copilot does **not** have:

- **Persistent memory** — no cross-conversation memory database. The instructions file (via `AGENTS.md` symlink) is the only way to carry context.
- **Auto-run commands** — Copilot suggests terminal commands but doesn't execute them automatically (no equivalent of Windsurf's `// turbo` annotation).

---

## 7. Adding New Skills

To add a new skill that Copilot (and all other AI tools) will discover:

1. Create a directory: `.agents/skills/<name>/`
2. Create `SKILL.md` with YAML frontmatter (`name`, `description`) and step-by-step instructions
3. Copilot auto-discovers it — no additional configuration needed

### Also update Windsurf

Windsurf requires a thin wrapper workflow for slash command invocation:
- Create `.windsurf/workflows/<name>.md` with a `description` frontmatter and a brief delegation to the skill

> **Note:** For project rules, no syncing is needed — `.github/copilot-instructions.md` is a symlink to `AGENTS.md`.

---

## Summary

```
AGENTS.md                                # Single source of truth for project rules
.github/
  copilot-instructions.md                # symlink → ../AGENTS.md
.agents/skills/                          # Agent Skills (auto-discovered by Copilot)
  new-api-endpoint/SKILL.md
  new-connector/SKILL.md
  release/SKILL.md
  db-migration/SKILL.md
```

- **`AGENTS.md`** → What Copilot should always know (via `.github/copilot-instructions.md` symlink)
- **Skills** → What Copilot can do (auto-discovered from `.agents/skills/`)

> **Keeping in sync:** Project rules are automatic (symlinks). Skills live in `.agents/skills/` and are shared across all tools. When adding a new skill, also create a thin wrapper in `.windsurf/workflows/` for Windsurf slash command support. See `docs/ai-coding-assistants.md` for details.
