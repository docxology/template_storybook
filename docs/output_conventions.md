# Generated output

The [complete book builder](../src/storybook/rendering.py) loads
[`content/story.yaml`](../content/story.yaml) from the selected project root.
The bundled story writes the paths below.

| Output | Purpose |
| --- | --- |
| `output/figures/storybook_pages/` | Full-page PNGs in the configured page order. Filenames come from the page specs. |
| `output/pdf/the-shape-between.pdf` | Primary illustrated book. Its path comes from `storybook.output_pdf`. Set a custom value to a relative path under the selected project root. |
| `output/figures/storybook_contact_sheet.png` | Inspection image assembled from the ordered page PNGs. |
| `output/data/storybook_manifest.json` | Story metadata and the render results for this native build. |
| `output/reports/storybook_summary.md` | Page and illustration counts plus the PDF, image-directory, and contact-sheet paths. |

## Read the manifest

[`storybook_variables(spec)`](../src/storybook/story.py) supplies the title,
subtitle, trim-size name, page count, cast, and ordered `pages` records.
Each page record includes its number, slug, scene and generated
`alt_text`. The builder adds `render` from the
[`RenderResult` serializer](../src/storybook/models.py). It contains
the PDF path, page count, ordered image paths, and the manifest, summary,
and contact-sheet paths. For paths inside the supplied project root,
the serializer writes project-relative paths.

### Read the per-page contrast audit

`render.text_contrast_audit` contains one record per configured page, in
the same order as `pages` and `render.image_paths`. The
[contrast helper](../src/storybook/text_layout.py) returns these fields.

| Field | Meaning |
| --- | --- |
| `page` | The page slug. |
| `ink_present` | The exact expected ink RGB value occurs somewhere in the page PNG after conversion to RGB. Every recorded result has `true`. |
| `contrast_ratio` | The relative-luminance ratio of the declared ink and background colors, rounded to three decimal places. The audit compares the unrounded ratio with 4.5. |
| `overlay` | True when the page sets `overlay_box` or has the slug `publication_information`. The cover always uses its own declared color pair. |

The ratio describes a declared palette pair and the ink check scans the
entire image for an exact color match. For checks that sample rendered
panel colors in the caption region, see the
[contrast tests](../tests/test_contrast_audit.py).

The helper raises `ValueError` when the expected ink is missing or the
declared contrast ratio is below 4.5. The builder runs that audit after
writing the page PNGs, PDF, and contact sheet and before writing the
manifest and summary. Use the build result and its fresh manifest together.
A failed audit can leave updated images and PDF alongside reports from
an earlier run.

## Inspect or rebuild

The complete builder refreshes every configured page. It removes stale
PNG filenames from the page output directory before drawing the current
set. Use a disposable project checkout to inspect fresh results.

The [Template manuscript](manuscript/README.md) describes the project and
has its own PDF, HTML, and validation reports. Template's copy step may
place deliverables under `output/templates/template_storybook/` in the
monorepo.
