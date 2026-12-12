# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-12-12

### Added

- Walmart integration (`walmart`) with UI config flow and options flow.
- Delivery status feature built on the core IMAP integration's `imap_content` events:
  - `sensor.walmart_delivery_status` (enum: ordered, arriving, on_its_way, delivered, delayed, canceled).
  - `event.walmart_delivery` event entity.
  - `walmart_delivery_status_changed` bus event with a ready-to-speak `announcement`.
  - Configurable senders, subject keywords per status, ignore keywords, and maximum age to announce.
  - Deduplication across restarts and no announcements for old emails.

[Unreleased]: https://github.com/Ronll/ha-walmart/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/Ronll/ha-walmart/releases/tag/v0.1.0
