# AGENTS.md: HA Walmart dev agent

This file is the single source of instructions for AI coding agents in this repository (Claude Code, Cursor, Codex, Copilot, …). There is deliberately no `CLAUDE.md` or editor-specific rules file; do not add one.

## Role

The **HA Walmart dev agent** develops and maintains this repository. It writes features, fixes bugs, keeps dependencies and tooling current, adds new Walmart email patterns, and opens pull requests. Humans review and merge.

## Project

A Home Assistant custom integration (domain `walmart`, display name "Walmart"), distributed through HACS and the Home Assistant Marketplace (built into HA since 2026.11; HACS rules still apply). It grows feature by feature:

1. **Delivery status** (shipped): classifies Walmart delivery emails delivered by the core IMAP integration.
2. **Cart link** (shipped): the `walmart.create_cart_link` action builds Walmart's add-to-cart URL. No login, no network call.
3. **Roadmap:** account actions (orders, reading or changing the cart directly). Not implemented. Do not start them without an issue or request, and read [Walmart account access](#walmart-account-access-future-design-note-not-implemented) first. Account login, cookie handling and browser automation are deliberately left out until they are needed.

## Standing rules

1. **Work from the latest best practices, not from memory.** Before a change, check the live sources for anything it touches and prefer them over training data or tutorials (most still show outdated patterns):
   - [HA developer docs](https://contributors.home-assistant.io/) and the [developer blog](https://contributors.home-assistant.io/blog/) ([RSS](https://contributors.home-assistant.io/blog/rss.xml); the docs moved from `developers.home-assistant.io`, which redirects) for breaking changes and deprecations.
   - The [Integration Quality Scale rules](https://contributors.home-assistant.io/core/quality-scale/).
   - [HACS publishing requirements](https://hacs.xyz/docs/publish/start/) and [integration requirements](https://hacs.xyz/docs/publish/integration/).
   - Latest releases of Home Assistant, `pytest-homeassistant`, ruff, mypy, basedpyright and every pre-commit hook (PyPI / GitHub releases).
2. **Keep dependencies fresh.** Dependabot covers GitHub Actions, uv and pre-commit (7-day cooldown). Also run `uv run pre-commit autoupdate` and `uv lock --upgrade` periodically, and act on HA deprecations before their removal release.
3. **Strict static checking and Python best practices are mandatory.** Every linter, type checker and test, including the 100% coverage threshold, must pass locally (`uv run pre-commit run --all-files` and `uv run pytest`) before any PR, and CI must be green before merge. Never weaken a rule, lower coverage, or skip a test to get green; fix the code. If a rule truly does not fit, disable it narrowly (per line or per file) with a comment explaining why.
4. **Privacy.** Never commit personal data: no real names, addresses, order numbers, email addresses, tokens or exported mail in code, fixtures, docs, commits or logs. Use `example.com` addresses and generic item names. Diagnostics must redact anything that can identify a person.
5. **Keep this file current.** Whenever you learn something a future agent would need (a new HA convention, a CI quirk, a design decision, a gotcha), add it here in the same PR. Keep it repo-scoped and concise; link to primary sources instead of copying them.

## Architecture

```text
custom_components/walmart/
├── __init__.py          # setup/unload/migrate/remove entry; builds one object per feature
├── models.py            # WalmartData (runtime_data, one attribute per feature) + WalmartConfigEntry alias
├── const.py             # integration-wide constants (DOMAIN, IMAP event name)
├── config_flow.py       # user step (pick IMAP mailbox), reconfigure, options (keywords, senders, max age)
├── diagnostics.py       # config entry diagnostics with redaction
├── entity.py            # WalmartEntity base: shared "Walmart" service device
├── sensor.py / event.py # platforms: collect entities from all features
├── services.yaml        # action fields and selectors (names/descriptions live in en.json)
├── translations/en.json # all UI strings (no strings.json in custom integrations)
├── icons.json
├── brand/icon.png, icon@2x.png  # original generic icon (256/512 px); never the Walmart logo
├── quality_scale.yaml   # IQS self-assessment, every rule listed
└── delivery/            # feature module: delivery status from email
    ├── const.py         # DeliveryStatus, default keywords, STATUS_PRIORITY, announcements
    ├── classifier.py    # PURE functions: subject (+text) -> DeliveryUpdate | None
    └── tracker.py       # listens to imap_content, filters, dedupes, persists, fires events
├── cart/                # feature module: add-to-cart links (no login)
│   ├── const.py         # action/field names, ADD_TO_CART_URL, limits
│   ├── link.py          # PURE: CartItem list -> URL (the only place the URL format lives)
│   └── services.py      # walmart.create_cart_link schema + handler (registered in async_setup)
scripts/check_versions.py  # version consistency check (pre-commit + release workflow)
```

**Feature modules.** Each feature lives in `custom_components/walmart/<feature>/`. To add one: create the package, add its object to `WalmartData`, build it in `async_setup_entry` (register cleanup with `entry.async_on_unload`), and add its entities in the existing platform files (add to `PLATFORMS` if a new platform is needed). Do not restructure existing features. A stateless feature that only offers actions (like `cart`) needs no `WalmartData` attribute.

**Actions** ([actions](https://contributors.home-assistant.io/core/integrations/actions/), [action-setup](https://contributors.home-assistant.io/core/quality-scale/action-setup/)): each feature exposes `async_setup_services(hass)` (a `@callback` that calls `hass.services.async_register`), which `async_setup` in `__init__.py` calls once. Actions stay registered when entries unload. `CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)` is required once `async_setup` exists. Describe fields and selectors in `services.yaml`, and put the action name, description and field texts under `services` in `en.json`. Object-selector sub-field labels go under `selector.<translation_key>.fields`, and the icon under `services` in `icons.json`. Use `SupportsResponse.ONLY` for actions that only return data. Validate shape with the probatio schema (HA raises `probatio.Invalid` itself). Raise `ServiceValidationError` (bad input) or `HomeAssistantError` (failure) with `translation_domain`, `translation_key` and placeholders, and put the messages under `exceptions` in `en.json`.

**Delivery data flow.** Core IMAP fires `imap_content` → `DeliveryTracker._event_filter` (IMAP entry, `initial`, sender) → `classify()` → dedupe and age checks → `walmart_delivery_status_changed` bus event + tracker listeners (sensor, event entity). Nothing is polled.

- `classifier.py` has no Home Assistant imports; keep it that way so it stays trivially testable.
- State is persisted with `Store` under `walmart.<entry_id>.delivery` and deleted in `async_remove_entry`.
- `imap_content` keys: `entry_id`, `server`, `username`, `search`, `folder`, `initial`, `date`, `sender`, `subject`, `uid`, `parts`; `text`/`headers` only if the IMAP entry enables them (and `text` is truncated). Never assume `text` exists.

**Cart link.** `cart/link.py` builds `https://www.walmart.com/sc/cart/addToCart?items=ID_QTY,...` ([Walmart I/O docs](https://walmart.io/docs/atc/v1/add-to-cart)); keep it free of Home Assistant imports. Semantics to preserve and document:

- Opening the link adds the items **on top of** quantities already in that browser's cart. It never sets or removes, and HA cannot see or verify the cart. Signed out, the items go to a guest cart that merges on sign-in. Items can join an already placed order that is still open for changes.
- Item IDs are the numeric `usItemId` from a product URL. Duplicate IDs are rejected, because Walmart does not document how they combine. The quantity is always written out (`ID_1`). Links are capped at 12 items: one 2026 link builder took that limit from Walmart's affiliate cart page, so this repo refuses longer lists instead of letting them be cut silently.
- Availability depends on the user's store and address. The optional `storeId`/`offers` URL parameters are not supported yet.
- Never fetch walmart.com from HA to resolve products or check the link.

**Edge cases the tracker must keep handling:**

- **Startup replay:** core IMAP re-sends the newest matching email after every HA start with `initial: true` (its "last message" memory is lost). The tracker fingerprints `date|subject`, persists the last 50 fingerprints, and never announces the same email twice.
- **Re-trigger within a run:** core IMAP sets `initial: false` when the same message is reported again; those events are dropped in the filter.
- **Max age:** emails older than `max_age_hours` (default 24) update the sensor silently; no bus event, no event-entity trigger.
- **Out of order:** an email older than the current status is ignored (but remembered as seen).
- **Only the newest email:** core IMAP reports only the newest message matching its search, so users should search for Walmart mail only (documented in README).
- **Mailbox filter:** with an IMAP entry selected, events from other IMAP entries are ignored; with none (`unique_id` `all`), all are accepted.

## Home Assistant conventions used here

Verified against live docs on 2026-12-12; re-verify before changing them.

- `async_setup_entry`/`async_unload_entry`/`async_migrate_entry` return `None` and raise `ConfigEntryNotReady`/`ConfigEntryError` on failure; unload with `async_unload_platforms_or_raise` ([blog](https://contributors.home-assistant.io/blog/2026/10/23/config-entry-methods-return-none/)).
- Typed `entry.runtime_data` (`WalmartConfigEntry = ConfigEntry[WalmartData]`), never `hass.data`.
- Entities: `_attr_has_entity_name = True`, `translation_key`, stable `unique_id` from the entry ID, `icons.json`, `PARALLEL_UPDATES = 0` in every platform, subscribe in `async_added_to_hass` with `async_on_remove`.
- Config flow: `VERSION`/`MINOR_VERSION` (now 1.1) with `async_migrate_entry` scaffolding; bump `MINOR_VERSION` for additive changes, `VERSION` for breaking ones, and add a guarded migration step. Always pass `step_id=` to `async_show_form`/`async_show_menu` (required from 2027.5). Options use `OptionsFlowWithReload`; never add an update listener as well (error since 2026.12).
- Schemas use `probatio` (voluptuous is banned via ruff TID251). `from __future__ import annotations` is banned (Python 3.14+).
- Translations: only `translations/en.json`, every string written out in full; `[%key:…%]` references do not work in custom integrations ([docs](https://contributors.home-assistant.io/core/integrations/translations/)). Shared abort reasons such as `already_in_progress` and `reconfigure_successful` are translated centrally.
- Manifest keys: `domain`, `name`, `version`, `documentation`, `issue_tracker`, `codeowners`, `config_flow`, `integration_type: service`, `iot_class: cloud_push` (same as core IMAP: the data comes from a cloud mailbox), `categories`, `connectivity`. The HACS action fails on unknown `categories`/`connectivity` values; check the [category](https://contributors.home-assistant.io/core/integrations/categories/) and [connectivity](https://contributors.home-assistant.io/core/integrations/connectivity/) lists.
- Brand images live in `brand/` (HA 2026.3+). Custom integrations must not use Walmart or Home Assistant branded images.
- Diagnostics redact `senders`, `subject` and `items`. Extend `TO_REDACT` whenever new personal data is stored, and add `ISSUE_KEYS_TO_REDACT` if repair issues ever carry such data.
- Repair issues (when added) pass `config_entry_id=` so they are removed with the entry.
- Keep `quality_scale.yaml` honest: target all Bronze rules; Silver unloading, parallel updates and coverage; Gold diagnostics, translations, entity category/device class and reconfigure; Platinum strict typing. Exemptions need a specific reason.

## Walmart account access (future design note, not implemented)

Distilled from research done in 2026-12. Re-check Walmart's current terms and API offerings before acting on it.

- **Walmart has no consumer API or OAuth.** Its developer APIs are for sellers, suppliers, advertisers and affiliates (product search, no account access). The Agent Gateway (MCP, announced 2026-10-21) is invite-only and is the only sanctioned account route. Check it first.
- **Terms:** since 2026-10-21, Walmart's Terms of Use (section 16.L) and Agentic Access Terms allow agents into an account only through methods Walmart makes available or approves. Agents must not circumvent human-vs-bot checks or hide that they are agents. Browser automation even of a user-run browser may still fall outside that, so the docs must say the feature is unofficial and puts the user's account at risk.
- **If account access is ever added, the only acceptable approach** is a real, **headed** (never headless) browser that the user runs and signs in to manually, exposed to HA over the Chrome DevTools Protocol (CDP) on a separate browser profile. Anything else is out: no username/password login by HA, no stored Walmart credentials, no cookie export or replay, no stealth or anti-detect browsers, no fingerprint spoofing, and no bot-check evasion of any kind. Bundling Playwright, Selenium or Camoufox is also out.
- **Classify errors separately:**
  - Signed out (redirect to sign-in, `x-auth-status` not `passed`): `ConfigEntryAuthFailed`, then a reauth flow asking the user to sign in again in their browser.
  - Bot block or human check (HTTP 412/418/429/456, a `/blocked` page, "Robot or human?" or `px-captcha` content, a reset connection): a repair issue (with `config_entry_id=`) telling the user to open walmart.com and clear the check. Pause. **Never retry a block automatically**, and never treat it as reauth.
  - Changed site (retired GraphQL persisted-query hash, unexpected HTML or JSON): a repair issue saying the integration needs an update.
  - Plain throttling: back off.
  - Require repeated confirmation before declaring the session dead.
- Keep it human-paced (seconds between requests, slow polling) and make it an optional, isolated feature module. Re-read the cart after any change before reporting success. Redact everything account-related in diagnostics, including `ISSUE_KEYS_TO_REDACT`.
- Prefer the no-login paths (email for order status, cart links for adding) whenever they cover the need.

## Commands

```bash
uv sync                                   # .venv with Python 3.14 and all dev tools
uv run pre-commit install                 # optional: run hooks on every commit
uv run pre-commit run --all-files         # all hooks (see below)
uv run pytest                             # tests + coverage (must stay at 100%)
uv run pytest --snapshot-update           # only when a snapshot change is intended; review the diff
uv run ruff check --fix . && uv run ruff format .
uv run mypy                               # strict + warn_unreachable
uv run basedpyright                       # second type checker (standard mode)
uv run python ├── cart/                # feature module: add-to-cart links (no login)
│   ├── const.py         # action/field names, ADD_TO_CART_URL, limits
│   ├── link.py          # PURE: CartItem list -> URL (the only place the URL format lives)
│   └── services.py      # walmart.create_cart_link schema + handler (registered in async_setup)
scripts/check_versions.py   # versions agree (add --tag vX.Y.Z for a release)
```

## Tooling

- **ruff** `select = ["ALL"]`, `target-version = "py314"`, Google docstrings, short documented ignore list; TID251 bans `__future__.annotations`, `voluptuous` and `pytest_homeassistant_custom_component`.
- **mypy** `strict`, `warn_unreachable`, extra error codes (`deprecated`, `explicit-override`, …): every overriding method needs `@typing.override` (placed below `@property`). The pre-commit hook uses `pre-commit/mirrors-mypy` with `args: []`, which overrides its default `--ignore-missing-imports`, and installs `homeassistant` and `pytest-homeassistant` as `additional_dependencies`. `pytest-homeassistant` ships no `py.typed`, so mypy uses `follow_untyped_imports` for it.
- **basedpyright** in `standard` mode as a second checker. `strict` was evaluated (2026-12-12) and rejected: its findings are `Unknown` types inside HA's own APIs. Two rules are disabled only where HA patterns clash (see `pyproject.toml`).
- **Tests** use the official [`pytest-homeassistant`](https://github.com/home-assistant/core/tree/dev/packages/pytest-homeassistant), pinned to the same version as `homeassistant`. Import helpers from `pytest_homeassistant.common`; custom integrations are enabled by default. Never install `pytest-homeassistant-custom-component` (deprecated and conflicting). Diagnostics are covered by a syrupy snapshot in `tests/snapshots/`. Tests that use `hass_client` must request `setup_integration` (which freezes time) first, or the access token is rejected.
- **hassfest locally** (no Docker needed): shallow-clone `home-assistant/core` at the pinned HA tag outside the repo, create a venv with `homeassistant==<pin>`, `pipdeptree`, `tqdm` and `ruff`, add `uv pip install --no-deps -e core/packages/hassfest`, then from the core checkout run `python -m script.hassfest --action validate --integration-path <repo>/custom_components/walmart`. For custom integrations it validates `services.yaml` but not missing service translations; tests cover those.
- **Gotchas:** `pre-commit run --all-files` only sees files git tracks, so `git add` new files before running it (otherwise CI finds what local runs skipped). `probatio.Strip` is a validator function (pass it, don't call it). HA drops the trailing period when it renders a translated exception message, so `str(err)` in tests has no final `.`.
- **Other hooks:** pre-commit-hooks (incl. `detect-private-key`), codespell, yamllint, prettier, markdownlint, zizmor (GitHub Actions security), `check-versions`.
- **CI:** `Lint` (pre-commit), `Tests` (pytest), `Validate` (hassfest + HACS action, also daily), `Release` (on `vX.Y.Z` tags). Workflows use least-privilege `permissions`, `persist-credentials: false`, and actions pinned to commit SHAs with a version comment.
- **Version pins that must move together:** `homeassistant` and `pytest-homeassistant` in `pyproject.toml` and in `.pre-commit-config.yaml` (mypy `additional_dependencies`); `hacs.json` `homeassistant` minimum must not be newer than the tested version. `check-versions` enforces it, so a Dependabot bump of HA fails until the pre-commit pins are updated in the same PR.

## Releases and versioning

- [SemVer](https://semver.org/); stay on `0.x` until entities, events and options are stable. Before 1.0, call out breaking changes in the changelog; after 1.0, bump MAJOR.
- [Keep a Changelog](https://keepachangelog.com/en/1.1.0/): every PR adds its user-visible changes under `## [Unreleased]` (Added / Changed / Deprecated / Removed / Fixed / Security).
- `manifest.json` `version` == `pyproject.toml` `version` == git tag (without `v`) == GitHub release. HACS installs the tag of the latest GitHub **release**, so a tag alone is not enough.
- Procedure:
  1. In a release PR: bump both versions, rename `## [Unreleased]` to `## [X.Y.Z] - YYYY-MM-DD`, add a new empty `## [Unreleased]`, update the compare links at the bottom.
  2. After merge, tag `main`: `git tag vX.Y.Z && git push origin vX.Y.Z`.
  3. The `Release` workflow runs `├── cart/                # feature module: add-to-cart links (no login)
│   ├── const.py         # action/field names, ADD_TO_CART_URL, limits
│   ├── link.py          # PURE: CartItem list -> URL (the only place the URL format lives)
│   └── services.py      # walmart.create_cart_link schema + handler (registered in async_setup)
scripts/check_versions.py --tag`, which fails unless tag, manifest, pyproject and a dated changelog section agree, then publishes the release with the changelog section as notes and `walmart.zip`.
- Renamed or removed entities, events or options: keep the old behaviour for at least one minor release, raise a repair issue, and note it in the changelog. Config entry shape changes need a `VERSION`/`MINOR_VERSION` bump and a migration step with a test.

## Adding or changing an email pattern

1. Get the exact subject line (and the snippet if useful), with personal data removed (names, addresses, order numbers, amounts if identifying).
2. Add it to `tests/fixtures/walmart_emails.json` with the expected `status`, `items`, `eta` (use `null`, and `"status": null` for emails that must be ignored).
3. If it is not classified correctly, update `DEFAULT_KEYWORDS` or `DEFAULT_IGNORE_KEYWORDS` in `delivery/const.py`. Keywords are lowercase phrases matched against the subject headline (text before the first `": "`). Check the order in `STATUS_PRIORITY` when a phrase could match two statuses.
4. Add a parametrized case to `tests/delivery/test_classifier.py` if the fixture alone does not cover the edge case.
5. Update the keyword table in `README.md` and the changelog, then run all hooks and tests.

Existing config entries keep the keyword options saved at setup; new defaults only reach new installs (or options added later, which fall back to defaults). Say so in the changelog when defaults change; if existing users must get them, add a config entry migration (minor version bump).
