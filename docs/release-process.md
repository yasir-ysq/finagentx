# Release Deployment Guide

This guide outlines our standardized release process. It follows a "Release Branch" methodology to ensure that new features are isolated, tested, and synchronized with `main` before reaching Production.

## TL;DR
This workflow utilizes a dedicated `release/v*` branch to isolate new features and ensure a stable environment for final testing. Before deployment, `main` is merged into the release branch to resolve any conflicts. Release documentation (`CHANGELOG.md`, `docs/release-notes/RELEASE_NOTES_v*.md`, version bump) is then finalized on the release branch, followed by a code freeze and the creation of a versioned tag. Once the tag is successfully deployed to Stage and Prod, the release branch is merged back into `main` to synchronize the project history.

---

## Step 1: Kickoff the Release
Create a dedicated release branch from the latest `main`.

```bash
# Ensure you have the latest main
git checkout main
git pull origin main

# Create the release branch (e.g., v1.0.0)
git checkout -b release/v1.0.0

# Push to origin so the team can fetch it
git push origin release/v1.0.0
```

---
## Step 2: Active Development
All features intended for this release must branch off the release branch, not main.

```bash
# Fetch the latest release branch
git fetch origin
git checkout release/v1.0.0

# Create your feature branch
git checkout -b feature/new-method
```

---
## Step 3: Integration (PR to Release)
Once a feature is complete, create a Pull Request (PR) in GitHub/GitLab to merge the feature/* branch into the release/v* branch.

> **Note:** Do NOT merge directly into main during this phase.

---
## Step 4: Final Sync with Main
Once all features for this release are merged and testing is complete, we sync with main to resolve any conflicts from hotfixes or other parallel work.

```bash
# Rebase with main to get latest changes
git fetch origin
git rebase origin/main

# Resolve any conflicts and continue
git add .
git rebase --continue

# push the changes
git push --force-with-lease origin release/v1.0.0

```
---
## Step 5: Release Documentation

Before the hard freeze, finalize all release documentation **on the release branch** so the tag is a complete, self-documenting artifact.

1. **Update `CHANGELOG.md`** — add a new `## [1.0.0]` section above `[Unreleased]` following [Keep a Changelog](https://keepachangelog.com/) format. Update the comparison links at the bottom of the file. Use existing entries as reference.

2. **Create release notes** — copy [`docs/release-notes/TEMPLATE.md`](release-notes/TEMPLATE.md) to `docs/release-notes/RELEASE_NOTES_v1.0.0.md` and fill it in. Refer to previous release notes for style guidance.

3. **Version bump** — update the application version string (e.g., in `src/api/main.py` or `pyproject.toml`) to match the release version.

4. **Commit & push:**
   ```bash
   git add CHANGELOG.md docs/release-notes/RELEASE_NOTES_v1.0.0.md
   git commit -m "docs: add v1.0.0 release notes and changelog"
   git push origin release/v1.0.0
   ```

---
## Step 6: Hard Freeze
1. Technical Freeze: Admin should lock the release/v* branch in repository settings.

2. Policy: No more changes are permitted after the freeze. Any issues found after this point must be addressed in a subsequent release (e.g., v1.0.1 or v2.0.0).

---
## Step 7: Tagging
Create a versioned static tag from the frozen release branch.
```bash
git checkout release/v1.0.0
git tag -a v1.0.0 -m "Release version 1.0.0"
git push origin v1.0.0
```

---
## Step 8: Deployment

The created tag (v1.0.0) is the "Source of Truth" for deployment.

1. Deploy the Tag to the Stage environment for final verification.

2. Upon approval, deploy the Tag to the Production environment.

---
## Step 9: Merge to Main

After a successful Production deployment, merge the release branch back into main to ensure main contains all new features and bug fixes.

1. Verify that `CHANGELOG.md` and `docs/release-notes/RELEASE_NOTES_v1.0.0.md` are present on the release branch (they should have been added in Step 5).

2. Create a PR: release/v1.0.0 → main.

3. Once merged, delete the remote release branch to keep the repo clean.

```bash
# Cleanup local branch
git branch -d release/v1.0.0
```