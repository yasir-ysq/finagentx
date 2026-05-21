# AI Coding Assistants — Comprehensive Reference Guide

> **Personal notes by Yasir** — Last updated: May 2026 (full pass: corrected Claude Code & Copilot now read `.agents/skills/` natively; only Windsurf still needs thin `/workflows/` wrappers; cleaned up file-locations cheat sheet)
> Reference project: [FinAgentX](https://github.com/yasir-ysq/finagentx)

---

## Table of Contents

1. [The Big Picture](#the-big-picture)
2. [`AGENTS.md` — Single Source of Truth (Symlink Pattern)](#agentsmd--single-source-of-truth-symlink-pattern)
3. [Official Terminology](#official-terminology)
4. [Project Rules — Always-On Context](#1-project-rules--always-on-context)
5. [Custom Commands / Workflows / Prompts — Mostly Legacy](#2-custom-commands--workflows--prompts--mostly-legacy)
6. [Skills — Agent Skills Open Standard](#3-skills--agent-skills-open-standard)
7. [Memory & Persistence](#4-memory--persistence)
8. [Subagents — Claude Code Only](#5-subagents--claude-code-only)
9. [Feature Comparison Matrix](#feature-comparison-matrix)
10. [File Locations Cheat Sheet](#file-locations-cheat-sheet)
11. [Format Differences](#format-differences)
12. [How to Keep Everything in Sync](#how-to-keep-everything-in-sync)
13. [Other Tools (Cursor, Cody, Aider)](#other-tools)
14. [What I Used in FinAgentX](#what-i-used-in-finagentx)
15. [Tips & Best Practices](#tips--best-practices)

---

## The Big Picture

Every modern AI coding assistant lets you customize how it behaves in your project. The concepts are the same across tools — only the naming and file formats differ:

```
┌─────────────────────────────────────────────────────────────────┐
│                    AI Coding Assistant                          │
│                                                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │ Project Rules │  │   Commands   │  │  Skills / Abilities  │  │
│  │ (always-on)   │  │ (on-demand)  │  │  (auto-discovered)   │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
│                                                                 │
│  ┌──────────────┐  ┌──────────────┐                            │
│  │   Memory /   │  │  Subagents   │                            │
│  │ Persistence  │  │ (delegated)  │                            │
│  └──────────────┘  └──────────────┘                            │
└─────────────────────────────────────────────────────────────────┘
```

Not every tool has every layer — the table below shows who has what.

---

## `AGENTS.md` — Single Source of Truth (Symlink Pattern)

Project rules are written **once** in `AGENTS.md` at the repo root. The vendor-specific filenames (`CLAUDE.md`, `.windsurfrules`, `.github/copilot-instructions.md`) are **symlinks** to it — already set up in FinAgentX. Edit `AGENTS.md` and every tool sees the change instantly; no sync needed.

[`AGENTS.md`](https://agents.md) is an emerging vendor-neutral open convention (adopted by OpenAI Codex, Cursor, Aider, Jules, Zed, and others). Tools that don't yet read it natively follow the symlink transparently.

```
AGENTS.md                                            ← real file
CLAUDE.md                       → AGENTS.md         (symlink)
.windsurfrules                  → AGENTS.md         (symlink)
.github/copilot-instructions.md → ../AGENTS.md      (symlink)
```

**Caveats:** Windows needs Developer Mode for symlinks (otherwise fall back to a pre-commit hook that copies `AGENTS.md` → the three filenames). GitHub's web UI renders symlinks as small text files containing the target path.

---

## Official Terminology

This is the **correct, official terminology** for each tool. Don't mix them up.

| Concept | Open / cross-tool | Claude Code | Windsurf Cascade | GitHub Copilot |
|---|---|---|---|---|
| **Always-on project rules** | `AGENTS.md` ([agents.md](https://agents.md) open convention) | Project memory (`CLAUDE.md`) | Rules (`.windsurfrules`) | Custom instructions (`.github/copilot-instructions.md`) |
| **Reusable task playbooks** | `.agents/skills/<name>/SKILL.md` | Reads `.agents/skills/` natively — no `.claude/commands/` needed | Reads `.agents/skills/` for context, **but** needs a thin wrapper in `.windsurf/workflows/<name>.md` for explicit `/name` invocation | Reads `.agents/skills/` natively — no `.github/copilot/prompts/` needed |
| **Capability bundles** | **Agent Skills** open standard ([agentskills.io](https://agentskills.io)) — `.agents/skills/<name>/SKILL.md` | Agent Skills — auto-discovers `.agents/skills/` (legacy fallback: `.claude/skills/`) | Cascade Skills — auto-discovers `.agents/skills/` (legacy fallback: `.windsurf/skills/`) | Agent Skills — auto-discovers `.agents/skills/` (legacy fallback: `.github/skills/`) |
| **Cross-session memory** | — | Learned context + `CLAUDE.md` | Cascade Memories (database) | — (no equivalent) |
| **Delegated AI agents** | — | Subagents (`.claude/agents/`) | — | — |
| **Invoking a skill / command** | `/skill-name` | `/skill-name` (auto-discovered from `.agents/skills/`) | `/workflow-name` (resolved via the thin wrapper in `.windsurf/workflows/`) | `/skill-name` (auto-discovered from `.agents/skills/`) |
| **Global user rules** | `~/.agents/skills/` (skills) | `~/.claude/CLAUDE.md` | Cascade Memories | VS Code settings |

### Key terminology traps

- **`AGENTS.md`** is a **vendor-neutral open convention** ([agents.md](https://agents.md)) — not a Claude/Windsurf/Copilot feature. Tools that natively read `AGENTS.md` (Codex, Cursor, Aider, Jules, Zed, …) pick it up directly. For tools that still expect a vendor-specific filename (Claude Code, Windsurf, Copilot), **symlink** `CLAUDE.md`, `.windsurfrules`, and `.github/copilot-instructions.md` to `AGENTS.md` rather than maintaining three copies. See [§ AGENTS.md — Single Source of Truth](#agentsmd--single-source-of-truth-symlink-pattern).
- **"Skills"** originated with **Claude Code / Anthropic** but is now an **open standard** ([agentskills.io](https://agentskills.io)) adopted by GitHub Copilot (as "Agent Skills") and Windsurf Cascade (as "Cascade Skills"). All three use the same `SKILL.md` format and all three auto-discover from `.agents/skills/`. Skills can be invoked explicitly as a slash command **and** are auto-selected by the agent when a task matches the skill's `description`.
- **"Workflows"** is exclusively a **Windsurf** term. In FinAgentX, the `.windsurf/workflows/<name>.md` files are *thin wrappers* (3–5 lines of frontmatter + a one-line "invoke the `<name>` skill" body). The real content lives in `.agents/skills/<name>/SKILL.md`. Wrappers exist only because Windsurf doesn't yet expose skills directly as slash commands.
- **"Prompt files"** is exclusively a **Copilot** term. They're no longer needed — Copilot now auto-discovers `.agents/skills/` and exposes each skill as `/skill-name`.
- **"Custom slash commands"** (`.claude/commands/`) is a Claude Code term. Also no longer needed — Claude Code auto-discovers `.agents/skills/` and invokes each skill as `/skill-name`.
- **"Rules"** in Windsurf means the `.windsurfrules` file. In Claude Code, the equivalent is called "project memory" (`CLAUDE.md`). The cross-tool open name is `AGENTS.md`.
- **"Memories"** in Windsurf means the persistent database. Claude Code doesn't have a "memories" feature — it has "learned context" and `CLAUDE.md`. Copilot has no equivalent.
- **Invocation prefix has converged on `/`**. The old `#prompt-name` (Copilot) and `/project:command-name` (Claude Code) prefixes still work for legacy files, but skills are uniformly `/skill-name` in all three tools.

### Important practical finding (May 2026)

- **Claude Code and GitHub Copilot** both auto-discover skills from `.agents/skills/<name>/SKILL.md` *and* expose each one as a `/skill-name` slash command directly — no wrapper files needed.
- **Windsurf Cascade** auto-discovers `.agents/skills/` for *context*, but to invoke a skill explicitly as `/name` you still need a tiny wrapper file under `.windsurf/workflows/<name>.md` that delegates to the skill. The wrapper is ~5 lines — see the [Custom Commands section](#2-custom-commands--workflows--prompts--mostly-legacy) for the exact format used in FinAgentX.
- The minimum-friction setup for multi-tool repos in 2026:
  - **1×** `AGENTS.md` (symlinked from `CLAUDE.md`, `.windsurfrules`, `.github/copilot-instructions.md`)
  - **1×** `.agents/skills/` tree (real content, shared by all three tools)
  - **N×** thin `.windsurf/workflows/<name>.md` wrappers (one per skill that should be invokable as `/name` in Windsurf)

---

## 1. Project Rules — Always-On Context

These files are read **automatically** every time the AI starts a conversation. They contain architecture rules, code conventions, database patterns, anti-patterns — everything the AI needs to write code that matches your project style.

### Comparison

| | Claude Code | Windsurf | Copilot |
|---|---|---|---|
| **File** | `CLAUDE.md` | `.windsurfrules` | `.github/copilot-instructions.md` |
| **Location** | Repo root | Repo root | `.github/` directory |
| **Format** | Markdown, free-form | Markdown, free-form | Markdown, free-form |
| **When loaded** | Every session start | Every conversation start | Every chat interaction |
| **Global user-level** | `~/.claude/CLAUDE.md` | N/A (use Cascade Memories) | VS Code settings JSON |
| **Nested/scoped** | Yes — `CLAUDE.md` in subdirectories | No | No |
| **Max size** | No hard limit (but be concise) | No hard limit | No hard limit |
| **Committed to Git** | Yes (should be) | Yes (should be) | Yes (should be) |

> **In practice**, make all three symlinks to a single `AGENTS.md`. See [§ AGENTS.md — Single Source of Truth](#agentsmd--single-source-of-truth-symlink-pattern).

### Content best practices

The content should be **identical** across all three files (only the headers differ). Include:

- **Architecture boundaries** — what packages exist, how they relate
- **Code style** — language version, linter, formatter, naming conventions
- **Database rules** — schema names, migration commands, ORM patterns
- **Secrets management** — how to handle API keys, env vars, Docker secrets
- **Docker / CI conventions** — how to build, test, deploy
- **Anti-patterns** — things the AI should never do
- **Testing requirements** — test framework, where tests go, how to run them

### What NOT to put in project rules

- Long API docs (use Skills or reference files instead)
- Frequently changing data (use dynamic sources)
- Personal preferences that differ between team members (use personal config)

---

## 2. Custom Commands / Workflows / Prompts — Mostly Legacy

Historically each tool had its own per-tool format for "reusable task playbooks":

| Tool | Legacy directory | Status in 2026 |
|---|---|---|
| Claude Code | `.claude/commands/` | **No longer needed** — Claude reads `.agents/skills/` directly and invokes each skill as `/skill-name`. |
| GitHub Copilot | `.github/copilot/prompts/` | **No longer needed** — Copilot reads `.agents/skills/` directly and invokes each skill as `/skill-name`. |
| Windsurf Cascade | `.windsurf/workflows/` | **Still needed**, but only as a thin wrapper (~5 lines) that points to the real skill in `.agents/skills/`. Windsurf doesn't yet expose `.agents/skills/` directly as `/name` slash commands. |

**Rule of thumb:** write the real content **once** in `.agents/skills/<name>/SKILL.md`, and add a thin Windsurf wrapper only if you want that skill invokable as `/name` inside Windsurf chat.

### Windsurf thin-wrapper format (the only one still in active use)

FinAgentX example — `.windsurf/workflows/db-migration.md`:

```markdown
---
description: Create and run a database migration for the API or connectors
---

This workflow invokes the db-migration Agent Skill to create and run database migrations.

Steps:

1. Invoke the db-migration skill using the skill tool. The skill will guide you through:
   - Determining which package the migration belongs to (API or connectors)
   - Generating the migration using make commands
   - Reviewing and applying the migration
```

That's the whole file. The actual steps, examples, anti-patterns, scripts, and templates all live in `.agents/skills/db-migration/SKILL.md`, which is read by Claude Code and Copilot directly and by Windsurf via this wrapper.

### Legacy formats (for reference only — not used in FinAgentX)

<details>
<summary>Click to expand legacy per-tool formats</summary>

**Claude Code legacy** (`.claude/commands/<name>.md`) — supersded by skills:
```markdown
# Add a New API Endpoint

Create a new FastAPI route for the $ARGUMENTS resource.

## Steps
1. Create the route file in `src/api/routes/`
2. Register the router in `src/api/main.py`
```

**Copilot legacy** (`.github/copilot/prompts/<name>.prompt.md`) — superseded by skills:
```markdown
---
description: Scaffold a new FastAPI API endpoint
mode: agent
---

# Add a New API Endpoint

## Steps
1. Create the route file in `src/api/routes/`
2. Register the router in `src/api/main.py`
```

Legacy formats still work; they're just redundant if you already have an equivalent `SKILL.md`.
</details>

### When to use a skill vs a Makefile target

| Use a... | When... |
|---|---|
| **Makefile target** | The steps are fixed shell commands that never change |
| **Agent Skill** (`.agents/skills/<name>/SKILL.md`) | The task requires reading code, making decisions, or generating new code |

They complement each other — skills often **call** Make targets as individual steps.

---

## 3. Skills — Agent Skills Open Standard

**Skills** were introduced by Anthropic for Claude Code and have since become an **open standard** ([agentskills.io](https://agentskills.io)) adopted natively by **GitHub Copilot** (as "Agent Skills") and **Windsurf Cascade** (as "Cascade Skills"). All three tools use the same `SKILL.md` format — a single skill authored once is portable across all three.

Skills are **richer than legacy commands** — each skill is a directory containing a `SKILL.md` plus optional supporting files. Skills are **both** auto-discovered by the agent (when a task matches the skill's `description`) **and** explicitly invokable as a slash command (`/skill-name` in Claude Code and Copilot directly; in Windsurf via a thin wrapper).

### Platform support

All three tools honor the open Agent Skills standard and auto-discover skills from `.agents/skills/<name>/SKILL.md`. The tool-specific paths (`.claude/skills/`, `.github/skills/`, `.windsurf/skills/`) are **legacy fallbacks** kept for backwards-compat — you don't need them if you use `.agents/skills/`.

| Platform | Open-standard path (primary, recommended) | Legacy tool-specific path (also scanned) | Global / personal paths |
|---|---|---|---|
| **Claude Code** | `.agents/skills/<name>/SKILL.md` | `.claude/skills/<name>/SKILL.md` | `~/.agents/skills/`, `~/.claude/skills/` |
| **GitHub Copilot** | `.agents/skills/<name>/SKILL.md` | `.github/skills/`, `.claude/skills/` | `~/.agents/skills/`, `~/.copilot/skills/`, `~/.claude/skills/` (extra dirs via `chat.agentSkillsLocations`) |
| **Windsurf Cascade** | `.agents/skills/<name>/SKILL.md` | `.windsurf/skills/`, `.claude/skills/` (when Claude config reading is enabled) | `~/.agents/skills/`, `~/.codeium/windsurf/skills/` |
| **Cursor** | — (no `SKILL.md` support yet) | Use `.cursor/rules/*.mdc` for rule-style guidance | User Rules in Settings |

> **Recommended:** put every skill under `.agents/skills/<name>/SKILL.md`. Claude Code, Copilot, and Windsurf all discover it natively — no duplication into `.claude/skills/`, `.github/skills/`, or `.windsurf/skills/`.
>
> **Windsurf-only caveat (slash-command surfacing, *not* discovery):** Windsurf auto-discovers `.agents/skills/` for context and lets the agent invoke skills via its internal `skill` tool. However, to make a skill **explicitly invokable as `/name`** from Windsurf chat, you currently need a thin `.windsurf/workflows/<name>.md` wrapper (~5 lines) that delegates to the skill. This is a UI/invocation limitation, not a discovery limitation — the skill itself is fully picked up. See [§ Custom Commands](#2-custom-commands--workflows--prompts--mostly-legacy).

### What makes Skills different from legacy Commands

| | Legacy custom commands | Skills |
|---|---|---|
| **Structure** | Single `.md` file | Directory with `SKILL.md` + optional supporting files |
| **Invocation** | Explicit only: `/project:name`, `/name`, `#name` | **Auto-discovered** by the agent **and** invokable as `/skill-name` |
| **Purpose** | Step-by-step playbook ("do this now") | Teach the agent a capability ("know how to do this") |
| **Scope** | Per-tool (`.claude/commands/` etc.) | Cross-tool (`.agents/skills/`) or personal (`~/.agents/skills/`) |
| **Supports templates** | No | Yes — templates the agent fills in |
| **Supports examples** | No (inline only) | Yes — example outputs showing expected format |
| **Supports scripts** | No | Yes — executable scripts the agent can run |
| **Supports reference docs** | No | Yes — detailed reference material |
| **Still needed in 2026?** | No (Claude Code & Copilot) / Yes as thin wrapper (Windsurf) | **Yes — the primary format** |

### Skill directory structure

```
.agents/skills/<skill-name>/
├── SKILL.md                    # Required — main instructions
├── templates/                  # Optional — file templates for the agent to fill in
│   └── component.tsx.template
├── examples/                   # Optional — example outputs
│   └── good-output.md
├── scripts/                    # Optional — scripts the agent can execute
│   └── validate.sh
└── reference.md                # Optional — detailed reference docs
```

### SKILL.md format

```markdown
---
name: your-skill-name
description: One-line summary of what this skill does AND when the agent should use it.
---

# Your Skill Name

## Instructions
[Clear, step-by-step guidance for the agent to follow]

## Examples
[Concrete examples of using this skill]
```

Required frontmatter fields:
- **`name`** — max 64 chars, lowercase, hyphens only, no XML tags
- **`description`** — what the skill does AND when the agent should use it (the agent uses this to decide whether to auto-invoke)

### Types of Skills

| Type | Where | Shared? |
|---|---|---|
| **Personal** | `~/.agents/skills/` (or `~/.claude/skills/`) | No — only you |
| **Project** | `.agents/skills/` | Yes — via Git, discovered by Claude Code, Copilot, and Windsurf |
| **Anthropic pre-built** | API / claude.ai | Yes — everyone |
| **Open-source** | [github.com/anthropics/skills](https://github.com/anthropics/skills) | Yes — installable |

### Pre-built Agent Skills (API / claude.ai)

Anthropic provides these pre-built Skills:

| Skill | Capability |
|---|---|
| **PowerPoint (pptx)** | Create presentations, edit slides |
| **Excel (xlsx)** | Create spreadsheets, analyze data, charts |
| **Word (docx)** | Create documents, edit content, format text |
| **PDF (pdf)** | Generate formatted PDF documents |
| **Claude API** | Up-to-date API reference for 8 languages |

### Security considerations for Skills

- **Audit thoroughly** — review all files in the Skill (SKILL.md, scripts, templates)
- **External sources are risky** — Skills that fetch external data can be compromised
- **Treat like installing software** — only use Skills from trusted sources
- **Tool misuse risk** — malicious Skills can invoke bash commands, file operations in harmful ways

### Best practices for writing Skills

- Keep `SKILL.md` focused — move detailed docs to separate reference files
- Use **one level of file references** max (SKILL.md → reference.md, not SKILL.md → a.md → b.md → c.md)
- For reference files >100 lines, include a table of contents at the top
- Include concrete examples showing expected output format

---

## 4. Memory & Persistence

How each tool remembers things across conversations.

| | Claude Code | Windsurf | Copilot |
|---|---|---|---|
| **Cross-session memory** | `CLAUDE.md` (manual) + learned context | Cascade Memories (automatic database) | None |
| **Memory storage** | File-based (`CLAUDE.md`) | Structured database (tagged, titled, workspace-associated) | N/A |
| **Memory creation** | Edit `CLAUDE.md` manually, or Claude may suggest edits | Automatic + explicit ("Remember that...") | N/A |
| **Memory retrieval** | Reads `CLAUDE.md` every session | Automatic retrieval when relevant | N/A |
| **Memory management** | Edit/delete in `CLAUDE.md` | Ask Cascade to show/update/delete | N/A |
| **Memory scope** | Per-project (`CLAUDE.md`) or global (`~/.claude/CLAUDE.md`) | Per-workspace + cross-workspace | N/A |
| **Workaround for no memory** | N/A | N/A | Put everything in `.github/copilot-instructions.md` |

### Windsurf Cascade Memories in detail

Cascade Memories are unique to Windsurf. They persist across all conversations automatically:

```
User: "Remember that we always use service accounts for production connectors"
Cascade: ✓ Saved to memory
```

Each memory is:
- **Tagged** with relevant topics
- **Titled** with a descriptive name
- **Associated** with one or more workspaces
- **Automatically retrieved** in future conversations when the context matches

You can manage them:
- "Show me my memories about database conventions"
- "Delete the memory about using SQLite" (if outdated)
- "Update the memory about our API auth to include the new OAuth2 flow"

### Claude Code `CLAUDE.md` scoping

Claude Code supports multiple `CLAUDE.md` files at different levels:

| Location | Scope | Example |
|---|---|---|
| `~/.claude/CLAUDE.md` | Global (all projects) | "I prefer tabs over spaces" |
| `<repo>/CLAUDE.md` | Project-wide | "This project uses Ruff, FastAPI, PostgreSQL" |
| `<repo>/src/CLAUDE.md` | Subdirectory only | "Routes in this directory follow X pattern" |

All applicable `CLAUDE.md` files are loaded and merged at session start.

---

## 5. Subagents — Claude Code Only

Claude Code supports **subagents** — specialized AI assistants with custom prompts and tool permissions. These are defined in `.claude/agents/`.

| Feature | Description |
|---|---|
| **Location** | `.claude/agents/<name>.md` |
| **Purpose** | Delegate specific tasks to a focused agent |
| **Tool permissions** | Can restrict which tools the subagent can use |
| **Custom prompt** | Each subagent has its own system prompt |

> **Note:** Windsurf and Copilot have no equivalent of subagents.

---

## Feature Comparison Matrix

| Feature | Claude Code | Windsurf | Copilot |
|---|---|---|---|
| Always-on project rules | ✅ `CLAUDE.md` (→ `AGENTS.md`) | ✅ `.windsurfrules` (→ `AGENTS.md`) | ✅ `.github/copilot-instructions.md` (→ `AGENTS.md`) |
| Slash-command invocation of skills | ✅ `/skill-name` directly from `.agents/skills/` | ⚠️ Needs thin wrapper in `.windsurf/workflows/<name>.md` | ✅ `/skill-name` directly from `.agents/skills/` |
| Skills / capability bundles (`SKILL.md` standard) | ✅ `.agents/skills/` (primary) | ✅ `.agents/skills/` (primary) | ✅ `.agents/skills/` (primary) |
| Cross-session memory | ✅ (file-based, via `CLAUDE.md`) | ✅ (database — Cascade Memories) | ❌ |
| Global user-level rules | ✅ `~/.claude/CLAUDE.md` | ✅ Cascade Memories | ⚠️ VS Code settings only |
| Nested/scoped rules | ✅ `CLAUDE.md` in subdirs | ❌ | ❌ |
| Subagents | ✅ `.claude/agents/` | ❌ | ❌ |
| Auto-run command steps | ❌ | ✅ `// turbo` | ❌ |
| Command arguments | ✅ `$ARGUMENTS` (in legacy `.claude/commands/`) | ❌ | ❌ |
| Command modes | ❌ | ❌ | ✅ `agent` / `edit` / `ask` |
| IDE integration | Terminal (CLI) | Windsurf IDE | VS Code / JetBrains |
| Underlying model | Claude (Anthropic) | Claude / GPT (configurable) | GPT-4o / Claude / Gemini |

---

## File Locations Cheat Sheet

```
# ── Claude Code ──────────────────────────────────────────
CLAUDE.md                          # Project memory (always-on rules)
~/.claude/CLAUDE.md                # Global user-level rules
.claude/
  commands/                        # Custom slash commands
    new-api-endpoint.md            #   → /project:new-api-endpoint
    db-migration.md                #   → /project:db-migration
  skills/                          # Agent Skills (capability bundles)
    <skill-name>/
      SKILL.md                     #   Required — main instructions
      templates/                   #   Optional — file templates
      examples/                    #   Optional — example outputs
      scripts/                     #   Optional — executable scripts
  agents/                          # Subagents (delegated AI)
    <agent-name>.md

# ── Windsurf Cascade ─────────────────────────────────────
.windsurfrules                     # Rules (always-on context)
.windsurf/
  workflows/                       # Workflows (slash commands)
    new-api-endpoint.md            #   → /new-api-endpoint
    db-migration.md                #   → /db-migration
  skills/                          # Cascade Skills (SKILL.md bundles)
    <skill-name>/SKILL.md
~/.codeium/windsurf/skills/        # Global (personal) Windsurf skills

# ── GitHub Copilot ───────────────────────────────────────
.github/
  copilot-instructions.md          # Custom instructions (always-on)
  copilot/
    prompts/                       # Prompt files (reusable tasks)
      new-api-endpoint.prompt.md   #   → #new-api-endpoint
      db-migration.prompt.md       #   → #db-migration
  skills/                          # Copilot Agent Skills (SKILL.md bundles)
    <skill-name>/SKILL.md
~/.copilot/skills/                 # Global (personal) Copilot skills

# ── Cross-agent (Copilot & Windsurf) ─────────────────────
.agents/skills/                    # Discovered by both Copilot & Windsurf
  <skill-name>/SKILL.md
```

---

## Format Differences

### Project rules files

All three are plain Markdown with identical content — in practice they're all symlinks to a single `AGENTS.md`. The file just needs a clear opening paragraph; no special header convention is required.

### Skill files (`.agents/skills/<name>/SKILL.md`)

One format, all three tools:

```markdown
---
name: db-migration
description: Create and run a database migration for the API or connectors. Use when SQLAlchemy models have been added or changed and an Alembic migration is needed.
---

# Database Migration

## Steps

1. Determine which package the migration belongs to ...
2. Generate the migration: `make db-migration m="..."`
3. Review the generated file ...
```

Required frontmatter: `name` (max 64 chars, lowercase, hyphens) and `description` (what + when to use it).

### Windsurf workflow wrapper (`.windsurf/workflows/<name>.md`)

```yaml
---
description: Short description shown in the slash-command list
---
```

Body is one short paragraph saying "invoke the `<name>` skill" — the real content lives in the skill.

### Legacy formats

| Format | Frontmatter | Extension | Notes |
|---|---|---|---|
| `.claude/commands/<name>.md` | None | `.md` | `$ARGUMENTS` substitution; superseded by skills |
| `.github/copilot/prompts/<name>.prompt.md` | `description`, `mode` | `.prompt.md` | `mode: agent`/`edit`/`ask`; superseded by skills |
| `.windsurf/workflows/<name>.md` (full body) | `description` | `.md` | `// turbo` to auto-run a step; in 2026 used only as a thin wrapper |

---

## How to Keep Everything in Sync

### Recommended setup: don't sync — symlink + colocate

In FinAgentX nothing needs manual syncing because of three structural choices:

1. **Project rules** — written once in `AGENTS.md`; `CLAUDE.md`, `.windsurfrules`, and `.github/copilot-instructions.md` are symlinks to it (see [§ AGENTS.md](#agentsmd--single-source-of-truth-symlink-pattern)).
2. **Skills** — written once under `.agents/skills/<name>/SKILL.md`. Claude Code and Copilot both discover and expose these as `/skill-name` directly. No copies under `.claude/skills/`, `.github/skills/`, or `.windsurf/skills/`.
3. **Windsurf slash-command wrappers** — each skill that should be invokable as `/name` in Windsurf gets a ~5-line `.windsurf/workflows/<name>.md` wrapper that delegates to the skill. The wrapper contains no real content, so there's nothing to keep in sync — only the skill itself changes.

### Legacy sync matrix (only if you can't use `.agents/skills/` or symlinks)

| When you change... | Also update... |
|---|---|
| `CLAUDE.md` (real file) | `.windsurfrules` + `.github/copilot-instructions.md` |
| `.windsurfrules` (real file) | `CLAUDE.md` + `.github/copilot-instructions.md` |
| `.github/copilot-instructions.md` (real file) | `CLAUDE.md` + `.windsurfrules` |
| `.claude/commands/<name>.md` | `.windsurf/workflows/<name>.md` + `.github/copilot/prompts/<name>.prompt.md` |
| `.claude/skills/<name>/SKILL.md` | `.windsurf/skills/<name>/SKILL.md` + `.github/skills/<name>/SKILL.md` — **or** just move to `.agents/skills/<name>/SKILL.md` (discovered by all three) |

For mixed-OS teams that can't use symlinks (Windows without Developer Mode), a pre-commit hook that copies `AGENTS.md` → the three tool-specific filenames is a reasonable fallback.

### What doesn't need syncing

- **Subagents** (`.claude/agents/`) — Claude Code only
- **Cascade Memories** — Windsurf only, automatic
- **`// turbo` annotations** — Windsurf workflows only

---

## Other Tools

### Cursor

| Feature | Cursor |
|---|---|
| **Project rules** | `.cursorrules` (repo root) or **Rules for AI** in settings |
| **Custom commands** | **Notepads** — reusable context snippets (not task playbooks) |
| **Memory** | Per-conversation context (no cross-session) |
| **IDE** | Cursor (VS Code fork) |
| **Models** | GPT-4o, Claude, and others |

### Sourcegraph Cody

| Feature | Cody |
|---|---|
| **Project rules** | `.cody/cody.json` |
| **Custom commands** | `.cody/commands.json` — custom chat commands |
| **Memory** | Context from codebase indexing |
| **IDE** | VS Code extension, JetBrains, web |
| **Models** | Claude, GPT, Gemini, local |

### Aider

| Feature | Aider |
|---|---|
| **Project rules** | `.aider.conf.yml` or `CONVENTIONS.md` |
| **Custom commands** | N/A |
| **Memory** | Chat history in `.aider.chat.history.md` |
| **IDE** | Terminal (CLI only) |
| **Models** | Any OpenAI-compatible model |

---

## What I Used in FinAgentX

FinAgentX uses the **minimum-friction setup**: one `AGENTS.md` + one `.agents/skills/` tree + a few thin Windsurf wrappers. Nothing else is duplicated.

### 1. Project rules — one real file, three symlinks

| Tool | File on disk | Resolves to |
|---|---|---|
| (open standard) | `AGENTS.md` | — (the real file) |
| Claude Code | `CLAUDE.md` | → `AGENTS.md` (symlink) |
| Windsurf | `.windsurfrules` | → `AGENTS.md` (symlink) |
| Copilot | `.github/copilot-instructions.md` | → `../AGENTS.md` (symlink) |

Content: FastAPI architecture, Ruff code style, Alembic migrations, pydantic-settings patterns, Docker/Make conventions, Keycloak OAuth2 auth, anti-patterns.

### 2. Skills — one tree, all three tools discover it

All skills live under `.agents/skills/<name>/SKILL.md`. The same `SKILL.md` is auto-discovered for context **and** (in Claude Code & Copilot) exposed as a `/skill-name` slash command directly.

| Skill | `/skill-name` in Claude Code | `/skill-name` in Copilot | `/skill-name` in Windsurf |
|---|---|---|---|
| `.agents/skills/new-api-endpoint/SKILL.md` | direct | direct | via wrapper |
| `.agents/skills/new-connector/SKILL.md`    | direct | direct | via wrapper |
| `.agents/skills/release/SKILL.md`          | direct | direct | via wrapper |
| `.agents/skills/db-migration/SKILL.md`     | direct | direct | via wrapper |

### 3. Windsurf wrappers — one ~5-line file per skill

Because Windsurf doesn't yet expose `.agents/skills/` directly as slash commands, FinAgentX includes a thin wrapper per skill:

```
.windsurf/workflows/
  new-api-endpoint.md     # → invokes the new-api-endpoint skill
  new-connector.md        # → invokes the new-connector skill
  release.md              # → invokes the release skill
  db-migration.md         # → invokes the db-migration skill
```

Each wrapper is frontmatter + one paragraph; the real content lives in the skill. See the [Custom Commands section](#2-custom-commands--workflows--prompts--mostly-legacy) for the exact format.

### Directories *not* used in FinAgentX

- `.claude/` — doesn't exist; Claude Code reads `CLAUDE.md` (symlink) + `.agents/skills/` directly
- `.claude/commands/` — obsolete; Claude invokes skills as `/skill-name`
- `.claude/skills/` — redundant; covered by `.agents/skills/`
- `.github/copilot/prompts/` — obsolete; Copilot invokes skills as `/skill-name`
- `.github/skills/` — redundant; covered by `.agents/skills/`
- `.windsurf/skills/` — redundant; covered by `.agents/skills/`

### Documentation

| Document | Purpose |
|---|---|
| `docs/ai-coding-assistants.md` | Overview of all three platforms with sync guide |
| `docs/claude-code-guide.md` | Detailed Claude Code setup |
| `docs/windsurf-guide.md` | Detailed Windsurf setup (including the workflow-wrapper pattern) |
| `docs/copilot-guide.md` | Detailed Copilot setup |

### Key lessons learned

1. **Symlink `AGENTS.md` instead of maintaining three copies** — `CLAUDE.md`, `.windsurfrules`, and `.github/copilot-instructions.md` all point to a single real file. No pre-commit sync hook needed.
2. **Put real skill content under `.agents/skills/`** — Claude Code, Copilot, and Windsurf all discover from this directory. Tool-specific skill dirs are redundant.
3. **Claude Code & Copilot expose skills as `/skill-name` directly** — no `.claude/commands/` or `.github/copilot/prompts/` files needed.
4. **Windsurf is the one exception** — it needs a tiny `.windsurf/workflows/<name>.md` wrapper per skill for explicit slash-command invocation. The wrapper has no real content, so it's not a sync burden.
5. **Windsurf Memories ≠ Skills** — different purpose (persistence vs capability).
6. **`// turbo`** is Windsurf-only — lets specific workflow steps auto-execute without approval.

---

## Tips & Best Practices

### Writing effective project rules

1. **Be concise** — the AI reads this every session; don't make it 500 lines
2. **Use bullet points** — easier for the AI to parse than long paragraphs
3. **Include anti-patterns** — "Do NOT do X" is as valuable as "Do Y"
4. **Reference specific files** — "Follow the pattern in `src/api/routes/documents.py`"
5. **Update when conventions change** — stale rules are worse than no rules

### Writing effective skills (and Windsurf wrappers)

1. **Be specific about file paths** — "Create `src/api/routes/<name>.py`"
2. **Include verification steps** — "Run `make lint` and `make test`"
3. **Reference existing code** — "Follow the pattern in the existing route files"
4. **Don't duplicate the Makefile** — if a step is just a shell command, tell the agent to run the Make target
5. **Keep skill steps numbered** — the agent follows them in order
6. **Keep Windsurf wrappers thin** — frontmatter + one line that delegates to the skill; never duplicate the skill body

### Choosing the right tool for the job

| Situation | Best tool |
|---|---|
| Quick inline code completion | Copilot (fastest, always-on) |
| Multi-step refactoring with judgment | Claude Code or Windsurf |
| Remembering project context across sessions | Windsurf (Cascade Memories) |
| Teaching the AI new capabilities | Any — use Agent Skills (`SKILL.md`), portable across Claude Code, Copilot, and Windsurf |
| Delegating to specialized sub-tasks | Claude Code (Subagents) |
| Auto-running safe commands in workflows | Windsurf (`// turbo`) |
| Working in VS Code | Copilot or Windsurf |
| Working in terminal | Claude Code |

### Security reminders

- **Never put secrets** in project rules, commands, or skills files — they're committed to Git
- **Audit third-party Skills** thoroughly before using them
- **Treat Skills like installing software** — they can execute scripts and access files
- **`.env` files should be gitignored** — reference them in rules but don't include actual values

---

## Quick Reference Card

```
╔══════════════════════════════════════════════════════════════════╗
║                    QUICK REFERENCE (2026 minimum-friction)     ║
╠══════════════════════════════════════════════════════════════════╣
║                                                                  ║
║  SINGLE SOURCE OF TRUTH                                          ║
║  AGENTS.md                            ← real file               ║
║  ├── CLAUDE.md                       → AGENTS.md     (symlink)   ║
║  ├── .windsurfrules                  → AGENTS.md     (symlink)   ║
║  └── .github/copilot-instructions.md → ../AGENTS.md  (symlink)   ║
║                                                                  ║
║  SKILLS (one tree, all three tools)                              ║
║  .agents/skills/<name>/SKILL.md  ← real content                  ║
║    • Claude Code:  /skill-name  (direct)                         ║
║    • Copilot:      /skill-name  (direct)                         ║
║    • Windsurf:     /skill-name  (via thin wrapper below)         ║
║                                                                  ║
║  WINDSURF SLASH-COMMAND WRAPPERS (~5 lines each)                 ║
║  .windsurf/workflows/<name>.md   → invokes .agents/skills/<name> ║
║                                                                  ║
║  CLAUDE-CODE-ONLY EXTRAS                                         ║
║  .claude/agents/<name>.md        ← subagents (delegated AI)      ║
║  ~/.claude/CLAUDE.md             ← personal Claude rules         ║
║                                                                  ║
║  WINDSURF-ONLY EXTRA                                             ║
║  Cascade Memories                ← automatic cross-session DB    ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
```

---

*End of notes. Keep this updated as tools evolve — AI coding assistants are moving fast.*
