# Research: Message Review

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-24

No interactive clarification was possible. Each open technical question below is resolved by a decision, with rationale and alternatives. Items marked **Verify** were not confirmed by reading code in this step and must be checked before implementation.

## Existing code this design relies on (verified by reading)

| Area | Location | What it provides |
|---|---|---|
| Send pipeline | `zerver/actions/message_send.py`: `check_message` (~L1897), `do_send_messages` (~L1108), `build_message_send_dict`, `get_recipient_info` | Permission checks and mention handling run in `check_message`; delivery in `do_send_messages`. |
| Scheduled messages | `zerver/models/scheduled_jobs.py` (`ScheduledMessage`, `ScheduledMessageNotificationEmail`); `zerver/actions/scheduled_messages.py` (`do_schedule_messages`, `send_scheduled_message`, `try_deliver_one_scheduled_message`) | A stored, not-yet-visible message that later becomes a real `Message` through `delivered_message`. Also the delayed-email pattern. |
| Message edit | `zerver/actions/message_edit.py` (`do_update_message`, `update_message_content`) | Edit rules for delivered messages. Held messages do not use this path; they have their own edit action. |
| Groups | `zerver/lib/user_groups.py`: `get_recursive_group_members`, `is_user_in_group`, `user_has_permission_for_group_setting` | Group membership and permission checks. |
| Group permission settings | `zerver/lib/types.py` (`GroupPermissionSetting`, `ServerSupportedPermissionSettings`); `zerver/models/streams.py` (`can_send_message_group`, `can_add_subscribers_group` as foreign keys) | The pattern for per-channel group permissions. |
| Realm settings | `zerver/models/realms.py` (`waiting_period_threshold`, ~L433) | Existing account-age setting, reused as the new-member threshold (A-19). |
| Audit log | `zerver/models/realm_audit_logs.py` (`AuditLogEventType`, `RealmAuditLog`) | Where review-setting and resolution audit entries go. |
| Queues | `zerver/lib/queue.py`; `zerver/worker/base.py` (`assign_queue`); `zerver/worker/deferred_work.py`; `zerver/worker/digest_emails.py`; `zerver/worker/missedmessage_mobile_notifications.py` | Queue workers and sharded queue naming. `retry_event` is available in `zerver/lib/queue.py`. |
| Outbound HTTP | `zerver/lib/outgoing_http.py` (`OutgoingSession`, `OutgoingHTTPAdapter`) | Requires a timeout, routes through the Smokescreen proxy with an `X-Smokescreen-Role` header, supports retries. |
| Settings | `zproject/default_settings.py` (boolean flags such as `WEB_PUBLIC_STREAMS_ENABLED`, `BILLING_ENABLED`) | The pattern for a server-level feature switch. No per-realm feature-flag framework was found in `zerver/` or `zproject/`. |
| Digests | `zerver/lib/digest.py` (`enqueue_emails`, `queue_digest_user_ids`) | Digest scheduling. |

## R-1: Where held messages are stored

**Decision**: A new `HeldMessage` table, not a flag on `Message`. Approval creates a real `Message` via the send pipeline and records it in `HeldMessage.delivered_message`, the same way `ScheduledMessage` does.

**Rationale**: The spec requires held content to be invisible to everyone except the sender and reviewers, and absent from unread counts, search, inboxes and history (FR-031, SC-002). Every read path in Zulip assumes a `Message` row is visible to someone with access. A separate table keeps all existing queries untouched, so the "no change when off" requirement (SC-010) holds by construction.

**Alternatives considered**:
- *Flag on `Message` plus `UserMessage` filtering*: rejected. It would touch every message query path and make a leak one missed filter away.
- *Store held content in a `Draft`-like table*: rejected. Drafts are per-user, with no channel, reviewer or claim semantics.

## R-2: How approval delivers the message

**Decision**: Approval re-runs the send pipeline (`check_message` and `do_send_messages`) with the held message's latest content, topic, sender, and the original send time (via the existing forged-timestamp path in `check_message`, **Verify** that this path is safe for non-bot senders, since it is used for mirrored messages today).

**Rationale**: Mentions, alert words, topic handling, link previews and the other delivery steps must follow the normal rules when the message is finally delivered (FR-019, FR-030). Re-running the pipeline is the only way to get them right without duplicating logic.

**Risk**: `check_message` re-checks send permission at approval time. This is wanted: FR-023 says approval is refused if the sender lost posting rights. The check must return a clear reason, not a generic error.

**Alternatives considered**: A bespoke delivery path that builds `Message` rows directly. Rejected for duplicated notification logic.

## R-3: Concurrency for claims and resolutions (SC-006)

**Decision**: Every state change is one conditional `UPDATE` on `HeldMessage`:
- Claim: `UPDATE ... WHERE id = ? AND state = pending AND (claimed_by_id IS NULL OR claim_expires_at < now)`.
- Resolution: `UPDATE ... WHERE id = ? AND state = pending AND (claimed_by_id IS NULL OR claimed_by_id = actor OR claim expired)`. The winning row proceeds to delivery or rejection; a zero-row update reports the current state.

Claim lapse is computed from `claim_expires_at` on read and enforced by the maintenance worker, which also clears expired claims for display.

**Rationale**: Database-enforced compare-and-set gives "no item is resolved by two reviewers in parallel" without application locks. It also works across web requests and one-click requests.

**Alternatives considered**: `select_for_update` inside a transaction. Acceptable, but the conditional update is simpler to reason about and test, and it avoids holding row locks during classifier or delivery work.

**Verify**: Delivery after winning the update must be idempotent (a crash between winning and delivering must not deliver twice or lose the item). Plan: record the state transition and the delivered message in one transaction, and let maintenance retry rows left in an intermediate `approving` state. The intermediate state is added to the data model.

## R-4: One-click action keys (A-14)

**Decision**: On hold, generate a random key with Python's `secrets` module (32 bytes, URL-safe). Store only a SHA-256 hash of it on the row, and build links from the plain value once, in the emails. The key is never written to logs. Action pages look up by hash.

**Rationale**: A database read by an attacker or a backup should not reveal live bearer links. Hashing is cheap and gives the same lookup behavior. Spec A-14 requires unguessable keys, no logging beyond audit needs, and invalidation after resolution.

**Alternatives considered**:
- *Store the plain key*: rejected for the reason above.
- *Signed, stateless tokens (HMAC over the message id)*: rejected. They cannot be invalidated on resolution without a database check, which negates the benefit.

**Verify**: Check whether existing Zulip email link keys (the confirmation-key pattern in `zerver/lib/send_email.py`, which the grep for `confirmation_key`/`get_random_string` matched) can be reused for generation, so that the key format matches other email links. Also check whether the Zulip access logs record the full URL path, which would leak keys: if so, the path must be scrubbed or keys moved to a fragment/POST body in the landing page. This is a security decision to review; see Open risks.

## R-5: Classifier calls to private-network addresses (A-13)

**Decision**: Classifier requests are made from a new queue worker through `OutgoingSession` with a dedicated role (`held-message-classifier`), a 10-second timeout, and retries handled by `retry_event` (one retry after 30 seconds for connection and 5xx errors only). The Smokescreen proxy must be configured to allow the role to reach configured private addresses. This is an operations change and is **not** implemented by application code alone.

**Rationale**: The spec requires reaching private-network classifiers (Halden pilot). `OutgoingSession` is the repository's only sanctioned path for outbound requests, so bypassing it would be worse than the proxy change. The proxy role header already exists for this kind of ACL (`zerver/lib/outgoing_http.py` docstring).

**Risk (security-sensitive)**: Allowing outbound requests to private addresses opens server-side request forgery paths. Mitigations in the plan: only channel and organization administrators can set the address; the Test action sends only a sample message; the proxy ACL is scoped to the role; responses are truncated to 2,000 characters for display; address validation rejects link-local and metadata addresses. **Verify** with the security team before enabling. Also **Verify** the exact Smokescreen policy in the deployment tooling.

**Alternatives considered**: Calling the classifier directly, bypassing the proxy. Rejected: it breaks the repository's egress rule. Restricting to public addresses only. Rejected: contradicts A-13 and the Halden requirement; left as a documented fallback if the security review rejects private addresses.

## R-6: Notifications and digests

**Decision**:
- Real-time count: a review-count event through the existing event system (`zerver/tornado` and `web/src/server_events_dispatch`), sent on hold, claim, and resolution, to affected reviewers.
- Mobile push: a new push payload with counts and channel names only, sent through `zerver/lib/push_notifications.py`, respecting per-user settings.
- Digest email: a new worker modeled on `zerver/worker/digest_emails.py`, with a per-user last-sent timestamp to enforce "at most one every 10 minutes while unclaimed items wait."
- Sender waiting email: a delayed job at hold time plus 15 minutes, modeled on `ScheduledMessageNotificationEmail`. It is cancelled if the sender reads the held item or the item is resolved.

**Rationale**: Each reuses an existing mechanism rather than inventing one. The push payload restriction (FR-028) is enforced by the payload builder, not by callers.

**Verify**: Whether the sender "offline" test should use presence data (`zerver/lib/presence.py`) or only the 15-minute timer. The plan uses the timer plus "not resolved", and treats presence as an optional refinement.

## R-7: Mentions held until approval (A-2)

**Decision**: While held, no mention, group mention or alert-word notification is sent. The held item stores a `has_mentions` flag, computed at hold time from the rendered content, for display. Notifications are generated only at approval, because approval re-runs the pipeline (R-2).

**Rationale**: Protects Goal 2 (rejected content never seen by others). This is a deliberate deviation from PRD FR-26 that the spec flags for product confirmation.

**Verify**: Computing `has_mentions` from the rendered content must use the same mention parser as delivery, so the flag cannot disagree with what approval will notify.

## R-8: Feature flag and rollout (FR-040, FR-041)

**Decision**: A server setting `MESSAGE_REVIEW_ENABLED = False` in `zproject/default_settings.py`. Every entry point checks it first. When off: no hold, no UI, no events, no workers doing review work. Self-hosted servers need no configuration to keep current behavior (FR-041).

**Rationale**: The repository has no per-realm feature-flag framework (verified: none in `zerver/lib` or `zproject`). A boolean server setting matches existing precedent (`WEB_PUBLIC_STREAMS_ENABLED`).

**Alternatives considered**: A realm-level flag stored in the database. More flexible for cloud rollout, but it adds a schema field and admin UI for a temporary switch. Can be added later if Zulip Cloud needs per-organization rollout.

## R-9: Channel settings and tri-state classifier address (FR-003 to FR-005)

**Decision**:
- `Stream.review_policy`: small integer choices for off, guests, new members, everyone. Default off.
- `Stream.can_review_group` (FK to `UserGroup`, default: the channel's administrators group, following the existing `can_*_group` pattern) and `Stream.can_skip_review_group` (nullable FK). Both use `GroupPermissionSetting` entries in `zerver/lib/types.py`. The review group must not be "nobody" while the policy is not off (FR-003).
- `Stream.review_classifier_url`: nullable text. **NULL** means inherit `Realm.review_default_classifier_url`. **Empty string** means classifier off for this channel. A non-empty value is the address. This tri-state implements FR-005 and Story 7 scenarios 6 and 8 exactly.

**Rationale**: Reusing the group-setting pattern keeps the new settings consistent with the other channel permissions and with the group picker (FR-003). The tri-state is the only representation that distinguishes "inherit" from "off" without a second field.

**Alternatives considered**: A separate boolean `classifier_enabled` plus a URL. Rejected: two fields that can disagree.

**Verify**: The naming and default for the realm-level group, and whether the nullable FK needs `null=True` in `GroupPermissionSetting` for "skip-review group not chosen" (the spec says one is created on first trust, so the FK is nullable until then).

## R-10: Automatic "trusted senders" group (FR-004, A-10)

**Decision**: On the first trust action for a channel without a skip-review group, create a `UserGroup` named "<channel name> trusted senders" owned by the channel's administrators, through the existing user group actions in `zerver/actions/user_groups.py`, then set `can_skip_review_group` to it. The name is fixed at creation (A-10).

**Rationale**: Reuses group creation and membership audit paths (FR-038 requires group membership audit entries).

**Alternatives considered**: Creating the group at channel creation. Rejected: most channels never use review, and empty groups add clutter.

## R-11: Approve & trust without group-management rights (FR-020)

**Decision**: The trust action calls the membership-add function directly from the review action module, under the reviewer's permission to review the channel, and does not go through the user-group permission check. The skip-review group's membership change is still audited.

**Rationale**: FR-020 requires the TA to trust a sender without permission to manage groups. The check that matters is "can review this channel", which the action enforces before calling the internal helper.

**Risk**: A reviewer could add anyone to a skip-review group if the channel's review group is broad. Mitigation: trust may only add a sender who is the held item's sender, and it is refused when the skip-review group is role-based (FR-004, Story 5 scenario 2).

## R-12: Sender-facing and reviewer-facing visibility

**Decision**: Held items appear only through the review endpoints and in the sender's own feed (through a held-message list merged into the message feed for the sender only). No change to `Message` queries, search, unread counts or history.

**Rationale**: Satisfies FR-031 and SC-002 structurally rather than by filtering.

## Open risks requiring human decision before merge

1. **Security review of one-click bearer links (A-14)**: Hashed keys mitigate database exposure, but the landing page shows message content, and email forwarding is a known risk. Also verify that access logs do not record full key URLs (R-4).
2. **Security review of private-network classifier requests (A-13, R-5)**: Requires a Smokescreen ACL change and an SSRF review of the address validation.
3. **Schema migration review (AGENTS.md)**: New tables and columns must follow `docs/subsystems/schema-migrations.md`.
4. **Product confirmations from the spec**: A-2 (mentions deferred), A-23 (Moderators group not exempt), A-24 (numeric targets).
5. **Public API**: Mobile review (FR-042, A-11) will eventually need public API endpoints. Those need `zerver/openapi/zulip.yaml` changes and the changelog process. v1 has none (contracts/README.md).

## Items to verify during implementation

- R-2: safety of the forged-timestamp path for approval.
- R-3: idempotent delivery after winning a resolution (intermediate `approving` state).
- R-4: reuse of the existing email key generator; access-log scrubbing of keys.
- R-6: presence versus timer for the sender email.
- R-7: `has_mentions` computed by the same parser used at delivery.
- R-9: nullable group FK semantics in `GroupPermissionSetting`.
