# Release Deployment Guide

This guide outlines our standardized release process using a **Release Branch** methodology. It ensures new features are isolated, thoroughly tested, and properly synchronized before reaching Production.

## TL;DR
- Create a `release/v*` branch from `main`.
- All features **must** branch from and merge into the `release/v*` branch (→ **QA**).
- Final sync, documentation, and freeze.
- Tag push → automatically deploys to **Stage**.
- Merge release branch to `main` → **automatically** creates GitHub Release + deploys to **Production**.

---

## Step 1: Kickoff the Release

```bash
git checkout main
git pull origin main

# Create the release branch (e.g., v1.0.0)
git checkout -b release/v1.0.0

# Push to origin so the team can fetch it
git push origin release/v1.0.0
```

---

## Step 2: Active Development

All features for this release must branch from the release/v* branch (not from main).

```bash
# Fetch the latest release branch
git fetch origin
git checkout release/v1.0.0

# Create your feature branch
git checkout -b feature/new-method
```

---

## Step 3: Integration (PR to Release)

When a feature is complete:

1. Push your feature branch.
2. Open a Pull Request targeting release/v4.0.0.
3. Get review and merge.

> **Note:** Do NOT merge directly into main during this phase.

CI/CD: Every PR merged into release/v* automatically deploys to QA.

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

3. **Version bump** — update the `version` field in both `pyproject.toml` files to `1.0.0`:
   - `pyproject.toml`
   - `src/connectors/pyproject.toml`

   You can update them manually or use the helper script:
   ```bash
   uv run python scripts/bump_version.py 1.0.0
   ```

   ```bash
   uv run python scripts/bump_version.py 4.0.0
   ```

4. **Commit & push:**
   ```bash
   git add CHANGELOG.md docs/release-notes/RELEASE_NOTES_v1.0.0.md pyproject.toml src/connectors/pyproject.toml
   git commit -m "docs: add v1.0.0 release notes and changelog"
   git push origin release/v1.0.0
   ```

---

## Step 6: Hard Freeze

1. Technical Freeze: Admin should lock the release/v* branch in repository settings.

2. Policy: No more changes are permitted after the freeze. Any issues found after this point must be addressed in a subsequent release (e.g., v1.0.1 or v2.0.0).

---

## Step 7: Tagging & Stage Deployment

Create a versioned static tag from the frozen release branch.

```bash
git checkout release/v1.0.0
git tag -a v1.0.0 -m "Release version 1.0.0"
git push origin v1.0.0
```

This automatically deploys the release to the Stage environment.

---

## Step 8: Stage Verification

Perform final testing and obtain sign-off on Stage.

---

## Step 9: Merge to Main & Production Release (Automated)

After Stage approval:

1. Create a Pull Request: release/v4.0.0 → main
2. Merge the PR
3. Production deployment is fully automatic:
   - GitHub Action creates and publishes the GitHub Release (v4.0.0)
   - Production deployment is triggered

Cleanup:
```bash
git branch -d release/v4.0.0
git push origin --delete release/v4.0.0
```

> **Note:** No manual action is needed on the GitHub Releases page.

---

### CI/CD Trigger Summary

| Trigger                    | Environment | Automatic? | Description                                              |
|----------------------------|-------------|------------|----------------------------------------------------------|
| PR merged into `release/v*` | QA         | Yes        | Deploys latest features for continuous testing (happens multiple times) |
| Tag push (`v*`)            | Stage       | Yes        | Deploys frozen release for final verification (happens once) |
| Merge `release/v*` → `main`| Production  | Yes        | Creates GitHub Release and deploys to live Production (happens once) |

#### Workflow File Mapping

| Push Event              | Workflow          | Calls CI via `uses:` then… | Environment |
|-------------------------|-------------------|----------------------------|-------------|
| PR to `main`/`release/*`| `ci.yml`          | Runs lint, test, docker build | — |
| Push to `release/v*`    | `release-cd.yml`  | `deploy-qa`                | QA          |
| Tag push `v*`           | `release-cd.yml`  | `deploy-stage`             | Stage       |
| Push to `main`          | `release-cd.yml`  | `deploy-prod` + GitHub Release | Production |

---

## Hotfix Process

```bash
git checkout -b hotfix/v4.0.1 v4.0.0
# Fix the bug, update changelog & version, then follow Steps 5–9 for v4.0.1
```

---

## Key Rules

- Feature branches must start from the active release/v* branch.
- All feature merges go to the release/v* branch (never to main during release).
- main always contains released, production-ready code.
- Tags are immutable — never rewrite history on a released tag.