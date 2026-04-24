# AI Coding Assistants — Comprehensive Reference Guide

> **Personal notes by Yasir** — Last updated: April 2026 (Skills: revised after GitHub & Windsurf adopted the Agent Skills open standard)
> Reference project: [FinAgentX](https://github.com/yasir-ysq/finagentx)

---

## Table of Contents

1. [The Big Picture](#the-big-picture)
2. [Official Terminology](#official-terminology)
3. [Project Rules — Always-On Context](#1-project-rules--always-on-context)
4. [Custom Commands / Workflows / Prompts](#2-custom-commands--workflows--prompts)
5. [Skills — Agent Skills Open Standard](#3-skills--agent-skills-open-standard)
6. [Memory & Persistence](#4-memory--persistence)
7. [Subagents — Claude Code Only](#5-subagents--claude-code-only)
8. [Feature Comparison Matrix](#feature-comparison-matrix)
9. [File Locations Cheat Sheet](#file-locations-cheat-sheet)
10. [Format Differences](#format-differences)
11. [How to Keep Everything in Sync](#how-to-keep-everything-in-sync)
12. [Other Tools (Cursor, Cody, Aider)](#other-tools)
13. [What I Used in FinAgentX](#what-i-used-in-finagentx)
14. [Tips & Best Practices](#tips--best-practices)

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

## Official Terminology

This is the **correct, official terminology** for each tool. Don't mix them up.

| Concept | Claude Code | Windsurf Cascade | GitHub Copilot |
|---|---|---|---|
| **Always-on project rules** | Project memory (`CLAUDE.md`) | Rules (`.windsurfrules`) | Custom instructions (`.github/copilot-instructions.md`) |
| **Reusable task playbooks** | Custom slash commands (`.claude/commands/`) | Workflows (`.windsurf/workflows/`) | Prompt files (`.github/copilot/prompts/`) |
| **Capability bundles** | **Agent Skills** (`.claude/skills/`) | **Cascade Skills** (`.windsurf/skills/`) | **Agent Skills** (`.github/skills/`) |
| **Cross-session memory** | Learned context + `CLAUDE.md` | Cascade Memories (database) | — (no equivalent) |
| **Delegated AI agents** | Subagents (`.claude/agents/`) | — | — |
| **Invoking a command** | `/project:command-name` | `/command-name` | `#prompt-name` |
| **Global user rules** | `~/.claude/CLAUDE.md` | Cascade Memories | VS Code settings |

### Key terminology traps

- **"Skills"** originated with **Claude Code / Anthropic** but is now an **open standard** ([agentskills.io](https://agentskills.io)) adopted by GitHub Copilot (as "Agent Skills") and Windsurf Cascade (as "Cascade Skills"). All three use the same `SKILL.md` format. Don't confuse Skills with workflows or prompt files — those are user-invoked playbooks, whereas Skills are auto-discovered capability bundles.
- **"Workflows"** is exclusively a **Windsurf** term. Claude Code calls them "custom commands."
- **"Prompt files"** is exclusively a **Copilot** term. Claude Code and Windsurf don't use this phrase.
- **"Rules"** in Windsurf means the `.windsurfrules` file. In Claude Code, the equivalent is called "project memory" (`CLAUDE.md`).
- **"Memories"** in Windsurf means the persistent database. Claude Code doesn't have a "memories" feature — it has "learned context" and `CLAUDE.md`.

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

## 2. Custom Commands / Workflows / Prompts

Step-by-step instructions the AI follows when you invoke them. Perfect for multi-step tasks that require judgment, code generation, and context awareness.

### Comparison

| | Claude Code | Windsurf | Copilot |
|---|---|---|---|
| **Official name** | Custom slash commands | Workflows | Prompt files |
| **Directory** | `.claude/commands/` | `.windsurf/workflows/` | `.github/copilot/prompts/` |
| **File extension** | `.md` | `.md` | `.prompt.md` |
| **Frontmatter** | None (plain Markdown) | YAML (`description`) | YAML (`description`, `mode`) |
| **Invocation** | `/project:name` | `/name` | `#name` in chat |
| **User-level commands** | `~/.claude/commands/` | N/A | N/A |
| **Variables / arguments** | `$ARGUMENTS` placeholder | N/A | N/A |
| **Auto-run annotation** | N/A | `// turbo` above a step | N/A |
| **Modes** | N/A | N/A | `agent`, `edit`, `ask` |

### Command format examples

**Claude Code** (`.claude/commands/new-api-endpoint.md`):
```markdown
# Add a New API Endpoint

Create a new FastAPI route for the $ARGUMENTS resource.

## Steps

1. **Create the route file** in `src/api/routes/`
2. **Register the router** in `src/api/main.py`
3. **Add Pydantic schemas** for request/response
4. **Run linting**: `make lint`
5. **Add tests** in `tests/`
```

**Windsurf** (`.windsurf/workflows/new-api-endpoint.md`):
```markdown
---
description: Scaffold a new FastAPI API endpoint with route, schemas, tests, and registration
---

# Add a New API Endpoint

## Steps

1. **Create the route file** in `src/api/routes/`
2. **Register the router** in `src/api/main.py`
3. **Add Pydantic schemas** for request/response
// turbo
4. **Run linting**: `make lint`
5. **Add tests** in `tests/`
```

**Copilot** (`.github/copilot/prompts/new-api-endpoint.prompt.md`):
```markdown
---
description: Scaffold a new FastAPI API endpoint with route, schemas, tests, and registration
mode: agent
---

# Add a New API Endpoint

## Steps

1. **Create the route file** in `src/api/routes/`
2. **Register the router** in `src/api/main.py`
3. **Add Pydantic schemas** for request/response
4. **Run linting**: `make lint`
5. **Add tests** in `tests/`
```

### When to use commands vs Makefile targets

| Use a... | When... |
|---|---|
| **Makefile target** | The steps are fixed shell commands that never change |
| **AI command** | The task requires reading code, making decisions, or generating new code |

They complement each other — AI commands often **call** Make targets as individual steps.

---

## 3. Skills — Agent Skills Open Standard

**Skills** were introduced by Anthropic for Claude Code and have since become an **open standard** ([agentskills.io](https://agentskills.io)) adopted natively by **GitHub Copilot** (as "Agent Skills") and **Windsurf Cascade** (as "Cascade Skills"). All three tools use the same `SKILL.md` format — a single skill authored once can be portable across all three.

Skills are **richer than commands** — each Skill is a directory containing a `SKILL.md` plus optional supporting files. Unlike user-invoked commands, Skills are **auto-discovered** and invoked by the agent when a task matches the skill's `description`.

### Platform support

| Platform | Feature name | Workspace path | Global path | Cross-agent paths also scanned |
|---|---|---|---|---|
| **Claude Code** | Agent Skills (original) | `.claude/skills/<name>/SKILL.md` | `~/.claude/skills/<name>/SKILL.md` | — |
| **GitHub Copilot** | Agent Skills | `.github/skills/`, `.claude/skills/`, `.agents/skills/` | `~/.copilot/skills/`, `~/.claude/skills/`, `~/.agents/skills/` | Additional dirs via `chat.agentSkillsLocations` |
| **Windsurf Cascade** | Cascade Skills | `.windsurf/skills/<name>/SKILL.md` | `~/.codeium/windsurf/skills/<name>/SKILL.md` | `.agents/skills/`, `~/.agents/skills/`, and `.claude/skills/` (when Claude config reading is enabled) |
| **Cursor** | — (no SKILL.md support yet) | Use `.cursor/rules/*.mdc` for rule-style guidance | User Rules in Settings | — |

> **Cross-agent tip:** Place a skill under `.agents/skills/<name>/SKILL.md` to have it discovered by **both** Copilot and Windsurf without duplication. Claude Code does not currently scan `.agents/skills/`, so symlink or copy into `.claude/skills/` if you also want Claude to see it.

### What makes Skills different from Commands

| | Custom Commands | Skills |
|---|---|---|
| **Structure** | Single `.md` file | Directory with `SKILL.md` + supporting files |
| **Invocation** | Explicit: `/project:name` | **Automatic**: Claude discovers and uses when relevant |
| **Purpose** | Step-by-step task playbook ("do this now") | Teach Claude a new capability ("know how to do this") |
| **Scope** | Project (`.claude/commands/`) | Project (`.claude/skills/`) or personal (`~/.claude/skills/`) |
| **Supports templates** | No | Yes — templates Claude fills in |
| **Supports examples** | No (inline only) | Yes — example outputs showing expected format |
| **Supports scripts** | No | Yes — executable scripts Claude can run |
| **Supports reference docs** | No | Yes — detailed reference material |
| **Equivalent in Windsurf** | Workflows | **Cascade Skills** (`.windsurf/skills/`) — same `SKILL.md` standard |
| **Equivalent in Copilot** | Prompt files | **Agent Skills** (`.github/skills/`) — same `SKILL.md` standard |

### Skill directory structure

```
.claude/skills/<skill-name>/
├── SKILL.md                    # Required — main instructions
├── templates/                  # Optional — file templates for Claude to fill in
│   └── component.tsx.template
├── examples/                   # Optional — example outputs
│   └── good-output.md
├── scripts/                    # Optional — scripts Claude can execute
│   └── validate.sh
└── reference.md                # Optional — detailed reference docs
```

### SKILL.md format

```markdown
# Your Skill Name

## Instructions
[Clear, step-by-step guidance for Claude to follow]

## Examples
[Concrete examples of using this Skill]
```

Required fields in `SKILL.md`:
- **`name`** — max 64 chars, lowercase, hyphens only, no XML tags
- **`description`** — what the Skill does AND when Claude should use it

### Types of Skills

| Type | Where | Shared? |
|---|---|---|
| **Personal** | `~/.claude/skills/` | No — only you |
| **Project** | `.claude/skills/` | Yes — via Git |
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
| Always-on project rules | ✅ `CLAUDE.md` | ✅ `.windsurfrules` | ✅ `.github/copilot-instructions.md` |
| Custom commands | ✅ `.claude/commands/` | ✅ `.windsurf/workflows/` | ✅ `.github/copilot/prompts/` |
| Skills / capability bundles (`SKILL.md` standard) | ✅ `.claude/skills/` | ✅ `.windsurf/skills/` | ✅ `.github/skills/` |
| Cross-session memory | ✅ (file-based) | ✅ (database) | ❌ |
| Global user-level rules | ✅ `~/.claude/CLAUDE.md` | ✅ Cascade Memories | ⚠️ VS Code settings only |
| Nested/scoped rules | ✅ `CLAUDE.md` in subdirs | ❌ | ❌ |
| Subagents | ✅ `.claude/agents/` | ❌ | ❌ |
| Auto-run commands | ❌ | ✅ `// turbo` | ❌ |
| Command arguments | ✅ `$ARGUMENTS` | ❌ | ❌ |
| Command modes | ❌ | ❌ | ✅ `agent`/`edit`/`ask` |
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

All three use plain Markdown. The only difference is the header comment:

| Tool | Header convention |
|---|---|
| Claude Code | `# Project — Rules for Claude Code` |
| Windsurf | `# Project — Rules for Cascade` |
| Copilot | `# Project — Rules for GitHub Copilot` |

### Command/workflow/prompt files

| Aspect | Claude Code | Windsurf | Copilot |
|---|---|---|---|
| **Frontmatter** | None | `description` | `description` + `mode` |
| **Extension** | `.md` | `.md` | `.prompt.md` |
| **Title** | `# Title` at top | `# Title` after frontmatter | `# Title` after frontmatter |
| **Steps** | Numbered Markdown list | Numbered Markdown list | Numbered Markdown list |
| **Auto-run** | N/A | `// turbo` above step | N/A |
| **Arguments** | `$ARGUMENTS` in body | N/A | N/A |

### Frontmatter examples

**Windsurf:**
```yaml
---
description: Short description shown in slash command list
---
```

**Copilot:**
```yaml
---
description: Short description shown when browsing prompts
mode: agent
---
```

**Claude Code:** No frontmatter — filename becomes the command name.

---

## How to Keep Everything in Sync

When you support multiple AI tools in the same project, the **content must stay identical** — only the format and location differ.

### Sync matrix

| When you change... | Also update... |
|---|---|
| `CLAUDE.md` | `.windsurfrules` + `.github/copilot-instructions.md` |
| `.windsurfrules` | `CLAUDE.md` + `.github/copilot-instructions.md` |
| `.github/copilot-instructions.md` | `CLAUDE.md` + `.windsurfrules` |
| `.claude/commands/<name>.md` | `.windsurf/workflows/<name>.md` + `.github/copilot/prompts/<name>.prompt.md` |
| `.windsurf/workflows/<name>.md` | `.claude/commands/<name>.md` + `.github/copilot/prompts/<name>.prompt.md` |
| `.github/copilot/prompts/<name>.prompt.md` | `.claude/commands/<name>.md` + `.windsurf/workflows/<name>.md` |
| `.claude/skills/<name>/SKILL.md` | `.windsurf/skills/<name>/SKILL.md` + `.github/skills/<name>/SKILL.md` — **or** place a single copy under `.agents/skills/<name>/SKILL.md` (discovered by both Copilot and Windsurf) |

### What doesn't need syncing

- **Subagents** (`.claude/agents/`) — Claude Code only
- **Cascade Memories** — Windsurf only, automatic
- **`// turbo` annotations** — Windsurf only, add to workflow files only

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

In the FinAgentX project I developed, I set up all three major AI coding assistants with equivalent configurations:

### Project rules (identical content across all three)

| Tool | File |
|---|---|
| Claude Code | `CLAUDE.md` |
| Windsurf | `.windsurfrules` |
| Copilot | `.github/copilot-instructions.md` |

Content includes: FastAPI architecture, Ruff code style, Alembic migrations, pydantic-settings patterns, Docker/Make conventions, Keycloak OAuth2 auth, and anti-patterns.

### Custom commands (4 task playbooks, synced across tools)

| Task | Claude Code | Windsurf | Copilot |
|---|---|---|---|
| New API endpoint | `/project:new-api-endpoint` | `/new-api-endpoint` | `#new-api-endpoint` |
| New connector | `/project:new-connector` | `/new-connector` | `#new-connector` |
| Prepare a release | `/project:release` | `/release` | `#release` |
| Database migration | `/project:db-migration` | `/db-migration` | `#db-migration` |

### Documentation

| Document | Purpose |
|---|---|
| `docs/ai-coding-assistants.md` | Overview of all three platforms with sync guide |
| `docs/claude-code-guide.md` | Detailed Claude Code setup (project memory, commands, Skills) |
| `docs/windsurf-guide.md` | Detailed Windsurf setup (rules, workflows, Cascade Memories) |
| `docs/copilot-guide.md` | Detailed Copilot setup (instructions, prompts, VS Code settings) |

### Key lessons learned

1. **Keep content identical** — the rules and command steps are the same; only format/location differ
2. **Skills are now cross-tool** — Claude Code, Copilot, and Windsurf all implement the same `SKILL.md` standard. Place shared skills under `.agents/skills/` for automatic pickup by Copilot and Windsurf.
3. **Windsurf Memories ≠ Skills** — they solve different problems (persistence vs capability)
4. **Copilot is the simplest** — no memory, no auto-run, just instructions + prompts
5. **`// turbo`** is Windsurf-only — it lets specific workflow steps auto-execute without approval

---

## Tips & Best Practices

### Writing effective project rules

1. **Be concise** — the AI reads this every session; don't make it 500 lines
2. **Use bullet points** — easier for the AI to parse than long paragraphs
3. **Include anti-patterns** — "Do NOT do X" is as valuable as "Do Y"
4. **Reference specific files** — "Follow the pattern in `src/api/routes/documents.py`"
5. **Update when conventions change** — stale rules are worse than no rules

### Writing effective commands/workflows/prompts

1. **Be specific about file paths** — "Create `src/api/routes/<name>.py`"
2. **Include verification steps** — "Run `make lint` and `make test`"
3. **Reference existing code** — "Follow the pattern in the existing route files"
4. **Don't duplicate Makefile** — if a step is just a shell command, tell the AI to run the Make target
5. **Keep steps numbered** — the AI follows them in order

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
║                    QUICK REFERENCE                              ║
╠══════════════════════════════════════════════════════════════════╣
║                                                                  ║
║  CLAUDE CODE                                                     ║
║  ├── CLAUDE.md              → project memory (always-on)         ║
║  ├── .claude/commands/      → /project:name (task playbooks)     ║
║  ├── .claude/skills/        → SKILL.md (capability bundles)      ║
║  └── .claude/agents/        → subagents (delegated AI)           ║
║                                                                  ║
║  WINDSURF CASCADE                                                ║
║  ├── .windsurfrules         → rules (always-on)                  ║
║  ├── .windsurf/workflows/   → /name (workflows)                  ║
║  ├── .windsurf/skills/      → SKILL.md (Cascade Skills)          ║
║  └── Cascade Memories       → automatic cross-session memory     ║
║                                                                  ║
║  GITHUB COPILOT                                                  ║
║  ├── .github/copilot-instructions.md → custom instructions       ║
║  ├── .github/copilot/prompts/       → #name (prompt files)       ║
║  └── .github/skills/                → SKILL.md (Agent Skills)    ║
║                                                                  ║
║  CROSS-AGENT (Copilot + Windsurf)                                ║
║  └── .agents/skills/        → SKILL.md (portable Agent Skills)   ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
```

---

*End of notes. Keep this updated as tools evolve — AI coding assistants are moving fast.*
