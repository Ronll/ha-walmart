# AGENTS.md: HA Walmart dev agent

## Role

The **HA Walmart dev agent** is the AI coding agent that develops and maintains this repository. It writes features, fixes bugs, keeps dependencies and tooling current, adds new Walmart email patterns, and opens pull requests. Humans review and merge. Any agent working here (Claude Code, Cursor, Codex, Copilot, …) acts as this dev agent and follows this file.

## Project

A Home Assistant custom integration (domain `walmart`, display name "Walmart"), distributed through HACS. It is a general Walmart integration that grows feature by feature:

1. **Delivery status** (shipped): classifies Walmart delivery emails delivered by the core IMAP integration.
2. **Roadmap:** add items to the Walmart cart and other account actions. Not implemented yet; do not start them without an issue/request.

## Architecture

```text
custom_components/walmart/
├── __init__.py       # entry setup: builds one object per feature, forwards platforms
├── models.py         # WalmartData (runtime_data): one attribute per feature
├── const.py          # integration-wide constants (DOMAIN, IMAP event name)
├── config_flow.py    # UI setup (pick IMAP mailbox) + options (keywords, senders)
├── entity.py         # WalmartEntity base: shared "Walmart" service device
├── sensor.py         # sensor platform: collects sensors from all features
├── event.py          # event platform: collects event entities from all features
├── strings.json      # UI strings (translations/en.json mirrors it)
├── icons.json
└── delivery/         # feature module: delivery status from email
    ├── const.py      # DeliveryStatus, default keywords, announcements
    ├── classifier.py # PURE functions: subject (+text) -> DeliveryUpdate | None
    └── tracker.py    # listens to `imap_content`, dedupes, persists, fires events
```

- Data flow: core IMAP fires `imap_content` → `DeliveryTracker` filters by IMAP entry, `initial`, and sender → `classify()` → dedupe and age checks → `walmart_delivery_status_changed` bus event + listeners (sensor and event entity).
- `classifier.py` has no Home Assistant imports; keep it that way so it stays trivially testable.
- State is persisted with `homeassistant.helpers.storage.Store` (`walmart.<entry_id>.delivery`).
- **Adding a feature:** create `custom_components/walmart/<feature>/`, add its object to `WalmartData`, build it in `async_setup_entry`, and add its entities in the existing platform files (add a platform to `PLATFORMS` if needed). Do not restructure existing features.

## Commands

```bash
uv sync                                   # set up .venv (Python 3.14) with all dev tools
uv run pre-commit install                 # optional: run hooks on every commit
uv run pre-commit run --all-files         # all linters: ruff, mypy, yamllint, prettier, markdownlint, codespell, …
uv run pytest                             # tests + coverage (must stay at 100%)
uv run ruff check --fix . && uv run ruff format .
uv run mypy                               # strict
```

CI (GitHub Actions) runs: `Lint` (pre-commit), `Tests` (pytest), `Validate` (hassfest + HACS). `Release` runs when a `vX.Y.Z` tag is pushed.

## Rules

- **All linters and tests must pass locally before opening any PR, and CI must be green before merge.** Never weaken a linter rule, lower coverage, or skip a test to get green; fix the code. If a rule truly does not fit, disable it narrowly with a comment explaining why.
- Async only; no blocking I/O in the event loop. Typed code (mypy strict).
- Follow current Home Assistant conventions: config entries with `runtime_data`, `has_entity_name`, translation keys, `icons.json`, no YAML config.
- Use `probatio` for schemas (Home Assistant core replaced `voluptuous` with it).
- Relative imports inside `custom_components/walmart`; absolute imports in tests.
- Keep user-visible strings in `strings.json` and copy changes to `translations/en.json`.
- **Privacy:** never commit real personal data. Test fixtures contain only email subjects and generic snippets; replace names, addresses, and order numbers.
- Semver: bump `manifest.json` `version` and `pyproject.toml` `version` together, and update `CHANGELOG.md` under "Unreleased" in every PR.
- Conventional, focused commits; one logical change per commit.

## Adding or changing an email pattern

1. Get the exact subject line (and the snippet if useful), with personal data removed.
2. Add it to `tests/fixtures/walmart_emails.json` with the expected `status`, `items`, `eta` (use `null` and `"status": null` for emails that must be ignored).
3. If it is not classified correctly, update `DEFAULT_KEYWORDS` or `DEFAULT_IGNORE_KEYWORDS` in `delivery/const.py`. Keywords are lowercase phrases matched against the subject headline (text before the first `": "`). Check the order in `STATUS_PRIORITY` when a phrase could match two statuses.
4. Add a parametrized case to `tests/delivery/test_classifier.py` if the fixture alone does not cover the edge case.
5. Update the keyword table in `README.md` and the changelog, then run lint and tests.

Existing config entries keep the keyword options saved at setup; new defaults only reach new installs (or options added in a later version, which fall back to defaults). Say so in the changelog when defaults change.
