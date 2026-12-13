# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.2.0] - 2026-12-12

### Added

- `walmart.create_cart_link` action: builds Walmart's add-to-cart link (`https://www.walmart.com/sc/cart/addToCart?items=ID_QTY,...`) from up to 12 item IDs with quantities and returns it as response data. No Walmart login and no network access. The link adds to the existing cart quantities when you open it in your browser.
- README example automation that sends the cart link to a phone notification.

### Changed

- Quality scale: `action-setup`, `action-exceptions`, `docs-actions` and `exception-translations` are now done.

## [0.1.0] - 2026-12-12

### Added

- Walmart integration (`walmart`) with UI config flow and options flow.
- Delivery status feature built on the core IMAP integration's `imap_content` events:
  - `sensor.walmart_delivery_status` (enum: ordered, arriving, on_its_way, delivered, delayed, canceled).
  - `event.walmart_delivery` event entity.
  - `walmart_delivery_status_changed` bus event with a ready-to-speak `announcement`.
  - Configurable senders, subject keywords per status, ignore keywords, and maximum age to announce.
  - Deduplication across restarts and no announcements for old emails.
- Reconfigure flow to switch the IMAP mailbox of an existing entry.
- Diagnostics download with subjects, item names and senders redacted.
- Original brand icon (`brand/icon.png`, `brand/icon@2x.png`); the Walmart logo is not used.
- Manifest `categories` (`productivity_information.shopping_groceries`) and `connectivity` (`cloud`).
- `quality_scale.yaml` tracking every Integration Quality Scale rule.
- Config entry `VERSION`/`MINOR_VERSION` (1.1) and `async_migrate_entry` scaffolding.

### Requirements

- Home Assistant 2026.12.0 or newer (`hacs.json`); tested with 2026.12.2.

[Unreleased]: https://github.com/Ronll/ha-walmart/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/Ronll/ha-walmart/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/Ronll/ha-walmart/releases/tag/v0.1.0
