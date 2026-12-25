# Phase 0 Research: Message Review

No `NEEDS CLARIFICATION` items remain; the spec's Clarifications section settled
the product conflicts. The items below are technical decisions.

## R1. Where do held messages live?
- **Decision**: Separate `HeldMessage` table (content, rendered content, topic, sender, recipient/stream, original send time, client, state, claim, classifier result), modelled on `ScheduledMessage`; approval calls `check_message`-equivalent validation and `do_send_messages` with the original `date_sent`.
- **Rationale**: No `Message`/`UserMessage` row means search, unread counts, fetch, export, notifications and the inbox cannot leak (FR-011, SC-003) without auditing every path. A flag on `Message` would require filtering in every query.
- **Alternatives**: `Message` row with a `held` flag (rejected: leak surface everywhere); reuse `ScheduledMessage` (rejected: different lifecycle — claims, history, classifier, per-user visibility).

## R2. Policy evaluation point
- **Decision**: In `check_message` flow after `check_message_sender`/stream-permission checks (FR-009), via `lib/message_review.should_hold_message(sender, stream)`; returns a held result that `send_message_backend` serializes as `{held_message_id}` instead of `id`. Applies only to stream messages; DMs untouched (FR-050). Bots evaluated using `bot_owner`. Admins/moderators never held.
- **Rationale**: One choke point guarantees review never widens permissions. Reuses `UserProfile.is_provisional_member` for the new-member threshold.
- **Alternatives**: Hook in views only (rejected: misses email gateway, webhooks, scheduled sends).

## R3. Channel settings storage
- **Decision**: On `Stream`: `review_policy` (small int enum: off/guests/new_members/everyone, default off), `can_review_messages_group` and `can_skip_review_group` as `GroupPermissionSetting`s (review group: `allow_nobody_group=True` at the type level but API-validated non-nobody when policy ≠ off; default = channel administrators via the existing `can_administer_channel_group` default pattern), and `review_classifier_mode` (inherit/custom/off) + `review_classifier_url`. `Realm.default_review_classifier_url`. Settings changes go through `do_change_stream_group_based_setting` / a new action with `RealmAuditLog` entries holding old/new values.
- **Rationale**: Reuses group-permission validation, event propagation and audit mechanisms. Migration adds nullable-then-backfilled groups following existing channel-permission migrations.

## R4. Reviewer eligibility and queue
- **Decision**: A user is a reviewer of a channel if they are in `can_review_messages_group` (evaluated live per action, using `is_user_in_group`). Hand-off sets `claimed_by` to the recipient and records `handed_off=True`; queue query = items for channels the user reviews ∪ items where `claimed_by = user`. A claimer's access is item-scoped. Claims lapse via `claimed_at + 30 min` evaluated at read/act time (no timer needed) plus a periodic cleanup that emits events. A held sender who is a non-admin reviewer cannot resolve (FR-024).
- **Rationale**: Evaluation-at-action satisfies the "rechecked at confirmation" requirements without cache invalidation.

## R5. Atomic resolution
- **Decision**: Resolve inside `transaction.atomic()` with `select_for_update()` on the `HeldMessage` row, re-check `state == pending`, eligibility, claim, sender can still post; then create the message with `do_send_messages`. Conditional `UPDATE ... WHERE state='pending'` for cheap claim races.
- **Rationale**: Gives exactly-one outcome (FR-029, SC-006); same pattern as scheduled message delivery.
- Approved delivery uses the held row's latest content; sender edit/withdraw take the same row lock.

## R6. One-click email links
- **Decision**: New `HeldMessageEmailLink` model: random 32-byte URL-safe token (stored hashed, SHA-256), `held_message`, `recipient`, `purpose` (`sender`/`reviewer`), `expires_at`. Landing page `GET /message-review/link/<token>` is read-only (renders item plus a form); actions are `POST` with CSRF-style form token and the chosen action. Server re-verifies purpose, item pending, eligibility and attributes the action to `recipient` with route `email`. Invalid/ineligible shows a generic page; failed lookups rate-limited by IP using `rate_limiter` machinery. Pages send `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex`.
- **Rationale**: Existing `Confirmation` is not purpose/recipient scoped and its keys are meant to be single-use by type; a dedicated model makes scoping explicit and testable. POST-to-act defeats scanners/prefetchers (FR-040).
- **Alternatives**: signed (stateless) tokens (rejected: can't revoke on resolution cheaply, needs audit of use); reuse `Confirmation` (rejected above).

## R7. Classifier calls
- **Decision**: New queue `message_review_classifier`; worker builds the exact FR-033 payload, POSTs through `OutgoingSession(role="message_review_classifier", timeout=10)`, so Smokescreen enforces the operator's allow/deny lists (internal destinations only if operator ACL allows; admins cannot override). Validates JSON against a strict schema (`verdict` ∈ approve/reject/review, `reason` string ≤ 500 chars). Each job carries `held_message_id` and `version` (incremented on sender edit); result is applied under row lock only if still pending and version matches. Retry once after 30 s for connection/5xx via the existing delayed-queue mechanism (`queue_json_publish` with `scheduled` retry pattern used by other workers). Test action is a synchronous view using the same session; blocked destinations map Smokescreen's proxy-denial error to a generic "destination not permitted".
- **Rationale**: Satisfies FR-031–FR-035 using the repo's standard SSRF control. Without Smokescreen (dev), localhost is allowed only in `DEVELOPMENT`.

## R8. Notifications
- **Decision**: Mentions/alert words are not computed until approval, as delivery goes through `do_send_messages` then. Reviewer badge/live count via events. Reviewer push: new push payload type carrying counts and channel names only (reuses `missedmessage_mobile_notifications` queue plumbing; payload excludes content/sender). Reviewer email digest: an `ScheduledEmail`-style job driven by a once-a-minute cron/queue check with a per-reviewer `last_review_digest_sent` timestamp (≥ 10 min). Sender 15-minute offline email: a delayed job reusing the presence check used by missed-message emails. New settings `enable_review_notifications_email`, `enable_review_notifications_push` on `UserBaseSettings` (user + realm defaults, with the existing notification-settings UI).
- **Alternatives**: Piggyback on missed-message emails (rejected: no `UserMessage`).

## R9. Events and initial state
- **Decision**: New event types `held_message` (op add/update/remove, delivered to sender and eligible reviewers/claimers only, with per-user payload), `message_review_counts`; register parameter `held_messages` returns sender's own pending items and reviewer per-channel counts (FR-044). Event delivery lists computed server-side at send time; claim-lapse and role changes re-emit.
- Stream/realm setting change events reuse `stream op=update`.

## R10. Sender feed rendering and attachments
- **Decision**: Web client keeps held items in a `message_review_data` store, rendering the sender's held message in the message feed as a local-echo-like row with "Waiting for review"/"In review" label; never inserted into `message_store`. Attachments: `Attachment.held_messages` M2M; the upload access check (`access_upload_file`) allows sender and current reviewers while pending; after approval the attachment is linked to the new `Message`; after reject/withdraw/expiry it's unlinked and access denied.

## R11. Retention and expiry
- **Decision**: Cron-driven `expire_held_messages` (14-day reject with reason "Expired"), claim-lapse sweep, and `purge_held_messages` (content blanked/deleted 30 days after reject/withdraw/expiry). Realm/user deletion cascades.

## R12. Feature flag and rollout
- **Decision**: `settings.MESSAGE_REVIEW_ENABLED` (default False, dev True); when off, setting endpoints reject non-off policy and no queue state is sent. Pending cap `MAX_PENDING_HELD_MESSAGES_PER_USER = 20`.
- Realm onboarding suggestion (FR-047) uses `OnboardingStep`; analytics (FR-048) via `analytics` `CountStat`s for held per day, plus a query-time computation for medians/ratios from `HeldMessage` timestamps.

## R13. API and docs
- New endpoints documented in `zerver/openapi/zulip.yaml` with `api_docs/unmerged.d/ZF-*.md` (created by `tools/create-api-changelog`); `API_FEATURE_LEVEL` is never edited by hand. Help-center: new `message-review.mdx`, updates to `channel-permissions.mdx` and `moderating-open-organizations.mdx`.
