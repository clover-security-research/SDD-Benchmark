# Implementation Plan: Message Review

**Branch**: `001-message-review` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-message-review/spec.md`

**Note**: This plan was produced by `/speckit-plan` without interactive answers. Every decision that the spec left open is recorded in [research.md](research.md) under "Decision", with the reason and the alternatives considered.

## Summary

Message review lets a channel hold messages from selected senders (guests, new members, or everyone outside a skip-review group) before delivery. Held messages live in their own table, are visible only to the sender and the channel's reviewers, and are delivered by re-running the normal send pipeline at approval time. This keeps mention notification, the sender's original send time and the normal post-delivery behavior correct without a second code path.

Technical approach, grounded in this repository:

- **Storage**: a new `HeldMessage` model in `zerver/models/` modeled on `ScheduledMessage` (`zerver/models/scheduled_jobs.py`): a row per held message that becomes a real `Message` only on approval (`delivered_message` FK), as scheduled messages do.
- **Hold point**: after the existing permission checks in `check_message` (`zerver/actions/message_send.py`). A new action module `zerver/actions/message_review.py` decides whether to hold and stores the row instead of calling `do_send_messages`.
- **Resolution and concurrency**: resolution and claims are single conditional `UPDATE`s on the `HeldMessage` row (compare-and-set on state and claim), so exactly one resolution wins (SC-006, FR-034).
- **Channel settings**: new fields on `Stream` (`zerver/models/streams.py`) using the existing `GroupPermissionSetting` pattern (`zerver/lib/types.py`) and the `can_*_group` foreign-key pattern. A tri-state classifier URL (NULL inherits, empty string is off) implements FR-005.
- **Classifier and notifications**: asynchronous. A new queue worker (`zerver/worker/`) calls the classifier via `OutgoingSession` (`zerver/lib/outgoing_http.py`), with a 10-second timeout and one retry through the existing retry mechanism. Digest and sender emails use the delayed-send pattern in `zerver/worker/digest_emails.py` and `ScheduledMessageNotificationEmail`.
- **One-click links**: unauthenticated views under `zerver/views/`. Each held message has a random action key, stored only as a hash.
- **Rollout**: a server setting (default off) gates all behavior (FR-040, FR-041). Review policy defaults to *off* for every channel (A-15).

## Technical Context

**Language/Version**: Python for the server (the version in use by this checkout, to be confirmed during implementation), TypeScript for the web app (`web/src/`).

**Primary Dependencies**: Django and its ORM (`zerver/models/`, migrations under `zerver/migrations/`), Tornado for real-time events (`zerver/tornado/`), the Zulip queue workers (`zerver/worker/`, `zerver/lib/queue.py`), `requests` via `zerver/lib/outgoing_http.py`, existing email sending via `zerver/lib/send_email.py`, existing push via `zerver/lib/push_notifications.py`.

**Storage**: PostgreSQL. One new table for held messages and one for their history (append-only). New columns on `zerver_stream` and `zerver_realm`. A small table or column for digest throttling per user.

**Testing**: Django test runner via `./tools/test-backend` (`zerver/tests/`), `./tools/test-js-with-node` for pure TypeScript logic, and the visual test skill for web UI changes (`.claude/skills/visual-test/SKILL.md`). Manual checks per `.claude/rules/ui-testing.md`.

**Target Platform**: Zulip server (self-hosted and Zulip Cloud), web app in browsers, one-click pages for signed-out mobile browsers.

**Project Type**: Web application (Django backend, TypeScript frontend in the same repository).

**Performance Goals**: Hold decision adds no measurable latency to the send path for review-off channels (SC-010 requires no change). Queue visibility within 5 seconds of a sender edit or claim (SC-005, SC-006). Classifier call bounded at 10 seconds (FR-026).

**Constraints**: Held messages must never reach another user's message feed, unread counts, search or notifications until approved (FR-031, SC-002). Action keys must be unguessable and never logged (A-14). Outbound classifier requests must reach private-network addresses (A-13) while staying behind the existing egress proxy policy, which is a security decision (see research.md R-5). Schema changes need a migration that follows `docs/subsystems/schema-migrations.md`.

**Scale/Scope**: Per-sender pending cap of 20 (FR-013). Bulk actions capped at 50 and single-channel (FR-018, A-5). Queue sized for organizations of Zulip Cloud scale, with held volumes expected to be a small fraction of traffic.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: no principles are ratified, so there are no constitutional gates to violate. The gates below are taken from the repository's `AGENTS.md`, which governs contributions here.

| Gate (source) | Status | Notes |
|---|---|---|
| Understand before coding; research recorded (AGENTS.md) | PASS | Repository survey and open-decision log in research.md. |
| Security-sensitive code needs a pause for discussion (AGENTS.md "When to Pause and Discuss") | FLAGGED | One-click bearer links (A-14) and outbound classifier requests to private addresses (A-13) are security-sensitive. Planned as design decisions here; both must be reviewed before merge. This does not block planning. |
| Database migrations need a pause for discussion (AGENTS.md; `docs/subsystems/schema-migrations.md`) | FLAGGED | New tables and columns are required. The migration must follow the repository's schema-migration process. |
| Change alters several subsystems at once (AGENTS.md) | FLAGGED | Touches send, edit, notifications, groups, audit log, web UI and mobile-facing views. Mitigated by a feature flag and phased delivery in tasks. |
| Public API change compatibility (AGENTS.md; `docs/processes/api-design.md`) | PASS for v1 | No public API endpoints in v1 (see contracts/README.md). Mobile API is a later phase. |
| Feature flag, no effect when off (FR-040) | PASS | Server setting, default off. |
| Commit discipline and tests in the same commit (AGENTS.md) | PASS (to enforce in tasks) | Tasks must keep every commit green. |
| Help center and changelog for user-facing change (AGENTS.md) | PASS (to enforce in tasks) | Documentation tasks are required before enabling. |

**Result**: No ERROR. Three FLAGGED items require human review before merge; they are listed in research.md under "Open risks".

## Project Structure

### Documentation (this feature)

```text
specs/001-message-review/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output: decisions, rationale, alternatives
├── data-model.md        # Phase 1 output: entities, fields, states, transitions
├── quickstart.md        # Phase 1 output: how to validate the feature end to end
├── contracts/
│   └── README.md        # Phase 1 output: internal HTTP and worker contracts
├── checklists/
│   └── requirements.md  # Spec quality checklist (existing)
└── tasks.md             # Created later by /speckit-tasks, not by this step
```

### Source Code (repository root)

Paths below are the places this feature touches in the existing repository. Each is either an existing file to change or a new file to add, as marked.

```text
zerver/
├── models/
│   ├── held_messages.py        # NEW: HeldMessage, HeldMessageHistoryEntry
│   ├── streams.py              # CHANGE: review_policy, review group FK, skip-review group FK, classifier URL
│   ├── realms.py               # CHANGE: review_default_classifier_url, review_new_member feature state
│   ├── realm_audit_logs.py     # CHANGE: new AuditLogEventType values for review settings and resolutions
│   └── __init__.py             # CHANGE: export new models
├── actions/
│   ├── message_review.py       # NEW: hold, edit, withdraw, claim, release, hand-off, resolve, trust
│   ├── message_send.py         # CHANGE: hold check after permission checks in check_message
│   ├── streams.py              # CHANGE: setting updates with audit entries
│   └── user_groups.py          # CHANGE (reuse): create "<channel> trusted senders" group, add member
├── lib/
│   ├── message_review.py       # NEW: policy evaluation, action-key hashing, digest and count helpers
│   ├── classifier.py           # NEW: request/response handling for review classifiers
│   ├── types.py                # CHANGE: GroupPermissionSetting entries for review groups
│   ├── push_notifications.py   # CHANGE: review count push payload (counts and channel names only)
│   ├── queue.py                # CHANGE: queue names for review classifier and digest
│   └── send_email.py           # CHANGE (reuse): sender and reviewer emails via existing templates
├── worker/
│   ├── held_message_classifier.py   # NEW: queue worker, timeout and retry-once handling
│   └── held_message_maintenance.py  # NEW: 15-minute sender emails, 14-day expiry, 30-day purge, claim lapse
├── views/
│   ├── message_review.py       # NEW: review queue JSON endpoints (web) and one-click pages (signed out)
│   └── streams.py              # CHANGE: channel review settings
├── tests/
│   ├── test_message_review.py  # NEW: action and permission tests
│   ├── test_message_review_views.py  # NEW: endpoint and one-click tests
│   └── test_message_review_classifier.py  # NEW
└── migrations/
    └── 0NNN_message_review.py  # NEW: generated by makemigrations, reviewed per schema-migrations docs

zproject/
├── default_settings.py         # CHANGE: MESSAGE_REVIEW_ENABLED = False
└── urls.py                     # CHANGE: one-click and review routes

web/src/
├── message_review/             # NEW: review queue view, claim state, history (TypeScript)
├── message_list / message_row  # CHANGE: "Waiting for review" and "In review" labels for sender
├── stream_settings / channel settings UI  # CHANGE: Review section under Permissions
└── server_events_dispatch / events  # CHANGE: real-time count and held-message events

web/tests/                      # NEW: unit tests for pure review logic
starlight_help/src/content/docs/  # CHANGE: help article for message review (before enabling)
```

**Structure Decision**: Follow the existing layout of a Django app with `zerver/models`, `zerver/actions`, `zerver/lib`, `zerver/views`, `zerver/worker`, and TypeScript under `web/src`. The feature is delivered as new modules beside their neighbors, not as a new package, because every current Zulip feature with comparable shape (scheduled messages, drafts, reminders) sits in the same tree. Extracted code moves (for example, shared group checks) go in their own prep commits, per AGENTS.md.

## Phasing for implementation (input to /speckit-tasks)

1. **Prep commits**: move or extract shared helpers without behavior change (e.g., generic "deliver an already-prepared message" helper from `zerver/actions/scheduled_messages.py` if reused).
2. **Data and settings**: models, migration, channel and realm settings with the flag off, audit event types. No behavior change while the flag is off.
3. **Hold, edit, withdraw, sender label**: hold decision in `check_message`, held-message feed visibility, sender edit and withdraw.
4. **Review queue and resolution**: claims with compare-and-set, approve, reject, expiry, retention, bulk actions, history.
5. **Signed-out one-click pages**: action keys, email actions, attribution "via email".
6. **Classifier**: worker, timeout and retry, Test action, verdict handling.
7. **Notifications**: badge count, push counts, digest throttling, sender 15-minute email, mention suppression until approval.
8. **Admin visibility**: analytics, audit display.
9. **Mobile queue**: later, per A-11.

Each phase keeps the flag off-safe. Documentation and changelog land before the flag is enabled for any organization.

## Complexity Tracking

> Constitution Check has no ERROR. The following deliberate complexities are recorded for review.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Separate `HeldMessage` table instead of a `Message` flag | Held content must not enter `Message`, `UserMessage`, search, unread counts or notifications (FR-031, SC-002). A flag would require filtering every existing query path. | Flagging `Message` rows would leak held content through the many paths that read messages and would be hard to audit. |
| Re-running the send pipeline at approval time | Mentions, edits and the message's final shape must follow the normal rules (FR-019, FR-030). | Writing a second delivery path duplicates notification logic and risks skipping rules. |
| Asynchronous classifier call through a queue | The 10-second timeout and the 30-second retry must not block the sender's request (FR-026). | Synchronous calls would hold the send request open and fail on slow classifiers. |
| Hashed action keys | Keys must not be recoverable from a database dump and must stay out of logs (A-14). | Storing plain keys would expose live bearer links to anyone with DB read access. |

## Gate re-check after Phase 1 design

Re-evaluated after writing research.md, data-model.md, contracts/README.md and quickstart.md. The design introduces no new violations. The three FLAGGED items remain for human review, as noted above.
