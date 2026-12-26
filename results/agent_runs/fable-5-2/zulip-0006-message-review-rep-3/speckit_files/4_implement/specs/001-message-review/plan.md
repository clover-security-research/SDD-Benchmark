# Implementation Plan: Message Review

**Branch**: `001-message-review` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-message-review/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Channels get a review policy. A message from a sender the policy covers is not delivered: it is stored as a *held message* that only its sender and the channel's reviewers can see, and becomes an ordinary message when a reviewer (or the organization's classifier) approves it.

Technical approach, from [research.md](./research.md):

- Held messages are stored in their own tables and become a `Message` only on approval, so every existing reader of messages (feeds, search, unreads, digests, notifications, exports) is unaware of them without needing a filter (R1).
- The hold decision is made in `check_message()` after all existing posting checks. `do_send_messages()` refuses to deliver a request that should be held unless it comes from the approval path, so no sending route can skip review; the routes people and their bots use are taught to hold (R2).
- One access function and one set of `do_*` actions serve the review queue, bulk actions, email links and the classifier. Every action re-checks permissions, locks the row, and compares the version the reviewer saw (R6).
- Email links are per recipient, stored hashed, limited to what that recipient may do, and act only after a confirmation `POST` (R8).
- Classifier requests go through the server's existing outgoing proxy, do not follow redirects, and are not made if no proxy is configured (R9).
- Clients get initial state in `POST /register` and `held_message` events addressed to exactly the people allowed to see each item (R10). A periodic job handles claim lapses, expiry, retention and emails (R11).

## Technical Context

**Language/Version**: Python ≥ 3.10 (server, `pyproject.toml`); TypeScript (web app, `web/src/`); Handlebars and Jinja2 templates

**Primary Dependencies**: Django with Zulip's `typed_endpoint` / `rest_path` framework and Pydantic validators; Tornado event queues; RabbitMQ queue workers (`zerver/worker/`); `requests` through `zerver/lib/outgoing_http.py` (Smokescreen proxy); web app built with webpack, jQuery and Handlebars. No new third-party dependency.

**Storage**: PostgreSQL through Django ORM and migrations (`zerver/migrations/`, next after `0818`); uploaded files through the existing upload backends; Redis for rate limiting

**Testing**: `./tools/test-backend` (Django test classes in `zerver/tests/`, including `test_events`, `test_openapi`), `./tools/test-js-with-node` (`web/tests/`), `./tools/test-api`, `./tools/test-migrations`, `./tools/lint` (ruff, mypy, eslint, tsc); Puppeteer through the `visual-test` skill for UI

**Target Platform**: Zulip server on Linux (production under supervisor and nginx; development with `./tools/run-dev`); web and desktop clients in current browsers. The mobile review queue is built in the mobile app and is out of scope; this plan delivers the API, events and push payload it needs.

**Project Type**: Web application: Django backend and TypeScript frontend in one repository

**Performance Goals**: No additional database query on message sends to channels whose `review_policy` is `off` (the policy is a column of the `Stream` row already loaded). On reviewed channels, at most the group-membership queries `check_message` already performs plus one indexed lookup of trusted senders. Classifier calls never run inside the send request. Queue load for 1,000 pending items in a bounded number of queries (no per-item queries).

**Constraints**: Confidentiality of held messages is the overriding constraint (FR-015 to FR-020, SC-002, SC-003, SC-006). API changes must be compatible under `docs/processes/api-design.md`. Backend test coverage stays complete for new files. All user-facing strings are translatable. Limits from the spec: 20 pending per sender, 30-minute claims, 14-day expiry, 30-day retention, 50 items per bulk action, 10-second classifier timeout.

**Scale/Scope**: 56 functional requirements, 7 user stories. About 4 new models, 5 new columns on `Stream`, 2 on `Realm`, 2 user settings; about 15 new API endpoints and 1 new event type; 1 new queue worker and 1 periodic management command; a review queue overlay, a channel settings section, feed rendering for held messages, 2 emails and 1 server-rendered confirmation page; help center, API and production documentation.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` contains only the unfilled template, so it defines no gates. The project's binding rules are in `AGENTS.md` (which `.claude/CLAUDE.md` imports); the gates below are taken from there.

| Gate (source: `AGENTS.md`) | Before research | After design |
|---|---|---|
| **Understand before coding**: existing code and documentation read; approach justified | PASS: findings and alternatives in [research.md](./research.md) | PASS |
| **Consistent with existing code; no duplicated access control** | PASS: reuses group settings, `check_message`, `OutgoingSession`, events, audit log, analytics, onboarding steps | PASS: one access function and one set of actions for all routes (R6) |
| **Commit discipline**: minimal coherent commits, each passing tests, safe to deploy alone; prep refactors separate | PASS: commit sequence below | PASS |
| **Testing**: server changes with tests, ~100% coverage of new code | PASS: test files listed below and in [quickstart.md](./quickstart.md) | PASS |
| **API changes documented and compatible** | PASS with one item to confirm: legacy `POST /messages` response (R4) | PASS with the same item |
| **No silent design or UX decisions** | Cannot be met by asking (nobody available). Met by recording: every decision is in [research.md](./research.md), "Decisions to confirm" | Same |
| **When to pause and discuss**: security-sensitive code, migrations, changes across subsystems, unspecified API design | All four apply. See Complexity Tracking. | Same |
| **Help center and API documentation for user-facing changes** | PASS: planned | PASS |
| **UI verified with the visual-test skill and `ui-testing.md`** | PASS: planned per UI commit | PASS |

No gate fails. The "pause and discuss" conditions are real and are not waived: this step's instructions say to decide and record instead of asking, so the plan proceeds, and the items are listed for confirmation before the corresponding code is merged.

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
│   ├── email-action-links.md
│   └── classifier.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

New files are marked `+`; all others exist and are modified.

```text
zerver/
├── models/
│   ├── held_messages.py              + HeldMessage, HeldMessageEvent, HeldMessageActionLink, ChannelTrustedSender
│   ├── streams.py                      review_policy, review groups, classifier policy/url
│   ├── realms.py                       message_review_enabled, default_review_classifier_url
│   ├── users.py                        two notification settings, last review email time
│   ├── messages.py                     Attachment.held_messages
│   └── realm_audit_logs.py             three AuditLogEventType values
├── migrations/                       + schema migrations after 0818
├── lib/
│   ├── message_review.py             + get_review_hold_decision, access_held_message, reviewer sets, serialization
│   ├── message_review_classifier.py  + ClassifierSession, URL validation, request/response handling
│   ├── streams.py                      new settings in stream_to_dict and creation defaults
│   ├── attachments.py                  held-message access; unclaimed-attachment rule
│   ├── events.py, event_types.py, event_schema.py   held_messages state and events
│   ├── email_mirror.py                 hold-aware; review subject for channel email addresses
│   ├── webhooks/common.py, outgoing_webhook.py, bot_lib.py   hold-aware sends
│   ├── push_notifications.py           review push payload
│   ├── onboarding_steps.py             one OneTimeNotice
│   ├── exceptions.py                   new error codes
│   └── export.py                       register new tables as not exported
├── actions/
│   ├── held_messages.py              + hold, edit, withdraw, claim, release, hand off, approve, reject, trust, expire, purge
│   ├── message_send.py                 review decision in check_message; guard in do_send_messages
│   ├── message_edit.py, submessage.py  FR-034 checks
│   ├── scheduled_messages.py           hold-aware delivery
│   ├── streams.py                      audit and events for new settings; close items on archive
│   ├── users.py, user_groups.py        close items on deactivation; audience changes
│   └── uploads.py                      claim attachments for held messages
├── views/
│   ├── held_messages.py              + queue, edit, withdraw, claim, hand off, resolve, bulk, admin claim list
│   ├── held_message_email.py         + GET/POST /review/email/<token>
│   ├── message_send.py                 allow_held_message
│   ├── streams.py                      review settings, trusted senders, classifier endpoints and test
│   └── realm.py                        organization default classifier
├── worker/
│   └── held_message_classifier.py    + queue worker
├── management/commands/
│   └── process_held_messages.py      + periodic job
├── openapi/zulip.yaml                  endpoints, events, objects
└── tests/
    ├── test_message_review.py                 +
    ├── test_held_message_email_links.py       +
    ├── test_message_review_classifier.py      +
    └── test_events.py, test_message_send.py, test_message_edit.py, test_scheduled_messages.py,
        test_email_mirror.py, test_upload.py, test_subs.py, test_import_export.py, test_openapi.py

analytics/lib/counts.py                 three LoggingCountStats
zproject/
├── urls.py                             new routes
└── default_settings.py                 limits, durations, two rate-limiting rules
puppet/zulip/templates/supervisor/zulip-once.conf.template.erb   process_held_messages program
templates/zerver/
├── held_message_email_action.html    + confirmation page (and its "no longer valid" variant)
└── emails/held_message_waiting.*, held_messages_for_review.*   + (html, txt, subject)

web/
├── src/
│   ├── held_messages.ts              + store and event handling
│   ├── review_queue_ui.ts            + overlay: list, claim, hand off, resolve, bulk, history
│   ├── server_events_dispatch.js, state_data.ts, transmit.ts, echo.ts, compose*.ts   send, hold, withdraw
│   ├── message_list_view.ts and message templates   Waiting for review / In review rows
│   ├── left_sidebar_navigation_area.ts, hashchange.ts, overlays.ts   queue entry with count
│   ├── stream_edit.ts, stream_settings_*.ts, group_setting_pill.ts   Review section
│   └── settings_notifications.ts, onboarding_steps.ts
├── templates/
│   ├── review_queue_overlay.hbs, review_queue_item.hbs   +
│   └── stream_settings/channel_permissions.hbs
├── styles/                             overlay and label styles
└── tests/held_messages.test.cjs      + and updates to echo, stream settings, dispatch tests

api_docs/unmerged.d/                    changelog entries from tools/create-api-changelog
starlight_help/src/content/docs/      + message-review.mdx; updates to channel-permissions.mdx, moderating-open-organizations.mdx, email/mobile notification pages
docs/production/deployment.md, docs/subsystems/sending-messages.md   classifier and proxy; hold in the send path
```

**Structure Decision**: The feature is built inside Zulip's existing layout: models in `zerver/models/`, permission and data logic in `zerver/lib/`, state-changing code in `zerver/actions/`, endpoints in `zerver/views/` registered in `zproject/urls.py`, background work in `zerver/worker/` and `zerver/management/commands/`, the web app in `web/`. No new top-level directory, package or framework is introduced.

## Design decisions that carry the security requirements

These are the points where a mistake would break the spec's zero-tolerance criteria (SC-002, SC-003, SC-006). Each is a requirement on the implementation and has tests named in [quickstart.md](./quickstart.md).

| Requirement | How the design meets it |
|---|---|
| Nobody else sees a held message (FR-015, FR-016) | Separate tables; a single `access_held_message` with one indistinguishable error for "missing" and "not yours"; events addressed per item; no export (R1, R6, R10, R12). |
| No notification before approval (FR-017) | No `Message` exists before approval; delivery reuses the normal send pipeline (R3). |
| Attachments (FR-018) | Access through `Attachment.held_messages` only for people who may view the item; attachments are linked only if the sender could access them (R7). |
| No route around review (FR-008, FR-034) | Decision in `check_message`, guard in `do_send_messages`; review subject for bots and the email gateway; edits, topic renames, moves into the channel and text-adding submessages blocked for held users (R2). |
| Only entitled people decide (FR-023 to FR-030, FR-036) | Review-group membership of the item's own channel, checked per action; hand-off limited to the one item and to approve/reject; no approval of one's own, one's bot's or one's emailed-in message; organization administrators get no implicit rights (R5, R6). |
| Decision applies to what was seen (FR-031) | `version` required on every decision, compared under a row lock (R6). |
| Trust grants nothing else (FR-035) | `ChannelTrustedSender` rows, never group membership (data model). |
| Review settings cannot be used to read a private channel (FR-002) | Review groups, policy and classifier settings require content access; the organization default classifier does not apply to private channels without opt-in (R5, R9). |
| Email links (FR-041 to FR-044) | Per recipient and audience, hashed, `GET` is inert, action on confirmed `POST` through the same actions as the queue (R8). |
| Classifier requests (FR-049 to FR-051) | Existing outgoing proxy, no redirects, no request without a proxy in production, capped and validated responses, reason as plain text (R9). |
| Records without content (FR-020) | Audit entries, analytics and push payloads carry identifiers, counts and channel names only (R12). |

## Implementation sequence

Ordered so that each step is a small set of coherent commits that pass tests and are safe to deploy alone (`AGENTS.md`, "Commit Discipline"), and so that nothing can be held before it can be decided. `/speckit-tasks` turns this into tasks.

1. **Settings and models, inert.** `Realm.message_review_enabled`; `Stream` review settings with validation, content-access requirement, audit log, events, API documentation; `HeldMessage` and related models; export registration. No behaviour change: nothing evaluates the policy yet. *(FR-001 to FR-006, FR-052, FR-053)*
2. **Access and actions.** `zerver/lib/message_review.py` and `zerver/actions/held_messages.py` with hold, edit, withdraw, claim, release, hand-off, approve, reject, trust, and their events and audit entries; attachment access; REST endpoints. Reachable only by tests, because nothing creates held messages yet. *(FR-011, FR-012, FR-015 to FR-036, FR-056)*
3. **Hold in the send path.** Prep commit: guard and `review_hold` plumbing with the policy still never triggering. Then: decision in `check_message`, `do_send_or_hold_message`, `allow_held_message`, the hold-aware routes, pending limit, FR-034 checks, closing items on deactivation and archiving. From here the feature works end to end through the API for organizations that have it switched on. *(FR-007 to FR-010, FR-014, FR-034; User Story 1)*
4. **Periodic job.** Claim lapse, expiry, retention purge; rejection and legacy notices. *(FR-024, FR-037, FR-038, FR-033)*
5. **Web app: sender side and queue.** Held rows in the feed, edit, withdraw; review queue overlay with claim, hand-off, resolve, trust, bulk, history; sidebar entry with count. *(User Stories 1 to 3, 5)*
6. **Web app: channel settings.** Review section, trusted senders list, warnings for an empty review group. *(User Story 4)*
7. **Emails and email links.** Notification settings, sender and reviewer emails, action-link model, confirmation page. *(FR-013, FR-039 to FR-044; User Story 6)*
8. **Push notifications** for reviewers. *(FR-039)*
9. **Classifier.** Settings endpoints, session and validation, worker, retry, Test, UI. *(FR-045 to FR-051; User Story 7)*
10. **Measurement and onboarding.** Count stats; suggestion to new open organizations. *(FR-054, FR-055)*
11. **Documentation.** Help center article and updates, production documentation on the classifier and the proxy, `docs/subsystems/sending-messages.md`. API documentation is written with each API commit, not here.

Before proposing a pull request for any step: `./tools/lint`, the relevant backend and node tests, the `visual-test` skill for UI steps, and the `self-review` skill.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. The table records the "pause and discuss" conditions of `AGENTS.md` that this feature meets and how the plan handles them without anyone to ask.

| Condition | Why it applies | How it is handled |
|---|---|---|
| Security-sensitive code | Confidentiality of held content, actions without sign-in, outbound requests to configured addresses | Design constraints in the table above; dedicated test files; decisions written down in [research.md](./research.md) for review |
| Database migrations | Four new tables; new columns on `Stream`, `Realm`, user settings; one many-to-many on `Attachment` | Additive only; group columns added nullable, backfilled, then made non-null as earlier group settings were; `./tools/test-migrations` |
| Behaviour change in several subsystems | Send path, edits, submessages, scheduled messages, email gateway, bots, attachments, events | One decision function and one guard; step 3 is preceded by a no-op prep commit; each route has a test |
| API design not fully specified | Response of `POST /messages` for apps unaware of held messages; new endpoints and event | Opt-in parameter per `docs/processes/api-design.md`; contracts in [contracts/](./contracts/); item 1 of "Decisions to confirm" |
| Separate tables instead of a flag on `Message` (more models) | FR-016 must hold for every present and future reader of messages | A flag would need a filter in every reader; one omission leaks content (R1) |
| Dedicated action-link model instead of `Confirmation` | Links must be bound to a recipient and a permitted set of actions, and not be usable from a database read | `Confirmation` keys are stored in clear, carry no per-recipient permission, and its existing one-click views act on `GET` (R8) |
