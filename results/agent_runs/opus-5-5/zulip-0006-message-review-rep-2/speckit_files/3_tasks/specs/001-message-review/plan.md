# Implementation Plan: Message Review

**Branch**: `001-message-review` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-message-review/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Let channels hold some messages for review before delivery. A held message is stored in a new
`HeldMessage` table, **outside** `zerver_message`. No existing message-reading path can return it, and
nothing (mentions, pushes, emails, unreads) happens until approval. On approval, it is delivered through
the normal `check_message` → `do_send_messages` path with the original timestamp. This re-checks the
sender's permissions and triggers notifications only then. The hold decision is the last step of
`check_message`, after every existing send check. Visibility and permission to act come from one function
(`get_held_message_viewer_ids`): the channel's current `can_review_messages_group` members who could read
the channel, plus the claimer. Every action is version-bound and row-locked. Classifier calls go through
a new queue worker using `OutgoingSession` (Smokescreen). Time-based work (claim lapse, expiry, retries,
emails, purge) runs in a supervisor-managed `process_held_messages` loop modeled on
`deliver_scheduled_messages`. One-click email links use per-recipient, per-role tokens with a read-only
GET and a confirming POST. The web app gets a held-row display in the conversation feed (modeled on
`scheduled_messages_feed_ui.ts`), a `#review-queue` overlay with a sidebar badge, channel and personal
settings, and help center pages. Everything is gated by a server-side feature flag. All design decisions
are in [research.md](./research.md) (R-01…R-23).

## Technical Context

**Language/Version**: Python 3.10+ (Django 5.x) backend; TypeScript web app (jQuery + Handlebars templates); Puppet for production config

**Primary Dependencies**: Django ORM/PostgreSQL, RabbitMQ queue workers (`zerver/worker/`), Tornado event system (`send_event_on_commit`), `requests` via `zerver/lib/outgoing_http.py:OutgoingSession` (Smokescreen proxy), Zulip Markdown processor, push notification stack (`zerver/lib/push_notifications.py`), email templates (`templates/zerver/emails/`), Starlight help center (MDX)

**Storage**: PostgreSQL. Four new tables (`zerver_heldmessage`, `zerver_heldmessageevent`, `zerver_heldmessageactiontoken`, `zerver_heldmessagereviewernotificationstate`), one M2M (`zerver_attachment_held_messages`), new columns on `zerver_stream`, `zerver_realm`, `zerver_userprofile`/`zerver_realmuserdefault`

**Testing**: `./tools/test-backend` (Django `ZulipTestCase`, `responses` for HTTP mocks, `test_events.py` schema checks, `test_openapi`, import/export tests, 100% coverage for new backend modules); `./tools/test-js-with-node` for web logic; `./tools/test-migrations`; manual and `/visual-test` UI checks per `.claude/rules/ui-testing.md`

**Target Platform**: Linux server (Zulip Cloud and self-hosted 12.0); modern browsers; API consumers including the Flutter mobile app (out of scope here apart from the API and push contract)

**Project Type**: Web service + web application in an existing monorepo (Django backend, TypeScript frontend)

**Performance Goals**: The send path adds O(1) queries for non-held sends: policy-off channels short-circuit on a column already loaded on `Stream`. The hold decision costs ≤ 3 queries (group membership, pending-count lock). The review queue for a reviewer is served from the partial index `pending_by_stream`, under 100 ms for 1,000 pending items. Sweeper iterations finish under 1 s at Zulip Cloud scale by using partial indexes.

**Constraints**: Zero leakage of held content to non-entitled users (SC-002). No delivery of an unseen version (SC-003). Fixed product timings: claim 30 min, expiry 14 d, retention 30 d, digest 10 min, sender email 15 min, classifier 10 s timeout plus one ~30 s retry, bulk 50, pending limit 20 (server setting). Behavior is unchanged when the flag is off or the policy is Off (FR-045). API changes are documented with a feature level.

**Scale/Scope**: Organizations up to ~100k users and thousands of channels; per-realm pending items expected in the hundreds; 9 user stories, 46 FRs; ~6 backend modules, 1 worker, 1 management command, ~12 API endpoints, ~6 web modules, 3 email templates, 1 landing page, 3 help center articles

No open NEEDS CLARIFICATION items remain. Every unknown was resolved in [research.md](./research.md). The
decisions that product should confirm are marked **(product)** there: R-03 (send-response compatibility),
R-10 (~30 s retry precision), R-11 (classifier authentication deferred), R-12 (restore-to-compose on
withdraw), R-15 (settings-based flag), R-17 (no Notification Bot DM on reject), and the contract notes on
sender-visible claim identity and landing-page attachments.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template and defines no principles. The
effective constitution for this repository is `AGENTS.md`/`CONTRIBUTING.md` and the docs they point to.
The gates below come from those documents.

| # | Gate (source) | Pre-design | Post-design |
|---|---|---|---|
| G1 | Understand before coding: read existing code and docs, follow existing patterns (AGENTS.md "Understand before coding") | PASS. Patterns identified: `ScheduledMessage`, `deliver_scheduled_messages`, stream group settings (`0764`–`0766`), `OutgoingSession`, `scheduled_messages_feed_ui.ts`, `scheduled_messages_overlay_ui.ts`, `unsubscribe` views | PASS. Every new component maps to a named precedent (research R-01, R-10, R-12, R-13, R-16, R-18) |
| G2 | Security-sensitive code / "pause and discuss" (AGENTS.md "When to Pause and Discuss") | FLAG. Access control, unauthenticated links, SSRF and migrations are all in scope | PASS with conditions. A single access function (R-04); per-recipient tokens with a side-effect-free GET (R-18); Smokescreen for all classifier calls (R-11); deviations recorded in the spec. **Must be reviewed by a maintainer before merge**, as AGENTS.md requires for security-sensitive code and migrations |
| G3 | Avoid duplicating access-control logic (AGENTS.md "Code Style") | PASS | PASS. `get_held_message_viewer_ids` / `access_held_message_*` / `can_approve_and_trust` are the only entitlement sources, shared by API, events, emails, tokens and attachments. Clients receive `can_approve_and_trust` and `hand_off_candidates` from the server |
| G4 | API changes documented with feature level, double-entry changelog (`.claude/rules/api-changelog.md`) | PASS (planned) | PASS. [contracts/rest-api.md](./contracts/rest-api.md) and [contracts/events.md](./contracts/events.md) list every change for `zulip.yaml`, `api_docs/changelog.md` and `version.py` |
| G5 | API compatibility (`docs/processes/api-design.md`) | FLAG. `POST /messages` may omit `id` | PASS with justification. Only affects channels where review is enabled. Documented in R-03 and Complexity Tracking |
| G6 | Tests with every change; ~98% backend coverage; `test_events` for every event (AGENTS.md "Testing Requirements") | PASS (planned) | PASS. Test modules are listed in Project Structure. The leak test is required in [quickstart.md](./quickstart.md) |
| G7 | Migrations follow `docs/subsystems/schema-migrations.md`; separate commits | PASS (planned) | PASS. Three-step group-setting migrations; new tables in their own migration (data-model.md) |
| G8 | Minimal coherent commits; independently useful refactors as separate PRs (AGENTS.md "Commit Discipline") | PASS (planned) | PASS. Delivery is split into ordered slices (see "Delivery slices"). The prep refactor (`date_sent_override` in the send path, R-06) is a separate prep commit |
| G9 | UI changes verified visually; help center updated (AGENTS.md, `docs/documentation/helpcenter.md`) | PASS (planned) | PASS. Quickstart S8 and R-23 |
| G10 | No silent design/UX decisions (AGENTS.md "What Not To Do") | FLAG. Nobody was available to ask | PASS with record. Every such choice is marked **(product)** in research.md for design review, and the spec's PRD deviations are kept as written |

**Result**: no unjustified violations. G2, G5 and G10 pass on condition of the maintainer/product review
noted above.

## Project Structure

### Documentation (this feature)

```text
specs/001-message-review/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── rest-api.md
│   ├── events.md
│   ├── classifier-protocol.md
│   └── one-click-links.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── held_messages.py              # NEW: HeldMessage, HeldMessageEvent, HeldMessageActionToken,
│   │                                 #      HeldMessageReviewerNotificationState, enums
│   ├── __init__.py                   # export new models
│   ├── streams.py                    # new review columns + group settings (R-16)
│   ├── realms.py                     # message_review_classifier_url
│   ├── users.py                      # enable_message_review_{emails,push_notifications}
│   ├── messages.py                   # Attachment.held_messages, is_claimed()
│   └── realm_audit_logs.py           # HELD_MESSAGE_* event types
├── migrations/
│   ├── 0819_…_heldmessage_and_related.py          # new tables + M2M
│   ├── 0820_…_stream_message_review_settings.py   # nullable columns
│   ├── 0821_…_set_default_message_review_groups.py# backfill (copy of can_administer_channel_group / Nobody)
│   ├── 0822_…_alter_stream_message_review_groups.py # non-null
│   └── 0823_…_message_review_user_settings.py     # realm + user settings
├── lib/
│   ├── message_review.py             # NEW: should_hold_message, get_held_message_viewer_ids,
│   │                                 #      access_held_message_*, can_approve_and_trust,
│   │                                 #      get_reviewed_stream_ids, message_review_enabled_for_realm,
│   │                                 #      held-message API dict builders
│   ├── message_review_classifier.py  # NEW: payload build, HTTP call via OutgoingSession, response parse
│   ├── streams.py                    # "channel_administrators" default sentinel; settings validation hooks
│   ├── attachments.py                # validate_attachment_request held-message branch (R-19)
│   ├── events.py / event_types.py    # held_messages, held_message_counts; register state
│   ├── export.py / import_realm.py   # new tables (R-21)
│   ├── push_notifications.py         # held_messages_summary payload (R-17)
│   └── user_groups.py                # helper for trusted-senders group creation settings
├── actions/
│   ├── message_review.py             # NEW: do_hold_message, do_edit_held_message, do_withdraw_held_message,
│   │                                 #      do_claim/release/hand_off, do_approve/reject_held_message,
│   │                                 #      do_bulk_resolve, do_expire, do_apply_classifier_result,
│   │                                 #      do_change_stream_message_review_settings,
│   │                                 #      process_held_messages_tick (sweeper body)
│   ├── message_send.py               # hook after check_message; date_sent_override prep commit
│   ├── streams.py                    # group-setting changes → claim release / count events
│   ├── user_groups.py                # membership removal → release claims / count events
│   └── realm_settings.py             # realm classifier URL property
├── views/
│   ├── message_review.py             # NEW: REST endpoints + /review/{key} landing page
│   ├── message_send.py               # held response shape
│   └── streams.py / realm.py         # new parameters
├── worker/
│   └── message_review_classifier.py  # NEW: queue worker (R-10, R-11)
├── management/commands/
│   └── process_held_messages.py      # NEW: supervisor loop, with --once for testing
├── openapi/zulip.yaml                # all API docs
└── tests/
    ├── test_message_review.py                 # NEW: hold rules, visibility/leak, actions, races, lifecycle
    ├── test_message_review_classifier.py      # NEW: worker, retries, stale verdicts, proxy refusal, Test
    ├── test_message_review_email_links.py     # NEW: tokens, GET-no-op, POST rules, role escalation
    ├── test_message_review_settings.py        # NEW: channel/realm settings permissions + audit
    ├── test_events.py, test_subs.py, test_message_send.py, test_attachments.py,
    │   test_import_export.py, test_push_notifications.py, test_retention.py  # extended
templates/
├── zerver/message_review_action.html          # NEW landing page
└── zerver/emails/held_message_{waiting,reviewer_digest,resolved}.{subject.txt,html,txt}  # NEW
zproject/
├── urls.py                                    # REST routes + /review/<key>
├── default_settings.py                        # MESSAGE_REVIEW_ENABLED, MESSAGE_REVIEW_LIMIT_TO_REALMS,
│                                              # MAX_PENDING_HELD_MESSAGES_PER_USER
└── computed_settings.py                       # queue name registration if required
web/
├── src/
│   ├── held_messages.ts               # NEW: sender's held items (state, events)
│   ├── held_messages_feed_ui.ts       # NEW: held rows in conversation feed (R-12)
│   ├── held_messages_review.ts        # NEW: reviewer counts/queue data
│   ├── review_queue_overlay_ui.ts     # NEW: #review-queue overlay (R-13)
│   ├── echo.ts                        # skip local echo / handle held response
│   ├── left_sidebar_navigation_area.ts# Review queue entry + badge
│   ├── server_events_dispatch.js      # new event types
│   ├── stream_settings_*.ts, stream_edit.ts, settings_org.ts, settings_notifications.ts  # settings UI
│   ├── hash_util/ hashchange.ts       # #review-queue route
│   └── state_data.ts / stream_types.ts# new register/stream fields (zod schemas)
├── templates/                         # held_message_row.hbs, review_queue_*.hbs, settings partials
├── styles/                            # review_queue.css, held message row styles
└── tests/                             # held_messages.test.cjs, held_messages_review.test.cjs, echo, sidebar
analytics/lib/counts.py                # held_messages_created::day, held_messages_resolved::day
analytics/views/…                      # median time-to-resolution in activity report
puppet/zulip/templates/supervisor/zulip-once.conf.template.erb  # zulip_process_held_messages
puppet/zulip/templates/logrotate/zulip.template.erb             # its log
puppet/zulip/manifests/app_frontend_base.pp (or queue list)     # new worker queue in supervisor config
api_docs/changelog.md, api_docs/message-review-classifier.md, version.py
starlight_help/src/content/docs/{message-review,review-messages,messages-waiting-for-review}.mdx (+ links)
docs/subsystems/sending-messages.md, docs/production/ (outgoing proxy note)
```

**Structure Decision**: Use Zulip's existing monorepo layout: `zerver/{models,lib,actions,views,worker,management}`
for the backend, `web/src` + `web/templates` for the frontend, `templates/zerver` for server-rendered
pages and emails, `starlight_help` for user docs. New feature code is concentrated in
`message_review.py` modules in `lib/`, `actions/` and `views/`, following how `scheduled_messages` is
split. Existing files receive narrowly scoped hooks.

## Delivery slices (input for `/speckit-tasks`)

Ordered so each slice is shippable behind the flag and every commit passes tests (G8):

1. **Prep**: `date_sent_override` in `check_message`/`do_send_messages` (no behavior change); feature-flag settings.
2. **Data and settings (US9)**: models and migrations; channel/realm/user settings, API, events, audit; settings UI.
3. **Hold and approve (US1)**: hold in the send path; viewer function; sender/reviewer API, events, `/register`;
   attachment access; approve with permission re-check; feed rows; review queue overlay; sidebar badge.
4. **Reject and lifecycle (US2)**: reject, sweeper with expiry and purge, rejection notice, leak tests, audit
   entries, export/import.
5. **Sender edit/withdraw (US3)**: endpoints, versioning, edit UI reuse, waiting email.
6. **Claims and hand-off and bulk (US4)**.
7. **Approve & trust (US5)**.
8. **Reviewer notifications (US8)**: digest email, push payload, settings.
9. **One-click links (US6)**: tokens, landing page, email buttons.
10. **Classifier (US7)**: worker, retries, Test endpoint, Smokescreen error mapping, admin UI.
11. **Analytics, help center, developer/production docs**; optional open-sign-up banner (may slip).

Slices 8 and 9 depend on 3. Slice 10 depends on 3 and 5 (versions). Slices 4–7 can proceed in parallel after 3.

## Post-design Constitution Re-check

Re-evaluated after writing data-model.md and contracts/: all gates are PASS (see the table). The
design adds no new architecture beyond existing precedents: one worker, one supervisor loop, models in the
`zerver` app. The only flagged items (G2 security review, G5 API compatibility, G10 product
confirmations) are recorded, not silently decided.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Separate `HeldMessage` table, duplicating some `Message`/`ScheduledMessage` columns | Guarantees no existing `Message` reader can leak held content (SC-002) | A flag on `Message` needs filters in dozens of read paths; one miss leaks content (R-01) |
| New supervisor-managed daemon `process_held_messages` | Minute-granularity timers (lapse, expiry, retry, digest, purge) with no generic scheduler in Zulip | Cron has a 1-minute floor and process start cost; sleeping in a queue worker blocks other jobs (R-10) |
| `POST /messages` response without `id` when held | FR-009: a held message has no message id | Fake/null ids would break clients that fetch or edit by id; a capability opt-in would make review channels unusable for old clients (R-03) |
| Dedicated token model instead of `Confirmation` | Validity is tied to the held message's state and per-role allowed actions | `Confirmation`'s one-shot status/expiry model and generic FK don't express this (R-18) |
| Server settings as a feature flag | FR-045 needs per-realm gating before GA | A `Realm` column is a schema change for a temporary flag (R-15) |
