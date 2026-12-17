# Quickstart

From a standalone checkout, use the [SDK setup and build instructions](../README.md#standalone-repository-project-root).
The commands below apply from the Template monorepo root with its environment
prepared.

```bash
uv run python scripts/pipeline/stage_02_analysis.py --project templates/template_storybook
open projects/templates/template_storybook/output/pdf/the-shape-between.pdf
```

Run tests:

```bash
uv run pytest projects/templates/template_storybook/tests/ \
  --cov=projects/templates/template_storybook/src --cov-fail-under=90
```
