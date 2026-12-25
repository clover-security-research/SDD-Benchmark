# Phase 0 Research: Message Review

All decisions below were made without a reviewer available. Items that a maintainer should confirm are collected in [plan.md](plan.md#decisions-to-confirm). File and symbol names refer to the current checkout.

## R1. Where held messages are stored

- **Decision**: A new `HeldMessage` table. No `Message` or `UserMessage` row exists until approval.
- **Rationale**: Every read path in FR-012 (narrows, search, unreads, topic lists, digests, exports, bots, `/get_events`) reads `Message`/`UserMessage`. With a separate table they are safe by construction, including paths written in future. `ScheduledMessage` is the precedent for a pre-delivery table that is later turned into a `Message`.
- **Alternatives considered**: A `held` flag on `Message` needs a filter on every query, and one omission leaks. Reusing `ScheduledMessage` mixes states with a table that has its own delivery worker and sender-only API.

## R2. Where the hold is decided

- **Decision**: `check_message` computes `SendMessageRequest.requires_review` as its **last** step, after all existing checks. A new function `send_or_hold_message` in `zerver/actions/message_send.py` either calls `do_send_messages` or creates a `HeldMessage`. `do_send_messages` raises an assertion error if it receives a request with `requires_review=True`.
- **Rationale**: Evaluating last satisfies FR-010. The assertion makes a forgotten call site fail closed instead of delivering unreviewed text.
- **Call sites to convert** (from `git grep do_send_messages`):

  | Path | Function |
  |---|---|
  | API and web, incoming webhooks, outgoing webhook replies, replies to notification emails | `check_send_message`, `check_send_stream_message`, `check_send_stream_message_by_id` |
  | Channel email addresses | `internal_send_stream_message` (from `send_zulip`) |
  | Embedded bots | `internal_send_stream_message_by_name` (from `bot_lib.py`) |
  | Scheduled messages, at delivery time | `send_scheduled_message` |

  Calls to `check_message` that only validate (creating or editing a scheduled message, reminders) ignore the flag. Bulk system notifications come from cross-realm bots, which are exempt.
- **Alternatives considered**: Deciding in `send_message_backend` misses five other routes. Diverting inside `do_send_messages` changes the return contract of a bulk function used mostly for system messages.

## R3. Whose standing counts: the "review subject"

- **Decision**: `get_review_subject(sender, channel_email_creator)` returns the bot owner for an owned bot, the address creator when the sender is the email gateway bot, and otherwise the sender. It is stored on the held message as `review_subject`. The subject is used for role, account age, exemptions, trust, the pending limit and the self-review ban.
- **Details**:
  - Cross-realm system bots are exempt, except the email gateway bot when it carries an email to a channel address. `process_stream_message` passes the address creator through to `check_message`.
  - An old address with no recorded creator is judged like a bot with no owner: on the gateway bot's own role and age. It is therefore held only under **everyone**.
  - The limit of 20 (FR-015) is counted per subject, so owning several bots does not multiply it.
  - "Administrators and moderators" (FR-007) means organization roles (`UserProfile.is_moderator` includes administrators).
  - **New members** uses the subject's guest role or `is_provisional_member`, which reads `realm.waiting_period_threshold`.

## R4. Delivery on approval, exactly once

- **Decision**: One transaction locks the `HeldMessage` row, checks state, version, claim and the reviewer's access, checks that the sender, bot owner and realm are active, re-runs `check_message(..., review_approved=True)`, sets `message.date_sent` to the original time, calls `do_send_messages`, and stores `state=approved` and `delivered_message`.
- **Rationale**: The row lock and single commit give exactly-once delivery. Re-running `check_message` re-applies channel access, topic, wildcard and group mention rules (FR-023) and re-renders, so notifications come from the approved version (FR-025). A `JsonableError` rolls the delivery back; the item stays pending and the text is shown to the reviewer.
- **Consequences of keeping the original send time** (required by FR-024), accepted and documented:
  - The new message ID is the highest, so the message is in delivery order and unread for recipients, while its displayed time is earlier. Data imports and `forged` messages already behave this way.
  - Edit and delete time limits and retention run from the original time.
  - Existing `messages_sent` statistics may miss messages delivered after their window closed. Review statistics do not depend on these (R14).
- The sender's own copy is marked as read.

## R5. Versioning

- **Decision**: An integer `version`, starting at 1 and incremented by every sender edit. Every decision, whatever its source, carries the version it was made on and is compared under the row lock (FR-022).
- **Alternatives considered**: A content hash misses topic changes and does not order versions. Timestamps can collide.

## R6. Closing the edit and move bypass (FR-026)

- **Decision**: `check_update_message` calls the same policy function, for the acting user, and refuses:
  1. content edits in a channel where that user's new messages would be held;
  2. topic edits in such a channel, whoever wrote the messages, because a topic is text that everybody reads;
  3. moving messages into such a channel.

  Pure resolve/unresolve is allowed, since it adds no text chosen by the user. `process_submessage` refuses text-bearing widget updates (`question`, `new_option`, `new_task`, `new_task_list_title`) in such a channel. `vote` and `strike` stay allowed.
- **Finding**: Polls and to-do lists can be changed after delivery through submessages, which do not go through `check_update_message`. Without the submessage rule a sender could get a harmless poll approved and then rewrite its question.
- Point 2 is slightly stricter than the wording of FR-026, which names the user's own messages.
- **`widget_content` parameter**: a held message with this undocumented parameter is refused with a clear error, because reviewers would not see what it renders. `/poll` and `/todo` work, as they come from the content.

## R7. Channel settings

- **Decision**:
  - `Stream.review_policy`: small integer enum, default off, following `topics_policy`.
  - `Stream.can_review_messages_group` and `Stream.can_skip_review_group`: entries in `Stream.stream_permission_group_settings`. They reuse the existing picker, `PATCH /streams/{stream_id}`, events, audit log and "group in use" checks.
  - `can_skip_review_group` defaults to **Nobody**, meaning unset, and accepts only a named group, because FR-006 describes one existing group.
- **Default review group**: "the channel's administrators" means members of `can_administer_channel_group` plus organization administrators, who can administer any channel. New channels get an anonymous group containing both, through a new special default name `channel_administrators` handled next to `channel_creator`. The migration for existing channels uses `role:administrators` directly where `can_administer_channel_group` is Nobody, and otherwise creates one anonymous group per channel in batches. Groups are never shared between channels; migration 0756 had to repair exactly that.
- **"Nobody" rule (FR-004)**: checked on the proposed final state when either the policy or the group changes. An empty group is allowed but triggers the "nobody can review" warning.

## R8. Trusted senders group without a privacy leak

- **Decision**: A `NamedUserGroup` named "`<channel name>` trusted senders", linked by `Stream.review_trusted_senders_group` (one-to-one) and marked `is_channel_trusted_senders_group`. The marker **excludes it from every general user group surface**; it is read and managed only through the channel's review settings.
- **Finding**: Ordinary user groups are visible to the whole organization. A normal group named after a private channel would disclose that channel's name and some of its posters to everyone, which conflicts with Zulip's protection of private channel metadata.
- **Enforcement points**: `get_user_group_by_id_in_realm`, `user_group_ids_to_user_groups` and `update_or_create_user_group_for_setting` reject it (covering settings, subgroups, invitations and group edits, FR-039); `user_groups_in_realm_serialized` omits it; `MentionData.init_user_group_data` ignores it; SCIM group lookups exclude it. Membership changes do not send `user_group` events.
- **Name**: created on first use with the channel row locked. If the name is taken, " (2)", " (3)" and so on is added; an existing group is never adopted. It is renamed with the channel.
- **Residual risk**: group names are unique per organization, so somebody who guesses the exact name can learn from an "already exists" error that it is taken. Accepted, because FR-038 fixes the name.
- **Alternatives considered**: a plain many-to-many table is simpler but departs from FR-038, which requires a group.

## R9. Who may see and decide

- **Decision**: One module, `zerver/lib/message_review.py`, owns all rules, and every view, email action, attachment check and event sender uses it.
  - **Channel reviewer**: active, not a guest, not a bot, in `can_review_messages_group`, and passing `user_has_content_access`.
  - **Access to an item**: channel reviewer, or current claimer who still has content access.
  - **Deciding**: access, and not the sender or `review_subject`, and the item is unclaimed or claimed by this user.
  - Failure to access returns the same "Held message does not exist" 404 as a missing ID (FR-013).
- Bots are excluded because decisions must be traceable to a person (FR-055) and automated decisions have their own route, the classifier.
- Reviewer lists are computed in bulk, following `get_users_dict_with_metadata_access_to_streams_via_permission_groups`, to avoid N+1 queries.

## R10. Claims and timers

- **Decision**: `claimer` and `claim_expires_at` columns. An expired claim is treated as absent wherever it is read, so correctness does not depend on a worker. A new supervised command, `process_message_review_timers`, modeled on `deliver_scheduled_messages`, wakes every 10 seconds and handles:
  1. expired claims and claimers who are no longer eligible;
  2. classifier retries and requests that never finished;
  3. sender emails after 15 minutes;
  4. reviewer emails and pushes that are due;
  5. expiry after 14 days;
  6. deletion of content 30 days after rejection or expiry.
- Actions that extend a claim: claiming, being handed the item, and an attempt to resolve it that was refused.
- **Alternatives considered**: RabbitMQ has no delayed delivery in Zulip. Cron is too coarse for the 30-second retry.

## R11. Live updates without content

- **Decision**: Two event types. `held_messages` goes only to the sender and carries the sender's view. `review_queue` goes only to people who currently have access, and carries **no content**: item ID, version and whether it awaits a decision. Clients then fetch the item.
- **Rationale**: Events wait in Tornado queues. A person who loses access before fetching the queue would otherwise receive content they may no longer read (FR-013). Separate types also make it hard to send reviewer-only fields to the sender (FR-014). Review groups are small, so the additional fetch is cheap and fits the 2-second goal.
- Clients refetch the queue summary when their own role, groups, subscriptions or a channel's review settings change.

## R12. Attachments

- **Decision**: Add `Attachment.held_messages` (many-to-many), like `scheduled_messages`. `claim_attachment` must not set `is_realm_public` or `is_web_public` for held messages.
  - `validate_attachment_request` gains access through an accessible held message.
  - `get_old_unclaimed_attachments` treats held references as claims, in both of its queries.
  - On approval, `do_send_messages` claims the files normally and the held reference is removed.
  - On withdrawal the reference is removed and the file is an ordinary unclaimed upload, so **Restore to compose box** works.
  - While a rejected or expired message is retained, a file that nothing else references is available only to reviewers, not to its uploader, as FR-028 states. It is hidden from the uploader's file list and deleted with the content after 30 days.
- A link to a file the sender cannot access is not claimed and gives nobody access, as for ordinary messages.
- Thumbnail placeholders are refreshed with `rewrite_thumbnailed_images` when a held message is read.
- No website previews are fetched while a message is held.

## R13. Email links

- **Decision**: A `HeldMessageEmailLink` row per message, recipient and purpose, holding a SHA-256 hash of a random 256-bit token. The token is in the URL **fragment**: `https://<org>/review/email/approve#<token>`. The page's script posts it to `/json/review/email/view` and, on the button press, to `/json/review/email/act`.
- **Rationale**:
  - A fragment is never sent in the HTTP request, so it stays out of nginx and proxy logs and `Referer` headers (FR-041, FR-043). Tokens in paths, as `Confirmation` uses, are logged.
  - A GET request changes nothing, so scanners and previews are harmless (FR-042). A scanner that runs scripts can at most view.
  - Storing a hash keeps usable links out of database dumps.
  - The recipient and purpose come from the row. The action in the path only preselects a button, so altering it gains nothing.
- The request parameter is called `token`, which Sentry's default denylist scrubs. It is also added to `ZulipExceptionReporterFilter`.
- Tokens are created in the worker immediately before sending, so they are not in RabbitMQ either.
- The page is not indexed, sends `Referrer-Policy: no-referrer` and `Cache-Control: no-store`, loads no third-party resources, and is rate limited by IP address.
- **Alternatives considered**: the `Confirmation` model stores keys in clear text in the path, and has no recipient or purpose. Signed tokens without a row cannot be linked to an audit record as easily.

## R14. Analytics

- **Decision**: Compute all four measures from `HeldMessage`, whose rows are kept without content. Add the chart `message_review` to `get_chart_data`.
- **Rationale**: Medians cannot be added up in `CountStat` tables, and one source keeps the figures consistent.

## R15. Classifier requests

- **Decision**: A new queue `message_review_classifier` with its own worker, using `OutgoingSession`, which sends traffic through Smokescreen. Redirects are off, there is a 10-second deadline for the whole exchange, and at most 64 KiB is read.
  - The queue event has only the held message ID and version. The worker loads the current row and drops outdated events.
  - The verdict is applied by the same resolve function as a human decision, with source `classifier`.
  - Connection errors and 5xx set `classifier_retry_at` to 30 seconds later, once. A timeout, other status or unreadable answer goes straight to human review, as FR-051 distinguishes.
- **SSRF**: Smokescreen denies private addresses with status 407 (HTTP) or a proxy error mentioning 407 (HTTPS). Both are shown as "not permitted by the server's network rules". The operator permits an address with the existing `[http_proxy] allow_addresses` setting; no in-app override exists.
- **Saving an address** sends the sample request first. A proxy denial blocks saving; any other failure saves with a warning, since the service may not be running yet.
- A separate queue keeps slow classifiers from delaying `outgoing_webhooks` or `deferred_work`.
- **Address visibility (FR-048)**: addresses are not in `Stream.API_FIELDS`, realm data or events. They come only from endpoints restricted to people who can edit them.

## R16. Notifications to reviewers and senders

- **Decision**: Two user settings, `enable_review_email_notifications` and `enable_review_push_notifications`, both on by default. A `MessageReviewNotificationState` row per reviewer is locked and updated before sending, so there is at most one email in 10 minutes even after a crash.
  - An email is sent only when an item has started waiting since the last one. Old items do not cause repeated emails.
  - Reviewers active in Zulip in the last few minutes (`OFFLINE_THRESHOLD_SECS`) see the live badge instead; they remain eligible once idle.
  - Each email shows up to 10 messages and a count of the rest.
  - Pushes use the same throttle and contain only counts and channel names, with a new payload type.
- **Sender email**: sent once, when at least 15 minutes have passed since the hold and the sender has not been present for 15 minutes. Bots get none. The existing `enable_offline_email_notifications` setting is respected.

## R17. API compatibility of a held send

- **Decision**: `POST /messages` returns success with `held_message_id` and **without** `id`.
- **Rationale**: Returning a number in `id` would be wrong, since it names no message. An error would make clients offer a retry, producing duplicates.
- **Impact**: a client that requires `id` will report a problem for held messages, but only in channels where review has been turned on. This is documented in the API changelog, and the mobile and terminal apps need an update.

## R18. Rollout and version

- **Finding**: the spec mentions release 12.0, but this checkout is developing **14.0** (`version.py` has 13.3 as the latest release). The feature ships in the next major release, and API notes use "New in Zulip 14.0 (feature level ZF-XXXXXX)".
- **Decision**: Server setting `MESSAGE_REVIEW_REALMS: list[str] | None`, default `None` (all). Zulip Cloud lists the selected organizations until beta. It only prevents turning a policy **on**, so removing an organization never releases or strands messages.
- **Suggestion banner (FR-058)**: a `navbar_alerts.ts` banner for administrators. The server decides eligibility: new organization, open sign-up, #general exists with policy off. Dismissal is stored as an onboarding step, so it follows the user between devices.

## R19. Export and import

- **Decision**: The new tables are in `NON_EXPORTED_TABLES`, and `held_messages` is excluded when attachments are serialized. Channel settings and trusted sender groups are exported with their parent tables.
- **Rationale**: FR-012 limits held content to the sender and reviewers. Pending messages do not move with an organization; the export documentation will tell administrators to clear the queue first.
