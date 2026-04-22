# AI Coding Assistants in FinAgentX

This project supports **multiple AI coding assistants**. Developers are free to use whichever tool they prefer — the project provides equivalent configuration for each so that AI assistance is consistent regardless of the tool.

---

## Supported Platforms

| Platform | Project Rules | Custom Commands | Guide |
|---|---|---|---|
| **Windsurf Cascade** | `.windsurfrules` | `.windsurf/workflows/*.md` | `docs/windsurf-guide.md` |
| **Anthropic Claude Code** | `CLAUDE.md` | `.claude/commands/*.md` | `docs/claude-code-guide.md` |

Both platforms are configured with **identical project rules and commands**. Use whichever tool your IDE supports or you prefer.

---

## How It Works

Each AI coding assistant has two types of configuration:

### 1. Project Rules (always-on context)

A file at the repo root that the AI reads automatically on every session. It contains architecture rules, code conventions, database patterns, and anti-patterns — everything the AI needs to write code that matches the project style.

| Platform | File | Loaded |
|---|---|---|
| Windsurf | `.windsurfrules` | Every conversation |
| Claude Code | `CLAUDE.md` | Every session |

### 2. Custom Commands (reusable task playbooks)

Step-by-step instructions the AI follows when you invoke a command. These handle multi-step tasks like scaffolding a new API endpoint or preparing a release — tasks that require the AI to read code, make decisions, and generate new files.

| Task | Windsurf | Claude Code |
|---|---|---|
| New API endpoint | `/new-api-endpoint` | `/project:new-api-endpoint` |
| New connector | `/new-connector` | `/project:new-connector` |
| Prepare a release | `/release` | `/project:release` |
| Database migration | `/db-migration` | `/project:db-migration` |

---

## Keeping Specs in Sync

The project rules and command content are **identical** between platforms — only the file locations and formatting differ. When updating one, always update the other:

| When you change... | Also update... |
|---|---|
| `.windsurfrules` | `CLAUDE.md` |
| `CLAUDE.md` | `.windsurfrules` |
| `.windsurf/workflows/<name>.md` | `.claude/commands/<name>.md` |
| `.claude/commands/<name>.md` | `.windsurf/workflows/<name>.md` |

### Format differences

- **Windsurf workflows** use YAML frontmatter (`---\ndescription: ...\n---`) at the top
- **Claude Code commands** use a plain Markdown title and description (no frontmatter)
- **Step content** should be identical between the two

---

## Adding a New Platform

If you want to add support for another AI tool (e.g., GitHub Copilot, Cursor, Cody):

1. Create the platform's project rules file at the repo root (check the tool's docs for the expected filename)
2. Copy the content from `.windsurfrules` or `CLAUDE.md`
3. Create the platform's command directory and copy commands from `.claude/commands/` or `.windsurf/workflows/`
4. Add a guide in `docs/<platform>-guide.md`
5. Update this file to list the new platform

---

## File Layout

```
.windsurfrules                           # Windsurf project rules
CLAUDE.md                                # Claude Code project rules

.windsurf/workflows/                     # Windsurf custom commands
  new-api-endpoint.md
  new-connector.md
  release.md
  db-migration.md

.claude/commands/                        # Claude Code custom commands
  new-api-endpoint.md
  new-connector.md
  release.md
  db-migration.md

docs/
  ai-assistants.md                       # This file — overview and sync guide
  windsurf-guide.md                      # Detailed Windsurf guide
  claude-code-guide.md                   # Detailed Claude Code guide
```
