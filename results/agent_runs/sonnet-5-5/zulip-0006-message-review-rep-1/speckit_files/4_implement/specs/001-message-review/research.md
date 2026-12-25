# Research: Message Review

All items resolve unknowns in the plan; the format is Decision / Rationale / Alternatives.

## R1. Where held messages are stored
- **Decision**: New `HeldMessage` table (plus `HeldMessageEvent` history), shaped like `ScheduledMessage` (sender, recipient, stream, topic, content, rendered_content, attachments M2M, sending client, original timestamp).
- **Rationale**: Nothing in `Message`/`UserMessage`, search, unread counts, Recent conversations, Inbox or `first_message_id` can see rows that are not there (FR-010, SC-001). `ScheduledMessage` already proves the pattern for sender-only content with attachments (`zerver/lib/attachments.py` handles `scheduled_messages`).
- **Alternatives**: A `Message` row with a "held" flag and no `UserMessage` rows: every query over `Message` (fetch, search, topic history, stats, export) would need auditing and the topic/first-message side effects would leak. Rejected.

## R2. Hooking into sending
- **Decision**: Evaluate review in `check_message` (`zerver/actions/message_send.py`) after all existing permission checks (FR-008), for channel messages only, returning a "held" result. Callers on the REST path (`POST /messages`) turn this into the held response; internal and bot senders paths use the same rule via the bot owner. Direct messages and edits of delivered messages are never evaluated (FR-039).
- **Rationale**: One chokepoint keeps access logic un-duplicated. `should_hold(sender, stream)` lives in `zerver/lib/message_review.py`: policy off → no; org admin/moderator → no; skip-review group member → no; bot → evaluate as owner; guests / new members (`realm.is_new_member_threshold` via existing `UserProfile.is_provisional_member`) / everyone per policy.
- **Alternatives**: Hooking at the view layer misses scheduled messages and integrations (webhooks). Scheduled messages delivered later also pass `check_message`, so they are held when they fire; acceptable.

## R3. Visibility to sender and reviewers
- **Decision**: Dedicated `held_message` events sent only to the sender's and eligible reviewers' event queues (`send_event_on_commit`), and dedicated endpoints; the web app renders held items in a separate "waiting" area of the sender's feed plus the Review queue view, never inserting them into the message list store as normal messages.
- **Rationale**: Reuses the scheduled-messages event/register pattern; avoids touching narrow/unread logic. The sender sees held items in own-feed placement by merging client-side from the held list.
- **Alternatives**: Sending a fake `message` event to the sender: needs ids that collide with real messages and breaks unread/narrow assumptions. Rejected.

## R4. Settings storage
- **Decision**: On `Stream`: `review_policy` (small int enum), `can_review_messages_group` (default: channel administrators, via `GroupPermissionSetting` with `allow_nobody_group=True`, application-level check rejecting nobody while policy is on), `can_skip_review_group` (default nobody), `review_classifier_url` (nullable) and `review_classifier_enabled` tri-state (inherit/on/off folded into `review_classifier_mode`). On `Realm`: `default_review_classifier_url`. Audit via new `RealmAuditLog` event types with old/new values (FR-007).
- **Rationale**: Existing stream group settings machinery gives API, events, permission UI and validation for free. "Reviewer" is then derived: member of `can_review_messages_group` of at least one channel (computed query, cached per request) plus active hand-off recipients (FR-020).
- **Alternatives**: Separate settings table: loses the group-setting infrastructure.

## R5. Claims, hand-off and atomic resolution
- **Decision**: `HeldMessage.state`, `claimed_by`, `claimed_at`, `version` (incremented on sender edits). All transitions use `select_for_update()` inside `transaction.atomic()` and a conditional state check; approve takes the expected `version` and refuses stale ones (FR-025). Claim lapse is computed lazily (`claimed_at + 30 min`) and enforced on read and write, with `process_held_messages` sweeping to emit events. Hand-off sets `claimed_by` to the recipient, records `handed_off=True` so that loss of reviewer status does not release it (spec Assumptions), and requires recipient to be a reviewer who has content access to the channel.
- **Rationale**: Row-level lock gives exactly-one-winner across queue, email, classifier, sender withdrawal and expiry.

## R6. Delivery on approval
- **Decision**: In one transaction, lock the row, rebuild the send request with `check_message` using the original sender, current content/topic and attachment claims, then `do_send_messages` with the original `date_sent` (add an optional `timestamp` field to the send request, bypassing review). Failure raises `JsonableError` and leaves the item pending (FR-021). Mentions, alert words and notifications run in the normal send path at that moment (FR-036), so they are naturally withheld before.
- **Alternatives**: Deliver with now-timestamp: rejected by FR-021.

## R7. Approve & trust
- **Decision**: Allowed only when `can_skip_review_group` is a channel-dedicated group: a named user group created by the feature ("<channel> trusted senders"), recorded via a new `Stream.review_trusted_group` marker (or equivalent flag on the group), administered by `can_administer_channel_group` members. Reviewer rights suffice, so the action calls the group-membership action directly after its own permission check and writes `RealmAuditLog` attributed to the reviewer (US4 AC4). Not offered for system groups or shared groups.
- **Alternatives**: Add to any group the reviewer can edit: reviewers usually cannot, and shared groups would grant unrelated privileges.

## R8. Classifier
- **Decision**: `zerver/lib/review_classifier.py` posts JSON with `OutgoingSession(role="review_classifier", timeout=10)`, no credentials, from a `deferred`-style queue worker (`message_review_classifier`). One retry after 30 s on connection/5xx (re-enqueue with delay, following existing retry idioms in `zerver/worker`), 4xx/malformed/timeout → item stays pending with error recorded. Each submission carries the item `version`; a verdict is applied only if it matches the current version (US5 AC5). Private-network targets are governed by Smokescreen: no new bypass; self-hosted operators allow ranges in their Smokescreen ACL; documented in the self-hosting docs. The Test endpoint uses the same session and truncates body to 2,000 chars and is channel-administrator only.
- **Rationale**: Reuses the server's outbound-request protections (FR-030), no new SSRF surface. In development (`settings.DEVELOPMENT`) requests are direct, as for other outgoing features.

## R9. Email action links
- **Decision**: New `HeldMessageEmailLink` rows: unguessable token (`confirmation.models.generate_key`-style 24+ random chars, stored hashed), `held_message`, `recipient` (UserProfile), `role` (reviewer | sender), `expires_at` (item expiry), `revoked_at`. `GET /review/e/<token>` renders the item and a form only; `POST` with a CSRF token and `action` performs the change. Resolved/withdrawn/expired items invalidate every link. Sender-role tokens can only view/withdraw. History records `path=email` and the issued-to user plus review group (FR-033–035).
- **Rationale**: GET-only fetches by scanners never change state (FR-032). Per-recipient rows give attribution.
- **Alternatives**: Signed stateless tokens: cannot revoke on resolution without state; stored tokens are simpler to invalidate. A shared per-item key: rejected in spec.

## R10. Email digest and sender email
- **Decision**: Reviewer digest via a new queue worker that tracks `last_review_digest_sent` per user (field on a small per-user table or on `UserProfile`-adjacent model) and enforces ≥10 minutes; sender "waiting" email uses a delayed job (15 min, if user has no presence/not read) reusing the `ScheduledMessageNotificationEmail`/missedmessage pattern in `zerver/worker/missedmessage_emails.py`. Emails use `send_future_email`/`send_email` with templates in `templates/zerver/emails/`.
- **Alternatives**: Piggyback on the existing missed-message email: different content and recipients; rejected.

## R11. Push notifications to reviewers
- **Decision**: Counts-only payload through the existing mobile push path as a new notification type with no message content (FR-037).

## R12. Rollout flag and operator settings
- **Decision**: Server setting `MESSAGE_REVIEW_ENABLED` (default True on self-hosted, False on `CORPORATE_ENABLED` unless the realm is allowlisted) plus `MAX_PENDING_HELD_MESSAGES = 20`, in `zproject/default_settings.py`. With the flag off, `should_hold` returns False and the UI hides settings (FR-040).

## R13. Expiry, retention and metrics
- **Decision**: `process_held_messages` management command (supervisor-run, same shape as `deliver_scheduled_messages`) auto-rejects items older than 14 days with reason "Expired", releases lapsed claims, purges rejected/withdrawn/expired content older than 30 days (content blanked, attachments unclaimed and deleted via existing attachment cleanup, metadata and history kept). Daily metrics (FR-038) are `analytics` `CountStat`s: held count, resolutions by path and action; median time to resolution is computed from `HeldMessage` timestamps at query time.

## R14. Sender experience
- **Decision**: Web: held label in the sender's feed from the held list ("Waiting for review" / "In review"), edit and withdraw actions, withdraw puts content back into compose. Send response is `200` with `held_message_id` and `result: success` plus `held: true`, so older clients do not treat it as delivered with an id; a feature level bump documents the change.
- **Alternatives**: A new HTTP status (202): many clients treat non-200 as errors.
