# Research: Message Review

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-24

Every decision below was taken without stakeholder input (none was available during this run). Decisions marked **Confirm** should be reviewed by the product owner or the security reviewer before beta.

## Constitution gate source

- **Decision**: Use `AGENTS.md` and `CONTRIBUTING.md` as the gate source.
- **Rationale**: `.specify/memory/constitution.md` is still the unfilled template with placeholders such as `[PRINCIPLE_1_NAME]`. It contains no enforceable principles.
- **Alternatives considered**: Stop and ask for a constitution. Rejected because the user said no one can answer, and the repository already has binding AI-contribution rules.
- **Confirm**: Whether the project wants a real constitution. If so, re-run `/speckit-plan` after it is filled in.

## Repository facts the design depends on

These were verified by reading the repository, not from memory.

| Fact | Where |
|---|---|
| Send path: `check_message` validates the sender and channel, then `do_send_messages` stores `Message` and `UserMessage` rows and sends events. | `zerver/actions/message_send.py` (`check_message` near line 1897, `do_send_messages` near line 1108); `docs/subsystems/sending-messages.md` "Backend implementation" |
| `check_message` takes `forged_timestamp`, but it only sets `message.date_sent` when `forged=True`. | `zerver/actions/message_send.py` (around line 2040) |
| Scheduled messages: separate `ScheduledMessage` table, sender-visible pending list, delivered later by a management command through the normal send path. | `zerver/models/scheduled_jobs.py`, `zerver/actions/scheduled_messages.py`, `zerver/lib/scheduled_messages.py`, `zerver/management/commands/deliver_scheduled_messages.py` |
| Channel permissions are group settings (`GroupPermissionSetting`) with nullable `UserGroup` foreign keys, `on_delete=RESTRICT`. Included examples: `can_send_message_group`, `can_remove_subscribers_group`, `can_administer_channel_group`. | `zerver/models/streams.py` (`Stream` near line 33; group fields near line 130; settings map near line 173) |
| Stream post policy is legacy; group settings replaced it. | `zerver/models/streams.py` lines 88-90 |
| Realm roles: `ROLE_MODERATOR = 300`, `ROLE_GUEST = 600`; `is_guest` property. | `zerver/models/users.py` |
| New-member threshold: `Realm.waiting_period_threshold`. | `zerver/models/realms.py` line 433 |
| System groups: `role:administrators`, `role:moderators`, `role:members`, `role:everyone`, `role:nobody`, `role:fullmembers`, `role:owners`. | `zerver/models/groups.py` `SystemGroups` |
| Stream and group changes are audited with `CHANNEL_GROUP_BASED_SETTING_CHANGED = 608` and `USER_GROUP_GROUP_BASED_SETTING_CHANGED = 722`. | `zerver/models/realm_audit_logs.py` |
| Attachments are many-to-many with `Message`, and `do_claim_attachments` runs during send. | `zerver/models/messages.py` lines 789-795; `do_send_messages` |
| Outbound HTTP must use `OutgoingSession`, which forces Smokescreen proxy use, requires timeouts, and supports retries. | `zerver/lib/outgoing_http.py`; `zerver/lib/outgoing_webhook.py` |
| Key generation helper for random tokens. | `zerver/lib/utils.py` `generate_api_key` |
| Real-time events on commit: `send_event_on_commit(realm, event, users)`. | `zerver/tornado/django_api.py` line 275 |
| Message moderation reports already exist (`moderation_request_channel`, `zerver/lib/message_report.py`). This is a different feature and is not reused. | `zerver/models/realms.py` line 474; `zerver/lib/message_report.py` |
| Digest emails exist with a `DIGEST_CUTOFF` and queueing by realm. | `zerver/lib/digest.py` |
| Migration rules: the previous release's code must keep working against the new schema. | `docs/subsystems/schema-migrations.md` |
| Web sidebar: drafts, inbox and scheduled messages each have their own module, overlay and feed files. | `web/src/scheduled_messages_*.ts`, `web/src/drafts*.ts`, `web/src/left_sidebar_navigation_area.ts` |
| Help articles are `.mdx`. Channel permission articles: `channel-permissions.mdx`, `channel-posting-policy.mdx`, `restrict-permissions-of-new-members.mdx`. | `starlight_help/src/content/docs/` |
| The repository version is `14.0-dev+git`. | `version.py` |
| Python `>=3.10`. | `pyproject.toml` |

## Decisions

### D1. Held messages live in a separate table, not in `Message`

- **Decision**: New `HeldMessage` model (and `HeldMessageEvent` for history, and a join table for attachments). A held message is never a `Message` row until approval.
- **Rationale**: FR-008 and SC-002 require invisibility in every feed, search, unread count, inbox, recent-conversation list and message fetch. A separate table makes this true by construction, since none of the existing queries can see it. It also matches the scheduled-message precedent in this codebase.
- **Alternatives considered**:
  - A `Message` row with a `held` flag, filtered out everywhere. Rejected: every current and future message query would need the filter, and one miss leaks content. It also touches the hottest code in the project.
  - A `Message` row with no `UserMessage` rows. Rejected: `Message` still shows in search by content, in exports, and in the realm-wide admin views.
- **Confirm**: None.

### D2. Approval reuses the send pipeline and keeps the original send time

- **Decision**: On approve, build the send request through `check_message` and `do_send_messages`, with the held message's sender, channel, topic, latest content and attachments. Preserve the original send time by adding a narrow, keyword-only parameter (for example `send_time: datetime | None`) to `check_message`, instead of reusing `forged_timestamp`.
- **Rationale**: Approved messages must "behave like any ordinary message" (FR-021): notifications, mentions, alert words, unread counts and events come from the same code. `forged=True` is the mirror-email path and carries identity implications that do not apply here. A dedicated parameter keeps that path unchanged and makes the reason greppable.
- **Alternatives considered**:
  - Set `message.date_sent` after `check_message` returns. Rejected: `check_message` has already rendered and checked content; setting time afterwards is easy to get wrong and hides the intent.
  - Use `forged=True`. Rejected for the reasons above.
- **Confirm**: The exact parameter name is a code-review choice, not a product choice.

### D3. Access checks and permissions run before the review check

- **Decision**: The review check is added to `check_message` after `access_stream_for_send_message`, `check_for_can_create_topic_group_violation`, and the existing content checks. A held message is therefore always one the sender could have posted (FR-007). If the sender cannot post, the send fails as today and nothing is held.
- **Rationale**: FR-007 says a message the sender could not otherwise post must not be held in a way that lets it through later. Ordering the check last makes this explicit.
- **Alternatives considered**: Checking review first. Rejected: it would create held rows for messages that should fail.

### D4. Who is held: policy evaluation

- **Decision**: A pure function in `zerver/lib/message_review.py` takes the sender (role, `date_joined`, bot owner), the channel's review fields and the realm's `waiting_period_threshold`, and returns held or not. Rules in order:
  1. Channel policy `off` → not held.
  2. Sender is an administrator or moderator (FR-006) → not held. Bots take the owner's decision (FR-006).
  3. Sender is a member of the skip-review group → not held (FR-004).
  4. Policy `guests` and sender is a guest → held.
  5. Policy `new_members` and (sender is a guest or account age is less than `waiting_period_threshold` days) → held.
  6. Policy `everyone` → held.
- **Rationale**: The rules are small and pure, so they can be tested exhaustively, and they match the spec's FR-002 and US1 scenarios.
- **Open point**: Account age uses `date_joined` (the account's creation time). The spec says "account is younger than", which matches.
- **Confirm**: Bot owner rule (FR-006) is implemented by checking the owner's status, not the bot's.

### D5. Channel settings: group settings and plain fields

- **Decision**:
  - `review_policy`: a plain enum column (`off`, `guests`, `new_members`, `everyone`), default `off`.
  - `can_review_messages_group`: a `GroupPermissionSetting` on `Stream`, default the channel administrators (`can_administer_channel_group`'s value), with `allow_nobody_group=False` while the policy is not `off`, enforced in the action (see FR-003).
  - `can_skip_message_review_group`: a `GroupPermissionSetting`, optional (nullable), default unset. When unset, the automatic group described in D7 is created on first trust.
  - `message_classifier_url`: nullable text. `NULL` means inherit the realm default, an empty value means off for this channel, and a value overrides.
- **Rationale**: The spec says the review group uses "the same picker and rules as other channel group settings" (FR-003). Using `GroupPermissionSetting` gives the picker, validation, audit and event plumbing for free. The policy and URL are not group settings, so they stay plain columns.
- **Alternatives considered**: Storing all review settings in one JSON column. Rejected: it defeats DB validation and makes audit diffs harder.
- **Confirm**: Whether `can_review_messages_group` should be a fully separate setting from `can_administer_channel_group`. Chosen: separate, with the default copied from administrators.

### D6. Role-based skip-review groups disable Approve & trust

- **Decision**: If the skip-review group is a system group (`SystemGroups.*`), the UI and API do not offer Approve & trust for that channel (FR-004, US5-3). The backend also refuses the action, not only the UI.
- **Rationale**: The spec requires it, and enforcing it only in the UI would let an API client trust a sender into a role group.

### D7. Trusted-senders group creation

- **Decision**: When the skip-review group is unset, the first Approve & trust creates a `NamedUserGroup` named `"<channel name> trusted senders"`, owned by the channel's administrators (group-level ownership via `GroupGroupMembership` or the existing owner pattern in `zerver/actions/user_groups.py`), and sets it as the channel's skip-review group.
- **Name collisions**: Group names are unique per realm. On collision, append a numeric suffix (" (2)") and record the choice in the audit entry.
- **Permissions**: The reviewer does not need group-management permission (FR-022). The action runs server-side with the create-and-add helper, after the reviewer's approval has been validated.
- **Audit**: The group membership change is recorded with existing group membership entries (FR-040).
- **Confirm**: The collision suffix format.

### D8. Held content is never shown in the normal feed; the sender sees their own held items in the feed

- **Decision**: The sender's held messages are injected into the feed response only for the sender, by a targeted extension of the fetch path in `zerver/lib/narrow.py` (`fetch_messages`) for narrows that include the channel. Each entry carries a `held` marker and the review state. Other users never receive the injection.
- **Rationale**: FR-009 requires the feed position. Injecting only for the sender, after authorization, keeps FR-008 intact.
- **Alternatives considered**:
  - A separate "Waiting" overlay (like Scheduled messages). Simpler, but breaks FR-009 as written. **Confirm**: The product owner should decide whether the overlay is acceptable. This is the largest UI risk in the plan.
  - Client-side only, using a local echo. Rejected: it would not survive a reload.
- **Risk**: Narrow filters (search, topic, pagination) must include held items only when they match. The narrow logic is complex. This is a dedicated task with tests for each narrow type.

### D9. One-click keys

- **Decision**: One random key per held message, generated with `secrets.token_urlsafe(32)`, created at hold time (FR-034). Store only a SHA-256 hash in the database. Show the raw key only in emails. Key lookup uses the hash.
- **Rationale**: Storing the hash limits damage from a database read. A random 256-bit key is not guessable. Keys stop working on resolution, withdrawal or expiry (FR-037).
- **Alternatives considered**:
  - Signed URLs with an HMAC over the message ID. Rejected: they are not revocable on resolution without extra state, and they tie keys to server secret rotation.
  - Reusing the user API key. Rejected: that would grant API access.
- **Security**: This is security-sensitive. The spec lists it for review before build. Planned as a dedicated review task. **Confirm**: Security reviewer sign-off before beta.

### D10. One-click pages without sign-in

- **Decision**: Views under `zerver/views/message_review_action.py`, marked as public (no login required), that accept only the key and an action. Pages are server-rendered with a template in `templates/zerver/`, using no session. Each response shows the current state and, while pending, a link to switch actions (FR-035).
- **Rationale**: The spec requires action without sign-in (US4). Server rendering keeps the page usable on a phone, and no JavaScript is needed for the core action.
- **Security**: Use GET only for view. Approve, reject and trust must be POST, or a GET that renders a confirm page, to limit link-prefetch and mail-scanner side effects. **Decision**: Actions are POST from a button on the page. The email link opens a GET page showing the item with buttons. This also prevents mail-security scanners from resolving items. **Confirm**: This slightly increases the taps required; SC-004 allows two taps from the email, and the plan uses one tap to open plus one to act.
- **Recording**: Actor is the channel's review group, marked "via email" (FR-038).

### D11. Concurrency: exactly one delivery

- **Decision**: All state transitions lock the `HeldMessage` row with `select_for_update()` inside a transaction. The first transition wins, and later ones see the resolved state and return it (FR-036, edge case "approved from the queue and from an email at nearly the same moment").
- **Rationale**: A row lock is the simplest guarantee. It mirrors existing patterns in the codebase for conditional updates.

### D12. Claims and their lapse

- **Decision**: Claim state is stored on the row (`claimed_by`, `claimed_at`). A claim lapses when `claimed_at` is older than 30 minutes without an action. Lapse is evaluated lazily when the item is read or acted on, plus a periodic maintenance command that clears expired claims so notifications and counts stay correct (FR-016). Administrators can release any claim.
- **Rationale**: Lazy evaluation means correctness does not depend on the periodic job. The job only keeps counts and events accurate.

### D13. Classifier: queue worker, not request path

- **Decision**: The classifier call runs in a queue worker (new queue processor in `zerver/worker/queue_processors.py`), enqueued on hold and on each sender edit. It uses `OutgoingSession` with `timeout=10` seconds. Retries happen once, after 30 seconds, for connection errors and 5xx responses only (FR-027). Verdicts other than `approve`, `reject`, `review` and malformed responses are treated as errors.
- **Rationale**: The send request must not wait on a third-party service. Queues already exist for this. `OutgoingSession` forces the Smokescreen proxy and timeouts.
- **Security**: The URL is set by administrators and the request goes server-side, which may reach private networks (spec assumption). The URL is never shown to senders. Redirects are not followed. **Confirm**: Security review of outbound destinations, as the spec requires.
- **Request contract**: See `contracts/classifier-http.md`. It contains no attachment contents (FR-028).

### D14. Classifier verdicts applied automatically

- **Decision**: `approve` calls the same resolution path as a reviewer's approve, with actor "classifier" (FR-026). `reject` calls reject with the classifier's reason. `review` leaves the item pending with the reason stored. Errors leave the item pending with the error stored (FR-027).
- **Edge**: Classifier results from a stale version of an edited message are discarded. Each verdict carries the version number it was computed for.

### D15. Notifications

- **Decision**:
  - Reviewers: real-time count on the Review queue entry via events (FR-030). Push via `zerver/lib/push_notifications.py` with counts and channel names only (FR-031). Digest email at most once per 10 minutes while unclaimed items exist, via `zerver/lib/digest.py`'s queueing pattern and a new template (FR-031, FR-032). Digest content is the message content as of the digest moment (US9-3).
  - Sender: one "waiting for review" email after 15 minutes offline (FR-013), tracked with a per-item flag so it is sent once.
  - Mentions and alert words: not evaluated at hold time, so nothing is sent. Approval goes through `do_send_messages`, which evaluates them normally (FR-033).
- **Rationale**: Holding never calls `do_send_messages`, so no `UserMessage` or notification is created for held content. The "mentions people" marker is computed from the rendered content at hold time and stored on the row.

### D16. Lifecycle jobs

- **Decision**: One management command, `message_review_maintenance`, run on a schedule like `deliver_scheduled_messages`. It handles claim lapse, 14-day expiry (FR-024), 30-day purge of rejected content (FR-023), offline sender emails and reviewer digests. Each job is idempotent and bounded per run.
- **Rationale**: One command with a clear job list is easier to operate than several. This matches the scheduled-message precedent.
- **Confirm**: Whether the purge and expiry should move to a queue worker later for scale.

### D17. Feature flag and rollout

- **Decision**: A realm boolean `message_review_enabled` (default `False`) controls availability (FR-044). Server operators set it for Zulip Cloud realms by realm. For self-hosted servers, a server setting `MESSAGE_REVIEW_DEFAULT_ENABLED` (default `True`) sets the realm default at creation, so self-hosted servers need no settings (FR-044). Existing realms are backfilled to `False` in the migration.
- **Rationale**: Cloud rollout is per design partner, so a per-realm flag is required. A server-level default covers self-hosted.
- **Conflict**: FR-044 says self-hosted from version 12.0, but this repository is `14.0-dev+git` (`version.py`). The plan does not use a version gate, since the feature is new in this tree. **Confirm**: The release that ships the feature. Spec text should be updated.
- **Confirm**: Default for self-hosted (`True`) versus opt-in.

### D18. Audit and analytics

- **Decision**: New `RealmAuditLog` event types for review setting changes (policy, review group, skip-review group, classifier URL, realm flag) with old and new values (FR-039). Resolutions are recorded with held message ID, action, actor and channel (FR-040). Analytics for held messages per day, median time to resolution, approve-to-reject ratio and classifier and email shares (FR-041) are computed from `HeldMessageEvent` and the audit log, and are added as count stats in `analytics/lib/counts.py` only if reading events directly is too slow. Deferred to tasks.md.

### D19. Events

- **Decision**: New event types for held message create, update (edit, claim, release, hand-off, resolve, withdraw) and a reviewer count. Sent via `send_event_on_commit` to the sender and to reviewers of the channel only. Events never include held content to users who are not the sender or a reviewer. See `contracts/events.md`.
- **Rationale**: FR-008 and SC-003 require visibility restricted and updates within 5 seconds. Events on commit keep the state and the event consistent.

### D20. Web client

- **Decision**: Review queue entry in the left sidebar with live count (FR-030). Queue overlay modeled on `web/src/scheduled_messages_overlay_ui.ts`. Feed labels for held and in-review states. Channel settings section in `web/src/stream_edit.ts`. Org default classifier URL in `web/src/settings_org.ts`. Pure logic in `web/src/message_review.ts` for node tests.
- **Rationale**: Each has a close precedent in the existing code, which keeps the UI consistent with the rest of the product.
- **Verification**: Visual tests per `.claude/skills/visual-test/SKILL.md` for the sidebar, overlay and settings, in light and dark themes, at narrow widths, per `.claude/rules/ui-testing.md`.

### D21. API surface

- **Decision**: The review JSON routes are used only by the web app in this release. They are not documented in `zerver/openapi/zulip.yaml` and need no public API changelog entry. Revisit when a public API is requested.
- **Rationale**: Avoids committing to a public API before the design is validated with design partners. The API docs rule (`docs/processes/api-design.md`) applies if this changes.

### D22. Migrations

- **Decision**: Two-phase migration plan per `docs/subsystems/schema-migrations.md`:
  1. Add all new tables and nullable or defaulted columns. Old code ignores them.
  2. Backfill, then any constraints or indexes that old code must not violate, in a later release.
- **Rationale**: The shared database for Cloud staging and production requires the previous release to run against the new schema.
- **Confirm**: Migration review before merge, per AGENTS.md.

### D23. Help center and documentation

- **Decision**: New `message-review.mdx` article. Update `channel-permissions.mdx`, `channel-posting-policy.mdx` and `restrict-permissions-of-new-members.mdx`. Follow `docs/documentation/helpcenter.md`.

## Spec conflicts and open points (summary)

| # | Spec text | Conflict or gap | Decision | Owner to confirm |
|---|---|---|---|---|
| 1 | FR-044: self-hosted from version 12.0 | Repo is 14.0-dev | No version gate; server default flag | Product |
| 2 | FR-009: held messages in the feed at position | Overlay would be simpler | Sender-only feed injection (D8) | Product |
| 3 | FR-002: "new members" threshold | `date_joined` vs first message | Account creation time | Product |
| 4 | FR-014 and US2-5: 20 pending messages | Limit configurable by operator | Server setting `MESSAGE_REVIEW_MAX_PENDING_PER_SENDER`, default 20 | Ops |
| 5 | FR-022: trust without group permission | Server-side only | Server creates group and adds member (D7) | Security |
| 6 | US4-1: approve from email in one tap | Mail-scanner prefetch can resolve items | Two-step: open page, then POST (D10) | Security and product |
| 7 | Security review before build | Keys and classifier URL | Planned task, not a blocker for planning | Security |

## Out of scope for this research

The spec excludes direct messages, the built-in spam model, and changes to the Report message feature. No research was done for those.
