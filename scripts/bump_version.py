#!/usr/bin/env python3
"""Bump version across all pyproject.toml files in the project."""

import re
import sys
from pathlib import Path


def update_version_in_file(file_path: Path, new_version: str) -> bool:
    """Update version in a pyproject.toml file."""
    content = file_path.read_text()

    pattern = r'(version\s*=\s*")[^"]+(")'
    new_content = re.sub(pattern, rf"\g<1>{new_version}\g<2>", content)

    if content == new_content:
        return False

    file_path.write_text(new_content)
    return True


def get_current_version(file_path: Path) -> str | None:
    """Extract current version from pyproject.toml."""
    content = file_path.read_text()
    match = re.search(r'version\s*=\s*"([^"]+)"', content)
    return match.group(1) if match else None


def validate_version(version: str) -> bool:
    """Validate semantic version format."""
    pattern = r"^\d+\.\d+\.\d+(-[a-zA-Z0-9.]+)?$"
    return bool(re.match(pattern, version))


def main():
    if len(sys.argv) != 2:
        print("Usage: python scripts/bump_version.py <version>")
        print("Example: python scripts/bump_version.py 4.0.0")
        sys.exit(1)

    new_version = sys.argv[1]

    if not validate_version(new_version):
        print(f"❌ Invalid version format: {new_version}")
        print("Expected format: X.Y.Z or X.Y.Z-suffix (e.g., 4.0.0 or 4.0.0-beta.1)")
        sys.exit(1)

    project_root = Path(__file__).parent.parent

    pyproject_files = [
        project_root / "pyproject.toml",
        project_root / "src" / "connectors" / "pyproject.toml",
    ]

    print(f"🔄 Bumping version to {new_version}...\n")

    updated_files = []
    for file_path in pyproject_files:
        if not file_path.exists():
            print(f"⚠️  File not found: {file_path}")
            continue

        old_version = get_current_version(file_path)
        if update_version_in_file(file_path, new_version):
            print(
                f"✅ {file_path.relative_to(project_root)}: {old_version} → {new_version}"
            )
            updated_files.append(file_path)
        else:
            print(f"ℹ️  {file_path.relative_to(project_root)}: already at {new_version}")

    if not updated_files:
        print("\n⚠️  No files were updated")
        sys.exit(0)

    print(f"\n✅ Updated {len(updated_files)} file(s) to version {new_version}")
    print("📝 Files ready for commit")


if __name__ == "__main__":
    main()
