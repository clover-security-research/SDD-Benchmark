# Implementation Plan: Message Review

**Branch**: `001-message-review` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-message-review/spec.md`

## Summary

Channels can hold messages from some senders until a reviewer, or the organization's own classifier, approves them.

A held message is stored in a new `HeldMessage` table, not as a `Message`, so no existing feed, search, unread, notification or bot code can see it. The hold happens between the two existing steps of sending: after `check_message` has validated the message and before `do_send_messages` delivers it. Approval locks the held row, repeats `check_message` with today's permissions, and calls `do_send_messages`, all in one transaction. That gives exactly-once delivery and sends notifications at approval using the normal rules.

Around this core are channel settings built on the existing group permission framework, a queue with claims and hand-offs, action links that never act on GET, a classifier worker behind the existing outgoing proxy, and a small process for time-based work.

Details: [research.md](research.md) (decisions and reasons), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md).

## Technical Context

**Language/Version**: Python (server) and TypeScript (web app), at the versions this repository already pins

**Primary Dependencies**: Django, Tornado events system, RabbitMQ workers, `requests` through `OutgoingSession`, pydantic with `typed_endpoint`, Handlebars, jQuery, zod. No new dependencies

**Storage**: PostgreSQL: four new tables, one many-to-many table, new columns on `Stream`, `Realm`, `UserProfile` and `RealmUserDefault`. Redis for rate limits. Existing upload backends

**Testing**: `test-backend` (including `ZulipTransactionTestCase` for races, `responses`, `time_machine`), `test-js-with-node`, Puppeteer end-to-end tests, `test-migrations`, `lint` with mypy

**Target Platform**: Zulip Server on Linux (self-hosted and Zulip Cloud); the web and desktop app. Mobile UI is in another repository

**Project Type**: Web service with a web frontend

**Performance Goals**: Changes reach clients within 2 seconds in 95% of cases (SC-007). No added queries when sending to a channel with review off (SC-010)

**Constraints**: No held content reaches anyone but its sender and reviewers. Classifier deadline 10 seconds. At most one review email per reviewer per 10 minutes. API stays compatible with released clients

**Scale/Scope**: Up to 20 pending items per sender; bulk actions up to 50; channels with thousands of subscribers. 59 functional requirements, 8 user stories

No item is left as NEEDS CLARIFICATION.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so the gates come from `AGENTS.md`, as the spec assumes.

| Gate | Before research | After design |
|------|-----------------|--------------|
| Understand existing code first | Pass | Pass: research cites the functions affected |
| Reuse existing patterns | Pass | Pass: follows `ScheduledMessage`, group settings, `OutgoingSession`, overlays |
| Minimal, coherent commits that each pass tests | Pass | Pass: see the delivery order |
| Tests with every change, ~98% coverage | Pass | Pass: test files listed below |
| Double-entry API documentation; never edit `API_FEATURE_LEVEL` | Pass | Pass: `tools/create-api-changelog` |
| Help center and visual verification | Pass | Pass: planned per story |
| No silent design decisions | Pass | Pass: see "Decisions to confirm" |
| Pause to discuss security-sensitive code, migrations and new API design | **Applies** | **Applies**: nobody is available, so the choices are recorded; maintainers should review before merging |

No violations block the plan. One added process is justified under Complexity Tracking.

## Design Overview

### Sending

```text
check_message  ──►  send_or_hold_message  ──►  do_send_messages      (delivered)
 (unchanged)              │                      ▲ (unchanged)
                          └─► HeldMessage ───────┘ approval: lock, verify, check again
```

Five user-facing paths switch to `send_or_hold_message` (research, section 2). Zulip's own notices keep calling `do_send_messages`. For a channel with policy `off`, the function returns after one comparison on the `Stream` object already loaded.

### Where each hard guarantee is enforced

| Guarantee | Enforced by | Requirements |
|-----------|-------------|--------------|
| Held content is invisible to others | Separate table; one reviewer check; separate sender and reviewer serializers and events | FR-014 to FR-018 |
| Delivered once; what was reviewed is what is delivered | Row lock, `pending` state and `version` in one `resolve_held_message` function used by queue, bulk, email and classifier | FR-029 to FR-034 |
| Nobody resolves their own message | Check inside that same function | FR-030 |
| Trust gives nothing else | Hidden, restricted trusted senders group | FR-005, FR-006, FR-035 |
| Links and scanners cannot act | GET is read-only; keys are bound to recipient and role | FR-048 to FR-052 |
| Classifier cannot reach internal services | Existing outgoing proxy, no redirects, uniform "blocked" answer | FR-041, FR-042 |

### Easy to miss

- Attachments: five existing queries decide whether a file is unused; each must consider held messages (research, section 14).
- Email gateway and embedded bots send through `internal_send_*`, and need converting.
- The email gateway bot is shared: count its limit per channel and never offer to trust it.
- Action keys would leak through request logs, access logs and referrers without the listed measures.
- `update_stream_backend` applies settings one at a time; the *Nobody* rule needs a check on the final combination first.
- Local echo inserts the message, its topic and conversation into the web app before the response arrives; a held response must undo all of these.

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
│   ├── events-and-state.md
│   ├── classifier-protocol.md
│   └── email-and-push.md
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── held_messages.py             # NEW: four models
│   └── streams.py, realms.py, users.py, messages.py, realm_audit_logs.py
├── migrations/                      # NEW: add, backfill, make non-null
├── actions/
│   ├── held_messages.py             # NEW: send_or_hold_message, edit, withdraw, claim, release,
│   │                                #      hand off, resolve, expire, purge, events
│   ├── message_send.py, scheduled_messages.py, message_edit.py
│   └── streams.py, user_groups.py, users.py, uploads.py, realm_settings.py
├── lib/
│   ├── held_messages.py             # NEW: policy, reviewer access, effective claim, serializers
│   ├── message_review_classifier.py # NEW: request, response parsing, test
│   ├── message_review_notifications.py  # NEW: emails, push, action keys
│   ├── streams.py, user_groups.py, attachments.py, retention.py, export.py, upload/
│   ├── events.py, event_types.py, event_schema.py, onboarding_steps.py
│   └── email_mirror.py, bot_lib.py, push_notifications.py, exceptions.py, rate_limiter.py
├── views/
│   ├── held_messages.py             # NEW: queue and sender endpoints
│   ├── message_review_action.py     # NEW: landing page
│   └── message_send.py, streams.py, realm.py, user_settings.py
├── worker/
│   ├── held_message_classifier.py   # NEW
│   └── deferred_work.py, missedmessage_mobile_notifications.py, thumbnail.py
├── management/commands/process_held_messages.py   # NEW: timer loop
├── middleware.py                    # Hide action keys in logs
├── openapi/zulip.yaml
└── tests/                           # NEW: test_held_messages, test_held_message_confidentiality,
                                     #      test_held_message_classifier, test_held_message_action_links,
                                     #      test_held_message_notifications, test_channel_review_settings
analytics/lib/counts.py, analytics/views/stats.py
templates/zerver/
├── message_review_action.html       # NEW
└── emails/message_review_{reviewer,sender}.{html,txt,subject.txt}   # NEW
web/
├── src/
│   ├── held_messages.ts             # NEW: state and API calls
│   ├── held_messages_feed_ui.ts     # NEW: sender's rows in the feed
│   ├── review_queue_overlay_ui.ts   # NEW: queue
│   ├── stream_review_settings.ts    # NEW: Review section
│   └── echo.ts, compose.ts, message_edit.ts, server_events_dispatch.js, hashchange.ts,
│       navigation_views.ts, group_permission_settings.ts, stream_types.ts, state_data.ts
├── templates/                       # Queue, held row, stream_settings/channel_permissions.hbs
├── styles/                          # NEW: review_queue.css
└── tests/, e2e-tests/
zproject/                            # urls.py, default_settings.py, computed_settings.py
puppet/zulip/                        # Supervisor program, queue worker, nginx location, logrotate
scripts/                             # restart-server, stop-server, check_rabbitmq_queue.py
tools/run-dev
api_docs/unmerged.d/ZF-*.md          # NEW
starlight_help/src/content/docs/     # NEW: message-review.mdx; channel and moderation articles updated
docs/                                # NEW: subsystems/message-review.md; production/deployment.md
```

**Structure Decision**: Follow the repository's layers (models, lib, actions, views, workers). New logic goes into dedicated modules; existing files get small call-site changes.

## Delivery Order

Each phase leaves the server deployable. The feature stays unavailable through `REALM_FEATURE_FLAGS` until phase 3 is complete.

| Phase | Contents | Stories |
|-------|----------|---------|
| 1. Preparation | No-op refactors: posting paths return a result that can represent "held"; models and migrations; feature flag; attachment queries | |
| 2. Settings | Policy, review and skip-review groups, validation, warnings, audit, settings UI | US6 |
| 3. Core | Hold, sender view, edit, withdraw, approve, reject, basic queue, expiry, timers, purging, confidentiality tests | US1, US2 |
| 4. Teamwork | Claims, lapse, hand-off, bulk actions | US3 |
| 5. Trust | Trusted senders group, Approve & trust | US5 |
| 6. Notifications | Live badge, push, reviewer and sender emails, settings | US8 |
| 7. Email actions | Keys, landing page, log and referrer protection | US4 |
| 8. Classifier | Worker, retries, Test, settings UI | US7 |
| 9. Completion | Analytics, suggestion banner, help center, operator and API documentation | |

API documentation, changelog entries and tests ship in the commit that changes behavior, not in phase 9. The badge count and claim checks in the shared resolve function are designed in phase 3 so that later phases do not change its rules. Email buttons in phase 6 need phase 7, so phase 6 emails carry only **Open** until then.

## Test Strategy

- **Confidentiality**: hold a message with mentions, alert words, a new topic and an attachment, then check every place in FR-015 as a bystander, in public, private and protected-history channels, for each final state (SC-002). Also assert the exact keys of the sender view.
- **Races**: approve against edit, withdraw, expiry, verdict and a second approval, using separate connections (SC-006).
- **Policy table**: every role, policy, exemption, bot and email address combination.
- **Bypass guard**: the caller allowlist described in research, section 2.
- **Links**: every action and role combination by GET, HEAD and POST; log output does not contain the key (SC-005).
- **Performance**: existing query counts for sending are unchanged with review off.

## Decisions to Confirm

Made because nobody was available. Each is easiest to change before the phase shown.

| Decision | Phase |
|----------|-------|
| `id: 0` accompanies `held_message_id` so that existing apps do not report a failure and cause duplicates. Needs testing with released mobile apps | 3 |
| Trusted senders groups are hidden from general group lists, because their names would reveal private channels | 5 |
| Withdrawing deletes files, as the spec says, so *Restore to compose box* cannot restore them; the app warns about this | 3 |
| Senders learn of rejection and expiry by a Notification Bot message as well as in the feed | 3 |
| Organization administrators who cannot read a channel can release a claim only by item ID through the API, since listing items would reveal their existence | 4 |
| A review email needs at least one new item, not merely an old one still waiting, and lists at most 50 | 6 |
| Senders get the single "still waiting" email even if they turned off missed-message emails | 6 |
| Pending items are not included in data exports, so they do not move with an organization | 1 |
| Messages approved after their hour or day was counted are missing from general message statistics | 9 |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New long-running process `process_held_messages` | Six kinds of timed work, one needing 30-second precision | `deliver_scheduled_messages` wakes once a minute, and errors or load here would delay scheduled messages |
| New queue `held_message_classifier` | Requests can take 10 seconds each | Sharing `outgoing_webhooks` or `deferred_work` would let one slow classifier delay unrelated work |
| Special rules for trusted senders groups | FR-005 requires a group; FR-006 forbids any other effect | An ordinary group is visible to everyone, can be mentioned, and can be used in other permissions |
