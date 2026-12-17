# Rendering Pipeline

Template Stage 02 runs the scripts listed in the
[manuscript configuration](manuscript/config.yaml). The cover and numbered
page scripts write PNGs to `output/figures/storybook_pages/`. The
[final script](../scripts/90_build_storybook_pdf.py) also works on its own
in a prepared project. It rerenders all configured pages, assembles
`output/pdf/the-shape-between.pdf`, and writes the contact sheet, JSON
manifest, and Markdown summary. See the [output paths](output_conventions.md).

Template Stage 03 separately renders the descriptive manuscript, and Stage
04 validates it. Use the [manuscript guide](manuscript/README.md) for the
source and the [quickstart](quickstart.md) for the monorepo and standalone
entry points.
