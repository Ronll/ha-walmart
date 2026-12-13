# HA Walmart

<!-- ha-marketplace:exclude-start -->

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories/)
[![Tests](https://github.com/Ronll/ha-walmart/actions/workflows/tests.yml/badge.svg)](https://github.com/Ronll/ha-walmart/actions/workflows/tests.yml)
[![Lint](https://github.com/Ronll/ha-walmart/actions/workflows/lint.yml/badge.svg)](https://github.com/Ronll/ha-walmart/actions/workflows/lint.yml)
[![Validate](https://github.com/Ronll/ha-walmart/actions/workflows/validate.yml/badge.svg)](https://github.com/Ronll/ha-walmart/actions/workflows/validate.yml)

<!-- ha-marketplace:exclude-end -->

A Home Assistant custom integration for Walmart. It grows feature by feature; each feature is a separate module inside `custom_components/walmart/`.

| Feature                                         | Status     |
| ----------------------------------------------- | ---------- |
| Delivery status announcements (from your email) | ✅ v0.1    |
| Add-to-cart links (no Walmart login)            | ✅ v0.2    |
| Other account actions (orders, lists, …)        | 🗺️ Planned |

This is an unofficial project and is not affiliated with Walmart.

## Delivery status

Walmart has no public API, so this feature reads the delivery emails Walmart sends you (from `help@walmart.com`). It does **not** talk to your mailbox itself: Home Assistant's built-in [IMAP integration](https://www.home-assistant.io/integrations/imap/) watches the mailbox and fires an `imap_content` event for new emails; this integration listens for those events, classifies Walmart's subject lines and exposes the result.

```text
Gmail ──IMAP──▶ core IMAP integration ──imap_content──▶ Walmart integration ──▶ sensor + event entity + walmart_delivery_status_changed
```

Live driver location is out of scope (Walmart does not email it).

### Entities

| Entity                           | What it is                                                                                                                                                                                         |
| -------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `sensor.walmart_delivery_status` | Enum sensor with the latest status: `ordered`, `arriving`, `on_its_way`, `delivered`, `delayed`, `canceled`. Attributes: `subject`, `items`, `eta`, `received`, `announcement`.                    |
| `event.walmart_delivery`         | [Event entity](https://www.home-assistant.io/integrations/event/) that fires once per new Walmart status email. `event_type` is the status; attributes: `subject`, `items`, `eta`, `announcement`. |

### Event `walmart_delivery_status_changed`

Fired on the event bus once for every new, recent Walmart status email (also when the status is the same as before, for example a second order being delivered). Event data:

| Key               | Example                                          |
| ----------------- | ------------------------------------------------ |
| `status`          | `delivered`                                      |
| `previous_status` | `arriving` (or `null`)                           |
| `subject`         | `Delivered: Chosen Foods 100% Pure... +11 items` |
| `items`           | `Chosen Foods 100% Pure... +11 items`            |
| `eta`             | `by Sat, Dec 12` (arriving emails only)          |
| `received`        | `2026-12-12T15:00:00+00:00`                      |
| `announcement`    | `Your Walmart order has been delivered.`         |
| `config_entry_id` | ID of the Walmart config entry                   |

### How data is updated

Nothing is polled. Core IMAP checks the mailbox (push via IMAP IDLE, or on its own schedule) and fires `imap_content` for the newest matching email; the Walmart integration reacts to that event immediately. The sensor keeps its last value across restarts.

### How emails are classified

Only the subject **headline** (the text before the first `": "`) is matched, case-insensitively, so product names such as "Delivered Fresh Bread" can never trigger a status. Ignore keywords win first, then statuses are checked in this order (first match wins):

| Status       | Default subject keywords                                                                              | Example subject                                  |
| ------------ | ----------------------------------------------------------------------------------------------------- | ------------------------------------------------ |
| _ignored_    | refund, return, survey, review, feedback, receipt                                                     | `You're getting a $65.60 refund: [...]`          |
| `canceled`   | canceled, cancelled, cancellation                                                                     | `Canceled: Milk and 2 other items`               |
| `delayed`    | delayed, delay, running late, couldn't deliver, unable to deliver, undelivered                        | `Your delivery is delayed`                       |
| `delivered`  | delivered                                                                                             | `Delivered: Chosen Foods 100% Pure... +11 items` |
| `on_its_way` | on its way, on it's way, on the way, out for delivery, heading your way, driver, almost there, nearby | `Your order is out for delivery`                 |
| `arriving`   | arriving, arrives, shipped, delivery scheduled                                                        | `Package arriving by Sat, Dec 12`                |
| `ordered`    | thanks for your, order received, order confirmed, order placed, we got your order                     | `Thanks for your InHome delivery order, …`       |

All keyword lists and the accepted senders are editable in the integration's **Configure** dialog. Walmart does not publish its email templates; the `on_its_way` defaults cover the common phrasings, so if you get a subject that is not recognised, add a keyword in the options (and please [open an issue](https://github.com/Ronll/ha-walmart/issues/new?template=new_email_pattern.yml) with the subject, minus personal data).

To avoid stale announcements:

- an email that was already processed is never announced twice (core IMAP re-sends the newest email when Home Assistant starts);
- emails older than **Maximum age to announce** (default 24 h) update the sensor but do not fire events;
- an email older than the current status is ignored.

## Cart link

The `walmart.create_cart_link` action turns a list of Walmart items into Walmart's [add-to-cart link](https://walmart.io/docs/atc/v1/add-to-cart), `https://www.walmart.com/sc/cart/addToCart?items=ID_QTY,...`, and returns it as response data. Home Assistant does not sign in to Walmart, open a browser or contact Walmart at all. You open the link on your phone or computer where you are signed in to Walmart, review the cart and check out yourself.

| Field              | Required | Meaning                                                                                                                     |
| ------------------ | -------- | --------------------------------------------------------------------------------------------------------------------------- |
| `items`            | yes      | List of 1 to 12 items.                                                                                                      |
| `items[].item_id`  | yes      | The Walmart item ID: the number at the end of the product page URL, e.g. `10450114` in `walmart.com/ip/Some-Item/10450114`. |
| `items[].quantity` | no       | 1 to 99, default 1.                                                                                                         |

Response: `{"url": "https://www.walmart.com/sc/cart/addToCart?items=10450114_2,10315355_1"}`.

Good to know:

- The link **adds** the quantities on top of what is already in your cart; it does not set or remove anything. Opening it twice adds the items twice.
- If you are signed out, Walmart puts the items in a guest cart, which joins your account cart when you sign in.
- If you have a placed order that can still be changed, Walmart may add new items to that order.
- Each item ID may appear only once (combine the quantity instead). Invalid input fails the action with an error, and no link is created.
- Availability and price depend on the store and address chosen in your Walmart account.

### Example automation: send a cart link to your phone

Replace the item IDs with your own and `notify.mobile_app_my_phone` with your phone's notify action. Tapping the notification (or the button) opens the link.

```yaml
alias: Send the Walmart restock cart link
triggers:
  - trigger: state
    entity_id: input_button.walmart_restock
    not_from: unavailable
actions:
  - action: walmart.create_cart_link
    data:
      items:
        - item_id: "10450114"
          quantity: 2
        - item_id: "10315355"
    response_variable: cart
  - action: notify.mobile_app_my_phone
    data:
      title: Walmart
      message: Tap to add your restock items to the Walmart cart.
      data:
        url: "{{ cart.url }}" # iOS
        clickAction: "{{ cart.url }}" # Android
        actions:
          - action: URI
            title: Open cart link
            uri: "{{ cart.url }}"
```

## Installation

Requires Home Assistant 2026.12 or newer and the core [IMAP integration](https://www.home-assistant.io/integrations/imap/).

### HACS (recommended)

1. HACS → ⋮ → **Custom repositories** → add `https://github.com/Ronll/ha-walmart` with category **Integration**.
2. Install **Walmart** and restart Home Assistant.

### Manual

Copy `custom_components/walmart` into your Home Assistant `config/custom_components/` folder and restart.

## Setup

### 1. Gmail app password

1. Turn on [2-Step Verification](https://myaccount.google.com/signinoptions/twosv) for your Google account.
2. Create an [app password](https://myaccount.google.com/apppasswords) (for example named "Home Assistant") and copy the 16-character password.
3. IMAP access is always on for Gmail personal accounts.

### 2. (Optional, recommended) Gmail label

Create a Gmail filter `from:(help@walmart.com)` → **Apply the label** `Walmart` (you can keep it in the inbox). Gmail exposes labels as IMAP folders, so Home Assistant only has to watch Walmart emails.

### 3. Core IMAP integration

**Settings → Devices & services → Add integration → IMAP**:

| Field    | Value                                                          |
| -------- | -------------------------------------------------------------- |
| Username | your Gmail address                                             |
| Password | the app password                                               |
| Server   | `imap.gmail.com`, port `993`                                   |
| Folder   | `Walmart` (the label) or `INBOX`                               |
| Search   | `UnDeleted FROM "help@walmart.com"` (works with either folder) |

Why a Walmart-only search: core IMAP only fires an event for the **newest** message that matches the search, so a mailbox-wide search could hide a Walmart email behind a newer, unrelated one.

Optional: in the IMAP entry's **Configure** dialog, enable the `text` message data. The Walmart integration then also extracts item summaries from emails whose subject has none (such as order confirmations).

### 4. Walmart integration

**Settings → Devices & services → Add integration → Walmart**, choose the IMAP mailbox from step 3 (or leave it empty to listen to all IMAP mailboxes). No YAML needed.

| Setup field  | Meaning                                                                               |
| ------------ | ------------------------------------------------------------------------------------- |
| IMAP mailbox | The core IMAP entry whose events carry your Walmart emails. Empty = every IMAP entry. |

Use **Configure** to change the options, and **Reconfigure** (entry menu) to switch to another IMAP mailbox without losing the status or options.

| Option                  | Default            | Meaning                                                                                 |
| ----------------------- | ------------------ | --------------------------------------------------------------------------------------- |
| Senders                 | `help@walmart.com` | Addresses (exact match) or domains (domain and sub-domains) whose emails are read.      |
| _Status_ keywords       | see table above    | Subject headline phrases per status.                                                    |
| Ignore keywords         | see table above    | Emails whose headline contains one of these are ignored.                                |
| Maximum age to announce | 24 h               | Older emails update the sensor but fire no event (avoids announcements after downtime). |

## Example automation: announce on a Google Cast speaker

```yaml
alias: Announce Walmart delivery updates
triggers:
  - trigger: event
    event_type: walmart_delivery_status_changed
conditions:
  - condition: template
    value_template: "{{ trigger.event.data.status in ['on_its_way', 'arriving', 'delivered', 'delayed'] }}"
actions:
  - action: tts.speak
    target:
      entity_id: tts.google_translate_en_com
    data:
      media_player_entity_id: media_player.kitchen_speaker
      message: "{{ trigger.event.data.announcement }}"
mode: queued
```

Using the event entity instead (works in the visual editor):

```yaml
triggers:
  - trigger: state
    entity_id: event.walmart_delivery
    not_from: unavailable
conditions:
  - condition: state
    entity_id: event.walmart_delivery
    attribute: event_type
    state: delivered
actions:
  - action: tts.speak
    target:
      entity_id: tts.google_translate_en_com
    data:
      media_player_entity_id: media_player.kitchen_speaker
      message: "{{ state_attr('event.walmart_delivery', 'announcement') }}"
```

## Known limitations

- The sensor shows the latest Walmart email across all orders; overlapping orders are not tracked separately.
- If several Walmart emails arrive between two IMAP checks, core IMAP only reports the newest one.
- Default keywords are English (walmart.com, US).
- Cart links only add items. Home Assistant cannot read your cart, check what was added, or remove items. Finding item IDs is up to you.

## Troubleshooting

- **Nothing happens when a Walmart email arrives.** Check that the core IMAP entry fires events: **Developer tools → Events → Listen to events** `imap_content`. If nothing shows up, fix the IMAP search/folder first. If the event shows up, check its `sender` against the **Senders** option.
- **The email is received but the status does not change.** The subject headline matched no keyword, or matched an ignore keyword. Add a keyword in **Configure** and please report the subject (see above).
- **No announcement after a restart.** By design: an email that was already processed, or is older than the maximum age, is not announced again.
- **Debug logs:** add `custom_components.walmart: debug` under `logger:` `logs:`, or use **Enable debug logging** on the integration page.
- **Cart link adds nothing.** Open the link in the browser where you are signed in to Walmart, check the item IDs on their product pages, and look for a Walmart "Robot or human?" check, which you clear in the browser yourself.
- **Diagnostics:** **Download diagnostics** on the integration entry. Subjects, item names and senders are redacted, but please check the file before you attach it to an issue.

## Removal

1. **Settings → Devices & services → Walmart → ⋮ → Delete.** This also removes the stored delivery status.
2. Optionally remove the core IMAP entry, and uninstall the repository from HACS (or delete `custom_components/walmart`) and restart Home Assistant.

## Roadmap

- Build cart links from a shopping list or a voice command.
- Further account actions, each as its own feature module. Walmart has no public account API, so these are on hold. See [AGENTS.md](AGENTS.md) for the design rules.

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md) and [AGENTS.md](AGENTS.md).

## License

[MIT](LICENSE)
