# AI Coding Assistants in FinAgentX

This project supports **multiple AI coding assistants**. Developers are free to use whichever tool they prefer — the project provides equivalent configuration for each so that AI assistance is consistent regardless of the tool.

---

## Supported Platforms

| Platform | Project Rules | Custom Commands | Skills / Capabilities | Guide |
|---|---|---|---|---|
| **Windsurf Cascade** | `.windsurfrules` | `.windsurf/workflows/*.md` | `.windsurf/skills/<name>/SKILL.md` (Cascade Skills) | `docs/windsurf-guide.md` |
| **Anthropic Claude Code** | `CLAUDE.md` | `.claude/commands/*.md` | `.claude/skills/<name>/SKILL.md` (Agent Skills) | `docs/claude-code-guide.md` |
| **GitHub Copilot** | `.github/copilot-instructions.md` | `.github/copilot/prompts/*.prompt.md` | `.github/skills/<name>/SKILL.md` (Agent Skills) | `docs/copilot-guide.md` |

All three platforms now implement the same **[Agent Skills open standard](https://agentskills.io)** (`SKILL.md` with YAML frontmatter + instructions). Skills authored for one tool are portable to the others.

All platforms are configured with **identical project rules and commands**. Use whichever tool your IDE supports or you prefer.

---

## Comparison
| Tool              | Skills / Capability Bundles               | Project-Scoped Path (Recommended for teams)                          | Personal/Global Path                                      | Notes |
|-------------------|-------------------------------------------|-----------------------------------------------------------------------|-----------------------------------------------------------|-------|
| **Claude Code**   | **Agent Skills** (original)              | `.claude/skills/<skill-name>/SKILL.md`                               | `~/.claude/skills/<skill-name>/SKILL.md`                 | Each skill lives in its own folder with a `SKILL.md` file (YAML frontmatter + instructions). Auto-discovered by Claude. |
| **GitHub Copilot**| **Agent Skills**                         | `.github/skills/<skill-name>/SKILL.md`<br>or `.claude/skills/<skill-name>/SKILL.md` | `~/.copilot/skills/<skill-name>/SKILL.md`<br>or `~/.claude/skills/<skill-name>/SKILL.md` | Fully compatible with Claude's `SKILL.md` format. Also supports `.github/copilot-instructions.md` for general rules. |
| **Windsurf** (Codeium) | **Cascade Skills** + **Memories / Rules** | `.windsurf/skills/<skill-name>/SKILL.md`<br>or `.windsurf/rules/*.md` (for rules) | `~/.codeium/windsurf/skills/<skill-name>/SKILL.md`<br>or global rules via UI | Supports `SKILL.md` for skills. Rules/Memories are often configured via UI or in `.windsurf/rules/` (markdown files). `AGENTS.md` can also be used at repo root for agent behavior. |
| **Cursor**        | **Composer** + **Rules** (no `SKILL.md` yet) | `.cursor/rules/<rule-name>.md`<br>(or `.mdc` files)<br>Legacy: `.cursorrules` at repo root | User/global Rules (configured in Cursor Settings > Rules) | Modern approach uses the `.cursor/rules/` folder with individual markdown files. Legacy single `.cursorrules` file still works but folder is preferred for modularity. |

> **Cross-agent portability:** Place a skill under `.agents/skills/<skill-name>/SKILL.md` to have it discovered automatically by **both GitHub Copilot and Windsurf Cascade** without duplication — this is the recommended location when you want a single `SKILL.md` shared across tools. Claude Code does not yet scan `.agents/skills/`, so either symlink or keep a copy under `.claude/skills/` if you also want Claude to see it.

---

## How It Works

Each AI coding assistant has up to three types of configuration:

### 1. Project Rules (always-on context)

A file at the repo root that the AI reads automatically on every session. It contains architecture rules, code conventions, database patterns, and anti-patterns — everything the AI needs to write code that matches the project style.

| Platform | File | Loaded |
|---|---|---|
| Windsurf | `.windsurfrules` | Every conversation |
| Claude Code | `CLAUDE.md` | Every session |
| Copilot | `.github/copilot-instructions.md` | Every chat interaction |

### 2. Custom Commands (reusable task playbooks)

Step-by-step instructions the AI follows when you invoke a command. These handle multi-step tasks like scaffolding a new API endpoint or preparing a release — tasks that require the AI to read code, make decisions, and generate new files.

| Task | Windsurf | Claude Code | Copilot |
|---|---|---|---|
| New API endpoint | `/new-api-endpoint` | `/project:new-api-endpoint` | `#new-api-endpoint` |
| New connector | `/new-connector` | `/project:new-connector` | `#new-connector` |
| Prepare a release | `/release` | `/project:release` | `#release` |
| Database migration | `/db-migration` | `/project:db-migration` | `#db-migration` |

### 3. Skills (Agent Skills open standard)

**Skills** are reusable capability bundles that teach the agent new abilities. Unlike commands (step-by-step playbooks the user invokes), Skills are richer: each Skill is a directory containing a `SKILL.md` instruction file plus optional templates, examples, scripts, and reference docs. The agent **auto-discovers** Skills and uses them when a task matches the Skill's `description` frontmatter — no slash command required.

Claude Code introduced the format; GitHub Copilot and Windsurf Cascade both adopted the same **[Agent Skills standard](https://agentskills.io)**, so a single `SKILL.md` is portable across all three tools.

| Platform | Project (committed) | Personal (global) | Also discovered |
|---|---|---|---|
| **Claude Code** | `.claude/skills/<name>/SKILL.md` | `~/.claude/skills/<name>/SKILL.md` | — |
| **GitHub Copilot** | `.github/skills/`, `.claude/skills/`, `.agents/skills/` | `~/.copilot/skills/`, `~/.claude/skills/`, `~/.agents/skills/` | Configurable via `chat.agentSkillsLocations` |
| **Windsurf Cascade** | `.windsurf/skills/<name>/SKILL.md` | `~/.codeium/windsurf/skills/<name>/SKILL.md` | `.agents/skills/`, `~/.agents/skills/`, and `.claude/skills/` (when Claude config reading is enabled) |

> **Cross-agent tip:** For maximum portability, author skills under `.agents/skills/<name>/SKILL.md` — both Copilot and Windsurf discover this path automatically. Cursor does **not** yet implement the Agent Skills standard; use `.cursor/rules/*.mdc` for rule-style guidance there.

---

## Keeping Specs in Sync

The project rules and command content are **identical** between platforms — only the file locations and formatting differ. When updating one, always update the other:

| When you change... | Also update... |
|---|---|
| `.windsurfrules` | `CLAUDE.md` and `.github/copilot-instructions.md` |
| `CLAUDE.md` | `.windsurfrules` and `.github/copilot-instructions.md` |
| `.github/copilot-instructions.md` | `.windsurfrules` and `CLAUDE.md` |
| `.windsurf/workflows/<name>.md` | `.claude/commands/<name>.md` and `.github/copilot/prompts/<name>.prompt.md` |
| `.claude/commands/<name>.md` | `.windsurf/workflows/<name>.md` and `.github/copilot/prompts/<name>.prompt.md` |
| `.github/copilot/prompts/<name>.prompt.md` | `.windsurf/workflows/<name>.md` and `.claude/commands/<name>.md` |
| `.claude/skills/<name>/SKILL.md` | `.windsurf/skills/<name>/SKILL.md` and `.github/skills/<name>/SKILL.md` (or place a single copy under `.agents/skills/<name>/SKILL.md` for cross-agent discovery) |

### Format differences

- **Windsurf workflows** use YAML frontmatter (`---\ndescription: ...\n---`) at the top
- **Claude Code commands** use a plain Markdown title and description (no frontmatter)
- **Agent Skills** (Claude Code, Copilot, Windsurf) use a `SKILL.md` file with YAML frontmatter (`name`, `description`) plus instructions in the body, and optional supporting files (templates, examples, scripts)
- **Copilot prompt files** use YAML frontmatter (`---\ndescription: ...\nmode: agent\n---`) and require the `.prompt.md` extension
- **Command/workflow/prompt step content** should be identical across all three platforms

---

## Adding a New Platform

If you want to add support for another AI tool (e.g., Cursor, Cody):

1. Create the platform's project rules file at the repo root (check the tool's docs for the expected filename)
2. Copy the content from `.windsurfrules` or `CLAUDE.md`
3. Create the platform's command directory and copy commands from `.claude/commands/` or `.windsurf/workflows/`
4. Add a guide in `docs/<platform>-guide.md`
5. Update this file to list the new platform

---

## File Layout

```
.windsurfrules                           # Windsurf project rules
CLAUDE.md                                # Claude Code project rules ("project memory")
.github/copilot-instructions.md          # GitHub Copilot custom instructions

.windsurf/workflows/                     # Windsurf workflows (slash commands)
  new-api-endpoint.md
  new-connector.md
  release.md
  db-migration.md

.claude/commands/                        # Claude Code custom slash commands
  new-api-endpoint.md
  new-connector.md
  release.md
  db-migration.md

.claude/skills/                          # Claude Code Agent Skills (SKILL.md bundles)
.windsurf/skills/                        # Windsurf Cascade Skills (SKILL.md bundles)
.github/skills/                          # GitHub Copilot Agent Skills (SKILL.md bundles)
.agents/skills/                          # (optional) cross-agent Skills discovered by Copilot & Windsurf

.github/copilot/prompts/                 # GitHub Copilot prompt files
  new-api-endpoint.prompt.md
  new-connector.prompt.md
  release.prompt.md
  db-migration.prompt.md

docs/
  ai-coding-assistants.md                # This file — overview and sync guide
  windsurf-guide.md                      # Detailed Windsurf guide
  claude-code-guide.md                   # Detailed Claude Code guide
  copilot-guide.md                       # Detailed GitHub Copilot guide
```
