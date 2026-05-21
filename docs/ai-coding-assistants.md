# AI Coding Assistants in FinAgentX

This project supports **multiple AI coding assistants**. Developers are free to use whichever tool they prefer — the project provides consistent configuration via a single source of truth (`AGENTS.md`) and the open [Agent Skills standard](https://agentskills.io).

---

## Supported Platforms

| Platform | Project Rules | Custom Commands | Skills | Guide |
|---|---|---|---|---|
| **Windsurf Cascade** | `.windsurfrules` → symlink to `AGENTS.md` | `.windsurf/workflows/*.md` | `.agents/skills/<name>/SKILL.md` | `docs/windsurf-guide.md` |
| **Anthropic Claude Code** | `CLAUDE.md` → symlink to `AGENTS.md` | `.agents/skills/<name>/SKILL.md` (invoke via `/skill-name`) | `.agents/skills/<name>/SKILL.md` | `docs/claude-code-guide.md` |
| **GitHub Copilot** | `.github/copilot-instructions.md` → symlink to `AGENTS.md` | `.agents/skills/<name>/SKILL.md` (auto-discovered) | `.agents/skills/<name>/SKILL.md` | `docs/copilot-guide.md` |

All three platforms implement the same **[Agent Skills open standard](https://agentskills.io)** and automatically scan `.agents/skills/`. Project rules are maintained once in `AGENTS.md` and distributed via symlinks.

---

## Project Rules — Single Source of Truth

**`AGENTS.md`** at the repo root is the single, canonical project rules file. Tool-specific files are **symlinks**:

```
AGENTS.md                          ← Single source of truth
CLAUDE.md                          ← symlink → AGENTS.md
.windsurfrules                     ← symlink → AGENTS.md
.github/copilot-instructions.md    ← symlink → ../AGENTS.md
```

To update project rules, edit `AGENTS.md` — all tools pick up the change automatically.

> **No more sync burden.** Previously we maintained three separate copies. Now there is one file.

---

## How It Works

Each AI coding assistant has up to three types of configuration:

### 1. Project Rules (always-on context)

`AGENTS.md` at the repo root contains architecture rules, code conventions, database patterns, and anti-patterns. Each tool reads its own filename, which is a symlink back to `AGENTS.md`:

| Platform | File (symlink) | Loaded |
|---|---|---|
| Windsurf | `.windsurfrules` → `AGENTS.md` | Every conversation |
| Claude Code | `CLAUDE.md` → `AGENTS.md` | Every session |
| Copilot | `.github/copilot-instructions.md` → `AGENTS.md` | Every chat interaction |

### 2. Custom Commands (reusable task playbooks)

Step-by-step instructions the AI follows when you invoke a command. Claude Code uses skills (see below); Windsurf and Copilot still have native command formats:

| Task | Claude Code | Windsurf | Copilot |
|---|---|---|---|
| New API endpoint | `/new-api-endpoint` | `/new-api-endpoint` | `#new-api-endpoint` |
| New connector | `/new-connector` | `/new-connector` | `#new-connector` |
| Prepare a release | `/release` | `/release` | `#release` |
| Database migration | `/db-migration` | `/db-migration` | `#db-migration` |

Claude Code invokes skills from `.agents/skills/` directly. Windsurf and Copilot use their native formats (`.windsurf/workflows/`, `.github/copilot/prompts/`) plus auto-discover `.agents/skills/`.

### 3. Skills (Agent Skills open standard)

**Skills** are reusable capability bundles that teach the agent new abilities. Each Skill is a directory containing a `SKILL.md` instruction file plus optional templates, examples, scripts, and reference docs. The agent **auto-discovers** Skills when a task matches the Skill's `description` frontmatter.

All major tools implement the **[Agent Skills standard](https://agentskills.io)** and scan `.agents/skills/` automatically — so a single `SKILL.md` is portable across Claude Code, GitHub Copilot, and Windsurf Cascade with **no duplication**.

| Path | Discovered by |
|---|---|
| `.agents/skills/<name>/SKILL.md` | All tools (Claude Code, Copilot, Windsurf) |

Tool-native paths (`.claude/skills/`, `.github/skills/`, `.windsurf/skills/`) also work but are **not needed** — `.agents/skills/` is the recommended canonical location.

---

## Keeping Specs in Sync

### Project rules → nothing to sync

`AGENTS.md` is the single source. `CLAUDE.md`, `.windsurfrules`, and `.github/copilot-instructions.md` are symlinks. Edit `AGENTS.md` and you're done.

### Commands → minimal sync needed

Our Windsurf workflows (`.windsurf/workflows/`) use a **thin wrapper** pattern — each workflow delegates to the corresponding Agent Skill rather than duplicating its content. This means:

- When you update a **skill** (`.agents/skills/<name>/SKILL.md`), the workflows pick up the change automatically — no sync needed.
- Only update a workflow if the skill's **name or description** changes.

| When you change... | Also update... |
|---|---|
| `.agents/skills/<name>/SKILL.md` (content) | Nothing — workflows delegate to the skill |
| `.agents/skills/<name>/SKILL.md` (name/description) | `.windsurf/workflows/<name>.md` frontmatter description |
| Add a new skill | Create a matching `.windsurf/workflows/<name>.md` thin wrapper |

### Skills → nothing to sync

Skills live in `.agents/skills/<name>/SKILL.md` — all tools discover them automatically.

### Format differences

- **Agent Skills** (`.agents/skills/`) use `SKILL.md` with YAML frontmatter (`name`, `description`). Claude Code invokes these directly as `/skill-name`.
- **Windsurf workflows** use YAML frontmatter (`---\ndescription: ...\n---`) at the top
- **Copilot prompt files** use YAML frontmatter (`---\ndescription: ...\nmode: agent\n---`) and require the `.prompt.md` extension
- **Step content** should be identical across all three formats

---

## Adding a New Platform

If you want to add support for another AI tool (e.g., Cursor, Cody):

1. Create a symlink from the tool's expected rules filename to `AGENTS.md`
2. Create the tool's command directory and copy commands from `.agents/skills/` or `.windsurf/workflows/`
3. Skills in `.agents/skills/` are auto-discovered — no action needed if the tool supports the Agent Skills standard
4. Add a guide in `docs/<platform>-guide.md`
5. Update this file to list the new platform

---

## File Layout

```
AGENTS.md                                # Single source of truth — project rules
CLAUDE.md                                # symlink → AGENTS.md
.windsurfrules                           # symlink → AGENTS.md
.github/copilot-instructions.md          # symlink → ../AGENTS.md

.agents/skills/                          # Agent Skills (cross-agent, auto-discovered)
  <skill-name>/
    SKILL.md
    templates/
    references/

.windsurf/workflows/                     # Windsurf workflows (thin wrappers → slash commands)
  new-api-endpoint.md
  new-connector.md
  release.md
  db-migration.md

                                         # Note: .github/copilot/prompts/ not needed —
                                         # Copilot discovers skills from .agents/skills/ directly

docs/
  ai-coding-assistants.md                # This file — overview and sync guide
  windsurf-guide.md                      # Detailed Windsurf guide
  claude-code-guide.md                   # Detailed Claude Code guide
  copilot-guide.md                       # Detailed GitHub Copilot guide
```
