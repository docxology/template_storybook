# Changelog

All notable changes to `compliance-template_storybook` are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed

- Validate the storybook PDF destination before rendering so a build cannot
  overwrite project inputs through a misconfigured path or file link.
- Render only the six numbered manuscript sections in both the standalone
  configuration and the fork example.
- Align the CodeMeta version with the package and citation metadata.

### Security

- Pin the checkout and uv setup actions in CI to full commit hashes.

## [0.2.0] - 2026-12-26

### Added

- Docxology public-repository standard surfaces: `docs/`, `docs/manuscript/`,
  `docs/api/`, `docs/guides/`, verification notes, citation metadata, tests/CI
  baseline, and version alignment.
