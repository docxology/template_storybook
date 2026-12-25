# Output Conventions

- Page PNGs: `output/figures/storybook_pages/`
- Contact sheet: `output/figures/storybook_contact_sheet.png` (inspection aid,
  not the primary full-page artifact)
- Primary storybook PDF: `output/pdf/the-shape-between.pdf`
- Manifest: `output/data/storybook_manifest.json` (includes page-level alt text
  and contact-sheet provenance)
- Summary: `output/reports/storybook_summary.md`

## Read the manifest

`output/data/storybook_manifest.json` mirrors the loaded story and records the
rendered artifact paths relative to the project root, so the manifest never
contains checkout-absolute paths.

- `title`, `subtitle`, `page_count`, and `characters` describe the loaded story.
- `pages` lists each page in story order with its `number`, `slug`, `title`,
  `scene`, `overlay_box`, `caption_position`, generated `alt_text`, and
  `caption_zone` metadata.
- `render` holds `output_path`, the ordered `image_paths`, `manifest_path`,
  `summary_path`, `contact_sheet_path`, and the per-page
  `text_contrast_audit` entries produced while rendering.
