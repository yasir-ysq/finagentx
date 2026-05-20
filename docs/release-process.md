# Release Deployment Guide

This guide outlines our standardized release process using a **Release Branch** methodology. It ensures new features are isolated, thoroughly tested, and properly synchronized before reaching Production.

## TL;DR
- Create a `release/v*` branch from `main`.
- All features **must** branch from and merge into the `release/v*` branch (→ **QA**).
- Final sync, documentation, and freeze.
- Tag push → automatically deploys to **Stage**.
- Merge release branch to `main` → **automatically** creates GitHub Release + deploys to **Production**.

---

## Step 1: Create the Release Branch

Create a new release branch from `main` to begin work on the next version. For example, if `release/v2.0.0` is currently in Production, the next release branch would be `release/v3.0.0`.

```bash
git checkout main
git pull origin main

git checkout -b release/vx.y.z
git push -u origin release/vx.y.z
```

---

## Step 2: Create Feature Branches from the Release Branch

For local development, always create your feature branch from the latest release branch (not from `main`). This keeps release work isolated from ongoing development.

```bash
# Fetch and check out the latest release branch
git fetch origin
git checkout release/vx.y.z
git pull origin release/vx.y.z

# Create your feature branch from the release branch
git checkout -b feature/new-method
```

---

## Step 3: Merge Feature Branches into the Release Branch

When a feature is complete, merge it back into the release branch via Pull Request:

1. Push your feature branch.
2. Open a Pull Request targeting `release/vx.y.z`.
3. Get review and merge.

> **Note:** Do NOT merge directly into `main` during this phase.

CI/CD: Every PR merged into `release/v*` automatically deploys to QA.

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
git push --force-with-lease origin release/vx.y.z

```

---

## Step 5: Release Documentation

Before the hard freeze, finalize all release documentation **on the release branch** so the tag is a complete, self-documenting artifact.

1. **Update `CHANGELOG.md`** — add a new `## [x.y.z]` section above `[Unreleased]` following [Keep a Changelog](https://keepachangelog.com/) format. Update the comparison links at the bottom of the file. Use existing entries as reference.

2. **Create release notes** — copy [`docs/release-notes/TEMPLATE.md`](release-notes/TEMPLATE.md) to `docs/release-notes/RELEASE_NOTES_vx.y.z.md` and fill it in. Refer to previous release notes for style guidance.

3. **Version bump** — update the application version string (e.g., in `src/api/main.py` or `pyproject.toml`) to match the release version.

   ```bash
   uv run python scripts/bump_version.py vx.y.z
   ```

4. **Commit & push:**
   ```bash
   git add CHANGELOG.md docs/release-notes/RELEASE_NOTES_vx.y.z.md
git commit -m "docs: add vx.y.z release notes and changelog"
git push origin release/vx.y.z
   ```

---

## Step 6: Lock the Release Branch (Hard Freeze)

Prevent any further changes to the release branch before tagging.

1. **Technical Freeze:** Admin locks the `release/v*` branch in repository settings.
2. **Policy:** No more changes are permitted after the freeze. Any issues found after this point must be addressed in a subsequent release (e.g., `vx.y.z+1` or `vx+1.0.0`).

---

## Step 7: Tagging & Stage Deployment

Create a versioned static tag from the frozen release branch.

```bash
git checkout release/vx.y.z
git tag -a vx.y.z -m "Release version x.y.z"
git push origin vx.y.z
```

This automatically deploys the release to the Stage environment.

---

## Step 8: Stage Verification

Perform final testing and obtain sign-off on Stage.

---

## Step 9: Merge to Main & Production Release (Automated)

After Stage approval:

1. Create a Pull Request: release/vx.y.z → main
2. Merge the PR
3. Production deployment is fully automatic:
   - GitHub Action creates and publishes the GitHub Release (vx.y.z)
   - Production deployment is triggered

Cleanup:
```bash
git branch -d release/vx.y.z
git push origin --delete release/vx.y.z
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
git checkout -b hotfix/vx.y.z+1 vx.y.z
# Example: git checkout -b hotfix/v4.0.1 v4.0.0
# Fix the bug, update changelog & version, then follow Steps 5–9 for vx.y.z+1
```

---

## Key Rules

- Feature branches must start from the active release/v* branch.
- All feature merges go to the release/v* branch (never to main during release).
- main always contains released, production-ready code.
- Tags are immutable — never rewrite history on a released tag.
