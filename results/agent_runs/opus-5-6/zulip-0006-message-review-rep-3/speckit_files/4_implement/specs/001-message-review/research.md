# Research: Message Review

Phase 0 output for [plan.md](./plan.md). Paths and symbols were checked against commit `3ed5a54415`. Nobody was available to answer questions, so choices marked **[confirm]** should be reviewed by a maintainer.

## R1. Where a held message lives

**Decision**: A new `HeldMessage` table. No `Message` or `UserMessage` row exists until approval.

**Rationale**: FR-013 lists about a dozen surfaces (history, search, topics, unread counts, digests, exports, bots, ...). They all read `Message`/`UserMessage`, so a held message is absent from them by construction. Only code that names `HeldMessage` can leak one, which makes SC-002 reviewable. `ScheduledMessage` is the precedent.

**Alternatives considered**: A `held` flag on `Message` (every query, including raw SQL in narrowing, retention and analytics, would need a filter; one omission is a leak). Extending `ScheduledMessage` (different audience, lifecycle and retention).

## R2. Where the decision to hold is made

**Decision**:

1. `check_message` evaluates the policy last, after all existing checks, and records the result in a new `SendMessageRequest.review_required` field.
2. A new `send_or_hold_message()` in `zerver/actions/held_messages.py` either creates a `HeldMessage` or calls `do_send_messages`.
3. `do_send_messages` raises an assertion error if given a request with `review_required=True`, so a forgotten caller fails instead of delivering.

Callers that can carry a user's or bot's channel message, and must use `send_or_hold_message`:

| Caller | Covers |
|---|---|
| `check_send_message` | web, API, outgoing webhook replies, email notification replies |
| `check_send_stream_message`, `check_send_stream_message_by_id` | incoming webhooks (`webhooks/common.py`) |
| `internal_send_stream_message` | channel email (`email_mirror.send_zulip`) |
| `internal_send_stream_message_by_name` | embedded bots (`bot_lib.py`) |
| `send_scheduled_message` | scheduled messages, judged when due |

Other `do_send_messages` callers send direct messages or act as system bots, which are never held.

**Rationale**: `check_message` already has the stream, sender and group data and is common to all paths. With `review_policy` off the check reads one already-loaded field and adds no query (SC-011).

**Alternatives considered**: Only in `send_message_backend` (misses webhooks, email, scheduled messages, bots). Holding inside `do_send_messages` (it is a bulk function that returns message IDs, and approval itself must call it).

## R3. Who is held

**Decision**: `message_requires_review(sender, stream, responsible_user)` in `zerver/lib/message_review.py`:

1. Feature unavailable for the realm (R17) or policy off: no.
2. **Responsible user** = the creator of the channel email address for incoming email; otherwise the bot's owner; otherwise the sender. System bots with no responsible user are never held.
3. Responsible user is a moderator or above: no.
4. Sender or responsible user is, recursively, in `can_skip_review_group` or `trusted_senders_group`: no.
5. **guests**: `is_guest`. **new members**: `is_guest or is_provisional_member`. **everyone**: yes.

Details that are easy to get wrong:

- Use `UserProfile.is_provisional_member`, not the *Full members* group, which an hourly cron job updates.
- Judge a bot by its owner's role even if the bot itself is an administrator (FR-009).
- Channel email is normally sent as the Email Gateway bot, a system bot. Without passing the address's creator through `internal_send_stream_message`, all email would bypass review. An address with no recorded creator is held whenever the policy isn't off, because there is nobody to vouch for it.
- `responsible_user` is stored on the held message. It is used for the limit of 20 (FR-016) and to stop people reviewing their own bots' or email addresses' messages (FR-029).
- "Approve & trust" is unavailable for messages sent by the Email Gateway bot, since trusting it would exempt everybody's email.

## R4. Approval and exactly-once delivery

**Decision**: One function, `resolve_held_message()`, performs every resolution. In one transaction it locks the `HeldMessage` row (`select_for_update(no_key=True)`), checks state, permission, claim and version, then for approval calls `check_message(..., skip_review=True, date_sent=<original>)` and `do_send_messages`, sets `delivered_message`, and clears the held copy of the content.

**Rationale**: The row lock serializes approve, withdraw, edit, expiry and classifier verdicts; the loser sees a non-waiting state or a new version (SC-006). Running `check_message` again implements FR-034 and computes mentions, alert words and recipients at approval (FR-015), as scheduled messages do.

Consequences:

- **Order and time**: The message gets a new ID, so it appears at the end and unread; `date_sent` is the original time (FR-033). Forged and imported messages already have non-monotonic `date_sent`.
- `date_sent` also drives the edit/delete time limits, retention and hourly message counts. A message approved after a long wait may be past its edit limit, may be archived at the next run if the retention period is shorter than the wait, and is missing from an already computed hourly count. These follow from the required timestamp and will be documented, not worked around.
- `skip_stream_access_check` (outgoing webhook bots), `widget_content`, `read_by_sender` and the client are stored so approval reproduces the send.
- A `JsonableError` from `check_message` rolls back, leaves the item waiting, and is shown to the reviewer.
- Lock order is `HeldMessage`, then `Stream`. Archiving a channel updates `Stream` first, so it must not lock held rows in the same transaction (R10).

**Alternatives considered**: Storing the prepared `SendMessageRequest` (stale recipients and permissions). A status compare-and-swap without a lock (does not protect against edits between check and delivery).

## R5. Versions

**Decision**: An integer `version`, starting at 1 and incremented by each edit. Every resolution must send the version it applies to. A mismatch returns `HELD_MESSAGE_VERSION_MISMATCH` with the current item. Channel renames don't change the version.

**Alternatives considered**: A content hash, like `prev_content_sha256` (must cover topic, attachments and widgets; an edit back to old text would match).

## R6. Review access and claims

**Decision**: Access is computed on every use, never stored. In `zerver/lib/message_review.py`:

- **Channel reviewer**: active, human, non-guest, recursively in `can_review_messages_group`. Bots cannot review: a bot owned by the sender could approve its owner's message, and SC-012 needs a person.
- **Effective claim**: `claimed_by` is set, `claimed_at` is under 30 minutes old, and the claimer still has the right to act. Otherwise the item is treated as unclaimed.
- **Hand-off recipient**: the effective claimer through a hand-off, while the channel is public and they review at least one channel in the organization. If the channel becomes private, access ends at once without extra code.
- **Own item**: `sender` or `responsible_user` is the user. Such items appear in the user's queue without claimer, history, notes or classifier data and cannot be acted on. This reconciles FR-024 (list every item) with FR-020 (senders never see review internals).

Lapsed claims are cleared by the periodic process (R10), which records history and sends events. Correctness doesn't depend on it.

A user has a Review queue entry if they review a channel whose policy is on, or can act on an item. Every channel creator is in the default review group, so group membership alone would show the entry to nearly everyone.

## R7. Channel settings

**Decision**: `Stream.review_policy`, plus three settings registered in `Stream.stream_permission_group_settings`:

| Setting | nobody | everyone | Default |
|---|---|---|---|
| `can_review_messages_group` | storable; refused while review is on | no | copy of `can_administer_channel_group` |
| `can_skip_review_group` | yes | yes | nobody |
| `trusted_senders_group` | yes | n/a, see R8 | nobody |

**Rationale**: Registration gives the standard picker, API, events, audit log entries, import/export mapping and the check that prevents deactivating a group in use (`check_user_group_can_be_deactivated`).

Details:

- `allow_everyone_group=False` makes `user_has_permission_for_group_setting` reject guests. That is right for reviewers, but wrong for skipping review, where a guest contractor may be exempt; hence `True`.
- `check_setting_configuration_for_system_groups` only looks at a directly chosen group. `validate_review_settings()` must also reject anonymous groups that contain *Everyone* or *Everyone on the internet*, and require at least one eligible active reviewer.
- `PATCH /streams/{id}` applies settings one at a time. Validate the proposed final state (policy and group) before applying any of it.
- Anonymous groups must not be shared between settings (see migration `0756`), so the default is a copy.
- `can_review_messages_group` joins `stream_permission_group_settings_requiring_content_access` (FR-004). It does **not** grant metadata access: queue items carry the channel name themselves, so reviewers gain nothing else about a private channel.

## R8. Trusted senders group

**Decision**: An **anonymous** `UserGroup` (no `NamedUserGroup` row) as the value of `Stream.trusted_senders_group`. The first trust creates it; later ones add a `UserGroupMembership`, all under a lock on the `Stream` row. The API accepts only `{direct_members: [...], direct_subgroups: []}` for this setting.

**Rationale**: This satisfies FR-007 by construction. An anonymous group has no name to collide or leak, cannot be mentioned, cannot be a subgroup (`GroupGroupMembership.subgroup` points to `NamedUserGroup`), and cannot be chosen for another setting. A named group would be sent to every user in the organization by `do_send_create_user_group_event`, membership included. Members are visible only to those with metadata access to the channel, like other channel settings.

**Alternatives considered**: A named group (leaks; needs special cases in many places). A separate membership table (duplicates group UI, events and audit).

## R9. Attachments

**Decision**: Add `Attachment.held_messages` (many-to-many), following `scheduled_messages`:

- `claim_attachment`: for a held message, add the relation and return before setting `is_realm_public`/`is_web_public`. Otherwise a held image would be readable by the whole organization.
- `validate_attachment_request`: after existing checks, allow users who can currently view a held message referencing the file.
- `get_old_unclaimed_attachments` and the two attachment queries in `retention.py`: treat a held reference as a use.
- `thumbnail` worker: also update `HeldMessage.rendered_content` when a preview is ready.
- `export.py`: drop the relation from exported attachment rows.

When content is purged, delete files owned by the sender that have no `messages`, `scheduled_messages`, `held_messages` or archived reference, using `delete_message_attachments`.

**Restore and files [confirm]**: FR-019 requires files to be deleted on withdrawal, yet offers restoring the message. The withdrawal response returns the text and the deleted paths; the web app removes those links and tells the sender to attach the files again.

**Scheduled messages**: `ScheduledMessage` rows keep content after delivery, which would defeat purging. When a due message is held, delete its `ScheduledMessage` row.

## R10. Background processing

**Decision**: A management command, `process_held_messages`, run under supervisor next to `deliver_scheduled_messages`, looping every 10 seconds. It uses `select_for_update(skip_locked=True)`. Each pass:

1. Clears lapsed or invalid claims.
2. Rejects items whose sender or responsible user is deactivated, or whose channel is archived.
3. Expires items after 14 days.
4. Queues due classifier attempts and re-queues ones that never finished.
5. Queues sender emails and reviewer notifications.
6. Purges content 30 days after rejection or expiry.

Deactivating a user or archiving a channel also queues a `deferred_work` event after commit, so rejection normally takes seconds. Approval in the gap is refused by `check_message`.

**Rationale**: State is in the database, so nothing is lost across restarts. Ten seconds is short enough for the 30-second classifier retry.

**Alternatives considered**: Cron (one-minute minimum, start-up cost). In-memory timers in a worker (lost on restart).

## R11. Classifier requests

**Decision**: A dedicated `held_message_classifier` queue and worker. `OutgoingSession(role="held_message_classifier", timeout=10)`, `allow_redirects=False`, `stream=True`.

- The `requests` timeout applies per read, so a slow drip could exceed 10 seconds. The worker enforces a total deadline while reading and stops after 64 KB.
- The request is made outside any transaction. The verdict is applied through `resolve_held_message()`, which checks version and claim.
- Attempts are stored on the item: on connection failure, timeout or 5xx, one retry 30 seconds later. Then, or on an unusable answer, the state is `error`.
- Smokescreen refusals arrive as status 407 for HTTP and `ProxyError` for HTTPS. Both become "address not allowed".
- Exceptions from `requests` contain the URL, which may hold credentials. Store and log an error code, never the exception text.
- `widget_content` is added to the payload when present; otherwise a bot could get text approved that the classifier never saw.

**Rationale**: `OutgoingSession` is the server's existing SSRF protection, and operators already have `[http_proxy] allow_addresses` for internal hosts (documented in `docs/production/deployment.md`). Sharing `outgoing_webhooks` would let a slow classifier delay all bots.

**Configuration storage**: a separate `MessageReviewClassifier` table, not a `Realm`/`Stream` property, since those are broadcast and FR-010 restricts the address.

**Inherited default and private channels [confirm]**: FR-008 makes private channels inherit the organization default, so an organization administrator without access to a private channel can choose where its held messages are sent. FR-004 restricts exactly this for the channel's own setting. The plan follows FR-008, shows the inherited classifier in the channel's settings, warns when the default is set, and audits it. Product should decide whether private channels ought to opt in instead.

## R12. Email links

**Decision**: A `HeldMessageEmailCredential` table with a SHA-256 hash of a 160-bit random token, bound to one held message, user and role. The link is `https://<realm>/message_review/email#credential=<token>&action=approve`.

- The token is in the URL **fragment**, which browsers never send, so it cannot reach nginx or Django access logs or `Referer` headers (FR-046). Page JavaScript posts it in a request body.
- Loading the page changes nothing, and neither does a scanner that runs JavaScript, because acting needs the confirmation button (SC-005).
- `action` only preselects a button. The server takes the role from the database, so editing the link gains nothing.
- Every use re-runs the checks in R6 for the credential's user. Resolution goes through `resolve_held_message()` with route `email`.
- If message content in emails is off for the organization or user, the server requires a session of that same user.
- Responses use `Cache-Control: no-store`, `X-Robots-Tag: noindex` and `Referrer-Policy: no-referrer`. `credential` joins the filtered names in `zerver/filters.py`. Attempts are rate limited by IP address.
- The page removes uploaded media from the rendered content, as it needs a session, and lists names and sizes.

**Alternatives considered**: `Confirmation` (stores keys in plain text and puts them in the URL path, which is logged; has no role). Signed stateless tokens (cannot be listed or revoked). Putting the token in the query string (logged).

## R13. Notifications

**Decision**: `HeldMessageNotification(held_message, user, kind)` with a unique constraint records what each reviewer was told. For each reviewer and kind, send if there is an eligible item without a row and the latest row is at least 10 minutes old. Eligible means unclaimed, not their own, and not awaiting the classifier; or handed to them.

- Edits never notify again, because rows are per item (Edge Cases).
- A hand-off uses the same window: it goes out on the next pass unless that kind was sent in the last 10 minutes. This reads FR-054's limit strictly.
- The email lists every waiting item the reviewer can act on, newly reported ones first, up to 50, then links to the queue. A repeated item gets a fresh credential, since only hashes are stored.
- Reviewer settings `enable_review_queue_push_notifications` and `enable_review_queue_email_notifications` are normal notification settings, on by default. The email has an unsubscribe link.
- Push uses `prepare_payload_and_send_push_notifications` (legacy and end-to-end encrypted) with a new `message_review` type holding only counts and channel names.
- The sender's email is sent once (`sender_emailed_at`) if the item has waited 15 minutes and `UserPresence.last_active_time` is at least 15 minutes old. Bots are skipped. It is sent regardless of `enable_offline_email_notifications`, because FR-022 has no exception **[confirm]**.

## R14. Live updates and initial state

**Decision**: Two event types.

- `held_message` (`add`/`update`/`remove`), to the sender only, with the full sender view. `/register` returns `held_messages`.
- `message_review` (`update`/`remove`/`refresh`), to reviewers, with **no content, topic or notes**: only what the count and list order need. `/register` returns the same for all items as `review_queue`. Clients fetch content with `GET /message_reviews`.

Changes in who may review (group membership, role, channel privacy, settings) send `refresh` to affected users, who then refetch.

**Rationale**: Events wait in Tornado queues for offline clients. Without content they cannot disclose a message that has since been withdrawn or whose reader lost access.

## R15. Sent, but not delivered: the API response

**Decision [confirm]**: `POST /messages` returns success with `id: 0`, `held_message_id` and `held_message_version`, and no `message_url`/`message_link`.

**Rationale**: FR-012 needs a clear new signal, while an unaware app must see success and not retry. Clients parse `id` as a required integer, as our own `send_message_api_response_schema` in `echo.ts` does; if it were missing, they would report failure and people would resend. No message has ID 0, so later use fails safely.

**Alternatives considered**: Omitting `id` or `null` (parse errors in typed clients). An HTTP error (the app would say the send failed). Using the held ID as `id` (would be mistaken for an unrelated message).

## R16. Bypasses through editing

**Decision**: In `check_update_message`, if the acting user would be held:

- in the message's current channel: refuse content edits and topic edits, except pure resolve/unresolve (`topic_resolved`/`topic_unresolved`, which already require an otherwise identical name);
- in the target channel: refuse moving messages there.

Same predicate as R3. The web app applies it from data it already has, to disable the controls and explain why.

Known gap, from the spec: new options in existing polls and to-do lists (`do_add_submessage`).

## R17. Availability

**Decision**: `MESSAGE_REVIEW_REALMS: list[str] | None = None` in `default_settings.py`. `None` means all organizations, so self-hosted servers need no configuration; Zulip Cloud lists subdomains. Clients see `realm_message_review_available`. If an organization is removed, new messages are no longer held but waiting ones can still be resolved.

## R18. Audit log and statistics

**Decision**:

- Resolutions, administrators' claim releases and classifier changes get new `AuditLogEventType` values in `RealmAuditLog`. Policy, group and trust changes use the existing channel events. Classifier addresses are logged as scheme, host and port only.
- There is no interface or API for administrators to read `RealmAuditLog`, although stories 4 and 7 require it. Add an administrator-only endpoint limited to review entries, and a panel in organization settings.
- Statistics are computed from `HeldMessage`, whose rows outlive their content. `CountStat` stores sums and cannot give a median.

## R19. Exports

**Decision**: Add the new tables to `ALL_ZULIP_TABLES` and `NON_EXPORTED_TABLES`. Held content is thus never exported, including in full exports, and neither are classifier addresses. Channel review settings are exported with `Stream`. After an import, waiting messages are gone and classifiers must be entered again; document both.

## R20. Showing the sender's message in the feed

**Decision**: Keep held messages in a `held_messages.ts` store and insert them into message lists as local messages with fractional IDs, which `local_message.ts` and `echo.ts` already use for unacknowledged messages. The server supplies `position_message_id`, the highest message ID when the message was held, so the position survives reload and matches across devices.

**Rationale**: Lists sort by ID, and existing `locally_echoed` checks already disable reactions, stars, links and read tracking. A separate `held_message_id` property selects the label and the edit/withdraw actions.

**Alternatives considered**: Integer IDs from the server (collide with real ones). A separate panel (FR-017 asks for its place in the conversation).

## R21. Migrations

**Decision**: Zulip Cloud runs old code against the new schema (`docs/subsystems/schema-migrations.md`). New scalar columns use `db_default`. The group columns are added nullable, written by channel creation in the same commit, and then backfilled and made `NOT NULL` in a following commit deployed only after the first is in production. No code reads them before that.
