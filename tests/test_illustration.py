from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from storybook import load_storybook
from storybook.illustration import draw_cube, draw_tetrahedron, render_page_image
from storybook.text_layout import publication_panel


def _canvas(size: tuple[int, int] = (320, 240)) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    image = Image.new("RGBA", size, (255, 255, 255, 255))
    return image, ImageDraw.Draw(image)


def test_draw_tetrahedron_and_cube_mark_the_canvas() -> None:
    for draw_shape in (draw_tetrahedron, draw_cube):
        image, draw = _canvas()
        before = image.tobytes()
        draw_shape(draw, (160, 120), 90, "#e8f1f8", "#1d3557")
        assert image.tobytes() != before


def test_draw_functions_are_deterministic() -> None:
    first, first_draw = _canvas()
    second, second_draw = _canvas()
    draw_cube(first_draw, (160, 120), 90, "#ffffff", "#111111")
    draw_cube(second_draw, (160, 120), 90, "#ffffff", "#111111")
    assert first.tobytes() == second.tobytes()


def test_render_page_image_writes_sized_png(project_root: Path, tmp_path: Path) -> None:
    spec = load_storybook(project_root)
    for slug in ("cover", "tetra_inside_cube"):
        page = spec.page_by_slug(slug)
        out = render_page_image(spec, page, tmp_path / page.filename)
        assert out.exists()
        with Image.open(out) as rendered:
            assert rendered.size == (spec.page_width, spec.page_height)


def _hex_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return (int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))


@pytest.mark.parametrize(
    ("page_width", "page_height"),
    [(900, 900), (1600, 900), (800, 1200)],
)
def test_non_portrait_scenes_keep_main_characters_on_page(
    project_root: Path, tmp_path: Path, page_width: int, page_height: int
) -> None:
    spec = replace(
        load_storybook(project_root),
        page_width=page_width,
        page_height=page_height,
        trim_size="custom",
    )
    character_colors = {_hex_rgb(character.fill) for character in spec.characters}
    required_by_scene = {
        "square_house": ["#f5c84c", "#8fb3ff"],
        "pointed_house": ["#62c7d8", "#ff9d7a"],
        "shadow_school": ["#f5c84c", "#62c7d8"],
        "vector_garden": ["#f5c84c", "#62c7d8"],
    }

    for slug, required_colors in required_by_scene.items():
        page = replace(spec.page_by_slug(slug), text="A short caption.")
        out = render_page_image(spec, page, tmp_path / f"{slug}_{page_width}x{page_height}.png")
        with Image.open(out) as rendered:
            assert rendered.size == (page_width, page_height)
            colors = {rgb for _, rgb in rendered.convert("RGB").getcolors(maxcolors=page_width * page_height)}

        assert character_colors.issuperset({_hex_rgb(color) for color in required_colors})
        for color in required_colors:
            assert _hex_rgb(color) in colors, f"{slug} lost character color {color} at {page_width}x{page_height}"


@pytest.mark.parametrize(
    ("page_width", "page_height"),
    [(900, 900), (1600, 900), (800, 1200)],
)
def test_publication_information_text_fits_panel_on_non_portrait_sizes(
    project_root: Path, tmp_path: Path, page_width: int, page_height: int
) -> None:
    spec = replace(
        load_storybook(project_root),
        page_width=page_width,
        page_height=page_height,
        trim_size="custom",
    )
    page = spec.page_by_slug("publication_information")
    out = render_page_image(spec, page, tmp_path / f"publication_{page_width}x{page_height}.png")
    panel_left, panel_top, panel_right, panel_bottom = publication_panel(page_width, page_height)
    ink = (24, 28, 42)

    with Image.open(out) as rendered:
        image = rendered.convert("RGB")

    pixels = image.load()
    ink_count = 0
    outside: list[tuple[int, int]] = []
    for y in range(image.height):
        for x in range(image.width):
            if pixels[x, y] != ink:
                continue
            ink_count += 1
            if not (panel_left <= x < panel_right and panel_top <= y < panel_bottom):
                outside.append((x, y))

    assert ink_count > 0, "publication text was not rendered"
    assert not outside, (
        f"{len(outside)} text ink pixels rendered outside panel "
        f"{(panel_left, panel_top, panel_right, panel_bottom)} at {page_width}x{page_height}: "
        f"first={outside[0]}, last={outside[-1]}"
    )
