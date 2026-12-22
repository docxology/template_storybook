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

`render.text_contrast_audit` contains one rendered text contrast result
per page in the same order. Read this alongside the page metadata. The
[contrast checks](../tests/test_contrast_audit.py) cover page text and
declared colors.

## Inspect or rebuild

The complete builder refreshes every configured page. It removes stale
PNG filenames from the page output directory before drawing the current
set. Use a disposable project checkout to inspect fresh results.

The [Template manuscript](manuscript/README.md) describes the project and
has its own PDF, HTML, and validation reports. Template's copy step may
place deliverables under `output/templates/template_storybook/` in the
monorepo.
