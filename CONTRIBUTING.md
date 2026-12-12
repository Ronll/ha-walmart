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

Both must pass; coverage must stay at 100%. CI also runs hassfest and the HACS validation.

## Reporting a new Walmart email

Open a [new email pattern issue](https://github.com/Ronll/ha-walmart/issues/new?template=new_email_pattern.yml) with the subject line and the status it should map to. Remove your name, address, and order number first. See "Adding or changing an email pattern" in [AGENTS.md](AGENTS.md) to implement it yourself.

## Releases

1. Move the "Unreleased" entries in `CHANGELOG.md` under a new version heading.
2. Bump `version` in `custom_components/walmart/manifest.json` and `pyproject.toml`.
3. After merge, tag `vX.Y.Z` on `main` and push the tag; the Release workflow publishes the GitHub release that HACS picks up.
