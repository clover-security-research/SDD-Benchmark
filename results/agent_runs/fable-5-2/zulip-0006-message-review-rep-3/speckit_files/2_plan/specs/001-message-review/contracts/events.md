# Contract: Events and notifications

**Feature**: [../spec.md](../spec.md) | **REST API**: [./rest-api.md](./rest-api.md) | **Research**: [../research.md](../research.md) (R10–R12)

## Event `held_message`

Delivered through the normal event queue (`GET /events`). Schemas go in `zerver/lib/event_types.py` / `event_schema.py`; `apply_event` in `zerver/lib/events.py` keeps `state["held_messages"]` equal to a fresh `POST /register`.

| `op` | Payload | When |
|---|---|---|
| `add` | `held_message` (object in the recipient's view) | Message held; recipient gained access (joined review group, received a hand-off). |
| `update` | `held_message` (object in the recipient's view) | Sender edit; claim, release, lapse, hand-off; classifier result. |
| `remove` | `held_message_id`, and for the sender and reviewers `outcome` (`approved \| rejected \| withdrawn \| expired`); for the sender on approval also `message_id` | Resolved; recipient lost access (left review group, hand-off claim ended, deactivated). A recipient who merely lost access gets no `outcome`. |

**Recipients** are computed when the event is sent:

- the sender-side principal, who always receives the *sender view* (`review_state` only);
- active recursive members of the channel's review group and the current hand-off holder, who receive the *reviewer view*.

Nobody else receives any event about a held message. Events for the delivered message on approval are the ordinary `message` events of a new message and go to the channel's normal audience at that moment (FR-017).

A user who is both sender and reviewer of the channel cannot occur for a pending item, because reviewers are not held (FR-007); if group membership changes afterwards, the user receives the sender view and cannot approve the item (FR-030).

## Channel and settings events

The new channel properties travel in the existing `stream` `update` events (`property`: `review_policy`, `can_review_messages_group`, `can_skip_message_review_group`, `review_classifier_policy`). The classifier address is never in an event. The two new notification settings use `user_settings` / `realm_user_settings_defaults` events.

## Direct-message notices from Notification Bot

| Notice | To | Content |
|---|---|---|
| "Your message to #channel > topic is waiting for review." | Sender (bot: its owner), only when the send did not set `allow_held_message` | No message content. |
| "Your message to #channel was not approved." + reason if given | Sender (bot: its owner) on rejection by a reviewer or classifier | Reviewer's reason only; no reviewer name, no classifier reason, no message content (FR-033). |

Expiry sends the second notice with the reason "Expired".

## Emails

Templates under `templates/zerver/emails/`, sent through `zerver/lib/send_email.py`.

| Email | To | When | Links |
|---|---|---|---|
| `held_message_waiting` | Sender | Once per held message, after 15 minutes without sender activity while it is pending (FR-013) | View, Withdraw — sender action links |
| `held_messages_for_review` | Each reviewer with `enable_message_review_email_notifications` | At most every 10 minutes per reviewer while unclaimed items they may review exist and at least one is new to them (FR-039, FR-040) | Per item: Approve, Reject, Open — reviewer action links; Open leads to the web app queue |

Per item the reviewer email lists channel, topic, sender and, if the existing email-content settings allow it, the content at the time of the email. Link behaviour is specified in [email-action-links.md](./email-action-links.md).

## Push notifications

Sent to reviewers with `enable_message_review_push_notifications`, through `zerver/lib/push_notifications.py`. Payload: a new kind `message_review` with, per channel, the channel ID, channel name and number of waiting items; rendered as "2 messages waiting in #help". Never topic, sender or content (FR-020, FR-039).

## Audit log

`RealmAuditLog` rows, visible to organization administrators through the existing audit log access.

| Event | `acting_user` | `extra_data` |
|---|---|---|
| `CHANNEL_PROPERTY_CHANGED` (existing) | who changed it | property, old value, new value |
| `CHANNEL_GROUP_BASED_SETTING_CHANGED` (existing) | who changed it | setting, old value, new value |
| `CHANNEL_HELD_MESSAGE_RESOLVED` | reviewer; null for classifier and system | `held_message_id`, `action` (`approved \| rejected \| withdrawn \| expired`), `via` (`queue \| email \| classifier \| system \| sender`), `delivered_message_id` if any |
| `CHANNEL_TRUSTED_SENDER_ADDED` / `_REMOVED` | reviewer / channel administrator | `modified_user` is the trusted user |

No row contains message content, topic or reasons.
