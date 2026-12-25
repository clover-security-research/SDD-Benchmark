# Implementation Plan: Message Review

**Branch**: `001-message-review` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-message-review/spec.md`

## Summary

A channel can hold messages from guests, new members or everyone until a reviewer approves them. Reviewers work a shared queue, act from email links without signing in, or let the organization's classifier decide first.

**Approach**: Held messages live in their own `HeldMessage` table, so they cannot appear in message views, search, unread counts or exports. `check_message` decides at its end whether to hold, and `do_send_messages` refuses anything still needing review, so a missed send path fails instead of leaking. Approval re-checks permissions and sends through the normal pipeline in one locked transaction. One module holds all access rules for the web app, API, email links, files and events.

## Technical Context

**Language/Version**: Python ≥ 3.10 (3.12 in this environment); TypeScript for the web app

**Primary Dependencies**: Django, Pydantic (`typed_endpoint`), Tornado (events), RabbitMQ (queues), Redis (rate limits), `requests` through `OutgoingSession`; Handlebars, jQuery and Tippy in the web app. No new dependencies.

**Storage**: PostgreSQL. Four new tables, new columns on five existing models, one many-to-many table. Existing upload backends for files.

**Testing**: `test-backend` with `time_machine` and `responses`; `test-js-with-node`; one Puppeteer test; `visual-test` skill for UI

**Target Platform**: Zulip server on Linux, self-hosted and Zulip Cloud; web and desktop app. The mobile app is a separate repository.

**Project Type**: Web application (Django server and TypeScript client in one repository)

**Performance Goals**: 95% of held messages, edits and claim changes visible within 2 seconds. No additional database query when sending to a channel whose policy is off, or when registering a client beyond a small constant number.

**Constraints**: No disclosure of held content or its existence; exactly-once delivery; no action from a GET request; classifier exchange of at most 10 seconds, only through the outgoing proxy; every migration safe on a running server

**Scale/Scope**: Realms with tens of thousands of users; up to 20 pending messages per person; bulk decisions on 50 items; 59 functional requirements, 7 user stories

No NEEDS CLARIFICATION items remain; see [research.md](research.md).

## Constitution Check

`.specify/memory/constitution.md` is an unfilled template. As the spec states, `AGENTS.md` and `.claude/rules/` are used as the governing constraints.

| Gate | Before research | After design |
|---|---|---|
| Understand existing code, reuse its patterns | Pass | Pass. Group settings, `ScheduledMessage`, queue workers and typed events are reused. |
| Hard to make dangerous mistakes | Pass | Pass. Separate table, fail-closed assertion, one access module, content-free reviewer events. |
| Minimal, coherent commits that are each safe to deploy | Pass | Pass. The policy cannot be turned on until all protections have landed (see [Delivery order](#delivery-order)). |
| Tests with each change, about 98% coverage | Pass | Pass. Test modules are listed below. |
| API documentation and double-entry changelog | Pass | Pass. Covers every public endpoint and event. |
| No silent design decisions | Pass, with record | Pass, with record. Nobody could be asked, so choices are listed under [Decisions to confirm](#decisions-to-confirm). |
| Pause for security-sensitive code, migrations and new data models | **Cannot pause** | Justified under [Complexity Tracking](#complexity-tracking). Maintainer review is needed before implementation merges. |

## Design Overview

### Sending and approval

```text
check_message ── existing checks ──► get_review_subject + requires_review
                                             │
                          send_or_hold_message (all user send paths)
                             │ no                          │ yes
                             ▼                             ▼
                      do_send_messages              do_hold_message
                             ▲                             │ HeldMessage, events, queues
                             │                             ▼
                             │                 classifier (optional) or reviewer
                             └── check_message again ◄── do_resolve_held_message
                                 (review_approved=True)     lock, state, version, claim, access
```

### Requirement coverage

| Area | Requirements | Main location | Research |
|---|---|---|---|
| Channel settings | FR-001–009 | `Stream`, `views/streams.py`, `stream_edit.ts` | R3, R7 |
| Holding | FR-010, 011, 015 | `actions/message_send.py`, `actions/message_review.py` | R2, R3 |
| Visibility and files | FR-012–014, 016 | `lib/message_review.py`, `lib/attachments.py` | R1, R9, R11, R12 |
| Sender experience | FR-017–021 | `views/held_messages.py`, `held_messages*.ts` | R5, R16, R17 |
| Delivery and bypass | FR-022–028 | `actions/message_review.py`, `actions/message_edit.py`, `views/submessage.py` | R4–R6, R10 |
| Queue | FR-029–036 | `views/review_queue.py`, `review_queue*.ts` | R9–R11 |
| Trust | FR-037–040 | `actions/message_review.py`, `lib/user_groups.py` | R8 |
| Email actions | FR-041–043 | `views/message_review_email.py`, `portico/review-email.ts` | R13 |
| Notifications | FR-044–047 | `lib/message_review_notifications.py` | R11, R16 |
| Classifier | FR-048–054 | `lib/message_review_classifier.py`, `worker/message_review_classifier.py` | R15 |
| Audit, analytics, rollout | FR-055–059 | `realm_audit_logs.py`, `analytics/views/stats.py`, documentation | R14, R18 |

### Web app

- **Sender**: on a response with `held_message_id`, the local echo is removed, not converted to a real message, and tracking in `sent_messages` ends without waiting for a message event. `held_messages_feed_ui.ts` shows held messages below the message list in each view whose filter matches them. They never enter `message_store`, so unread counts, *Recent conversations*, *Inbox* and topic lists are unaffected. The bottom position is also where an approved message will arrive.
- **Queue**: a `#review` overlay following the drafts and scheduled messages overlays, with keyboard navigation and multi-select. The left sidebar entry is a built-in view shown only when `is_reviewer` is true.
- **Settings**: a **Review** section in `channel_permissions.hbs`, with the threshold warning, "nobody can review" warning, trusted senders, classifier and **Test**.
- Reviewer content uses the same rendered-content post-processing as ordinary messages.

## Project Structure

### Documentation (this feature)

```text
specs/001-message-review/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md
│   ├── events.md
│   ├── email-actions.md
│   └── classifier.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── held_messages.py                      # new: 4 models
│   ├── streams.py, groups.py, realms.py, users.py, messages.py, realm_audit_logs.py
├── migrations/0819_*.py …                    # new
├── actions/
│   ├── message_review.py                     # new: hold, edit, withdraw, claim, resolve, trust, expire
│   ├── message_send.py, scheduled_messages.py, message_edit.py
│   ├── streams.py, users.py, uploads.py
├── lib/
│   ├── message_review.py                     # new: policy, access rules, views of an item
│   ├── message_review_classifier.py          # new
│   ├── message_review_notifications.py       # new
│   ├── attachments.py, upload/__init__.py, user_groups.py, mention.py, scim.py
│   ├── streams.py, subscription_info.py, email_mirror.py, message.py, exceptions.py
│   ├── events.py, event_types.py, event_schema.py, export.py, push_notifications.py
├── views/
│   ├── held_messages.py                      # new: sender endpoints
│   ├── review_queue.py                       # new: reviewer endpoints
│   ├── message_review_settings.py            # new: classifier and trusted senders
│   ├── message_review_email.py               # new: email page and actions
│   ├── message_send.py, streams.py, submessage.py, user_settings.py
├── worker/message_review_classifier.py       # new queue worker
├── worker/deferred_work.py                   # reviewer and sender email jobs
├── management/commands/process_message_review_timers.py   # new
├── filters.py, openapi/zulip.yaml
└── tests/test_message_review*.py             # new: 5 modules
templates/zerver/
├── emails/held_message_waiting.*, messages_waiting_for_review.*   # new
└── message_review_email_action.html                               # new
web/
├── src/held_messages.ts, held_messages_feed_ui.ts                 # new
├── src/review_queue.ts, review_queue_ui.ts                        # new
├── src/portico/review-email.ts                                    # new
├── src/{compose,echo,transmit,sent_messages,server_events_dispatch,state_data,hashchange,
│        navigation_views,left_sidebar_navigation_area,navbar_alerts,settings_config,
│        stream_edit,stream_types,stream_settings_components}.*
├── src/stats/stats.ts
├── templates/, styles/, tests/, e2e-tests/message-review.test.ts
analytics/views/stats.py
zproject/{urls,default_settings,prod_settings_template}.py
puppet/zulip/                                 # queue list, supervisor program for timers
scripts/{restart-server,stop-server}, scripts/lib/check_rabbitmq_queue.py, tools/run-dev
starlight_help/src/content/docs/message-review.mdx   # new; related articles updated
api_docs/unmerged.d/ZF-XXXXXX.md              # from tools/create-api-changelog
docs/subsystems/message-review.md             # new; sending-messages.md, deployment.md updated
```

**Structure Decision**: Follow Zulip's existing split of `models`, `lib` (rules and reads), `actions` (writes and events) and `views` (request parsing), with new modules for the feature. Existing files get only the hooks needed to call them.

## Delivery Order

Each step is one or more commits that pass tests alone. Until step 6, the server refuses to turn a policy on, so nothing can be held before every protection exists.

1. **Foundations**: models and migrations; policy, access and review subject functions; trusted group exclusions; attachment rules; export rules.
2. **Hold and decide on the server**: `requires_review`, `send_or_hold_message` and all send paths; edit, withdraw, claim, resolve, trust; edit, move and submessage checks; deactivation hook.
3. **Endpoints and events**: sender, queue and settings endpoints; events and initial state; API documentation.
4. **Timers**: claim, expiry and content deletion.
5. **Web app**: sender view, queue, channel settings. This completes Stories 1 to 4.
6. **Enable the setting**, guarded by `MESSAGE_REVIEW_REALMS`, with help center articles.
7. **Notifications and email links** (Stories 5 and 7).
8. **Classifier** (Story 6), including deployment changes.
9. **Analytics, suggestion banner, remaining documentation**.

Stories 5 to 7 build on the same resolve function and can be done in any order after step 6.

## Main Risks

| Risk | Prevention |
|---|---|
| A send path delivers without review | Assertion in `do_send_messages`; one test per route in FR-011 |
| Held content leaks | A shared test helper that, for each state, checks a third user's messages, search, topics, unreads, files, events, `/register` and export |
| Double or stale delivery | Row lock and version check; concurrent transaction tests as in `docs/subsystems/database-concurrency.md` |
| Email token exposed | Fragment, stored hash, late creation; a test that no log line contains the token |
| Classifier used to reach internal hosts | `OutgoingSession` only, no redirects; test for the proxy's 407 answer |
| Large backfill for the review group | Batches outside one transaction, restartable; measure on a large database first |
| Clients that require `id` when sending | Only affects channels with review on; changelog entry and notice to mobile and terminal developers |

## Decisions to Confirm

These were made without a reviewer. The spec's own departures from the PRD also still await product confirmation.

1. **Trusted senders groups are hidden** from ordinary user group lists, because their names would reveal private channels (R8).
2. **A held send returns no `id`** (R17). Mobile and terminal apps need to handle this.
3. **Users subject to review cannot change any topic** in the channel, except to resolve it, and cannot change poll or to-do text (R6).
4. **Bots cannot be reviewers** (R9).
5. **Uploaders lose access to files of rejected messages** if nothing else uses them, as FR-028 literally says (R12).
6. **Release**: this repository is working towards 14.0, not the 12.0 named in the spec (R18).
7. **Sender emails respect the user's setting** that turns off emails while offline, although FR-020 says they must receive one (R16).
8. **Reviewers active in Zulip are not emailed**, and old items do not trigger repeated emails (R16).
9. **Held messages are not included in any export** (R19).
10. **Organization administrators see active claims** in channels they cannot read, as item ID, claimer and time only, so that they can release them (FR-032).
11. **Saving a classifier address contacts it once** through the proxy, to report a blocked address immediately (R15).

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Proceeding without the pause for security, migrations and data model that `AGENTS.md` recommends | The request says nobody is available and asks for decisions to be recorded | Stopping would leave no plan. This step changes no product code, and the decisions are listed for review. |
| New queue and new supervised process | Classifier calls take up to 10 seconds; claims, retries and expiry need timers | Existing queues would be delayed by slow classifiers; cron cannot retry after 30 seconds |
| Hidden kind of user group | FR-038 requires a group, but groups are visible organization-wide | An ordinary group reveals private channel names; a plain member table departs from FR-038 |
| Separate endpoints for classifier settings | Addresses may be shown only to people who can edit them | Channel objects are sent to everyone who can see the channel |
