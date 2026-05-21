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

- **`AGENTS.md`** is a vendor-neutral open convention ([agents.md](https://agents.md)) — not a Claude/Windsurf/Copilot feature. Tools that read it natively (Codex, Cursor, Aider, Jules, Zed, …) pick it up directly; the rest follow symlinks. See [§ AGENTS.md](#agentsmd--single-source-of-truth-symlink-pattern).
- **"Skills"** originated with Anthropic but is now an open standard ([agentskills.io](https://agentskills.io)). All three tools use the same `SKILL.md` format and auto-discover from `.agents/skills/`. Skills are both auto-selected by the agent (via the `description` field) **and** invokable as `/skill-name`.
- **"Workflows"** (Windsurf), **"Prompt files"** (Copilot), and **"Custom slash commands"** (Claude Code) are all legacy per-tool playbook formats. In FinAgentX only Windsurf workflows survive — as ~5-line wrappers that delegate to the real skill in `.agents/skills/`.
- **"Rules"** (Windsurf) = **"Project memory"** (Claude Code) = **"Custom instructions"** (Copilot). All three filenames are symlinks to `AGENTS.md`.
- **"Memories"** in Windsurf is the persistent Cascade Memories database. Claude Code's equivalent is `CLAUDE.md` + learned context; Copilot has nothing equivalent.
- **Invocation prefix has converged on `/`**. Legacy prefixes (`#prompt-name`, `/project:command-name`) still work but skills are uniformly `/skill-name` everywhere.

### The minimum-friction setup (May 2026)

- **1×** `AGENTS.md` — symlinked from `CLAUDE.md`, `.windsurfrules`, `.github/copilot-instructions.md`
- **1×** `.agents/skills/` tree — real skill content, shared by all three tools
- **N×** thin `.windsurf/workflows/<name>.md` wrappers — one per skill that should be invokable as `/name` in Windsurf chat

---

## 1. Project Rules — Always-On Context

Read automatically every time the AI starts a conversation. Contains architecture rules, code conventions, anti-patterns — everything the AI needs to write code that matches your project style.

**Setup:** one `AGENTS.md`, three symlinks (see [§ AGENTS.md](#agentsmd--single-source-of-truth-symlink-pattern)). All three files are Markdown, free-form, committed to Git, no hard size limit (but be concise).

**Tool specifics:**
- **Claude Code** also supports nested `CLAUDE.md` files in subdirectories; all are merged at session start. Global rules go in `~/.claude/CLAUDE.md`.
- **Windsurf** has no nesting; use Cascade Memories for personal/global notes.
- **Copilot** has no nesting; global rules live in VS Code settings JSON.

**What to include:** architecture boundaries, code style (language version, linter, formatter), database/migration rules, secrets handling, Docker/CI conventions, testing requirements, anti-patterns.

**What to avoid:** long API docs (use a skill or reference file), frequently changing data, personal preferences that differ per team member.

---

## 2. Custom Commands / Workflows / Prompts — Mostly Legacy

Each tool had its own per-tool format for "reusable task playbooks". In 2026 these are mostly obsolete because skills double as slash commands:

| Tool | Legacy directory | Status |
|---|---|---|
| Claude Code | `.claude/commands/` | **Obsolete** — invokes skills as `/skill-name` directly. |
| GitHub Copilot | `.github/copilot/prompts/` | **Obsolete** — invokes skills as `/skill-name` directly. |
| Windsurf Cascade | `.windsurf/workflows/` | **Still needed** as a thin wrapper for explicit `/name` invocation (Windsurf doesn't yet expose `.agents/skills/` as slash commands directly). |

**Rule of thumb:** write content once in `.agents/skills/<name>/SKILL.md`; add a Windsurf wrapper only if you want `/name` invocation in Windsurf chat.

### Windsurf thin-wrapper format

FinAgentX example — `.windsurf/workflows/db-migration.md`:

```markdown
---
description: Create and run a database migration for the API or connectors
---

This workflow invokes the db-migration Agent Skill.

Steps:
1. Invoke the db-migration skill using the skill tool. The skill will guide you through
   determining the package, generating the migration, and applying it.
```

That's the whole file. All real instructions (steps, examples, anti-patterns, scripts, templates) live in `.agents/skills/db-migration/SKILL.md`.

<details>
<summary>Legacy per-tool formats (for reference — not used in FinAgentX)</summary>

**Claude Code** (`.claude/commands/<name>.md`) — plain Markdown, supports `$ARGUMENTS` substitution.

**Copilot** (`.github/copilot/prompts/<name>.prompt.md`) — frontmatter: `description`, `mode: agent`/`edit`/`ask`.

Both still work but are redundant if you have an equivalent `SKILL.md`.
</details>

### Skill vs Makefile target

Use a **Makefile target** for fixed shell commands. Use an **Agent Skill** when the task requires reading code, making decisions, or generating new code. Skills often call Make targets as individual steps.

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

- **Audit thoroughly** — skills can ship scripts and templates the agent will execute
- **Treat third-party skills like installing software** — only use trusted sources
- **External sources are risky** — skills that fetch data over the network can be compromised

### Best practices for writing Skills

- Keep `SKILL.md` focused; move detailed docs to `reference.md` alongside it
- Use **one level of file references** max (`SKILL.md` → `reference.md`, not deeper chains)
- For reference files >100 lines, include a table of contents at the top
- Include concrete examples showing expected output format

---

## 4. Memory & Persistence

How each tool remembers things across conversations.

| | Claude Code | Windsurf | Copilot |
|---|---|---|---|
| **Cross-session memory** | `CLAUDE.md` (file-based, manual) + learned context | Cascade Memories (auto + explicit, structured DB) | None |
| **Scope** | Per-project or global (`~/.claude/CLAUDE.md`); nested `CLAUDE.md` in subdirs is merged | Per-workspace + cross-workspace | N/A — put everything in `AGENTS.md` |
| **Management** | Edit `CLAUDE.md` manually | "Show / update / delete memories about X" in chat | N/A |

### Windsurf Cascade Memories

Unique to Windsurf — persistent across all conversations. Tagged, titled, workspace-associated; created either automatically or explicitly (`"Remember that we always use service accounts for production connectors"`). Manage via chat: "Show my memories about database conventions", "Delete the memory about using SQLite", etc.

### Claude Code `CLAUDE.md` scoping

Claude merges all applicable `CLAUDE.md` files at session start:

| Location | Scope |
|---|---|
| `~/.claude/CLAUDE.md` | Global (all projects) |
| `<repo>/CLAUDE.md` | Project-wide (in FinAgentX this is a symlink to `AGENTS.md`) |
| `<repo>/src/CLAUDE.md` | Subdirectory-scoped — useful for component-specific conventions |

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

Actual layout used in FinAgentX — minimum files, no per-tool duplication.

```
# ── Single source of truth (project rules) ──────────────────────
AGENTS.md                                # ← real file
CLAUDE.md                       → AGENTS.md      (symlink, Claude Code)
.windsurfrules                  → AGENTS.md      (symlink, Windsurf)
.github/copilot-instructions.md → ../AGENTS.md   (symlink, Copilot)

# ── Skills (real content, shared by all three tools) ────────────
.agents/skills/
  <skill-name>/
    SKILL.md                             # Required — main instructions
    templates/                           # Optional — file templates
    examples/                            # Optional — example outputs
    scripts/                             # Optional — executable scripts
    reference.md                         # Optional — detailed reference docs
  # Auto-discovered by Claude Code, Copilot, and Windsurf
  # Invokable as /skill-name in Claude Code and Copilot directly

# ── Windsurf-only thin wrappers (for explicit /name invocation) ──
.windsurf/workflows/
  <skill-name>.md                        # ~5 lines: frontmatter + "invoke the <name> skill"

# ── Optional / NOT used in FinAgentX ────────────────────────────
.claude/agents/<name>.md                 # Claude Code subagents (Claude only)
.claude/skills/  .windsurf/skills/  .github/skills/   # Legacy fallbacks (redundant)
.claude/commands/  .github/copilot/prompts/           # Legacy command formats (obsolete)

# ── User-global (outside the repo) ──────────────────────────────
~/.agents/skills/<name>/SKILL.md         # Personal skills, all tools
~/.claude/CLAUDE.md                      # Personal Claude rules
~/.claude/skills/  ~/.copilot/skills/  ~/.codeium/windsurf/skills/   # Personal tool-specific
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

FinAgentX uses the minimum-friction setup: one `AGENTS.md` + one `.agents/skills/` tree + a few thin Windsurf wrappers.

### 1. Project rules — one real file, three symlinks

Content (FastAPI architecture, Ruff style, Alembic migrations, pydantic-settings, Docker/Make, Keycloak OAuth2, anti-patterns) lives in `AGENTS.md`. `CLAUDE.md`, `.windsurfrules`, and `.github/copilot-instructions.md` are symlinks to it.

### 2. Skills — one tree, all three tools discover it

All skill content lives under `.agents/skills/<name>/SKILL.md`. Auto-discovered by all three tools for context; exposed as `/skill-name` in Claude Code & Copilot directly, in Windsurf via wrapper.

| Skill | Claude Code | Copilot | Windsurf |
|---|---|---|---|
| `new-api-endpoint`, `new-connector`, `release`, `db-migration` | `/skill-name` direct | `/skill-name` direct | `/skill-name` via wrapper |

### 3. Windsurf wrappers — one ~5-line file per skill

```
.windsurf/workflows/
  new-api-endpoint.md     # → invokes the new-api-endpoint skill
  new-connector.md        # → invokes the new-connector skill
  release.md              # → invokes the release skill
  db-migration.md         # → invokes the db-migration skill
```

Frontmatter + one paragraph; real content stays in the skill.

### Directories *not* used

`.claude/` (no commands, no skills, no agents), `.github/copilot/prompts/`, `.github/skills/`, `.windsurf/skills/` — all redundant given the `.agents/skills/` + symlink setup.

### Documentation

| Document | Purpose |
|---|---|
| `docs/ai-coding-assistants.md` | Cross-platform overview |
| `docs/claude-code-guide.md`, `docs/windsurf-guide.md`, `docs/copilot-guide.md` | Per-tool setup details |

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
