# Contributing

Thanks for helping! This repository is developed and maintained by an AI dev agent (see [AGENTS.md](AGENTS.md)) with human review; human contributions follow the same rules.

## Setup

Requirements: [uv](https://docs.astral.sh/uv/) (it installs Python 3.14 for you) and Node.js (used by the prettier and markdownlint hooks).

```bash
uv sync
uv run pre-commit install
```

## Before opening a pull request

```bash
uv run pre-commit run --all-files
uv run pytest
```

Both must pass; coverage must stay at 100%. The hooks include ruff, mypy (strict), basedpyright, codespell, yamllint, prettier, markdownlint, zizmor and a version consistency check. Tests use the official [`pytest-homeassistant`](https://pypi.org/project/pytest-homeassistant/) package, pinned to the same version as `homeassistant`. CI also runs hassfest and the HACS validation.

## Reporting a new Walmart email

Open a [new email pattern issue](https://github.com/Ronll/ha-walmart/issues/new?template=new_email_pattern.yml) with the subject line and the status it should map to. Remove your name, address, and order number first. See "Adding or changing an email pattern" in [AGENTS.md](AGENTS.md) to implement it yourself.

## Releases

See "Releases and versioning" in [AGENTS.md](AGENTS.md). In short: bump `version` in `manifest.json` and `pyproject.toml`, move the "Unreleased" changelog entries under `## [X.Y.Z] - YYYY-MM-DD`, merge, then push the tag `vX.Y.Z` on `main`. The Release workflow refuses tags that do not match the manifest, pyproject and changelog.
