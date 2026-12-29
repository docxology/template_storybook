from __future__ import annotations

import re
import stat
from collections.abc import Mapping
from pathlib import Path
from typing import Any, cast

import yaml

from .characters import generate_cast
from .colors import validate_hex_rgb
from .models import PageSpec, StorybookSpec


def _require_mapping(value: object, name: str) -> Mapping[str, object]:
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be a mapping")
    return cast(Mapping[str, object], value)


def _require_text(record: Mapping[str, object], key: str) -> str:
    value = record.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} must be a non-empty string")
    return value


def _require_int(record: Mapping[str, object], key: str) -> int:
    value = record.get(key)
    if not isinstance(value, int):
        raise ValueError(f"{key} must be an integer")
    return value


_SAFE_SLUG = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")


def _palette(record: Mapping[str, object], page_label: str) -> tuple[str, str, str, str]:
    value = record.get("palette")
    if not isinstance(value, list) or len(value) != 4:
        raise ValueError(f"{page_label}.palette must contain exactly four colors")
    colors = [
        validate_hex_rgb(item, field=f"{page_label}.palette[{index}]") for index, item in enumerate(value)
    ]
    return (colors[0], colors[1], colors[2], colors[3])


VALID_CAPTION_POSITIONS = frozenset({"top", "bottom"})
TRIM_SIZES: dict[str, tuple[int, int]] = {
    "portrait": (1275, 1650),
    "square": (900, 900),
    "widescreen": (1600, 900),
}


def _caption_position(record: Mapping[str, object]) -> str:
    value = record.get("caption_position", "bottom")
    if not isinstance(value, str) or value not in VALID_CAPTION_POSITIONS:
        raise ValueError(f"page.caption_position must be one of {sorted(VALID_CAPTION_POSITIONS)}")
    return value


def _page(record: Mapping[str, object]) -> PageSpec:
    overlay_box = record.get("overlay_box")
    if not isinstance(overlay_box, bool):
        raise ValueError("page.overlay_box must be true or false")
    number = _require_int(record, "number")
    page_label = f"page {number}"
    slug = _require_text(record, "slug")
    if _SAFE_SLUG.fullmatch(slug) is None:
        raise ValueError(
            f"{page_label}.slug must be a safe filename token containing only letters, digits, underscores, "
            f"or hyphens, got {slug!r}"
        )
    return PageSpec(
        number=number,
        slug=slug,
        title=_require_text(record, "title"),
        scene=_require_text(record, "scene"),
        text=_require_text(record, "text"),
        overlay_box=overlay_box,
        palette=_palette(record, page_label),
        caption_position=_caption_position(record),
    )


def _output_pdf_path(storybook: Mapping[str, object], root: Path) -> Path:
    raw = _require_text(storybook, "output_pdf")
    candidate = Path(raw)
    if candidate.is_absolute():
        raise ValueError(f"storybook.output_pdf must be relative to the project root, got {raw!r}")
    if ".." in candidate.parts:
        raise ValueError(f"storybook.output_pdf must not contain parent-directory segments, got {raw!r}")
    if not candidate.is_relative_to("output") or candidate.suffix.lower() != ".pdf":
        raise ValueError(f"storybook.output_pdf must be a .pdf file under output/, got {raw!r}")

    # Resolve the project root first so a link at output/ itself cannot redirect the build.
    target = root.resolve() / candidate
    if target.resolve() != target:
        raise ValueError(f"storybook.output_pdf must not follow symbolic links, got {raw!r}")
    try:
        info = target.lstat()
    except FileNotFoundError:
        return candidate
    except OSError as error:
        raise ValueError(f"Cannot inspect storybook.output_pdf {raw!r}") from error
    # ReportLab truncates an existing file, including any input hard-linked to it.
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError(f"storybook.output_pdf must name an unshared regular file, got {raw!r}")
    return candidate


def load_storybook(project_root: Path | str) -> StorybookSpec:
    """Load and parse the storybook configuration."""
    root = Path(project_root)
    story_path = root / "content" / "story.yaml"
    payload = yaml.safe_load(story_path.read_text(encoding="utf-8"))
    data = _require_mapping(payload, "story.yaml")
    storybook = _require_mapping(data.get("storybook"), "storybook")

    character_records = data.get("characters")
    if not isinstance(character_records, list):
        raise ValueError("characters must be a list")
    characters = generate_cast(character_records)

    page_records = data.get("pages")
    if not isinstance(page_records, list):
        raise ValueError("pages must be a list")
    if not page_records:
        raise ValueError("pages must contain at least one page")
    pages = tuple(_page(_require_mapping(item, "page")) for item in page_records)
    page_numbers = [page.number for page in pages]
    if page_numbers != list(range(len(pages))):
        raise ValueError("pages must be numbered contiguously from 0")

    output_pdf = _output_pdf_path(storybook, root)
    page_width = _require_int(storybook, "page_width")
    page_height = _require_int(storybook, "page_height")
    trim_size = storybook.get("trim_size", "custom")
    if not isinstance(trim_size, str) or not trim_size.strip():
        raise ValueError("storybook.trim_size must be a non-empty string")
    trim_size = trim_size.strip().lower()
    allowed_trim_sizes = ("custom", *sorted(TRIM_SIZES))
    if trim_size not in allowed_trim_sizes:
        raise ValueError(f"storybook.trim_size must be one of {allowed_trim_sizes}, got {trim_size!r}")
    if trim_size in TRIM_SIZES and (page_width, page_height) != TRIM_SIZES[trim_size]:
        raise ValueError(f"storybook page dimensions do not match trim_size={trim_size!r}")
    if page_width < 1 or page_height < 1:
        raise ValueError("storybook page dimensions must be positive")
    spec = StorybookSpec(
        title=_require_text(storybook, "title"),
        subtitle=_require_text(storybook, "subtitle"),
        output_pdf=output_pdf,
        page_width=page_width,
        page_height=page_height,
        characters=characters,
        pages=pages,
        trim_size=trim_size,
    )
    accessibility_issues = validate_accessibility_metadata(spec)
    if accessibility_issues:
        raise ValueError("storybook accessibility metadata failed: " + "; ".join(accessibility_issues))
    return spec


def validate_accessibility_metadata(spec: StorybookSpec) -> tuple[str, ...]:
    """Validate title/alt-text/caption metadata before rendering."""
    issues: list[str] = []
    if not spec.title.strip() or not spec.subtitle.strip():
        issues.append("title and subtitle must be non-empty")
    slugs: set[str] = set()
    for page in spec.pages:
        if page.slug in slugs:
            issues.append(f"duplicate page slug: {page.slug}")
        slugs.add(page.slug)
        if not page.title.strip() or not page.scene.strip() or not page.text.strip():
            issues.append(f"page {page.number} lacks title, scene, or text metadata")
        if page.caption_position not in VALID_CAPTION_POSITIONS:
            issues.append(f"page {page.slug} has an invalid caption position")
    return tuple(issues)


def storybook_variables(spec: StorybookSpec) -> dict[str, Any]:
    """Generate manuscript variables from the storybook."""
    return {
        "title": spec.title,
        "subtitle": spec.subtitle,
        "trim_size": spec.trim_size,
        "page_count": spec.page_count,
        "characters": [
            {
                "id": character.character_id,
                "name": character.name,
                "shape": character.shape,
                "family_shape": character.family_shape,
                "role": character.role,
            }
            for character in spec.characters
        ],
        "pages": [
            {
                "number": page.number,
                "slug": page.slug,
                "title": page.title,
                "scene": page.scene,
                "overlay_box": page.overlay_box,
                "caption_position": page.caption_position,
                "caption_zone": {"position": page.caption_position, "minimum_height": 120},
                "alt_text": (f"Full-page illustrated scene '{page.title}' ({page.scene}). Story text: {page.text}"),
            }
            for page in spec.pages
        ],
    }
