# AGENTS - `template_storybook`

`template_storybook` is a public, standalone exemplar for full-page creative
PDFs. It renders a deterministic illustrated storybook from `content/story.yaml`
using project-local source code and thin Stage-02 scripts.

## Contract

- `content/story.yaml` owns the story text, cast, page order, overlay choice,
  and palettes.
- `src/storybook/` owns character generation, page validation, illustration,
  text overlay, accessible page metadata, contact-sheet generation, manifest
  writing, and PDF assembly.
- `scripts/` may only select a page or final artifact and call `src/storybook/`.
- `output/` is generated; regenerate it through scripts rather than editing it.

Configuration entry points are [story data](content/story.yaml) and the
[manuscript configuration](docs/manuscript/config.yaml). Keep the
[example configuration](docs/manuscript/config.yaml.example) aligned for forks.
See the [documentation index](docs/README.md) for interface and rendering guides.

For project-scale decisions and negative controls, follow the repository memory
and decision-record rule in
[`docs/rules/memory_and_decision_records.md`](https://github.com/docxology/template/blob/5f6566160ed5787b91a20fab984d31ce1366a8ee/docs/rules/memory_and_decision_records.md).

## Verification

For a standalone export, use the [prepared checkout instructions](README.md#standalone-repository-project-root).
In the Template monorepo, run from the Template root:

```bash
uv run pytest projects/templates/template_storybook/tests/ --cov=projects/templates/template_storybook/src --cov-branch --cov-fail-under=90
uv run python scripts/pipeline/stage_02_analysis.py --project templates/template_storybook
uv run python scripts/pipeline/stage_03_render.py --project templates/template_storybook
uv run python scripts/pipeline/stage_04_validate.py --project templates/template_storybook
uv run python scripts/pipeline/stage_05_copy.py --project templates/template_storybook
```

After illustration changes, inspect the full PDF and the generated
`projects/templates/template_storybook/output/figures/storybook_contact_sheet.png`.

## Publishing

This project is public and forkable, but the bundled story is illustrative
fiction. Do not present it as a sourced children's book, field study, or real
child-development intervention.
