"""Typography and text-overlay composition for storybook pages."""

from __future__ import annotations

import textwrap
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .models import PageSpec

PANEL_TEXT_RGB = (24, 28, 42)
PANEL_BACKGROUND_RGB = (255, 250, 240)
LIGHT_TEXT_RGB = (255, 250, 240)
DARK_SHADOW_RGB = (12, 14, 24)
COVER_TEXT_RGB = (255, 249, 236)

MINIMUM_TEXT_CONTRAST = 4.5
CAPTION_MARGIN = 86
CAPTION_MAX_CHARS = 40
PUBLICATION_MARGIN = 112
DESIGN_PUBLICATION_SIZE = (1275, 1650)
_PUBLICATION_TEXT_PADDING = 24
_PUBLICATION_TITLE_GAP = 30
_AUDIT_MAX_SAMPLES = 4000
_AUDIT_OFFSETS = tuple(
    (dx, dy)
    for radius in (1, 2, 3, 4, 6)
    for dx, dy in (
        (radius, 0),
        (-radius, 0),
        (0, radius),
        (0, -radius),
        (radius, radius),
        (-radius, -radius),
        (radius, -radius),
        (-radius, radius),
    )
)


def contrast_ratio(foreground: tuple[int, int, int], background: tuple[int, int, int]) -> float:
    """Return the WCAG relative-luminance contrast ratio for two RGB colors."""

    def luminance(color: tuple[int, int, int]) -> float:
        channels = []
        for component in color:
            normalized = component / 255
            channels.append(normalized / 12.92 if normalized <= 0.04045 else ((normalized + 0.055) / 1.055) ** 2.4)
        return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]

    lighter = max(luminance(foreground), luminance(background))
    darker = min(luminance(foreground), luminance(background))
    return (lighter + 0.05) / (darker + 0.05)


def validate_text_contrast(*, minimum: float = 4.5) -> float:
    """Validate the fixed overlay palette and return its contrast ratio."""
    ratio = contrast_ratio(PANEL_TEXT_RGB, PANEL_BACKGROUND_RGB)
    if ratio < minimum:
        raise ValueError(f"storybook overlay contrast {ratio:.2f} is below the {minimum:.2f} minimum")
    return ratio


def _caption_layout(page: PageSpec, height: int) -> tuple[list[str], list[str], int, int]:
    title_lines = wrapped_lines(page.title, 24)
    body_lines = wrapped_lines(page.text, CAPTION_MAX_CHARS)
    line_gap = 12
    title_height = 68 * len(title_lines)
    body_height = 48 * len(body_lines)
    box_height = title_height + body_height + 72
    top = height - box_height - 88
    if page.caption_position == "top":
        top = 92
    return title_lines, body_lines, top, box_height


def publication_panel(width: int, height: int) -> tuple[int, int, int, int]:
    """Return the publication-information panel scaled to the canvas width."""
    margin = min(PUBLICATION_MARGIN, max(48, width // 8))
    return (margin - 38, 150, width - margin + 38, height - 170)


def _audit_regions(width: int, height: int, page: PageSpec) -> list[tuple[int, int, int, int]]:
    if page.slug == "cover":
        return [
            (0, 60, width, min(height, 560)),
            (70, max(0, height - 360), width - 70, height - 50),
        ]
    if page.slug == "publication_information":
        return [publication_panel(width, height)]
    _, _, top, box_height = _caption_layout(page, height)
    return [
        (
            CAPTION_MARGIN - 10,
            max(0, top - 40),
            width - CAPTION_MARGIN + 10,
            min(height, top + box_height + 40),
        )
    ]


def audit_rendered_text_contrast(
    image_path: str | Path, page: PageSpec, *, minimum: float = MINIMUM_TEXT_CONTRAST
) -> dict[str, object]:
    """Audit the local raster contrast around the rendered text ink."""
    overlay = page.overlay_box or page.slug == "publication_information"
    if page.slug == "cover":
        ink = COVER_TEXT_RGB
    else:
        ink = PANEL_TEXT_RGB if overlay else LIGHT_TEXT_RGB

    with Image.open(image_path) as source:
        image = source.convert("RGB")
        width, height = image.size
        pixels = image.load()

    ink_points: list[tuple[int, int]] = []
    for x0, y0, x1, y1 in _audit_regions(width, height, page):
        for y in range(max(0, y0), min(height, y1)):
            for x in range(max(0, x0), min(width, x1)):
                if pixels[x, y] == ink:
                    ink_points.append((x, y))
    if not ink_points:
        raise ValueError(f"text contrast audit failed for {page.slug}: ink {ink} not found in rendered text region")

    step = max(1, len(ink_points) // _AUDIT_MAX_SAMPLES)
    ratios: list[float] = []
    backgrounds: list[tuple[int, int, int]] = []
    for x, y in ink_points[::step]:
        best_ratio = 0.0
        best_background: tuple[int, int, int] | None = None
        for dx, dy in _AUDIT_OFFSETS:
            nx, ny = x + dx, y + dy
            if not (0 <= nx < width and 0 <= ny < height):
                continue
            neighbor = pixels[nx, ny]
            if neighbor == ink:
                continue
            ratio = contrast_ratio(ink, neighbor)
            if ratio > best_ratio:
                best_ratio = ratio
                best_background = neighbor
        if best_background is not None:
            ratios.append(best_ratio)
            backgrounds.append(best_background)

    if not ratios:
        raise ValueError(
            f"text contrast audit failed for {page.slug}: no local background pixels adjacent to ink {ink}"
        )
    if len(ratios) * 2 < len(ink_points[::step]):
        raise ValueError(
            f"text contrast audit failed for {page.slug}: too few ink pixels have an adjacent background"
        )
    ratios.sort()
    median_ratio = ratios[len(ratios) // 2]
    if median_ratio < minimum:
        raise ValueError(
            f"text contrast audit failed for {page.slug}: local median contrast {median_ratio:.2f} "
            f"is below the {minimum:.2f} minimum"
        )
    median_background = tuple(
        sorted(background[index] for background in backgrounds)[len(backgrounds) // 2] for index in range(3)
    )
    return {
        "page": page.slug,
        "ink_present": True,
        "contrast_ratio": round(median_ratio, 3),
        "overlay": overlay,
        "background_rgb": list(median_background),
        "sample_count": len(ratios),
    }


def load_font(size: int, *, bold: bool = False) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    candidates = [
        "/System/Library/Fonts/Supplemental/Avenir Next.ttc",
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
        "/Library/Fonts/Arial.ttf",
        "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
    ]
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def text_width(draw: ImageDraw.ImageDraw, line: str, font: ImageFont.ImageFont | ImageFont.FreeTypeFont) -> int:
    bbox = draw.textbbox((0, 0), line, font=font)
    return int(bbox[2] - bbox[0])


def text_height(draw: ImageDraw.ImageDraw, line: str, font: ImageFont.ImageFont | ImageFont.FreeTypeFont) -> int:
    bbox = draw.textbbox((0, 0), line, font=font)
    return int(bbox[3] - bbox[1])


def wrapped_lines(text: str, width: int) -> list[str]:
    lines: list[str] = []
    for paragraph in text.splitlines():
        if not paragraph.strip():
            lines.append("")
            continue
        lines.extend(textwrap.wrap(paragraph, width=width))
    return lines


def pixel_wrapped_lines(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.ImageFont | ImageFont.FreeTypeFont,
    max_width: int,
) -> list[str]:
    lines: list[str] = []
    for paragraph in text.splitlines():
        words = paragraph.split()
        if not words:
            lines.append("")
            continue
        current = words[0]
        for word in words[1:]:
            candidate = f"{current} {word}"
            if text_width(draw, candidate, font) <= max_width:
                current = candidate
            else:
                lines.append(current)
                current = word
        lines.append(current)
    return lines


@dataclass(frozen=True)
class _PublicationLayout:
    title_font: ImageFont.ImageFont | ImageFont.FreeTypeFont
    title_lines: list[str]
    title_line_height: int
    body_font: ImageFont.ImageFont | ImageFont.FreeTypeFont
    body_lines: list[str]
    body_line_height: int
    blank_height: int
    body_top: int


def _draw_publication_text_design(draw: ImageDraw.ImageDraw, page: PageSpec) -> None:
    """Draw the publication text with the fixed portrait design geometry."""
    title_font = load_font(58, bold=True)
    body_font = load_font(32)
    small_font = load_font(26)
    margin = PUBLICATION_MARGIN
    draw.text((margin, 198), page.title, font=title_font, fill=(24, 28, 42, 255))
    y = 296
    for line in wrapped_lines(page.text, 57):
        if not line:
            y += 28
            continue
        font = body_font if y < 690 else small_font
        draw.text((margin, y), line, font=font, fill=(24, 28, 42, 255))
        y += 43 if font is body_font else 36


def _fit_publication_text(
    draw: ImageDraw.ImageDraw, page: PageSpec, panel: tuple[int, int, int, int]
) -> _PublicationLayout:
    """Find the largest font scale whose wrapped publication text fits the panel."""
    text_x = panel[0] + 38
    max_width = max(1, panel[2] - _PUBLICATION_TEXT_PADDING - text_x)
    bottom = panel[3] - _PUBLICATION_TEXT_PADDING
    title_y = panel[1] + 48
    candidate: _PublicationLayout | None = None
    for step in range(41):
        scale = 1.0 - step * 0.05
        if scale < 0.35:
            break
        title_size = max(12, round(58 * scale))
        body_size = max(10, round(32 * scale))
        title_font = load_font(title_size, bold=True)
        body_font = load_font(body_size)
        title_lines = pixel_wrapped_lines(draw, page.title, title_font, max_width)
        body_lines = pixel_wrapped_lines(draw, page.text, body_font, max_width)
        title_line_height = max(round(title_size * 1.17), title_size + 4)
        body_line_height = max(round(body_size * 1.34), body_size + 4)
        blank_height = max(round(body_size * 0.875), 6)
        body_top = title_y + len(title_lines) * title_line_height + _PUBLICATION_TITLE_GAP
        y = body_top + sum(blank_height if not line else body_line_height for line in body_lines)
        candidate = _PublicationLayout(
            title_font=title_font,
            title_lines=title_lines,
            title_line_height=title_line_height,
            body_font=body_font,
            body_lines=body_lines,
            body_line_height=body_line_height,
            blank_height=blank_height,
            body_top=body_top,
        )
        if y <= bottom and all(text_width(draw, line, title_font) <= max_width for line in title_lines):
            if all(text_width(draw, line, body_font) <= max_width for line in body_lines):
                return candidate
    assert candidate is not None
    return candidate


def draw_publication_text(image: Image.Image, page: PageSpec) -> None:
    validate_text_contrast()
    draw = ImageDraw.Draw(image, "RGBA")
    width, height = image.size
    panel = publication_panel(width, height)
    draw.rounded_rectangle(panel, radius=28, fill=(255, 250, 240, 232), outline=(35, 38, 55, 170), width=4)
    if (width, height) == DESIGN_PUBLICATION_SIZE:
        _draw_publication_text_design(draw, page)
        return
    layout = _fit_publication_text(draw, page, panel)
    text_x = panel[0] + 38
    y = panel[1] + 48
    for line in layout.title_lines:
        draw.text((text_x, y), line, font=layout.title_font, fill=(24, 28, 42, 255))
        y += layout.title_line_height
    y = layout.body_top
    for line in layout.body_lines:
        if not line:
            y += layout.blank_height
            continue
        draw.text((text_x, y), line, font=layout.body_font, fill=(24, 28, 42, 255))
        y += layout.body_line_height


def draw_page_text(image: Image.Image, page: PageSpec) -> None:
    if page.slug == "publication_information":
        draw_publication_text(image, page)
        return
    draw = ImageDraw.Draw(image, "RGBA")
    width, height = image.size
    title_font = load_font(58, bold=True)
    text_font = load_font(37)
    margin = CAPTION_MARGIN
    title_lines, body_lines, top, box_height = _caption_layout(page, height)
    line_gap = 12
    if page.overlay_box:
        validate_text_contrast()
        draw.rounded_rectangle(
            (margin - 28, top - 30, width - margin + 28, top + box_height),
            radius=24,
            fill=(255, 250, 240, 224),
            outline=(35, 38, 55, 190),
            width=4,
        )
        text_color = (24, 28, 42, 255)
    else:
        text_color = (255, 250, 240, 255)
        shadow_color = (12, 14, 24, 210)
        y_shadow = top + 4
        for line in title_lines:
            draw.text((margin + 4, y_shadow), line, font=title_font, fill=shadow_color)
            y_shadow += 68
        y_shadow += line_gap
        for line in body_lines:
            draw.text((margin + 4, y_shadow), line, font=text_font, fill=shadow_color)
            y_shadow += 48
    y = top
    for line in title_lines:
        draw.text((margin, y), line, font=title_font, fill=text_color)
        y += 68
    y += line_gap
    for line in body_lines:
        draw.text((margin, y), line, font=text_font, fill=text_color)
        y += 48
