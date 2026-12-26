# Implementation Plan: Message Review

**Branch**: `001-message-review` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-message-review/spec.md`

## Summary

Channel messages from guests, new members or everyone can be held until a reviewer approves them.

A held message is stored in its own table and becomes a `Message` only on approval, so every existing way of reading messages excludes it without changes. `check_message`, which all sending paths share, decides whether to hold; `do_send_messages` refuses anything that still needs review. One function performs every resolution under a row lock and checks the version the reviewer saw, whether the decision comes from the queue, a bulk action, an email or the classifier. Access is computed on each use from group membership. Research and alternatives: [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.10+; TypeScript 6 and Handlebars for the web app

**Primary Dependencies**: Django 5.2, Tornado (events), RabbitMQ (queues), Redis (rate limits), `requests` through Smokescreen. No new dependencies

**Storage**: PostgreSQL: five new tables, four `Stream` columns, two user settings, one `Attachment` relation. Files in the existing upload backends

**Testing**: `tools/test-backend`, `tools/test-js-with-node`, `tools/test-migrations`, `tools/lint` (mypy included), OpenAPI validation, visual checks with the `visual-test` skill

**Target Platform**: Self-hosted Zulip servers and Zulip Cloud; the mobile app uses the API from its own repository

**Project Type**: Web application (Django server and TypeScript client in one repository)

**Performance Goals**: No added queries when review is off (SC-011); edits, claims and resolutions visible within 2 seconds (SC-008); email to approval in under 15 seconds (SC-004)

**Constraints**: No disclosure before approval (SC-002); never delivered twice or in an unseen version (SC-006); all classifier traffic through the outgoing proxy; migrations safe while the previous release still runs

**Scale/Scope**: 62 functional requirements; up to 20 waiting messages per user, 50 items per bulk action, 14 days waiting, 30 days of rejected content

No open NEEDS CLARIFICATION items.

## Constitution Check

*GATE: passed before Phase 0 and again after Phase 1.*

`.specify/memory/constitution.md` is an unfilled template, so, as in the spec, the gates come from `AGENTS.md`.

| Gate | Status | How |
|---|---|---|
| Understand and reuse existing patterns | Pass | Group settings, attachments, events, queues, audit log and outgoing requests are extended, not duplicated |
| Access control in one place | Pass | `zerver/lib/message_review.py` holds every rule |
| Minimal, coherent commits that deploy individually | Pass | See [Delivery order](#delivery-order); holding cannot be turned on until reviewing works |
| Tests with each change, about 98% coverage | Pass | Test modules in [quickstart.md](./quickstart.md) |
| API documented with double-entry changelog | Pass | `tools/create-api-changelog` per API commit; `API_FEATURE_LEVEL` untouched |
| Online-safe migrations | Pass | Research R21 |
| User-facing documentation | Pass | Help center, API and server docs in scope |
| Pause for security-sensitive code, migrations and API design | **Needs human review** | Nobody was available. See [Decisions to confirm](#decisions-to-confirm) |

After design, no gate changed and there are no violations to justify.

## Project Structure

### Documentation (this feature)

```text
specs/001-message-review/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   ├── events.md
│   ├── classifier.md
│   ├── email-links.md
│   └── web-ui.md
└── tasks.md               # created by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── held_messages.py                    # new
│   ├── streams.py, users.py, messages.py   # fields and relation
│   └── realm_audit_logs.py                 # event types
├── migrations/                             # after 0818
├── lib/
│   ├── message_review.py                   # new: policy, access, validation, serialization
│   ├── held_message_classifier.py          # new: request and answer
│   ├── held_message_email.py               # new: credentials and emails
│   ├── message.py                          # SendMessageRequest.review_required
│   ├── streams.py, subscription_info.py, types.py
│   ├── attachments.py, upload/__init__.py, retention.py, export.py
│   ├── email_mirror.py, bot_lib.py         # callers; judge email by address creator
│   ├── events.py, event_types.py, event_schema.py
│   ├── push_notifications.py, onboarding_steps.py, rate_limiter.py, exceptions.py
├── actions/
│   ├── held_messages.py                    # new: hold, edit, withdraw, claim, resolve
│   ├── message_review_settings.py          # new: trusted senders, classifiers
│   ├── message_send.py, message_edit.py, scheduled_messages.py, uploads.py
│   └── streams.py, users.py, user_groups.py, realm_settings.py
├── views/
│   ├── held_messages.py, message_reviews.py          # new
│   ├── message_review_settings.py                    # new
│   ├── message_review_email.py                       # new
│   └── message_send.py, streams.py, user_settings.py, realm.py, unsubscribe.py
├── worker/
│   ├── held_message_classifier.py          # new
│   └── thumbnail.py, deferred_work.py
├── management/commands/process_held_messages.py      # new
├── openapi/zulip.yaml
├── filters.py
└── tests/test_message_review{,_access,_email,_classifier,_settings}.py   # new

templates/zerver/
├── emails/{held_message_waiting,review_queue}.*      # new
└── message_review_email.html                         # new

web/
├── src/
│   ├── held_messages.ts, held_messages_ui.ts         # new: sender
│   ├── review_queue_data.ts, review_queue_ui.ts      # new: reviewers
│   ├── settings_message_review.ts                    # new: organization panel
│   ├── portico/message_review_email.ts               # new: email page
│   ├── echo.ts, compose.ts, message_edit.ts, message_list_view.ts
│   ├── stream_data.ts, stream_types.ts, stream_events.ts, stream_settings_components.ts
│   ├── group_permission_settings.ts, settings_config.ts
│   ├── navigation_views.ts, left_sidebar_navigation_area.ts, hashchange.ts
│   └── navbar_alerts.ts, server_events_dispatch.js, state_data.ts
├── templates/, styles/, tests/
└── webpack.assets.json

zproject/{urls,default_settings,computed_settings}.py
puppet/zulip/                                         # queue, supervisor program, log rotation
scripts/{restart-server,stop-server,lib/check_rabbitmq_queue.py}
tools/run-dev
docs/subsystems/message-review.md                     # new
docs/production/deployment.md
starlight_help/src/content/docs/                      # three new articles
api_docs/
```

**Structure Decision**: The existing server and web app layout. New behavior goes in new modules named after held messages (storage and sending) or message review (people and settings); existing files get only hooks.

## Design overview

```text
web / API / webhook / bot / email / scheduled
        |
  check_message ---- existing checks fail --> existing error
        |
  review required? -- no --> do_send_messages
        | yes
  HeldMessage (WAITING) <---- edit, claim, release, hand off
        |        \
        |         classifier worker ---+
        |                              v
 queue, bulk, email --------> resolve_held_message
                              lock row; check state, access, claim, version
                                |                      |
                             approve            reject, withdraw, expire
                                |                      |
                  check_message + do_send_messages   purge now or after 30 days
```

### Security properties to preserve

1. Only `message_review.py` answers "may this user see or act on this item?".
2. Reviewer events carry no content (R14).
3. Held attachments never set the public flags (R9).
4. Email tokens appear only in URL fragments and request bodies, are stored hashed, and carry a server-side role (R12).
5. Classifier addresses and `requests` exception text are never logged or broadcast (R11).
6. Trusted senders are an anonymous group that can grant nothing else (R8).

## Delivery order

Each step is one or more commits. The setting that turns review on is exposed only in step 5, once messages can be held, reviewed and withdrawn.

1. **Schema**: new tables, scalar columns, nullable group columns written at channel creation, export registration.
2. **Schema, deployed after step 1 is in production**: backfill and `NOT NULL` (R21).
3. **Core server** (stories 1, 2): policy, `send_or_hold_message` and all callers, attachments, resolve, edit, withdraw, events, sender and reviewer APIs, edit restrictions, automatic rejection, expiry, purging. Disclosure and concurrency tests belong here.
4. **Core web app** (stories 1, 2): held messages in the feed, basic Review queue.
5. **Channel settings** (story 1, part of 7): API parameters, validation, Review section. Review becomes usable.
6. **Teamwork** (story 3): claims, hand-offs, bulk actions.
7. **Trust** (story 5).
8. **Notifications and email** (story 4, rest of 2): push, reviewer and sender emails, one-click page.
9. **Classifier** (story 6): settings, worker, test, server documentation.
10. **Oversight and rollout** (story 7): audit log, statistics, setup suggestion, help center.

The API and events are designed in full at step 3, so claims and versions exist from the start and later steps only add to them. The mobile team can build against [the contracts](./contracts/) after step 6.

## Risks

| Risk | Mitigation |
|---|---|
| A sending path is missed | Assertion in `do_send_messages`; tests for each path in R2 |
| A leak through a side channel | Separate table; content-free reviewer events; one disclosure test across all surfaces |
| Deadlocks between approval and archiving or deactivation | Fixed lock order; those actions reject items in a separate transaction |
| A stuck process delays lapses, emails or retries | Rights are computed at use; state is in the database; supervisor restarts and logs |
| A slow classifier | Own queue, total deadline, one retry, then people decide |
| A mail service rewrites links and drops fragments | Page explains and links to the Review queue; check with Zulip Cloud's mail provider before beta |

## Decisions to confirm

None blocks implementation, but the first two are costly to change later.

1. **`id: 0` for held messages** in `POST /messages` (R15): keeps older apps from reporting failure and causing resends.
2. **Private channels inherit the organization's classifier** (R11): required by FR-008, but lets an organization administrator without access choose where their held messages go.
3. **Bots cannot review** (R6): not stated in the spec.
4. **Restoring a withdrawn message loses its files** (R9), as FR-019 requires deletion.
5. **The sender's waiting email ignores the offline email setting** (R13), as FR-022 has no exception.
6. **An administrator-only audit log view** (R18): new, because none exists and the spec assumes one.
7. Decisions D1–D12 in the spec also await confirmation.

Made during implementation, also open to change:

8. **Classifier settings have their own save button.** Their address is confidential, so they aren't part of the channel or organization properties that the other controls save.
9. **`has_organization_classifier` and `is_reviewer`** were added to two API responses. Channel administrators must see whether an inherited classifier is in use without seeing its address, and clients must know whether to show an empty Review queue.
10. **Errors use HTTP 400**, like most of Zulip's API, with distinct codes.
11. **`cannot_deliver`** is an additional classifier error code: the classifier approved a message whose sender may no longer post.

### Validation record

- Scenarios 1, 2, 4, 7 and 10, live edits (part of 3) and withdrawing and restoring a message without files (part of 5) were tried in a browser. Backend tests cover those too, along with the rest of 3 and 5. Edits, claims and resolutions reached the other person in under 0.3 seconds on a development machine (SC-008). Scenarios 6, 8, 9, 11, 12 and 14 are covered by backend and node tests only.
- **Not done**: scenario 13 needs a production installation with Smokescreen. The backend tests only simulate its refusals. Timing scenario 7 with real people (SC-004) and checking links with a real mail provider also remain.

## Complexity Tracking

No violations.
