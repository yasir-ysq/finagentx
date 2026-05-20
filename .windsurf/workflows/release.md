---
description: Prepare a new release following the Release Branch methodology
---

This workflow invokes the release Agent Skill to cut a new version following the documented release process.

Steps:

1. Invoke the release skill using the skill tool. The skill will guide you through:
   - Asking for version number and confirming release branch
   - Bumping version in both pyproject.toml files
   - Updating CHANGELOG.md with the new version section
   - Creating release notes at docs/release-notes/RELEASE_NOTES_v*.md
   - Verifying version sync
   - Running lint and format checks
   - Providing instructions for manual steps (commit, push, tag, PR, GitHub Release)
