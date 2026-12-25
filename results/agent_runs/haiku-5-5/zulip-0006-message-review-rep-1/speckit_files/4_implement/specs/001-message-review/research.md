# Research: Message Review

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Each decision below resolves an open question from the Technical Context or a spec tension. Facts were checked by reading the repository at this checkout. Items marked **SPIKE** were not verified in code yet and must be confirmed before the related task starts.

## R1. Where held content is stored

**Decision**: Held content lives in new `HeldMessage` rows. It never lives in `Message`/`UserMessage` until approval. Approval creates an ordinary `Message` through the normal send pipeline.

**Rationale**:
- Public-channel history for non-subscribers is served from `Message` directly. `zerver/lib/message.py` has history helpers guarded by `stream.is_history_public_to_subscribers()`, and `zerver/lib/narrow.py` has web-public query branches (`is_web_public_query`). A held `Message` row would be visible through these paths unless every one filters it, and SC-002 demands zero leaks.
- `ScheduledMessage` (`zerver/models/scheduled_jobs.py`, `zerver/actions/scheduled_messages.py`) already proves the pattern of a separate table that is later delivered through `do_send_messages`.

**Alternatives considered**:
- Flagged `Message` row plus `UserMessage` gating: rejected for the leak risk above.
- Flagged `Message` row with a sender-only `UserMessage` and a DB-level exclusion: rejected, it still depends on each reader.

**Consequence**: The sender's feed (FR-012) and the reviewer queue (FR-019) are served by new read paths that merge `HeldMessage` rows. Every existing read path is untouched.

## R2. Approval re-enters the send pipeline with the original send time

**Decision**: Approval builds the message through `check_message` (`zerver/actions/message_send.py`) and sends it with `do_send_messages`. The original send time is set through an explicit `date_sent` parameter, added in a prep commit.

**Rationale**: `check_message` already takes `forged_timestamp`, but it only applies it when `forged=True` (see the `date_sent` assignment in the message build step). `forged` changes sender semantics (mirrored messages), so reusing it for approval would change permissions and mirror behaviour. An explicit parameter keeps those semantics unchanged.

**Alternatives considered**:
- Set `date_sent` after `do_send_messages`: rejected, it races with event ordering and unread state.
- Send with `timezone_now()` and accept a new timestamp: rejected, FR-026 requires the original send time.

**SPIKE (verified)**: `check_message` takes the `sender` as an argument and runs the channel access check against that sender (`access_stream_for_send_message(sender=sender, ...)` in `zerver/actions/message_send.py`), not against the request user. It also runs `check_for_can_create_topic_group_violation`, the topics policy checks and the mention permission checks for that sender. So approval can call `check_message` on behalf of the held item's sender, and the posting permission is re-checked there. FR-027 refusal is raised from those checks. The explicit `date_sent` parameter is still to be added (T005).

## R3. Where the hold decision is made

**Decision**: The hold decision is made in the send path, after the existing posting checks and before recipient fan-out. Concretely, after the code path that decides the sender may post in the channel, call a policy evaluator that either returns "deliver" or stores a `HeldMessage` and returns without creating `Message`/`UserMessage` rows.

**Rationale**: FR-010 says review is evaluated only after the normal posting checks. Placing the hold after those checks makes it impossible for review to permit a message the sender could not post.

**Exemptions in the evaluator**: organization administrators and moderators (FR-008), members of the skip-review group (FR-004), and the channel's administrators are never held (User Story 1, scenario 4). Bots are held under their owner's rules (FR-008).

**Pattern from existing code**: `user_profile.is_provisional_member` (`zerver/models/users.py`) already implements the new-member threshold using `realm.waiting_period_threshold`, and guest status comes from `is_guest`. Reuse both, so FR-047 holds without a new threshold.

**SPIKE (partly verified)**: The posting permission is enforced inside `check_message`, through `access_stream_for_send_message` (`zerver/lib/streams.py`), before the `Message` object is built. `check_message` returns a `SendMessageRequest` that `do_send_messages` consumes, and the local-echo fields (`local_id`, `sender_queue_id`) are carried on that request. A hold branch therefore has to sit after the access checks in `check_message` and either return a held result instead of a `SendMessageRequest`, or be handled by the caller before `do_send_messages`. Not yet verified: how the callers of `check_message` (the send view and `internal_send_*` helpers) would consume a non-request result, and whether the local-echo response can be produced for a held item. This stays open for T025.

## R4. Permission model for review settings

**Decision**:
- `Stream.review_policy`: a small integer enum (off, guests, new members, everyone), default off.
- `Stream.review_group`: a `GroupPermissionSetting` in `stream_permission_group_settings` with `allow_nobody_group=False` and `allow_everyone_group=False`. It defaults to the channel administrators, using the same default group mechanism as `can_administer_channel_group`. FR-003 forbids "nobody" while the policy is not off, which the setting validator enforces.
- `Stream.skip_review_group`: a nullable group reference. It is the one deliberate departure from the existing pattern, because FR-004 creates the group on first trust. Changes go through `do_change_stream_group_based_setting`.

**Rationale**: FR-001 and FR-003 say these settings use "the same picker and rules as the other channel group settings", so the `GroupPermissionSetting` mechanism is the right one (`zerver/models/streams.py`, `stream_permission_group_settings`). The existing per-channel settings and their audit entries already exist (`CHANNEL_GROUP_BASED_SETTING_CHANGED` in `zerver/models/realm_audit_logs.py`), which covers FR-050.

**Alternatives considered**: a separate settings table, rejected because it duplicates the permission machinery.

**SPIKE**: Confirm the default group for "the channel's administrators" (candidate: the existing `channel_creator` / administrators mechanism used by `can_administer_channel_group`). Confirm that a nullable group column works with `GroupPermissionSetting` validation, or add a small validator for it.

## R5. Visibility rules for held content

**Decision**: A single helper, `can_view_held_message(user, held)`, returns true only for the sender, the channel's review-group members, the current claimer, and any hand-off recipient (FR-042). Every reader of held content calls this helper. The sender's feed fetch and the queue fetch are the only two new readers, and both filter through it.

**Rationale**: Because held content is not in `Message`, existing readers (unread counts, search, recent conversations, inbox, message history) cannot see it. The helper is needed only for the new readers, which keeps the access rule in one place.

**Consequence for SC-002**: the acceptance test surface list in the spec (feed, unread counts, search, recent conversations, inbox, notifications, digests) must each get a test that asserts a held message is absent. This is a test requirement, not a runtime one.

## R6. Classifier outbound requests (security-sensitive)

**Decision**:
- All classifier requests use `OutgoingSession` (`zerver/lib/outgoing_http.py`) with a role name such as `message_review_classifier`, which sends requests through the Smokescreen egress proxy. No plain `requests` call.
- Redirects are not followed. The request uses a fixed timeout of 10 seconds. One retry runs after 30 seconds, only for connection failures and server errors (FR-035).
- Only organization administrators may set a classifier address, and it is validated as an `https` or `http` URL with no credentials.
- Test responses are capped at 2,000 characters for display (FR-036).

**Rationale**: The classifier address is admin-configured and can point at private networks (FR-006, PRD requirement for self-hosted pilots), which makes it SSRF-shaped. Smokescreen is the existing egress control, so routing through it is the least new surface.

**Alternatives considered**: a Zulip-internal allow-list of hosts. Rejected for beta because it breaks the self-hosted pilots the PRD requires. Revisit before general availability.

**Flagged for review before beta**: the spec says the review of allowed addresses must happen before the plan is finalised. The infrastructure owners must confirm Smokescreen's policy for private destinations. Until they confirm, the feature keeps the classifier setting behind the rollout flag (R9).

## R7. One-click email actions (security-sensitive)

**Decision**:
- One random 256-bit token per held message, generated with the secrets module. Only its SHA-256 hash is stored, on `HeldMessage`. A database read yields no working link.
- The token is valid until the item is resolved, withdrawn, or expired (FR-043). It is also invalidated at the 14-day expiry.
- The one-click page (`contracts/one-click-email.md`) shows the held content only to a valid token holder, and does not require a session (FR-044). Each action re-verifies the token and the item state, inside a transaction with a row lock, so the first resolution wins (FR-032).
- Actions from a link are recorded with the channel's review group as actor and route `email` (FR-046).
- Links are never logged. Outgoing emails are sent with the token in the URL only.

**Rationale**: FR-043 requires one link to serve every button, and FR-044 requires no sign-in. The hash-only design means a stolen database does not yield links, and `HeldMessage` rows are the only place a token can be checked.

**Flagged for review before beta** (spec Assumptions): anyone who receives a forwarded reviewer email can read the held message until the item is resolved. The decision here keeps the spec's behaviour. The product and security owners must confirm the view action and the lifetime. A tighter alternative (view requires a second confirmation, or the link lifetime is shortened) is recorded as a candidate, not implemented.

**Alternatives considered**: signed URLs with an expiry timestamp. Rejected, because the spec requires validity until resolution, and an expiry alone cannot track that.

## R8. Mention and alert-word notifications for held messages

**Decision**: When a message is held, mentions, group mentions and alert words are evaluated at send time with the existing mention helpers (`zerver/lib/mention.py`, `zerver/lib/notification_data.py`). Recipients are notified through push and email using the existing notification settings, but the notification carries no message text (FR-041). It links to the conversation. The recipient gets no `UserMessage` row for the held message, so the message does not appear in their feed.

**Rationale**: The spec requires immediate mention notifications (User Story 8) and no content before approval. Building notifications from the trigger metadata and not the message body keeps the content out.

**Alternatives considered**: delay mention notifications until approval. Rejected, the spec requires immediate notification.

**Flagged** (spec Assumptions): the mentioned person learns that a mention exists, even for a message later rejected. Product owner confirms this trade-off.

**SPIKE**: The existing push and email code paths are message-based (`zerver/lib/push_notifications.py`, `zerver/lib/email_notifications.py`, `zerver/worker/missedmessage_*`). A held-message notification needs a new payload type with no content. Confirm that the push server contract allows a non-message payload.

## R9. Rollout control and self-hosted behaviour

**Decision**: A server-side setting (in `zproject/default_settings.py`, overridable in `zproject/prod_settings.py`) gates the feature. For Zulip Cloud, a list of design-partner realm IDs is enabled first, then all Cloud organizations at beta (FR-053). Self-hosted servers enable the feature with no setting (FR-053). Feature code paths are no-ops when the flag is off, so FR-048 holds: no channel behaves differently until a channel administrator enables review.

**Rationale**: The repository already uses `settings.CORPORATE_ENABLED` and `realm.plan_type` to distinguish Cloud from self-hosted (`zerver/lib/events.py`, `zerver/lib/home.py`). The new flag follows that style. The design-partner list is needed because a plain boolean cannot express the staged rollout.

**SPIKE**: Confirm whether an existing beta or feature-flag mechanism is preferred by the maintainers, before adding a new setting.

## R10. Analytics, audit and digest

- **Audit (FR-050)**: review settings changes use the existing channel group-setting audit (`CHANNEL_GROUP_BASED_SETTING_CHANGED`) and the policy change adds its own event type. Resolutions are recorded in `HeldMessageHistoryEntry`, which is the item's audit trail, and each resolution also gets a `RealmAuditLog`-style entry with item ID, action, actor and route.
- **Analytics (FR-051)**: daily counts use logging count stats (`analytics/lib/counts.py`, `do_increment_logging_stat`), with the median time-to-resolution computed from `HeldMessage` timestamps for the day. The approve-to-reject ratio and the classifier and email shares come from the same history entries.
- **Digest (FR-039)**: the digest path (`zerver/lib/digest.py`, `zerver/worker/digest_emails.py`) is extended with a review section. Throttling to one digest per 10 minutes per user uses a stored last-sent timestamp on the review-notification state row.

## R11. Real-time updates

**Decision**: Review changes are sent as events through the existing event system (`zerver/lib/events.py`, `zerver/lib/event_types.py`, `send_event_on_commit`), sent only to the users who can act on the item (reviewers, claimer, hand-off recipient, sender). The badge count is included in the initial state and updated by events (FR-037). See `contracts/review-events.md`.

**Rationale**: The events system already routes per-user events and handles reconnect state (`docs/subsystems/events-system.md`). Sending held-item events only to eligible users keeps SC-002 true for live updates too.

## R12. Expiry, archive, delete and permission loss

- **Expiry (FR-031)**: a periodic job, using the existing scheduled-job machinery, rejects items older than 14 days with reason "Expired".
- **Archive / delete**: stream archive and delete hooks (`zerver/actions/streams.py`, `do_deactivate_stream`) reject or remove pending items.
- **Sender can no longer post**: approval refuses and the item stays pending (FR-027), so no automatic rejection is applied.

## Summary of NEEDS CLARIFICATION

None remain open. Items marked **SPIKE** are verification tasks for the first implementation tasks, not blockers for the plan. Security items in R6 to R8 are decided and flagged for review before beta.
