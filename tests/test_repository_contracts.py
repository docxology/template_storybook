from __future__ import annotations

import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

import yaml

from storybook import __version__


def test_release_metadata_matches_package(project_root: Path) -> None:
    package = tomllib.loads((project_root / "pyproject.toml").read_text(encoding="utf-8"))
    version = package["project"]["version"]
    assert __version__ == version
    assert json.loads((project_root / "codemeta.json").read_text(encoding="utf-8"))["version"] == version
    assert yaml.safe_load((project_root / "CITATION.cff").read_text(encoding="utf-8"))["version"] == version
    changelog = (project_root / "CHANGELOG.md").read_text(encoding="utf-8")
    release = re.search(r"^## \[(\d[^]]*)\]", changelog, re.MULTILINE)
    assert release is not None and release[1] == version


def test_manuscript_renders_only_numbered_sections(project_root: Path, tmp_path: Path) -> None:
    manuscript = project_root / "docs" / "manuscript"
    chapters = sorted(manuscript.glob("[0-9][0-9]_*.md"))
    assert chapters
    for name in ("config.yaml", "config.yaml.example"):
        config = yaml.safe_load((manuscript / name).read_text(encoding="utf-8"))
        assert config["files"] == [chapter.name for chapter in chapters]

    # Exercise the same dependency-free Markdown renderer used in manuscript CI.
    renderer = project_root / ".github" / "checks" / "render_manuscript.py"
    subprocess.run(
        [sys.executable, "-BS", str(renderer), "--output-dir", str(tmp_path), "--formats", "md"],
        check=True,
    )
    combined = (tmp_path / "_combined_manuscript.md").read_text(encoding="utf-8")
    assert combined == "\n\n".join(path.read_text(encoding="utf-8").strip() for path in chapters) + "\n"


def test_ci_actions_are_pinned_to_commits(project_root: Path) -> None:
    workflow = project_root / ".github" / "workflows" / "ci.yml"
    steps = yaml.safe_load(workflow.read_text(encoding="utf-8"))["jobs"]["test"]["steps"]
    actions = [step["uses"] for step in steps if "uses" in step]
    assert {"actions/checkout", "astral-sh/setup-uv"} <= {action.partition("@")[0] for action in actions}
    for action in actions:
        assert re.fullmatch(r"[^@]+@[0-9a-f]{40}", action), action
