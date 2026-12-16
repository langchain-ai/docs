"""Checks that packages.yml loads under the weekly downloads refresh."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from ruamel.yaml import YAML

PACKAGES_YML = Path(__file__).resolve().parents[2] / "packages.yml"


def test_packages_yml_has_one_entry_per_package() -> None:
    """Fail on duplicate keys or package names, which break the refresh."""
    data = YAML().load(PACKAGES_YML.read_text(encoding="utf-8"))
    counts = Counter(p["name"] for p in data["packages"])
    duplicates = sorted(name for name, n in counts.items() if n > 1)
    assert not duplicates, f"Duplicate packages in packages.yml: {duplicates}"
