# Implementation Plan: Message Review

**Branch**: `001-message-review` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-message-review/spec.md`

## Summary

Channels can hold selected senders' messages in a separate `HeldMessage` store
(never a `Message` row) until a reviewer approves, rejects, or an optional
classifier decides. Approval delivers through the existing
`check_message`/`do_send_messages` path with the original timestamp, so mentions,
notifications, flags and events behave as for any message at approval time.
Per-channel settings reuse the group-permission machinery; resolution is
serialized with row locks and a `version` check; unauthenticated one-click email
pages use per-message keys with signed role tokens and POST-only state changes;
classifier calls use `OutgoingSession` (Smokescreen) via a queue worker. Details
and rejected alternatives are in [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.12+ / Django (backend), TypeScript (web app), Handlebars templates, CSS

**Primary Dependencies**: Django ORM, Tornado event system, RabbitMQ queue workers, `requests` via `OutgoingSession`/Smokescreen, existing user-group and email infrastructure, Starlight help center

**Storage**: PostgreSQL (new tables `HeldMessage`, `HeldMessageEvent`, `ReviewerNotificationState`; new columns on `Stream`, `Realm`)

**Testing**: `./tools/test-backend` (Django), `./tools/test-js-with-node`, `./tools/lint`, `./tools/test-migrations`, Puppeteer visual checks

**Target Platform**: Linux server and the Zulip web app (mobile client built separately against the same API)

**Project Type**: Web application (Django server plus TypeScript web frontend in one repository)

**Performance Goals**: Policy-off sends add no extra queries (early exit); queue fetch bounded/paginated; live updates to sender and reviewers within 5 s (SC-010)

**Constraints**: No held content on any `Message`-backed surface; exactly-one resolver; outbound HTTP only via Smokescreen-protected session; classifier timeout 10 s; bulk cap 50; pending cap 20

**Scale/Scope**: Large organizations with many channels and reviewers; one queue spanning channels; feature touches sending, streams, user groups, events, emails, queue workers, uploads, analytics, API docs, help center

All earlier unknowns are resolved in research.md; no NEEDS CLARIFICATION remain.

## Constitution Check

`.specify/memory/constitution.md` is an unfilled template (no ratified
principles), so the effective gates are `AGENTS.md` and `.claude/rules/*`.

| Gate | Status |
|---|---|
| Understand before coding; read relevant docs (sending-messages, events-system, database-concurrency, schema-migrations, onboarding-steps) | Pass (referenced in research) |
| Existing patterns reused (group settings, ScheduledMessage, OutgoingSession, events, onboarding steps) | Pass |
| Tests for all server changes; coverage ~98% | Planned (see structure) |
| Double-entry API changelog, OpenAPI docs | Planned (contracts/rest-api.md) |
| Help center docs for user-facing change | Planned |
| Minimal coherent commits (prep refactors separate) | Planned (see Commit Sequence) |
| "When to pause": security-sensitive code, DB migrations, multi-subsystem change, new API | **Flagged**: all four apply; maintainer review recommended before implementation. Not a blocker, since the spec was approved for build. |
| No silent design/UX decisions | Decisions made autonomously are recorded in research.md (R7 Test output policy, R13 signed role token, R14 trusted-group marker) |

**Post-design re-check**: no new violations; open design risks listed under Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-message-review/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   ├── email-landing-page.md
│   └── classifier.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/models/message_review.py          # HeldMessage, HeldMessageEvent, ReviewerNotificationState
zerver/models/streams.py                 # new Stream columns, group-setting registration
zerver/models/realms.py                  # new Realm properties
zerver/migrations/                       # schema (3-step) + backfill migrations
zerver/lib/message_review.py             # should_hold_message, reviewer sets, claim/lapse, serialization
zerver/lib/message_review_classifier.py  # request building, verdict parsing, OutgoingSession call
zerver/actions/message_review.py         # hold, edit, withdraw, claim, release, hand_off, resolve, expire
zerver/actions/message_send.py           # hook after permission checks; skip-review for approval delivery
zerver/actions/streams.py                # review settings changes + audit logging
zerver/actions/user_groups.py            # trusted-group helper used only by resolve
zerver/views/message_review.py           # REST endpoints
zerver/views/message_review_email.py     # unauthenticated landing page
zerver/views/streams.py, realm.py        # new properties; classifier test endpoint
zerver/lib/events.py, zerver/tornado/    # initial state, event types, reviewer recipient sets
zerver/lib/attachments.py, upload code   # held-attachment access rule
zerver/worker/message_review_classifier.py
zerver/management/commands/expire_held_messages.py   # lapse, expiry, retention, digests (cron)
zerver/openapi/zulip.yaml, api_docs/unmerged.d/ZF-*.md
templates/zerver/emails/message_review_*.{html,txt,subject.txt}
templates/zerver/message_review_landing.html
analytics/lib/counts.py
zproject/default_settings.py, zproject/urls.py, puppet/ (cron), docs/production/ (internal classifier hosts)
web/src/message_review_*.ts, web/templates/message_review/*.hbs, web/styles/message_review.css
web/src/stream_settings_*, left-sidebar and message feed integration
starlight_help/src/content/docs/message-review.mdx (+ channel permissions articles)
zerver/tests/test_message_review*.py, web/tests/message_review*.test.cjs
```

**Structure Decision**: Single repository, existing Zulip layout (`zerver/` backend, `web/` frontend); new code is isolated in `message_review*` modules with thin hooks into send, streams, events and uploads.

## Commit Sequence (for the implementation step)

1. Prep refactors (no behavior change): factor a delivery helper taking an explicit `date_sent`; extract group-setting validation hooks if needed.
2. Models, migrations and channel/realm settings plumbing (API, events, audit, tests).
3. Hold on send + sender view (hold, labels, edit, withdraw, pending cap, attachments, events).
4. Reviewer queue: claim/release/hand-off/resolve/bulk, version check, Approve & trust, expiry/retention command.
5. Classifier worker, Test endpoint, outbound settings.
6. Notifications and email: digests, sender email, push, landing page.
7. Web UI: settings section, queue overlay, sidebar entry, feed labels.
8. Analytics, onboarding suggestion, OpenAPI/changelog, help center, developer docs.

Each commit carries its tests and passes lint.

## Complexity Tracking

| Risk / complexity | Why needed | Simpler alternative rejected because |
|---|---|---|
| Separate `HeldMessage` table | Guarantees content cannot leak through any `Message` surface | A flag on `Message` requires correct filtering in every query |
| Signed role token on email links | Sender and reviewer share one key but need different rights (FR-043) | Separate keys deviate from spec FR-040 (one key per item) |
| Test endpoint excerpt restriction | Meets FR-034 vs "first 2,000 characters" | Returning raw bodies enables internal service reads |
| Schema migrations on `Stream` (non-null group FK) | Matches group-permission pattern | Separate settings table duplicates plumbing |
| Cron-driven lapse/expiry plus lazy checks | Correctness independent of cron timing | Cron-only lapse could allow stale claims to block resolvers |
