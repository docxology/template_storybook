from __future__ import annotations

from dataclasses import replace

import pytest
import yaml

from storybook import child_pair, generate_character, load_storybook
from storybook.story import validate_accessibility_metadata


def test_load_storybook_story_contract(project_root) -> None:
    spec = load_storybook(project_root)
    assert spec.title == "The Shape Between"
    assert spec.subtitle == "A geometric fable of belonging, bracing, and reciprocal form"
    assert spec.trim_size == "portrait"
    assert spec.page_count == 14
    assert spec.pages[0].slug == "cover"
    assert spec.pages[1].slug == "publication_information"
    assert spec.page_by_number(6).slug == "tetra_inside_cube"
    assert spec.page_by_number(9).slug == "shadow_school"
    assert spec.page_by_number(10).slug == "tensegrity_lantern"
    assert spec.page_by_number(11).slug == "vector_garden"
    assert spec.page_by_number(12).slug == "mega_symbol"
    assert spec.pages[-1].slug == "shared_home"
    assert all(page.text for page in spec.pages)
    assert "A geometric fable of belonging" in spec.pages[0].text
    assert "Daniel Ari Friedman" in spec.pages[0].text
    assert "DOI 10.5281/zenodo.21176000" in spec.pages[0].text
    assert "Daniel Ari Friedman" in spec.pages[1].text
    assert "DOI: 10.5281/zenodo.21176000" in spec.pages[1].text
    assert "Synergetics" in spec.pages[1].text
    assert "tetrahedron inside the cube" in spec.page_by_number(6).text
    assert "struts that pushed and threads that pulled" in spec.page_by_number(10).text
    assert spec.page_by_number(2).caption_position == "bottom"
    assert spec.page_by_number(12).caption_position == "top"


def test_child_pair_uses_opposite_family_shapes(project_root) -> None:
    spec = load_storybook(project_root)
    tetra_child, cube_child = child_pair(spec.characters)
    assert tetra_child.shape == "tetrahedron"
    assert tetra_child.family_shape == "cube"
    assert cube_child.shape == "cube"
    assert cube_child.family_shape == "tetrahedron"


def test_unknown_page_slug_fails(project_root) -> None:
    spec = load_storybook(project_root)
    with pytest.raises(KeyError):
        spec.page_by_slug("missing")


def test_invalid_character_shape_fails() -> None:
    record = {
        "id": "round_one",
        "name": "Round One",
        "shape": "sphere",
        "family_shape": "cube",
        "fill": "#ffffff",
        "accent": "#000000",
        "role": "invalid shape",
    }
    with pytest.raises(ValueError):
        generate_character(record)


def test_invalid_palette_fails(isolated_project) -> None:
    story_path = isolated_project / "content" / "story.yaml"
    payload = yaml.safe_load(story_path.read_text(encoding="utf-8"))
    payload["pages"][0]["palette"] = ["#ffffff"]
    story_path.write_text(yaml.safe_dump(payload), encoding="utf-8")
    with pytest.raises(ValueError):
        load_storybook(isolated_project)


def test_known_trim_size_rejects_mismatched_dimensions(isolated_project) -> None:
    story_path = isolated_project / "content" / "story.yaml"
    payload = yaml.safe_load(story_path.read_text(encoding="utf-8"))
    payload["storybook"]["trim_size"] = "square"
    story_path.write_text(yaml.safe_dump(payload), encoding="utf-8")

    with pytest.raises(ValueError, match="trim_size"):
        load_storybook(isolated_project)


def test_unknown_trim_size_rejected(isolated_project) -> None:
    story_path = isolated_project / "content" / "story.yaml"
    payload = yaml.safe_load(story_path.read_text(encoding="utf-8"))
    payload["storybook"]["trim_size"] = "portriat"
    story_path.write_text(yaml.safe_dump(payload), encoding="utf-8")

    with pytest.raises(ValueError, match="trim_size") as error:
        load_storybook(isolated_project)
    assert "portrait" in str(error.value)
    assert "square" in str(error.value)
    assert "widescreen" in str(error.value)
    assert "custom" in str(error.value)


@pytest.mark.parametrize(
    ("trim_size", "dimensions"),
    [
        ("portrait", (1275, 1650)),
        ("square", (900, 900)),
        ("widescreen", (1600, 900)),
        ("custom", (800, 1200)),
    ],
)
def test_named_and_custom_trim_sizes_remain_valid(
    isolated_project, trim_size: str, dimensions: tuple[int, int]
) -> None:
    story_path = isolated_project / "content" / "story.yaml"
    payload = yaml.safe_load(story_path.read_text(encoding="utf-8"))
    payload["storybook"]["trim_size"] = trim_size
    payload["storybook"]["page_width"], payload["storybook"]["page_height"] = dimensions
    story_path.write_text(yaml.safe_dump(payload), encoding="utf-8")

    spec = load_storybook(isolated_project)
    assert spec.trim_size == trim_size
    assert (spec.page_width, spec.page_height) == dimensions


def test_accessibility_metadata_rejects_duplicate_slugs(isolated_project) -> None:
    spec = load_storybook(isolated_project)
    duplicate = replace(spec.pages[1], slug=spec.pages[0].slug)
    altered = replace(spec, pages=(spec.pages[0], duplicate, *spec.pages[2:]))

    assert any("duplicate page slug" in issue for issue in validate_accessibility_metadata(altered))


def _write_story(project, payload: dict[str, object]) -> None:
    story_path = project / "content" / "story.yaml"
    story_path.write_text(yaml.safe_dump(payload), encoding="utf-8")


def _story_payload(project) -> dict[str, object]:
    story_path = project / "content" / "story.yaml"
    return yaml.safe_load(story_path.read_text(encoding="utf-8"))


def test_empty_pages_fail_at_load_before_outputs(isolated_project) -> None:
    payload = _story_payload(isolated_project)
    payload["pages"] = []
    _write_story(isolated_project, payload)

    with pytest.raises(ValueError, match="pages"):
        load_storybook(isolated_project)

    assert not (isolated_project / "output").exists()


def test_valid_mixed_case_hex_colors_normalize(isolated_project) -> None:
    payload = _story_payload(isolated_project)
    payload["pages"][0]["palette"][0] = "#A1b2C3"
    payload["characters"][0]["fill"] = "#E8F1F8"
    payload["characters"][0]["accent"] = "#1D3557"
    _write_story(isolated_project, payload)

    spec = load_storybook(isolated_project)

    assert spec.pages[0].palette[0] == "#a1b2c3"
    assert spec.characters[0].fill == "#e8f1f8"
    assert spec.characters[0].accent == "#1d3557"


def test_invalid_palette_hex_fails_at_load(isolated_project) -> None:
    payload = _story_payload(isolated_project)
    payload["pages"][3]["palette"][1] = "#12zz56"
    _write_story(isolated_project, payload)

    with pytest.raises(ValueError, match=r"page 3\.palette\[1\]"):
        load_storybook(isolated_project)


def test_invalid_character_hex_fails_at_load(isolated_project) -> None:
    payload = _story_payload(isolated_project)
    payload["characters"][1]["accent"] = "#12zz56"
    _write_story(isolated_project, payload)

    with pytest.raises(ValueError, match=r"character\.ciro\.accent"):
        load_storybook(isolated_project)


@pytest.mark.parametrize("style", ["absolute", "parent"])
def test_output_pdf_cannot_escape_project_root(isolated_project, tmp_path, style: str) -> None:
    escaped = tmp_path / "escaped.pdf"
    payload = _story_payload(isolated_project)
    payload["storybook"]["output_pdf"] = str(escaped) if style == "absolute" else "../escaped.pdf"
    _write_story(isolated_project, payload)

    with pytest.raises(ValueError, match="output_pdf"):
        load_storybook(isolated_project)

    assert not escaped.exists()


def _configure_output_pdf(project, destination: str) -> None:
    payload = _story_payload(project)
    payload["storybook"]["output_pdf"] = destination
    _write_story(project, payload)


@pytest.mark.parametrize(
    "destination",
    ["content/book.pdf", "output-copy/book.pdf", "output/pdf/book", "output/pdf/book.pdf.yaml"],
)
def test_output_pdf_requires_a_pdf_under_output(isolated_project, destination: str) -> None:
    _configure_output_pdf(isolated_project, destination)
    with pytest.raises(ValueError, match="output_pdf"):
        load_storybook(isolated_project)
    assert not (isolated_project / "output").exists()


@pytest.mark.parametrize("destination", ["output/directory.pdf", "output/blocked/book.pdf"])
def test_output_pdf_rejects_a_directory_or_blocked_parent(isolated_project, destination: str) -> None:
    _configure_output_pdf(isolated_project, destination)
    (isolated_project / "output" / "directory.pdf").mkdir(parents=True)
    (isolated_project / "output" / "blocked").touch()

    with pytest.raises(ValueError, match="output_pdf"):
        load_storybook(isolated_project)


@pytest.mark.parametrize("directory", ["output", "output/pdf"])
def test_output_pdf_rejects_redirected_directories(isolated_project, directory: str) -> None:
    _configure_output_pdf(isolated_project, "output/pdf/book.pdf")
    link = isolated_project / directory
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(isolated_project / "content", target_is_directory=True)

    with pytest.raises(ValueError, match="output_pdf"):
        load_storybook(isolated_project)


@pytest.mark.parametrize("link_type", ["symlink", "hardlink"])
def test_output_pdf_cannot_alias_story_input(isolated_project, link_type: str) -> None:
    source = isolated_project / "content" / "story.yaml"
    target = isolated_project / load_storybook(isolated_project).output_pdf
    target.parent.mkdir(parents=True)
    if link_type == "symlink":
        target.symlink_to(source)
    else:
        target.hardlink_to(source)

    with pytest.raises(ValueError, match="output_pdf"):
        load_storybook(isolated_project)


def test_output_pdf_accepts_an_existing_custom_pdf(isolated_project) -> None:
    destination = "output/editions/print.PDF"
    _configure_output_pdf(isolated_project, destination)
    target = isolated_project / destination
    target.parent.mkdir(parents=True)
    target.write_bytes(b"previous edition")

    assert load_storybook(isolated_project).output_pdf.as_posix() == destination
    assert target.read_bytes() == b"previous edition"


@pytest.mark.parametrize("bad_slug", ["../outside", "nested/page", "a\\b"])
def test_page_slug_rejects_path_tokens(isolated_project, bad_slug: str) -> None:
    payload = _story_payload(isolated_project)
    payload["pages"][2]["slug"] = bad_slug
    _write_story(isolated_project, payload)

    with pytest.raises(ValueError, match="slug"):
        load_storybook(isolated_project)
