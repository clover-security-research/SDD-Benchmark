# Phase 0 Research: Message Review

All Technical Context unknowns are resolved below. Decisions were made
without stakeholder input (none available) and are grounded in existing
Zulip code paths named in each entry.

## R1. Where does a held message live?

- **Decision**: A new table `HeldMessage` (plus append-only `HeldMessageEvent`),
  modelled on `ScheduledMessage` (`zerver/models/scheduled_jobs.py`): it stores
  sender, recipient, topic, Markdown content, rendered content, sending client,
  and attachment links, and **never** creates a `Message`/`UserMessage` row
  until approval.
- **Rationale**: FR-010 and FR-039 require that a held message not exist as a
  normal message. Every viewing surface (unread counts, search, fetch, inbox,
  recent conversations, notifications) reads `Message`/`UserMessage`, so a
  separate table is excluded from all of them by construction (SC-002) rather
  than by adding filters to each query.
- **Alternatives**: a flag on `Message` (rejected: every query would need a
  filter; one missed query leaks content); reusing `ScheduledMessage` (rejected:
  different lifecycle, different visibility, and its delivery worker semantics
  differ).

## R2. Delivery on approval

- **Decision**: Approval calls the normal path (`check_message` →
  `do_send_messages` in `zerver/actions/message_send.py`) with
  `local_id`-free parameters, the sender as author and `date_sent` overridden
  to the held timestamp (as `send_scheduled_message` already does for
  scheduled sends). Review evaluation is skipped for this call via an explicit
  `skip_review=True`-style argument on the internal prep path so the approved
  message cannot be re-held.
- **Rationale**: FR-024/FR-029. Re-running `check_message` re-checks send
  permission, deactivation, archived channel and topic rules (edge case
  "sender cannot post at approval time") and generates mention/alert-word
  notifications at approval time (FR-038) for free.
- **Alternatives**: copying rows manually (rejected: duplicates notification,
  mention, flags and event logic).

## R3. Where review is evaluated on send

- **Decision**: A single function `should_hold_message(...)` in new
  `zerver/lib/message_review.py`, called from `check_message` **after** the
  existing send-permission checks (`check_can_send_to_channel` style checks) and
  only for channel messages from non-DM, non-edit paths. It returns early when
  the realm feature switch is off or the channel policy is `off` (FR-051).
  `check_send_message` and the REST `POST /messages` view return a
  `{"result":"success","held":true,"held_message_id":…}` response.
- **Rationale**: FR-009 requires review after permission checks. One decision
  point keeps access-control logic non-duplicated.
- **Alternatives**: evaluating in the view (rejected: bypasses internal senders
  such as webhooks/bots using `check_send_message`).

## R4. Policy semantics ("new members", skip group, bots)

- **Decision**: Reuse `Realm.waiting_period_threshold` and the existing
  `UserProfile.is_provisional_member` helper for "new members". Administrators
  and moderators (`UserProfile.is_realm_admin` / `is_moderator`) are never
  held. Bots resolve to `bot_owner`; ownerless bots are treated as ordinary
  members. Skip-review membership uses `is_user_in_group`.
- **Rationale**: FR-002/FR-008; no new notion of account age.

## R5. Channel settings storage

- **Decision**: Add to `Stream`: `review_policy` (small int enum, default off),
  `can_review_messages_group` (FK `UserGroup`, default = channel administrators
  group semantics, same as existing group settings), `skip_review_group`
  (nullable FK `UserGroup`, named `can_skip_review_group` for naming
  consistency with other group permission settings), `classifier_setting` (enum
  inherit/custom/off) and `classifier_url` (nullable). Review group and skip
  group are registered in `Stream.stream_permission_group_settings` so the
  existing group-setting picker, validation, event and audit machinery
  (`STREAM_GROUP_BASED_SETTING_CHANGED`) apply. "Nobody" is rejected by a
  validation hook while policy != off (FR-003).
- **Rationale**: Matches the established `can_*_group` pattern; the spec says
  "same picker and semantics as other channel group permissions".
- **Alternatives**: separate `ReviewSettings` table (rejected: duplicates
  stream property plumbing in events, `streams.py` actions, and the API).
- **Migration**: schema + data migration (non-null FK defaults to the
  administrators system group per realm); per `docs/subsystems/schema-migrations.md`
  this should be split into add-nullable, backfill, make-non-null. Flagged for
  maintainer discussion (AGENTS.md "pause and discuss").

## R6. Organization default classifier and rollout switch

- **Decision**: Add `Realm.default_review_classifier_url` (nullable text) and a
  per-realm feature switch via the existing realm-feature-gating idiom
  (server setting `MESSAGE_REVIEW_ENABLED_REALMS`-style override in
  `zproject/default_settings.py`, plus a realm-level toggle) so the feature is
  inert for non-participating organizations (FR-051).
- **Rationale**: Dates in the spec (design partners → beta default on → GA)
  need a switch that can flip default without a migration.

## R7. Classifier invocation and SSRF protection

- **Decision**: Calls go through `OutgoingSession`
  (`zerver/lib/outgoing_http.py`) with role `message_review_classifier`,
  timeout 10 s, from a new queue worker `message_review_classifier` in
  `zerver/worker/` (the same pattern as `outgoing_webhooks`). Retry once after
  30 s on connection error/5xx using the queue's existing delayed-retry
  mechanism (`queue_json_publish` with delay via `ScheduledMessageNotification`
  style / worker `retry`), never retry on 4xx or timeout beyond the 10 s rule.
  Private-network targets are reachable only if the operator sets a new
  setting `MESSAGE_REVIEW_CLASSIFIER_ALLOWED_INTERNAL_HOSTS` (Smokescreen ACL
  guidance documented in `docs/production/deployment.md`); otherwise Smokescreen
  refuses and we show a friendly error.
- **Test action**: synchronous in the request handler using the same session;
  response excerpt (first 2,000 chars) is returned **only when the HTTP status is
  2xx and the body parses as a valid verdict**; for other cases only status,
  time and a fixed error category are returned. This limits using Test as an
  internal-service reader (FR-034). Chosen as a conservative resolution of the
  spec's "MUST NOT be usable ... to read arbitrary internal services" versus
  "first 2,000 characters of the response"; recorded as a design decision.
- **Verdict parsing**: JSON `{"verdict":"approve|reject|review","reason":str?}`;
  anything else is an error → human review.
- **Stale-verdict protection**: each request carries the held message's
  `version`; the worker applies a verdict only if the stored version still
  matches and state is still pending (FR-030, story 6.5, FR-035).

## R8. Concurrency: exactly one resolver, version check

- **Decision**: Resolution runs in `transaction.atomic()` with
  `select_for_update()` on the `HeldMessage` row (see
  `docs/subsystems/database-concurrency.md`). A monotonically increasing
  integer `version` increments on each sender edit. Resolve endpoints require
  `expected_version`; mismatch returns an error carrying the updated item
  (FR-028). Terminal states are checked under the lock, so queue, email,
  classifier, expiry and withdraw are mutually exclusive.

## R9. Claims and lapse

- **Decision**: `claimed_by` + `claimed_at` on `HeldMessage`. Lapse is evaluated
  lazily (a claim older than 30 min is treated as absent in every check) and
  eagerly by a cron/management command `expire_held_messages`
  (run from `zerver/management/commands` + `puppet` cron entry, like
  existing `deliver_scheduled_messages` style jobs) that clears lapsed claims
  (sending the live update that reverts the sender's label) and expires items
  older than 14 days.
- **Rationale**: Correctness never depends on cron timing; cron only drives
  the live updates and expiry.

## R10. Visibility: sender feed, queue, live updates

- **Decision**: Two new event types delivered via the existing events system
  (`docs/subsystems/events-system.md`): `held_message` (to the sender, and to
  the user ids of the reviewers) with `op` add/update/remove, and
  `review_queue` count update. Initial state gains `held_messages` (own items)
  and `review_queue` (items + count) via `zerver/lib/events.py` `fetch_initial_state_data`
  with `fetch_event_types` support, mirroring `scheduled_messages`. Reviewer
  recipient sets are computed from the channel's review group
  (`get_user_ids_for_user_group`/`UserGroupMembersData`) plus claimers.
- **Web**: sender's held items render in the message feed via the same
  mechanism as scheduled-message feed display
  (`web/src/scheduled_messages_feed_ui.ts`); queue is a new overlay modelled on
  `scheduled_messages_overlay_ui.ts`; the "Review queue" left-sidebar entry with
  count follows existing sidebar counts patterns.

## R11. Attachments

- **Decision**: Held messages reference `Attachment` rows via a M2M
  (`HeldMessage.attachments`, as `ScheduledMessage.attachment` does). While
  pending, upload-access checks (`zerver/lib/attachments.py`/
  `validate_attachment_request`) additionally allow the sender and current
  reviewers for attachments linked **only** to pending held messages;
  approval links them to the new `Message` via the normal
  `do_claim_attachments`. Terminal non-approved states leave attachments
  unclaimed and unreachable by others (FR edge case "Attachments").

## R12. Mentions, notifications

- **Decision**: No mention/alert-word processing at hold time (nothing is
  persisted in `UserMessage`). Mentions are re-rendered/processed by
  `do_send_messages` at approval (R2). Reviewer push/email notifications
  contain only counts and channel names (push) and, for email, the content as
  of sending (FR-037), through new email templates in
  `templates/zerver/emails/` and a new queue worker entry in
  `zerver/worker/email_senders.py` pattern.
- **Reviewer digest**: at most one per 10 minutes per reviewer while unclaimed
  items exist — tracked by `last_review_digest_sent` on a small
  `ReviewerNotificationState` row (or a field on `UserProfile`-adjacent
  existing notification-tracking model; plan chooses a new tiny model to avoid
  widening `UserProfile`).
- **Sender email**: queued with a 15 minute delay (the scheduled-email
  mechanism in `zerver/lib/send_email.py` / `ScheduledEmail`), cancelled if the
  sender has an active presence/event queue or the item resolves first.

## R13. One-click email landing page

- **Decision**: New unauthenticated Django views under `/review/<key>/` in
  `zerver/views/message_review_email.py`. Key = `secrets.token_urlsafe(32)`,
  stored in plaintext in a unique indexed column (FR-040 says it is "stored
  with" the item; hashing would block regenerating links in later digests).
  Ensure keys are never logged (existing request-log
  scrubbing in `zerver/lib/logging_util.py` extended to the `/review/` path).
- **Scoped capabilities (FR-043)**: reviewers' and sender's links must differ.
  Chosen design: one key per held message (as spec) plus a **signed
  `role` token** appended to links (`?r=<signature>`) built with
  `django.core.signing` (salt `message_review_email`) over
  `(key, role, recipient_user_id)`. The view takes capabilities from the
  signature, not from a parameter, so a sender cannot forge reviewer rights.
- **State change requires POST with CSRF-style confirmation** (FR-042): GET only
  renders. Actions are POSTs from a form on the page; GET with an `action`
  shows a confirmation screen.
- **Resolved items** show status only, no content (FR-045); claims by others
  block (FR-044); first-wins uses R8.
- **Audit**: actor recorded as the "review team" with `via email`
  (FR-046), storing `acting_user=None` and `route="email"` in history.

## R14. Approve & trust

- **Decision**: Server-side helper in `zerver/actions/user_groups.py` style
  internal function `add_user_to_channel_trusted_group` that bypasses the
  `can_manage_group` check but is reachable only from the resolve action; it
  creates the group `"<channel name> trusted senders"` (via
  `create_user_group_in_database`) with `can_manage_group` = channel
  administrators, sets `Stream.can_skip_review_group`, and adds the sender with
  a `RealmAuditLog` `USER_GROUP_DIRECT_USER_MEMBERSHIP_ADDED` entry (FR-049).
  Eligibility ("auto-created group") is tracked by a nullable FK
  `Stream.review_trusted_group`, set only when the system created the group;
  Approve & trust offered iff
  `can_skip_review_group` is null or equals `review_trusted_group` (FR-006).
- **Rationale**: Distinguishes our own group from admin-chosen shared groups
  without name matching.

## R15. Bulk actions

- **Decision**: `POST /json/review_queue/bulk` takes up to 50 `{id, expected_version}`
  entries and an action; loops calling the single-item action in separate
  transactions; returns per-item results. Cap enforced server-side.

## R16. Analytics (FR-050)

- **Decision**: Compute from `HeldMessage`/`HeldMessageEvent` timestamps in a
  management command `message_review_stats` plus `analytics` `CountStat`
  entries (`message_review_held::day`, resolution by route) registered in
  `analytics/lib/counts.py`. Median is derived at query time from events.

## R17. API surface and documentation (FR-053)

- **Decision**: REST endpoints under `/json/` and `/api/v1/` with OpenAPI
  entries in `zerver/openapi/zulip.yaml`, an API changelog fragment created
  by `tools/create-api-changelog` (`api_docs/unmerged.d/ZF-*.md`; never bump
  `API_FEATURE_LEVEL` manually), new event docs, and a help-center article
  `starlight_help/src/content/docs/message-review.mdx` plus updates to
  channel permissions articles. See `contracts/`.

## R18. Suggestion banner for new organizations (FR-052)

- **Decision**: Reuse the existing admin onboarding-step mechanism
  (`docs/subsystems/onboarding-steps.md`) with a new one-time onboarding step
  `message_review_suggestion`, shown to admins of realms with open
  registration created within the last N days.

## R19. Retention (rejected/withdrawn/expired content)

- **Decision**: The same cron command nulls `content`/`rendered_content` and
  unlinks attachments 30 days after resolution; events retain metadata only.

## R20. Constitution

- `.specify/memory/constitution.md` is the unfilled template (no ratified
  principles). The binding project rules are therefore `AGENTS.md` and
  `.claude/rules/*`; the Constitution Check in `plan.md` evaluates against
  those.
