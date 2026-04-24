# Claude Code AI Assistant Guide

This guide explains how the FinAgentX project is configured to work with **Anthropic Claude Code** (the agentic AI coding tool). If you've used Windsurf Cascade with `.windsurfrules` / workflows, this will feel familiar — the concepts map directly.

> **Note:** This project supports multiple AI coding assistants. See `docs/ai-coding-assistants.md` for the full picture. Claude Code, Windsurf, and GitHub Copilot specs are all kept in sync.

---

## Quick Reference

| What you want | How to do it |
|---|---|
| Always-on project rules | Edit `CLAUDE.md` (project memory) |
| Reusable multi-step task | Add a command in `.claude/commands/` |
| Teach Claude a new capability | Add a Skill in `.claude/skills/` |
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

> **Important:** When editing `CLAUDE.md`, also update `.windsurfrules` and `.github/copilot-instructions.md` to keep them in sync (and vice versa). The content should be identical except for tool-specific headers.

---

## 2. Custom Slash Commands — Reusable Task Playbooks

**Directory:** `.claude/commands/`

Custom slash commands are step-by-step instructions that Claude Code follows when you invoke them with `/project:command-name`. They're the equivalent of Windsurf workflows and Copilot prompt files.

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

## 3. Skills — Reusable Capability Bundles

**Directory:** `.claude/skills/` (project) or `~/.claude/skills/` (personal)

**Skills** are an official Claude Code feature — richer than simple commands. Each Skill is a directory containing a `SKILL.md` instruction file plus optional supporting files (templates, examples, scripts, reference docs).

> **Portability note:** The `SKILL.md` format Claude Code introduced is now an [open **Agent Skills** standard](https://agentskills.io) implemented natively by **GitHub Copilot** (`.github/skills/`) and **Windsurf Cascade** (`.windsurf/skills/`). A skill authored for Claude Code can be reused in Copilot and Windsurf with no modification — see `docs/ai-coding-assistants.md` for the cross-tool picture.

### How Skills differ from Commands

| | Custom Commands | Skills |
|---|---|---|
| **Location** | `.claude/commands/` | `.claude/skills/` or `~/.claude/skills/` |
| **Invocation** | Explicit: `/project:command-name` | Automatic: Claude discovers and uses them when relevant |
| **Structure** | Single Markdown file | Directory with `SKILL.md` + optional supporting files |
| **Purpose** | Step-by-step task playbook | Teach Claude a new capability or domain expertise |
| **Equivalent in other tools** | Windsurf workflows, Copilot prompts | **Windsurf Cascade Skills** (`.windsurf/skills/`) and **GitHub Copilot Agent Skills** (`.github/skills/`) — both implement the same [Agent Skills open standard](https://agentskills.io), so `SKILL.md` bundles are portable across all three tools |

### Skill directory structure

```
.claude/skills/<skill-name>/
  SKILL.md                    # Required — main instructions
  templates/                  # Optional — file templates for Claude to fill in
  examples/                   # Optional — example outputs showing expected format
  scripts/                    # Optional — scripts Claude can execute
  reference.md                # Optional — detailed reference documentation
```

### When to use a Skill vs a Command

| Use a... | When... |
|---|---|
| **Custom command** | You have a specific multi-step task (e.g., "scaffold an API endpoint") |
| **Skill** | You want to teach Claude a reusable capability with templates, examples, or scripts |

> **Note:** This project currently uses custom commands for its task playbooks. Skills can be added as needed for more complex capabilities.

---

## 4. Commands vs Makefile — What's the Difference?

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

## 5. Creating New Commands

To add a new custom command:

1. Create a file: `.claude/commands/<command-name>.md`
2. Write a title, description, and numbered steps for Claude to follow
3. Use the command: `/project:<command-name>`

### Tips for good commands

- **Be specific** about file paths, patterns to follow, and conventions
- **Reference existing files** as examples (e.g., "follow the pattern in `src/api/routes/documents.py`")
- **Include verification steps** (lint, test, build) at the end
- **Don't duplicate Makefile** — if a step is just a shell command, tell Claude to run the Make target instead

### Also update the other tools

When adding a new command, create the matching files for the other AI assistants:
- Windsurf workflow: `.windsurf/workflows/<command-name>.md` (uses YAML frontmatter)
- Copilot prompt: `.github/copilot/prompts/<command-name>.prompt.md` (uses YAML frontmatter with `mode: agent`)

The step content should be identical; only the file format and location differ.

---

## Summary

```
CLAUDE.md                               # Always-on project memory (like .windsurfrules)
.claude/
  commands/                             # Custom slash commands (task playbooks)
    new-api-endpoint.md                  # /project:new-api-endpoint
    new-connector.md                     # /project:new-connector
    release.md                           # /project:release
    db-migration.md                      # /project:db-migration
  skills/                               # Skills (capability bundles with SKILL.md)
    (project-specific skills go here)
```

- **`CLAUDE.md`** → What Claude should always know (project memory)
- **Custom commands** → What Claude should do when asked (task playbooks)
- **Skills** → What Claude can learn to do (reusable capabilities)
