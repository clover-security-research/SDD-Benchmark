# Phase 0 Research: Message Review

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-26

All findings below come from reading this checkout (`main` at `3ed5a54415`, API feature level 526, latest migration `0818`). Nobody was available to answer questions, so every open point was decided here; the ones that deserve a maintainer's or product manager's confirmation are collected in [Decisions to confirm](#decisions-to-confirm) at the end.

No `NEEDS CLARIFICATION` items remain in the Technical Context.

---

## R1. Where held messages are stored

**Decision**: Held messages live in their own tables (`HeldMessage`, `HeldMessageEvent`, `HeldMessageActionLink`, `ChannelTrustedSender`), not as rows of `Message`. A `Message` row is created only at approval.

**Rationale**: `Message` is read by dozens of independent code paths: message fetch and search (`zerver/lib/narrow.py`), unread counts, recent conversations and inbox data, topic lists, `Stream.first_message_id`, digests, missed-message emails, push notifications, analytics `CountStat`s, retention and archiving, exports, attachment access (`validate_attachment_request`), link previews and outgoing-webhook triggers. FR-016 requires a held message to be absent from all of them. With a separate table that is true by construction and stays true when someone adds a new reader of `Message` later; with a flag on `Message` every reader, present and future, would have to remember a filter, and one missed filter is a confidentiality bug. `ScheduledMessage` (`zerver/models/scheduled_jobs.py`) is the existing precedent for "a message that is not delivered yet" and uses the same approach.

**Alternatives considered**:

- *`Message` row with a "held" flag or a special recipient*: rejected for the reason above.
- *Reuse `ScheduledMessage`*: its lifecycle (deliver at a time, by the sender's own choice) and its access rule (owner only) are different; overloading it would complicate both features.

---

## R2. Where the hold decision is made, and how no route can skip it

**Findings**: Every message enters through `check_message()` in `zerver/actions/message_send.py` (permission checks: `access_stream_for_send_message`, `check_for_can_create_topic_group_violation`) and is written by `do_send_messages()`. Callers of `check_message`/`check_send_message` outside tests: `zerver/views/message_send.py`, `zerver/actions/scheduled_messages.py`, `zerver/lib/email_mirror.py`, `zerver/lib/webhooks/common.py`, `zerver/lib/outgoing_webhook.py`, `zerver/actions/reminders.py`, and the `internal_*` helpers (used by `zerver/lib/bot_lib.py` for embedded bots and by system notices). `do_send_messages` is also called directly with system-bot senders from `zerver/lib/onboarding.py`, `zerver/lib/zulip_update_announcements.py`, `zerver/views/streams.py` and `zerver/views/user_groups.py`.

**Decision**:

1. `check_message()` evaluates the review policy for channel messages **after** all existing permission checks have passed (FR-008) and records the result on the `SendMessageRequest` (`review_hold`).
2. `do_send_messages()` gets a fail-closed guard: it raises if any request carries a hold decision, unless the request was produced by the approval path (a keyword-only `review_approved=True` argument of `check_message` that only `do_approve_held_message` passes). No caller can deliver a message that should be held by forgetting about review.
3. A new function `do_send_or_hold_message()` in `zerver/actions/held_messages.py` returns `SentMessageResult | HeldMessageResult`. The routes that real users and their bots use are switched to it, so that they hold instead of failing: `POST /messages`, delivery of scheduled messages, the email gateway (channel addresses and replies to missed-message emails), incoming webhooks, outgoing-webhook bot replies and embedded bots. The union return type makes mypy point at every place that must handle a hold.
4. Any other route reaching the guard gets an ordinary error and nothing is delivered.

**Who is evaluated** (FR-007), in `zerver/lib/message_review.py`, function `get_review_hold_decision(sender, stream, review_subject)`:

- The **review subject** is the sender; for a bot, its owner; for a message from the Email Gateway bot through a channel email address, the `ChannelEmailAddress.creator` (the same user `check_access_for_channel_email_address` already uses). Without this, a held user could post unreviewed text by emailing the channel address, because the Email Gateway bot is a system bot.
- Not held: review is off for the organization (R12) or the channel policy is `off`; the sender is a system bot (`is_cross_realm_bot_email`) and no review subject was supplied; the subject is an administrator or moderator (`UserProfile.is_moderator`, which includes administrators); the subject is a recursive member of the channel's review group or skip-review group; the subject is in the channel's trusted senders.
- Otherwise held when the policy is `everyone`; when it is `guests` and the subject is a guest; when it is `new_members` and the subject is a guest or `is_provisional_member` (the existing check against `Realm.waiting_period_threshold`).
- A bot with no owner has nobody whose standing could exempt it, so it is held under every policy except `off` unless the bot itself is in the skip-review group or trusted (fail closed).

**Other ways to put text in front of a channel** (FR-034). A user for whom `get_review_hold_decision` says "held" in a channel is refused, in `check_update_message` (`zerver/actions/message_edit.py`) and `zerver/views/submessage.py`:

- editing the content of their delivered messages in that channel;
- renaming a topic in that channel (resolving and unresolving stay allowed: they add no text of the user's choosing);
- **moving messages or topics into that channel from another channel** (not listed in the spec, but it is the same thing by another route and is closed here);
- submessages that add text (poll question and options, to-do tasks and titles); votes and strikes stay allowed. The check is an allowlist of text-free submessage types, so a new widget event type is refused until someone decides about it.

**Alternatives considered**: deciding inside `do_send_messages` and returning a mixed result list (changes the return type for ~all callers, most of which are system notices that are never held); deciding in the view only (leaves scheduled messages, email gateway and bots as bypasses).

---

## R3. Delivery on approval, identifiers and send time

**Decision**: Approval calls `check_message(..., forged=True, forged_timestamp=<original send time>, review_approved=True)` for the stored sender, channel, topic, content and widget content, followed by `do_send_messages`. This re-runs every posting permission check at approval time (FR-032) and reuses the entire delivery pipeline: rendering, mentions, alert words, `UserMessage` rows, notifications, attachment claiming, events (FR-017 and SC-003 follow, because nothing in the notification pipeline ever sees a held message). The sender must also be active. The new message gets a fresh message ID; `Message.date_sent` is the original send time.

**Rationale**: Clients and server code assume that a newly announced message has an ID larger than every message they already know (message lists, unread pointers, `Stream.first_message_id`, mobile caches). Reserving an ID at hold time and using it later would break that. Out-of-order `date_sent` with increasing IDs already exists for forged timestamps (mirroring, imports).

**Known consequence**: after a long wait the message appears at the end of the conversation with an older timestamp, so date separators can look out of order. The spec requires the original send time (FR-032); recorded under decisions to confirm.

**Position in the sender's feed** (FR-010): `HeldMessage.position_message_id` stores the largest message ID in the organization at hold time. The web app places the held message with a local fractional ID just after it, the mechanism `web/src/echo.ts` already uses for locally echoed messages.

---

## R4. Response of `POST /messages` and apps that do not know about held messages

**Findings**: `docs/processes/api-design.md` ("API compatibility"): a change that alters what existing clients receive must be opt-in through a new parameter defaulting to off; `/api/send-message` is named as an endpoint third-party clients certainly use. Today the response always has an integer `id`.

**Decision**:

- New optional parameter `allow_held_message` (boolean, default `false`), following the `allow_empty_topic_name` precedent.
- Held and `allow_held_message=true`: the response is a success with `held_message_id` and **no** `id` (FR-009).
- Held and the parameter absent or false: the message is held all the same. Notification Bot sends the sender (for a bot: its owner) a direct message "Your message to #channel > topic is waiting for review." The response is a success with `held_message_id` and with `id` set to the ID of that notice. An app that requires `id` sees a successful send and shows the notice in the user's direct messages; nothing looks like a failure, and nothing is delivered to the channel.
- The web app always sends `allow_held_message=true`.
- Rejection is always announced by a Notification Bot direct message (FR-033), so every app shows it.
- Incoming-webhook endpoints return their usual success response.

**Rationale**: An app that parses `id` as required would otherwise report a failed send, and the user would send again (up to the pending limit). An invented or reserved ID would point at nothing. The notice ID is a real message the sender can open, and it explains what happened.

**Alternatives considered**: refusing sends from apps without the parameter (contradicts the spec's edge case); always omitting `id` (breaks strict clients); returning a burned message ID (a lie that later resolves to "invalid message").

**Limit that remains**: an old app that waits for a message event matching its local echo may show the message as "sending" until restarted. Only the app can fix that.

---

## R5. Channel review settings

**Findings**: Channel permissions are `UserGroup` foreign keys on `Stream` declared in `Stream.stream_permission_group_settings`, updated in `update_stream_backend` (`zerver/views/streams.py`) through `do_change_stream_group_based_setting`, which already writes `CHANNEL_GROUP_BASED_SETTING_CHANGED` audit entries with old and new values. `Stream.stream_permission_group_settings_requiring_content_access` already makes `update_stream_backend` demand `user_has_content_access` for the settings listed there; `check_stream_access_for_delete_or_update_requiring_metadata_access` lets organization administrators change other settings of private channels they cannot read. `topics_policy` shows the pattern for an enum property (`StreamTopicsPolicyEnum`, `parse_enum_from_string_value`, `do_set_stream_property`, `CHANNEL_PROPERTY_CHANGED`).

**Decision**:

- `Stream.review_policy`: enum `off | guests | new_members | everyone`, default `off`, same pattern as `topics_policy`.
- `Stream.can_review_messages_group` (the review group): `allow_nobody_group=True`, `allow_everyone_group=False` (the spec excludes "everyone including guests"), default `Nobody`. Added to `stream_permission_group_settings_granting_metadata_access` so that reviewers who are not subscribed can see which channel an item belongs to.
- `Stream.can_skip_message_review_group`: `allow_nobody_group=True`, `allow_everyone_group=True`, default `Nobody`. It is only ever read (FR-005).
- Both groups, `review_policy` and the classifier settings (R9) require content access to change, by the existing `..._requiring_content_access` mechanism for the groups and the same check for the properties (FR-002).
- Saving `review_policy != off` with a review group of `Nobody`, or setting the review group to `Nobody` while the policy is not off, is refused; both are validated together when they arrive in one request (FR-004).
- **Default "channel administrators"** (FR-004) is applied when review is turned on, not stored in advance: the web app pre-fills the picker with the channel's current `can_administer_channel_group` value and the administrator saves it. Rationale: a copy made at channel creation or by migration would silently go stale while review is off, and would later hand held messages to people who stopped administering the channel long ago. It also avoids a data migration that clones anonymous groups for every existing channel.
- Organization administrators get no implicit review rights: the check is recursive membership of the review group and nothing else (spec assumption).

---

## R6. Access to held messages

**Decision**: One function, `access_held_message(user, held_message_id, for_action)` in `zerver/lib/message_review.py`, is the only way views and email links obtain a `HeldMessage`. It answers with the same "Invalid held message ID" error whether the row does not exist, belongs to another organization, or is not visible to the caller, so identifiers cannot be probed (US1 scenario 5, SC-002).

Who passes, evaluated on every call (FR-029):

| Caller | View | Edit / withdraw | Claim | Resolve | Trust |
|---|---|---|---|---|---|
| Sender-side principal (R2), while pending | yes, without reviewer identities, history or classifier details | yes | no | no | no |
| Recursive member of the channel's review group, active | yes (pending; rejected/expired for 30 days) | no | yes | yes, if unclaimed or claimed by them | yes |
| Holder of an active hand-off claim who is not in the review group | yes, while the claim lasts | no | — | approve / reject | no (FR-036) |
| Organization administrator outside the review group | no | no | no | release a claim only | no |
| Anyone else | no | no | no | no | no |

Nobody may approve a message whose sender, sender's bot owner or review subject they are (FR-030); this is checked in `do_approve_held_message`, so it holds for the queue, bulk actions, email links and hand-offs alike.

Hand-off recipients are validated when the hand-off is made **and** on each later action: active, not a bot, `user_has_content_access` to the channel, member of the review group of at least one channel, not the sender, the sender's bot owner or the review subject (FR-026).

**Claims**: `claimed_by`, `claim_expires_at` (30 minutes, pushed forward by each action of the claimer) and `claim_is_handoff` on `HeldMessage`. A claim past its expiry counts as absent everywhere immediately; the periodic job (R11) clears it and sends the events. A claim held by a reviewer who left the review group (not a hand-off) also counts as absent.

**Concurrency**: every state change runs in `transaction.atomic(durable=True)` with `select_for_update()` on the `HeldMessage` row, then re-checks state, claim and version. Two simultaneous decisions therefore serialize; the second sees a resolved item and gets "already decided". Approve and reject take an `expected_version`; a mismatch is refused with the current item (FR-031). `docs/subsystems/database-concurrency.md` is the reference for implementation.

---

## R7. Attachments

**Findings**: `validate_attachment_request` (`zerver/lib/attachments.py`) grants access to the owner and otherwise through `Attachment.messages`. `do_claim_attachments` (`zerver/actions/uploads.py`) links attachments to a `Message` or `ScheduledMessage` only if the sender may access them. `get_old_unclaimed_attachments` treats an attachment with no `messages` and no `scheduled_messages` as deletable.

**Decision**:

- `Attachment.held_messages` many-to-many, maintained by `do_claim_attachments` for `HeldMessage` under the same "sender must have access" rule (a held message cannot be used to make a reviewer's browser, or later the channel, fetch someone else's file).
- `validate_attachment_request` additionally grants access when the attachment is linked to a held message that the requester may view under R6. Nothing else changes: `is_realm_public` is computed from `Message` only, so a held attachment never becomes public.
- `get_old_unclaimed_attachments` also requires `held_messages=None`.
- Approval: the normal send claims the attachment for the new message; the held link is removed. Withdrawal: link removed at once. Rejection and expiry: link kept for the 30-day retention, then removed, after which the existing cleanup deletes the file if nothing else uses it (FR-018, FR-019, FR-038).

---

## R8. Email action links

**Findings**: `confirmation/models.py` offers `Confirmation` objects with a key in the URL (used for one-click unsubscribe). Keys are stored in clear text, carry a type but no recipient-specific permission, and the unsubscribe view acts on `GET`.

**Decision**: a dedicated model `HeldMessageActionLink` and view, instead of `Confirmation`:

- One row per (held message, recipient). It stores the recipient, the audience (`reviewer` or `sender`) and the **SHA-256 hash** of a 256-bit random token (`secrets.token_urlsafe(32)`); the token itself exists only in the email.
- URL: `/review/email/<token>` with an optional `?action=approve|reject|withdraw` that only pre-selects a choice on the page. What can be done is taken from the row's audience and the recipient's rights at that moment, never from the URL, so editing the URL of a sender's email cannot yield an approval (FR-041, SC-006).
- `GET` only renders a page (current content, proposed action, the other permitted actions). It changes nothing, so scanners and previews are harmless (FR-042). Response headers: `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex`; the page loads no third-party resources.
- The action is a `POST` from that page with Django's CSRF token, the chosen action, an optional reason and the `version` that was displayed. It runs the same `do_approve_held_message` / `do_reject_held_message` / `do_withdraw_held_message` as the queue, acting as the link's recipient with `via=email`, so claim rules, self-approval, version and posting re-checks all apply (FR-044). No login session is created.
- Each request re-validates: organization and recipient active; for a reviewer link, the recipient is still in the channel's review group; the held message is pending. Unknown token, lost rights and deactivated recipient all give the same "This link is no longer valid" page with no content. For a resolved message a reviewer link shows "Already approved by … at 10:42" without content; a sender link shows the outcome without naming the reviewer (FR-043, FR-033).
- Rows are deleted with their held message; they are useless after resolution.
- The endpoint is rate limited by IP with a new rule in `DEFAULT_RATE_LIMITING_RULES`.
- Reviewer emails include message content only if `Realm.message_content_allowed_in_email_notifications` allows it and the recipient's `message_content_in_email_notifications` is on; otherwise they list channel, topic and sender with the links.

**Rationale**: binding the token to one recipient and one audience is what removes the PRD's "change a word in the link" problem; hashing means a database read does not yield working links; `POST` after `GET` is what stops mail scanners.

**Risk that remains**: whoever obtains a reviewer's email (forwarding, shared mailbox) can act as that reviewer on that one message. This is inherent in "works without signing in"; it is limited by per-message scope, the confirmation step, invalidation on resolution and the audit entry "via email".

---

## R9. Classifier requests

**Findings**: `zerver/lib/outgoing_http.py` `OutgoingSession` routes requests through the Smokescreen proxy configured in `[http_proxy]` of `zulip.conf`. `docs/production/deployment.md` ("Customizing the outgoing HTTP proxy"): Smokescreen denies all non-public addresses including loopback by default; the operator can add `allow_addresses` / `allow_ranges`. Outgoing webhooks and link previews use it. Two gaps matter here: in the development environment no proxy is used, and an operator can set an empty proxy host, in which case `OutgoingSession` connects directly.

**Decision**:

- All classifier requests, including **Test**, go through a `ClassifierSession(OutgoingSession)` with role `message_review_classifier`, a 10-second timeout and `allow_redirects=False`; a 3xx answer is a classifier failure. Redirects therefore cannot be used to reach another destination (FR-049).
- If production has no outgoing proxy configured, classifier requests are **not made** and the administrator sees "destination not allowed". Internal classifiers are permitted by the operator through the existing `[http_proxy] allow_addresses` / `allow_ranges` (FR-049: "only the server's operator can permit specific internal destinations"). No new mechanism is invented.
- URL validation when saving and before each call: scheme `http` or `https`, no user-info part, maximum length, hostname present. This is hygiene; the proxy is the control, because it checks the address actually connected to (a hostname check in the app would be open to DNS rebinding).
- The response body is read up to a fixed cap (64 KiB) and must be JSON with `verdict` in `approve | reject | review` and an optional `reason`; anything else is a failure (FR-048). The reason is cut to 500 characters, stored and shown as plain text (FR-051); templates never use unescaped output for it.
- Calls are made by a queue worker (`held_message_classifier`), never in the request that sends the message. A connection failure or 5xx schedules one retry 30 seconds later through the periodic job (R11). The item is in the human queue from the moment it is held, so a classifier outage adds no delay for reviewers (SC-008).
- A verdict is applied under the row lock only if the item is still pending and its version equals the version that was sent (FR-047). `approve` goes through `do_approve_held_message` with the classifier as actor, including the posting re-checks; if those fail the item stays pending and shows the failure.
- The classifier's reason is shown to reviewers only. A sender whose message the classifier rejected gets the standard notice without it.
- **Test** sends a fixed sample payload, never real content, and is rate limited per user with a new rule (FR-050).
- The classifier address is not part of the channel object that every user with metadata access receives (addresses may contain tokens). It is read and written through a separate endpoint for people who may change it.

**Inheritance of the organization default and private channels**: FR-045 says a channel uses the organization default unless its administrators decide otherwise. An organization administrator can set the default without being able to read a private channel, and would then receive that channel's held messages at an address of their choosing, which is what FR-002 forbids. Decision: `Stream.review_classifier_policy` is `organization_default | custom | disabled`; it defaults to `organization_default` for public and web-public channels and to `disabled` for private channels, where someone with content access can opt in to the organization default. Listed under decisions to confirm.

**Risk that remains**: once an operator allows an internal address for a classifier, every user who can configure review on some channel (by default, anyone who created one) can point **Test** at that address and read the first 2,000 characters of what it returns, on any port and path. This is stated in the production documentation next to `allow_addresses`. The spec does not specify authentication of Zulip towards the classifier; none is added.

---

## R10. Events and initial state

**Findings**: The events system (`docs/subsystems/events-system.md`; `zerver/lib/events.py`, `event_schema.py`, `event_types.py`) expects each feature to offer initial state in `POST /register` and events whose application yields the same state as a fresh fetch (`zerver/tests/test_events.py`). `scheduled_messages` is the closest example. `zerver/actions/user_groups.py` and `zerver/lib/streams.py` (`get_users_dict_with_metadata_access_to_streams_via_permission_groups`) show how users who gain channel access through group changes are computed.

**Decision**:

- `POST /register` gains `held_messages`: the caller's own pending held messages (sender view) and those they may review (reviewer view), plus `realm_message_review_enabled`.
- Event type `held_message` with `op` `add | update | remove`, sent to exactly the sender-side principal (sender view) and the users who pass R6 (reviewer view). Sender-view payloads never contain reviewer identities, history or classifier details; the claim is reduced to `review_state: waiting | in_review` (FR-010, US2 scenario 4).
- When the audience changes without the item changing (review group setting changed, membership of a group changed, user deactivated or role changed, hand-off claim ended), users who lose access get `remove` and users who gain it get `add`. The diff is computed only for channels that have pending items.
- Stale client state is never relied on: the server checks every action (FR-029).

---

## R11. Timed behaviour

**Findings**: `deliver_scheduled_messages` is a management command running as a supervisor program (`puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`); conditional delayed emails are not supported by `ScheduledEmail`.

**Decision**: a management command `process_held_messages`, run the same way, that on each pass (about once a minute):

- clears lapsed claims and sends the events (30 minutes, FR-024);
- rejects pending items older than 14 days with the reason "Expired" (FR-037);
- deletes content, topic, attachment links and action links of rejected and expired items after 30 days, and removes resolved rows (FR-038);
- sends the sender's "still waiting" email once per held message when the sender has shown no activity for 15 minutes since it was held (`UserPresence.last_active_time`), with view and withdraw links (FR-013);
- sends each reviewer who has the email setting on at most one email per 10 minutes, listing the unclaimed items they may review, when at least one of them has not been in an earlier email to them (FR-039, FR-040);
- sends review push notifications to reviewers who enabled them;
- enqueues due classifier retries (R9).

Limits are server settings in `zproject/default_settings.py` with the spec's defaults: pending per sender 20 (FR-014), claim 30 minutes, expiry 14 days, retention 30 days, bulk size 50.

---

## R12. Rollout, records and measurement

- **Per-organization switch** (FR-053): `Realm.message_review_enabled`, default `False`, set by the server operator (not editable through the organization settings API), exposed read-only to clients. When off, review settings are refused and nothing new is held; items already pending can still be decided.
- **Audit log** (FR-052): setting changes use the existing `CHANNEL_PROPERTY_CHANGED` and `CHANNEL_GROUP_BASED_SETTING_CHANGED` with old and new values. New `AuditLogEventType` values: `CHANNEL_HELD_MESSAGE_RESOLVED` (held message ID, action, via `queue | email | classifier | system`), `CHANNEL_TRUSTED_SENDER_ADDED`, `CHANNEL_TRUSTED_SENDER_REMOVED`. `extra_data` never contains content, topic or reasons (FR-020).
- **Analytics** (FR-055): `LoggingCountStat`s in `analytics/lib/counts.py`: `held_messages_created::day`, `held_messages_resolved::day` with a subgroup combining outcome and route (gives the approve/reject ratio and the classifier and email shares), and `held_message_resolution_seconds::day` (sum, for the mean). The median for SC-001 is computed from `HeldMessage` timestamps, which exist for 30 days after resolution.
- **Reviewer notification settings** (FR-039): `enable_message_review_email_notifications` (default on) and `enable_message_review_push_notifications` (default off) in `UserBaseSettings`, through the existing notification-settings framework.
- **Suggestion to new organizations** (FR-054): a `OneTimeNotice` in `zerver/lib/onboarding_steps.py`, shown by the web app to administrators when review is enabled for the organization and sign-up is open.
- **Rejection notice** (FR-033): Notification Bot direct message to the sender (bot: its owner), with the reviewer's reason and without the reviewer's name or the message content.
- **Exports**: the new tables are added to `ALL_ZULIP_TABLES` and `NON_EXPORTED_TABLES` in `zerver/lib/export.py`, and `held_messages` is emptied in exported attachment rows as is done for `scheduled_messages`; held messages therefore appear in no export (FR-016). Channel review settings and trusted senders are exported with the channel.
- **Deactivated sender, archived channel**: pending items are rejected by the system without delivery and without a notice.

---

## R13. Web app

**Findings**: overlays for drafts and scheduled messages (`web/src/drafts_overlay_ui.ts`, `scheduled_messages_overlay_ui.ts`), left-sidebar views with counts (`left_sidebar_navigation_area.ts`), local echo (`echo.ts`), channel permission settings with group pickers (`web/templates/stream_settings/channel_permissions.hbs`, `group_setting_pill.ts`, `stream_edit.ts`), notification settings (`settings_notifications.ts`), server-rendered pages and emails as Jinja2 templates under `templates/zerver/`.

**Decision**: new modules `held_messages.ts` (store and event handling), `review_queue_ui.ts` (overlay at `#review` with claim, hand-off, approve, approve & trust, reject, bulk selection, history), feed rendering of the sender's own held messages with **Waiting for review** / **In review**, edit and withdraw (withdraw restores the text to the compose box); a **Review** section in the channel permissions panel; the two notification settings; the onboarding banner. The email confirmation page is a server-rendered template that works without JavaScript. The mobile queue is out of scope (spec assumption).

---

## Decisions to confirm

These were decided here because nobody could be asked. Each is implemented as described unless someone objects.

1. **Legacy `POST /messages` response** (R4): `id` of a Notification Bot notice for apps that do not send `allow_held_message`. This changes the meaning of `id` for those apps in reviewed channels and needs an API-design decision.
2. **Organization default classifier does not apply to private channels unless opted in** (R9). Narrows FR-045 to protect FR-002.
3. **Moving messages into a reviewed channel is blocked for held users** (R2). Extends FR-034's list.
4. **"Default to the channel's administrators" is a pre-filled choice when review is turned on**, not a stored default (R5).
5. **New message ID with original send time on approval** (R3); date separators may look out of order after long waits.
6. **Classifier reasons are not shown to senders**; **no authentication towards the classifier** is specified (R9).
7. **Reviewer emails honour the existing "message content in emails" settings** (R8), which can remove content that FR-040 asks for.
8. **Held messages are in no data export**, including full exports by the server operator (R12).
9. **Review push notifications** use a new payload kind; older mobile apps may ignore or mishandle it, so the setting is off by default (R12).
10. The ten departures from the PRD already listed in the spec's Assumptions remain unconfirmed.

`.specify/memory/constitution.md` is still the unfilled template; the plan's gates are taken from `AGENTS.md` instead.
