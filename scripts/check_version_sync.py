#!/usr/bin/env python3
"""Pre-commit hook to ensure all pyproject.toml files have matching versions."""

import re
import sys
from pathlib import Path


def get_version(file_path: Path) -> str | None:
    """Extract version from pyproject.toml."""
    if not file_path.exists():
        return None

    content = file_path.read_text()
    match = re.search(r'version\s*=\s*"([^"]+)"', content)
    return match.group(1) if match else None


def main():
    project_root = Path(__file__).parent.parent

    pyproject_files = [
        project_root / "pyproject.toml",
        project_root / "src" / "connectors" / "pyproject.toml",
    ]

    versions = {}
    for file_path in pyproject_files:
        version = get_version(file_path)
        if version:
            rel_path = file_path.relative_to(project_root)
            versions[str(rel_path)] = version

    if not versions:
        print("⚠️  No pyproject.toml files found")
        sys.exit(1)

    unique_versions = set(versions.values())

    if len(unique_versions) > 1:
        print("❌ Version mismatch detected in pyproject.toml files:\n")
        for file_path, version in versions.items():
            print(f"  {file_path}: {version}")
        print("\n💡 Run: python scripts/bump_version.py <version>")
        print("   Example: python scripts/bump_version.py 4.0.0")
        sys.exit(1)

    version = list(unique_versions)[0]
    print(f"✅ All pyproject.toml files are at version {version}")
    sys.exit(0)


if __name__ == "__main__":
    main()
