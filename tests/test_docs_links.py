from __future__ import annotations

import re
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
_EXCLUDED_DIRS = {".git", ".venv", ".pytest_cache", ".ruff_cache", "__pycache__", "build", "dist", "output"}
_LINK = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)\)")
_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")


def _markdown_files() -> list[Path]:
    return sorted(
        path
        for path in PROJECT_ROOT.rglob("*.md")
        if not _EXCLUDED_DIRS.intersection(path.relative_to(PROJECT_ROOT).parts)
    )


def _heading_slugs(path: Path) -> set[str]:
    slugs: set[str] = set()
    in_fence = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = _HEADING.match(line)
        if match is None:
            continue
        heading = match.group(2).replace("`", "").replace("*", "")
        slug = re.sub(r"[^\w\s-]", "", heading.lower())
        slugs.add(re.sub(r"\s+", "-", slug.strip()))
    return slugs


def _local_links(path: Path) -> list[str]:
    links: list[str] = []
    in_fence = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for match in _LINK.finditer(line):
            target = match.group(1)
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            links.append(target)
    return links


@pytest.mark.parametrize("path", _markdown_files(), ids=lambda path: str(path.relative_to(PROJECT_ROOT)))
def test_local_markdown_links_and_anchors_resolve(path: Path) -> None:
    for target in _local_links(path):
        link_path, _, fragment = target.partition("#")
        destination = path if not link_path else (path.parent / link_path).resolve()
        assert destination.exists(), f"{path.relative_to(PROJECT_ROOT)} links to missing target {target!r}"
        if fragment and destination.suffix.lower() == ".md":
            assert fragment in _heading_slugs(destination), (
                f"{path.relative_to(PROJECT_ROOT)} links to missing anchor {target!r}"
            )
