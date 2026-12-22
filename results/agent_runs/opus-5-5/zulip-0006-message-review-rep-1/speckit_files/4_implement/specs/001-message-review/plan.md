# Implementation Plan: Message Review

**Branch**: `001-message-review` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-message-review/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Channels gain a review policy (`off` / `guests` / `new_members` /
`everyone`). When the policy covers a sender, `POST /messages` and the
other user-content send paths store the message in a new `HeldMessage`
table instead of creating a `Message`. Because held content never
enters `Message`/`UserMessage`, every existing read path (feeds,
search, unread counts, Inbox, Recent conversations, notifications,
digests, exports) excludes it by construction (research R1). That is
how the plan delivers the spec's central guarantee.

Reviewers (a new channel group-permission setting,
`can_review_messages_group`) see a shared Review queue. They can claim,
hand off, and approve / approve & trust / reject. Every resolution is
bound to the version the reviewer saw and is serialized with row
locks. Approval re-runs `check_message` and delivers through
`do_send_messages`, like scheduled-message delivery. Supporting
pieces:

- recipient- and role-scoped one-click email links with a confirmation
  step;
- a periodic daemon for claim lapse, expiry, purging and emails;
- a queue worker that calls an organization classifier through the
  Smokescreen outgoing proxy;
- new real-time events, audit log entries and analytics count stats;
- a web Review queue overlay, a held-message indicator in the sender's
  feed, and settings UI.

## Technical Context

**Language/Version**: Python 3.10+ (Django 5.x) for the server. TypeScript and Handlebars for the web app. Jinja2 for server-rendered pages and emails. This is the existing Zulip stack (`pyproject.toml`, `package.json`).

**Primary Dependencies**: Django ORM, Zulip's `typed_endpoint` / OpenAPI (`zerver/openapi/zulip.yaml`), the RabbitMQ queue workers (`zerver/worker/`), `requests` via `zerver/lib/outgoing_http.OutgoingSession` with the Smokescreen proxy, the Tornado event system (`send_event_on_commit`), the push notification pipeline (`zerver/lib/push_notifications.py`), and `zerver/lib/send_email.py`. No new third-party dependencies.

**Storage**: PostgreSQL. New tables: `HeldMessage`, `HeldMessageHistoryEntry`, `HeldMessageActionLink`, `MessageReviewDigestState`. New fields on `Stream`, `Realm`, `UserProfile` and `Attachment` ([data-model.md](./data-model.md)). The migrations need maintainer review before implementation.

**Testing**: `./tools/test-backend` (Django `ZulipTestCase`, `BaseAction` event tests, `test_openapi`, migration tests, 100% coverage for new backend lines), `./tools/test-js-with-node` for web logic, the Puppeteer-based `visual-test` skill for UI, and `./tools/lint` (including mypy and the TypeScript checker). See [quickstart.md](./quickstart.md).

**Target Platform**: Linux servers running Zulip, both Zulip Cloud and self-hosted. Web app in modern browsers. The API is consumed by the separate Flutter mobile app, whose work is out of scope here.

**Project Type**: Web service with a web client (Django monolith plus a TypeScript SPA in the same repository).

**Performance Goals**:

- Zero added queries on the send path when `review_policy == off` (SC-010).
- One extra group-membership check when review is on.
- Status updates reach the sender within 2 s of a reviewer action (SC-009), which only requires normal event latency.
- Review queue fetch is O(pending items in the reviewer's channels), served by partial indexes.

**Constraints**:

- No held content reaches unauthorized users on any surface (SC-003).
- All state changes are serializable per item: `select_for_update` plus a version (FR-023).
- Classifier calls go only through the outgoing proxy, with a 10 s timeout (FR-031/032).
- One-click GET requests have no side effects (FR-036).
- The API is backward compatible: additive, versioned via feature level (R14).

**Scale/Scope**: Zulip Cloud scale: millions of channels, so no per-channel data migration (R4). Per-user pending cap of 20. Bulk actions up to 50 items. Items expire after 14 days, which bounds the queue. About 4 new models, ~12 API endpoints/changes, 2 event types, 1 worker, 1 daemon, 2 email templates, 1 landing page, and 3 web UI areas.

All Technical Context unknowns were resolved in [research.md](./research.md). No NEEDS CLARIFICATION remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled Spec Kit template and
has no ratified principles (research R19). The gates below are
therefore taken from the repository's binding contributor rules:
`AGENTS.md`, `.claude/rules/*.md`, and `docs/contributing/*`.

| # | Gate (source) | Pre-research | Post-design |
|---|---|---|---|
| G1 | **Understand before coding**: existing code and docs read; approach justified with alternatives (AGENTS.md "Understand before coding") | PASS. Send path, scheduled messages, attachments, outgoing proxy, confirmation links, audit log and events were surveyed; alternatives are recorded in research.md | PASS |
| G2 | **Consistency with existing patterns** (AGENTS.md "Understand the Code Style") | PASS. Reuses `GroupPermissionSetting`, the `ScheduledMessage` shape, the `OutgoingSession` webhook pattern, the `deliver_scheduled_messages` daemon pattern, overlay UIs, and Notification Bot notices | PASS |
| G3 | **Security-sensitive code → pause and discuss** (AGENTS.md "When to Pause and Discuss") | FLAGGED. Access control, one-click credentials and SSRF are all in scope. The design is centralized in single-purpose permission predicates (data-model.md) and needs maintainer review before implementation | FLAGGED (unchanged; tracked below) |
| G4 | **Database migrations → discuss** (`docs/subsystems/schema-migrations.md`) | FLAGGED. New tables and fields. Mitigation: `db_default`, no per-row data migration (R4) | FLAGGED (tracked) |
| G5 | **API changes documented with double-entry changelog, compatible** (`.claude/rules/api-changelog.md`, `docs/processes/api-design.md`) | PASS with one flag. All changes are additive. `POST /messages` omits `id` when held (R14, confirm with maintainers) | PASS. Contracts are in `contracts/rest-api.md` and `contracts/events.md` |
| G6 | **Testing: ~98% coverage, end-to-end tests, offline, error paths** (`.claude/rules/testing.md`) | PASS (planned) | PASS. Leak-proof suite (SC-003) is a merge gate; classifier tests use `responses`; time uses `time_machine` |
| G7 | **Commit discipline: minimal coherent commits, each passing tests, deployable** (`docs/contributing/commit-discipline.md`) | PASS (planned) | PASS. See "Delivery slices" below; each slice leaves review usable or invisible |
| G8 | **UI changes visually verified; help center updated** (`.claude/rules/ui-testing.md`, `docs/documentation/helpcenter.md`) | PASS (planned) | PASS. Quickstart lists visual scenarios; help center articles are listed in the structure |
| G9 | **Don't make design/UX decisions silently** (AGENTS.md "What Not To Do") | PASS. Every planner decision is recorded in research.md, with "(confirm with maintainers)" where applicable | PASS |
| G10 | **Changes spanning several subsystems → discuss** (AGENTS.md) | FLAGGED. This feature necessarily touches send, events, attachments, notifications, emails and analytics | FLAGGED (tracked) |

**Result**: No unjustified violations. G3, G4 and G10 are not
violations. They are "pause and discuss" triggers that the spec itself
anticipates ("migrations will be reviewed with maintainers before
implementation"). They are recorded in Complexity Tracking and must be
cleared with maintainers on chat.zulip.org before `/speckit-implement`.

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
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── message_review.py          # NEW: HeldMessage, HeldMessageHistoryEntry,
│   │                              #      HeldMessageActionLink, MessageReviewDigestState, enums
│   ├── __init__.py                # re-export new models
│   ├── streams.py                 # review_policy, can_review_messages_group, can_skip_review_group,
│   │                              # review_trusted_senders_group, review_classifier_* fields
│   ├── realms.py                  # message_review_classifier_url/_token
│   ├── users.py                   # enable_message_review_{email,push}_notifications
│   ├── messages.py                # Attachment.held_messages
│   └── realm_audit_logs.py        # HELD_MESSAGE_* event types
├── migrations/NNNN_message_review.py   # NEW (schema only; db_default)
├── lib/
│   ├── message_review.py          # NEW: policy evaluation, permission predicates, serialization
│   ├── message_review_classifier.py    # NEW: payload build, OutgoingSession call, response parsing
│   ├── attachments.py             # reviewer access rule; unclaimed-attachment cleanup
│   ├── event_types.py, events.py  # held_messages / review_queue events and register state
│   ├── push_notifications.py      # "message_review" payload type (counts only)
│   ├── streams.py                 # setting validation, default review group copy (R4)
│   └── export.py                  # new tables
├── actions/
│   ├── message_review.py          # NEW: send_or_hold_message, do_edit/withdraw/claim/release/
│   │                              #      hand_off/resolve_held_message, release_unauthorized_review_claims
│   ├── message_send.py            # check_message sets held_for_review; do_send_messages assertion
│   ├── scheduled_messages.py      # delivery via send_or_hold_message
│   ├── streams.py                 # archive → reject pending; settings audit logging
│   ├── user_groups.py, users.py   # call release_unauthorized_review_claims on membership/role/deactivation
│   └── realm_settings.py          # classifier URL
├── views/
│   ├── message_review.py          # NEW: REST endpoints + one-click landing/confirm views
│   ├── message_send.py            # held response shape
│   └── streams.py, realm.py       # new parameters
├── worker/message_review_classifier.py # NEW queue worker
├── management/commands/process_message_review_jobs.py  # NEW daemon (R7)
├── lib/email_mirror.py, lib/webhooks/common.py, lib/outgoing_webhook.py  # route via send_or_hold_message
├── openapi/zulip.yaml             # all endpoints/events
└── tests/
    ├── test_message_review.py               # NEW: policy, lifecycle, permissions, concurrency, leak suite
    ├── test_message_review_links.py         # NEW: one-click links and emails
    ├── test_message_review_classifier.py    # NEW: worker, retries, Test endpoint, proxy
    └── test_events.py, test_subs.py, test_attachments.py, test_audit_log.py, test_export.py (extended)

analytics/lib/counts.py            # message_review_* LoggingCountStats
zproject/
├── urls.py                        # routes
└── default_settings.py            # MESSAGE_REVIEW_REALM_ALLOWLIST, MESSAGE_REVIEW_MAX_PENDING_PER_USER
puppet/zulip/templates/supervisor/zulip-once.conf.template.erb  # process_message_review_jobs program
puppet/zulip/manifests/app_frontend_base.pp (queue list)         # message_review_classifier worker

templates/zerver/
├── message_review/action_link.html, action_link_result.html, action_link_error.html   # NEW
└── emails/held_message_waiting.{html,txt,subject.txt},
          message_review_digest.{html,txt,subject.txt}                                 # NEW

web/
├── src/
│   ├── held_messages.ts            # NEW: sender state (register + events)
│   ├── held_messages_feed_ui.ts    # NEW: indicator in sender's feed (pattern: scheduled_messages_feed_ui.ts)
│   ├── review_queue.ts             # NEW: reviewer state
│   ├── review_queue_overlay_ui.ts  # NEW: overlay (pattern: scheduled_messages_overlay_ui.ts)
│   ├── left_sidebar_navigation_area.ts   # Review queue entry + badge
│   ├── server_events_dispatch.js   # new events
│   ├── compose / echo paths        # handle held send response (no local-echo message)
│   ├── stream_settings_*.ts, settings_org.ts, settings_config.ts  # Review section, classifier, notification settings
│   └── hash_util / browser_history # #review-queue route
├── templates/ (review_queue_*.hbs, held_message_indicator.hbs, stream settings partials)
├── styles/ (review_queue.css)
└── tests/ (held_messages.test.cjs, review_queue.test.cjs, extended dispatch/settings tests)

starlight_help/src/content/docs/
├── message-review.mdx              # NEW: overview, turning on, reviewing, trusting
├── review-queue.mdx                # NEW
└── (updates) channel-permissions.mdx, email-notifications.mdx,
    mobile-notifications.mdx, restrict-permissions-of-new-members.mdx
api_docs/
├── message-review-classifier.md    # NEW (classifier protocol)
└── unmerged.d/ZF-*.md              # changelog entries
docs/production/deployment.md       # classifier example under "Customizing the outgoing HTTP proxy"
docs/subsystems/sending-messages.md # held-message branch of the send flow
```

**Structure Decision**: Zulip's existing monolith layout. Server code
follows the `models/` → `lib/` → `actions/` → `views/` layering, with
workers and management commands beside it. Web code goes in flat
`web/src/` modules with Handlebars templates. No new top-level
directories.

### Delivery slices (for `/speckit-tasks`; each is a reviewable PR series)

1. **Prep (no behavior change)**: refactor send entry points to return a
   result type through one helper. Add the `do_send_messages`
   assertion scaffolding.
2. **US7 + US1 backend**: models and migration, channel settings and
   validation, hold decision, sender list, approve/reject, leak-proof
   test suite, events, audit log, expiry/purge daemon, attachment
   access. Gated by `MESSAGE_REVIEW_REALM_ALLOWLIST`.
3. **US1/US2/US7 web**: settings UI, sender indicator, edit/withdraw,
   basic Review queue (approve/reject). Help center.
4. **US3**: claims, lapse, hand-off, bulk.
5. **US4**: Approve & trust and the trusted-senders group.
6. **US5**: emails, one-click links, push payload, notification settings.
7. **US6**: classifier worker, Test endpoint, proxy docs.
8. **Analytics** (FR-045) and the new-organization suggestion (FR-044).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| G3/G4/G10 "pause and discuss" triggers: new tables, security-sensitive access control, and a feature that crosses several subsystems | The spec requires per-item state, reviewer-scoped access, email credentials and outbound classifier calls. None of these exist today | A `Message` flag avoids new tables but requires filtering on every read path and is leak-prone (R1). Reusing `Confirmation` lacks recipient/role scoping (R9). Reusing `ScheduledMessage` weakens a model that is currently private to its owner (R1) |
| New supervisor daemon (`process_message_review_jobs`) | Claim lapse events, 14-day expiry, 30-day purge, 15-min sender email, 10-min digests, and the 30 s classifier retry are all time-based | `ScheduledEmail` cannot be cancelled per object. RabbitMQ has no delayed delivery. Lazy evaluation alone cannot send emails or events (R7) |
| New queue worker | Classifier HTTP calls (≤10 s) must not block the send request | Synchronous calls would add up to 10 s of latency to sends, and violate SC-010 for review-enabled channels (R8) |

### Open items to confirm with maintainers (from research.md)

- R11: whether a new push payload type is safe for older mobile clients.
- R12: whether delivered messages should keep the original `date_sent`
  (spec FR-024) or show "approved at".
- R14: the `POST /messages` held response without `id`.
- Migration review (G4) and security design review (G3) before implementation.
