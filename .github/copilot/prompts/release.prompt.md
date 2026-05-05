---
description: Prepare a new release following the Release Branch methodology
mode: agent
---

# Release Preparation

Use this prompt when you're ready to cut a new release. This follows the process in `docs/release-process.md`.

## Steps

1. **Ask the user** for:
   - Version number (e.g., `3.1.0`)
   - Confirm they are on the release branch (`release/v3.1.0`) or need to create it

2. **Bump version** in both pyproject.toml files:
   - Tell the user to run:
   ```bash
   uv run python scripts/bump_version.py 3.1.0
   ```

3. **Update CHANGELOG.md**:
   - Add a new `## [3.1.0]` section above `[Unreleased]`
   - Move items from `[Unreleased]` into the new section
   - Use [Keep a Changelog](https://keepachangelog.com/) format with categories: Added, Changed, Fixed, Removed
   - Update the comparison links at the bottom of the file

4. **Create release notes** at `docs/release-notes/RELEASE_NOTES_v3.1.0.md`:
   - Copy from `docs/release-notes/TEMPLATE.md` if it exists, otherwise follow the pattern of previous release notes
   - Fill in: highlights, breaking changes, new features, bug fixes, upgrade steps

5. **Verify version sync**:
   ```bash
   uv run python scripts/check_version_sync.py
   ```

6. **Run full quality checks**:
   ```bash
   make lint
   make format
   ```

7. **Tell the user** the remaining manual steps:
   - Commit: `git add -A && git commit -m "docs: add v3.1.0 release notes and changelog"`
   - Push: `git push origin release/v3.1.0`
   - Tag: `git tag -a v3.1.0 -m "Release version 3.1.0" && git push origin v3.1.0`
   - After Stage verification: create PR `release/v3.1.0 → main`
   - After merge: publish GitHub Release from the tag
