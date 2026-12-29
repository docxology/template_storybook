# Storybook interfaces

The installed import is `storybook`. Its [initializer](../../src/storybook/__init__.py)
enumerates the package exports. The [standalone setup](../../README.md#standalone-repository-project-root)
describes the standalone environment, and the [quickstart](../quickstart.md)
shows how to produce the illustrated book. Rendering is local. The project
does not expose an HTTP API or fetch illustrations from a service.

## Python exports

| Purpose | Exported names and behavior |
| --- | --- |
| Story and page types | [`Character`, `PageSpec`, `StorybookSpec`, `RenderResult`](../../src/storybook/models.py) are frozen dataclasses. The spec finds pages by slug or number and raises `KeyError` for an unknown page. The render result records paths and page count. |
| Load and validate input | [`load_storybook`, `TRIM_SIZES`, `validate_accessibility_metadata`, `storybook_variables`](../../src/storybook/story.py). Load `content/story.yaml` from a project root into a validated spec. The loader enforces a nonempty page list, contiguous page numbers starting at zero, safe filename slugs, six-digit RGB hex colors, a project-contained relative output path, and dimensions for recognized trim sizes. The metadata validator returns issue strings and the variable builder returns a dictionary with cast, page, and generated alternative text. |
| Create and find characters | [`generate_character`, `generate_cast`, `character_by_id`, `child_pair`](../../src/storybook/characters.py). Construct validated cube or tetrahedron shapes with six-digit RGB hex fill and accent colors, validate a nonempty cast with unique IDs, look up a character with `None` for a miss, or retrieve the bundled pair with IDs `tessa` and `ciro`. The last helper raises `ValueError` if either ID is missing. |
| Render and assemble | [`render_story_page`, `render_story_number`, `render_all_images`, `build_contact_sheet`, `build_storybook_pdf`](../../src/storybook/rendering.py). The first two create a PNG selected by slug or number. The all-images function returns the PNG paths in configured order. The contact-sheet builder accepts ordered image paths and writes a separate PNG. The PDF builder rerenders the images and returns a `RenderResult` for the PDF, page PNGs, contact sheet, JSON manifest, and Markdown summary. Non-portrait canvases scale the scene artwork to fit the configured page. |
| Audit text contrast | [`contrast_ratio`, `validate_text_contrast`, `audit_rendered_text_contrast`](../../src/storybook/text_layout.py). Compute the relative-luminance ratio of two RGB colors, check the fixed overlay palette against a configurable threshold (default 4.5), or sample the local background around rendered text ink and fail when the measured raster contrast is below the threshold. |

A minimal read-only inspection after setup is `load_storybook(Path("."))`.
See the [story data guide](../../content/README.md) for editable input.
`load_storybook` requires `storybook.output_pdf` to name a `.pdf` file under
`output/` relative to the project root. It rejects parent segments and symbolic
links. An existing destination must be a regular file with a single hard link.
Validation runs before full renders remove obsolete PNGs in
`output/figures/storybook_pages/`.

## Page accessibility metadata

[`validate_accessibility_metadata(spec)`](../../src/storybook/story.py)
returns a tuple of issue strings, or an empty tuple when its checks pass.
It checks the story title and subtitle, duplicate page slugs, blank page
titles, scenes or text, and caption positions. `load_storybook(project_root)`
raises `ValueError` on these issues when loading `content/story.yaml`.
The YAML loader also checks field shapes and supplies `bottom` when
`caption_position` is omitted. The accepted positions are `top` and
`bottom`.

`storybook_variables(spec)` returns a mapping whose `pages` list holds
the page records in story order. Each page's generated `alt_text` uses
its title, scene, and story text. Its `caption_zone` contains the
selected `position` and fixed `minimum_height` metadata value of `120`.
[Page text drawing](../../src/storybook/text_layout.py) uses the caption
position and the wrapped text to calculate the layout for ordinary story
pages.

The [native PDF builder](../../src/storybook/rendering.py) draws each
rendered page as an image. It writes the page descriptions only to the
[JSON manifest](../output_conventions.md#read-the-manifest). The Template
manuscript has a separate [figure registry](../manuscript/assets/figure_registry.json)
that supplies `metadata.alt_text` for its contact-sheet figure.

## Scripts and implementation

The [script guide](../../scripts/README.md) maps the thin wrappers for the
cover, numbered pages, and complete PDF. For the JSON output, see the
[manifest contract](../output_conventions.md#read-the-manifest).
The wrappers accept
`--project-root PATH` and delegate into the package. The Template stages in the
[rendering guide](../rendering_pipeline.md) run from the Template monorepo.

For internal changes, start with [the source guide](../../src/storybook/README.md).
[`illustration.py`](../../src/storybook/illustration.py) draws scenes with Pillow
and calls [`text_layout.py`](../../src/storybook/text_layout.py) for fonts,
wrapping, and overlays. [`rendering.py`](../../src/storybook/rendering.py)
assigns page paths, assembles the PDF using ReportLab, and writes the output
manifest. Keep these responsibilities in the package so the scripts remain
selectors.
