# Rendering Pipeline

Stage 02 runs the configured scripts in `docs/manuscript/config.yaml`.

The cover and each numbered page render first as PNG files in
`output/figures/storybook_pages/`. The final script assembles those images into
`output/pdf/the-shape-between.pdf`, writes the deterministic inspection sheet
to `output/figures/storybook_contact_sheet.png`, and writes manifest files under
`output/data/` and `output/reports/`.

## Trim sizes

`content/story.yaml` declares `trim_size` and the page dimensions. Supported
named sizes are `portrait` (1275×1650, the design canvas), `square` (900×900),
and `widescreen` (1600×900); `custom` accepts any positive dimensions. Scene
artwork is scaled uniformly to fit a non-portrait canvas, while the default
portrait render is unchanged.
