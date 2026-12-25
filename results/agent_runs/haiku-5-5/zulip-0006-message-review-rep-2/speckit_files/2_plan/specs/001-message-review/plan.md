# Implementation Plan: Message Review

**Branch**: `001-message-review` (spec directory name; no git branch exists yet, and the working tree is at `HEAD`) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-message-review/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Channel administrators can put a channel under review. Messages that match the channel's policy (guests, new members, or everyone outside a skip-review group) are **held**: stored in a separate `HeldMessage` table rather than as `Message` rows, shown only to the sender and to the channel's reviewers, and delivered as ordinary messages (with the original send time) only when approved. Reviewers work a shared queue with claim, hand-off, bulk actions, and one-click email actions that need no sign-in. An optional per-channel classifier can approve or reject clear cases automatically.

The technical approach follows Zulip's existing **scheduled messages** subsystem (`ScheduledMessage` in `zerver/models/scheduled_jobs.py`): a separate pending-message table, a sender-visible feed entry, and delivery through the standard `check_message` / `do_send_messages` pipeline on resolution. Separating held content from `Message` means that every existing message query (feed, search, unread counts, recent conversations, notifications) cannot leak a held message by construction (FR-008, SC-002). See [research.md](research.md) for each decision and its alternatives.

## Technical Context

**Language/Version**: Python 3.10+ (Django backend, the version pinned in `pyproject.toml`/`tools/provision`), TypeScript and JavaScript for the web app, Handlebars templates, Markdown for help center docs.

**Primary Dependencies**: Django ORM and migrations, Tornado (event queue), RabbitMQ queue workers (`zerver/worker/queue_processors.py`), `requests` via the `OutgoingSession` wrapper in `zerver/lib/outgoing_http.py`, the existing Markdown renderer (`zerver/lib/markdown`), the existing email and push notification helpers (`zerver/lib/send_email.py`, `zerver/lib/push_notifications.py`), jQuery/Handlebars/TypeScript on the web side (`web/src/`).

**Storage**: PostgreSQL. New tables `zerver_heldmessage`, `zerver_heldmessageevent`, and an attachment join table; new columns on `zerver_stream` (review policy, review group, skip-review group, classifier URL) and on `zerver_realm` (feature flag, default classifier URL). Migrations must follow `docs/subsystems/schema-migrations.md`.

**Testing**: Django `ZulipTestCase` in `zerver/tests/` (new `test_message_review.py`, plus additions to `test_scheduled_messages.py`-style and `test_events.py`-style modules where the existing pattern requires it), `node` tests under `web/tests/` for the TypeScript queue and count logic, Puppeteer visual tests (`.claude/skills/visual-test/SKILL.md`) for the sidebar entry, the queue overlay, and channel settings. Lint with `./tools/lint`, mypy via `./tools/run-mypy`.

**Target Platform**: Zulip server (Linux, Zulip Cloud and self-hosted) with the web app in modern browsers. Mobile push is delivered through the existing push notification pipeline; the mobile client is out of scope for this plan (per spec assumptions).

**Project Type**: Web application (server plus web client) within the existing Zulip monorepo. No new service is introduced.

**Performance Goals**: Holding a message adds at most one database write transaction and one event to the existing send path (the hold check is a single indexed lookup of the channel policy and sender role). Queue load per held message is one classifier call (when configured) plus at most one digest per reviewer per 10 minutes. Event delivery for the sender's label change and the reviewer count within 5 seconds (SC-003).

**Constraints**:
- Held content must never reach `Message`, `UserMessage`, or any event other than the review-specific events to the sender and reviewers (FR-008).
- The classifier URL is server-side, so requests may reach private networks; they must go through `OutgoingSession` with timeouts (10 s) and the existing retry configuration (FR-027).
- One-click keys act on a single message without sign-in, so keys must be random, stored hashed, and stop working on resolution (FR-034, FR-037).
- Existing organizations must see zero behaviour change while every channel policy is `off` (FR-043, SC-008).
- Migrations must be safe with the previous release's code still running (`docs/subsystems/schema-migrations.md`).

**Scale/Scope**: Design partners (a few organizations, low thousands of held messages per day at most); the queue is bounded per channel by the 14-day expiry and the 20-pending-per-sender limit (FR-014, FR-024). Zulip Cloud rollout is gated per realm and is not yet GA.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders such as `[PRINCIPLE_1_NAME]` remain), so it defines no gates. The gates below are therefore taken from `AGENTS.md` and `CONTRIBUTING.md`, the repository's governing rules for AI-assisted changes. This is recorded here as a decision; see research.md, section "Constitution gate source".

| Gate (source) | Status | Notes |
|---|---|---|
| Understand before coding; cite docs (AGENTS.md) | PASS | Sending, scheduled-message, notification, event and migration docs read. Patterns cited per decision in research.md. |
| Commit discipline: coherent commits, tests in same commit (AGENTS.md) | PASS (planned) | Commit sequence in tasks.md must split: prep refactors (check_message extraction), schema, backend, events, UI, email. |
| Tests for backend changes; coverage (AGENTS.md, testing rule) | PASS (planned) | `test_message_review.py` plus coverage for every new module (`fix-backend-coverage` applies). |
| Pause for security-sensitive code (AGENTS.md "When to Pause and Discuss") | FLAGGED | One-click action keys and the server-side classifier URL are security-sensitive. The spec already lists them for review before build. Planned as an explicit security review task; work proceeds because no one is available to answer, and the decision is recorded in research.md. |
| Pause for database migrations (AGENTS.md, schema-migrations.md) | FLAGGED | New tables and Stream/Realm columns. Planned as a two-phase migration (add nullable/defaulted columns first, backfill and enforce later). Recorded in research.md. |
| API or data model not fully specified (AGENTS.md) | RESOLVED | The spec fixes the data model at the entity level; data-model.md and contracts/ fill in the rest. Open conflicts are listed in research.md. |
| Performance implications unclear (AGENTS.md) | RESOLVED | The hold check is one indexed lookup; classifier and digest work runs in queue workers, not in the send request. |
| Help center and user-facing docs (AGENTS.md) | PLANNED | Channel permission article update and a new "Message review" article in `starlight_help/src/content/docs/`. Read `docs/documentation/helpcenter.md` before writing. |
| API changelog (AGENTS.md, api-changelog rule) | NOT TRIGGERED | Review endpoints are web-app-internal JSON routes, not public API (decision in research.md). Revisit if they are exposed publicly. |

**Re-check after Phase 1 design**: PASS with the FLAGGED items above carried into tasks.md as explicit review and migration tasks. No unjustified violations, so the Complexity Tracking table is not needed beyond the note at its end.

## Project Structure

### Documentation (this feature)

```text
specs/001-message-review/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── review-api.md        # Web-app JSON routes (queue, actions, settings)
│   ├── one-click-pages.md   # Signed-out email action pages
│   ├── events.md            # Real-time events to sender and reviewers
│   └── classifier-http.md   # Outbound classifier HTTP contract
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── messages.py              # + HeldMessage, HeldMessageEvent, HeldMessageAttachment (M2M)
│   ├── streams.py               # + review_policy, can_review_messages_group,
│   │                            #   can_skip_message_review_group, message_classifier_url
│   ├── realms.py                # + message_review_enabled, default_message_classifier_url
│   └── realm_audit_logs.py      # + review-setting and resolution audit event types
├── migrations/                  # One migration series per phase (see research.md, migrations)
├── actions/
│   ├── message_review.py        # NEW: hold, edit, claim, release, hand-off, resolve,
│   │                            #      withdraw, expire, one-click key handling
│   ├── message_send.py          # check_message: review check after access checks;
│   │                            #      internal approval path with original send time
│   ├── streams.py               # Validate and audit review settings
│   └── user_groups.py           # Create "<channel> trusted senders" and add member
├── lib/
│   ├── message_review.py        # NEW: policy evaluation, action keys, mention marker,
│   │                            #      classifier request/response parsing
│   ├── narrow.py                # Sender-only held items in feed; exclusion checks
│   ├── message.py               # get_raw_unread_data: held messages excluded (verified)
│   ├── event_types.py           # + held message events
│   ├── event_schema.py          # + checkers for held message events
│   ├── events.py                # Initial state: review queue count for reviewers
│   ├── digest.py                # Reviewer digest content (counts + content as of send)
│   └── push_notifications.py    # Reviewer push: counts and channel names only
├── views/
│   ├── message_review.py        # NEW: queue, claim, release, hand-off, resolve,
│   │                            #      withdraw, edit, test-classifier endpoints
│   └── message_review_action.py # NEW: signed-out one-click pages (no sign-in)
├── worker/queue_processors.py   # + classifier worker (retry after 30 s on connection/server errors)
├── management/commands/
│   └── message_review_maintenance.py  # NEW: claim lapse, 14-day expiry, 30-day purge,
│                                      #      sender offline emails, reviewer digests
├── urls.py                      # New routes
└── tests/
    ├── test_message_review.py       # NEW: policy, hold, visibility, resolve, one-click
    ├── test_message_review_classifier.py  # NEW: classifier verdicts, errors, retry
    ├── test_message_review_settings.py    # NEW: channel settings validation and audit
    └── test_events.py               # + held message event coverage

web/
├── src/
│   ├── message_review.ts            # NEW: queue state, counts, claim state (pure logic)
│   ├── message_review_overlay_ui.ts # NEW: Review queue overlay (modeled on scheduled messages overlay)
│   ├── message_review_feed_ui.ts    # NEW: "Waiting for review" / "In review" feed labels
│   ├── left_sidebar_navigation_area.ts  # Review queue entry with live count
│   ├── stream_edit.ts               # Review section in channel permission settings
│   ├── settings_org.ts              # Org default classifier URL
│   ├── server_event_types.ts        # + held message event types
│   └── server_events_dispatch.js    # + dispatch for held message events
└── tests/
    └── message_review.test.ts       # NEW: pure logic (node suite)

templates/zerver/
├── message_review_action.html       # NEW: signed-out result page
└── emails/
    ├── message_review_digest.*      # NEW: reviewer digest (html + txt + subject)
    ├── message_review_waiting.*     # NEW: sender "waiting for review" email
    └── message_review_*             # Shared macros in templates/zerver/emails/macros.html

starlight_help/src/content/docs/
├── channel-permissions.mdx          # Update: Review section
├── channel-posting-policy.mdx       # Update: relationship to review
├── restrict-permissions-of-new-members.mdx  # Update: "new members" policy cross-reference
└── message-review.mdx               # NEW help article (.mdx, matching existing files)

analytics/lib/counts.py              # + held message count stats (deferred to tasks.md if needed)
```

**Structure Decision**: Single web application inside the existing Zulip monorepo. Backend logic goes in `zerver/actions/message_review.py` (state transitions, the only place that writes held state) and `zerver/lib/message_review.py` (pure helpers). The scheduled-message module (`zerver/actions/scheduled_messages.py`, `zerver/lib/scheduled_messages.py`) is the reference for module layout, naming and tests. Every state transition goes through `zerver/actions/message_review.py`, so access checks, audit records and events cannot be bypassed by a new endpoint.

## Phases

### Phase 0: Research (research.md)

All NEEDS CLARIFICATION items are resolved in research.md. Contradictions between the spec and the repository are recorded there with the decision taken. No NEEDS CLARIFICATION markers remain.

### Phase 1: Design (data-model.md, contracts/, quickstart.md)

- data-model.md: `HeldMessage`, `HeldMessageEvent`, channel review fields, realm flag, state machine, validation rules.
- contracts/: web-app JSON routes, signed-out one-click pages, real-time events, the outbound classifier HTTP contract.
- quickstart.md: how to enable the feature in a development server and run the end-to-end validation scenarios.

### Post-design Constitution re-check

Re-checked; see the Constitution Check table. Still PASS with the same FLAGGED items.

## Complexity Tracking

Only justified complexity is listed here, since the Constitution Check had no hard violations.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Separate `HeldMessage` table plus sender-side feed merge | FR-008 and SC-002 require that held content is invisible everywhere except to the sender and reviewers, including search, unread counts and recent conversations. A separate table makes this hold by construction. | Storing held rows in `Message` with a flag would require every message query in `narrow.py`, `message.py`, notifications and search to filter it. Any one miss would leak content. |
| Feed merge for the sender's held messages | FR-009 requires held messages at their send position in the feed. | A separate "waiting" overlay would be simpler but breaks FR-009 as written. This is flagged for product confirmation in research.md. |
