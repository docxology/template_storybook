# Rendering Pipeline

Template Stage 02 runs the scripts listed in the
[manuscript configuration](manuscript/config.yaml). The cover and numbered
page scripts write PNGs to `output/figures/storybook_pages/`. The
[final script](../scripts/90_build_storybook_pdf.py) also works on its own
in a prepared project. It rerenders every configured page before assembling
the book at the configured PDF path. It then writes the contact sheet, JSON
manifest, and Markdown summary. Use the [output guide](output_conventions.md)
to identify the bundled paths and read the manifest.

Template Stage 03 separately renders the descriptive manuscript, and Stage
04 validates it. Use the [manuscript guide](manuscript/README.md) for the
source and the [quickstart](quickstart.md) for the monorepo and standalone
entry points.
