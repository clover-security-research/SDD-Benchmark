# Implementation Plan: Message Review

**Branch**: `001-message-review` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-message-review/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Channels can require that messages from some senders (guests, new members,
or everyone not exempt) are reviewed by a person before anyone else sees
them. Reviewers work one shared queue (claim, hand off, approve, approve &
trust, reject, bulk), can act from email without signing in, and an
organization can plug in its own classifier.

Technical approach (details and alternatives in [research.md](./research.md)):

- A held message is a row in a new `HeldMessage` table and becomes a
  `Message` only on approval, so every existing message surface (narrows,
  search, unreads, notifications, exports) cannot see it by construction
  (R-01).
- The review policy is evaluated at the end of `check_message`, and
  `do_send_messages` diverts held requests, so every route that creates a
  channel message (API, scheduled messages, email gateway, webhooks, bots)
  passes through one choke point (R-02). Approval re-runs `check_message`
  as the original sender with the original timestamp.
- "Who is held" and "who may review this item" are each one function in
  `zerver/lib/message_review.py`, used by every view, action, event, email
  and background job (R-03, R-05). Access is re-checked on every view and
  action.
- Review group and skip-review group are ordinary channel group-permission
  settings; changing review settings on a private channel requires content
  access (R-04).
- Every decision is bound to the item version the reviewer was shown, under
  a row lock (R-06).
- Email links are per recipient and role, stored hashed, and act only on a
  confirmed POST; GET never changes anything (R-14).
- Classifier calls go through the existing outgoing proxy
  (`OutgoingSession` → Smokescreen), never follow redirects, and fail closed
  (R-13).
- Rollout is controlled by a server setting plus a per-organization flag
  (R-20).

## Technical Context

**Language/Version**: Python ≥ 3.10 (server; `pyproject.toml`), TypeScript (web app, `web/src/`), Handlebars and Jinja2 templates, CSS

**Primary Dependencies**: Django 5.2, `requests` via `zerver.lib.outgoing_http.OutgoingSession` (Smokescreen proxy), RabbitMQ queue workers (`zerver/worker/`), Tornado event system (`zerver/tornado/`), pydantic-based `typed_endpoint`, Zod (client-side schemas), jQuery-based web app modules. No new third-party dependency.

**Storage**: PostgreSQL through the Django ORM (new tables and columns in the `zerver` app; counts in `analytics`); existing upload backend (local or S3) for attachments; Redis for rate limiting

**Testing**: `./tools/test-backend` (Django test suite; coverage enforced), `./tools/test-js-with-node`, `./tools/test-migrations`, `./tools/test-api` and `zerver.tests.test_openapi` (API docs vs. behaviour), `zerver.tests.test_events` (event schemas), Puppeteer (`web/e2e-tests/`) and the `visual-test` skill for UI, `./tools/lint` (ruff, mypy, eslint, tsc, prettier, stylelint)

**Target Platform**: Zulip server on Linux (Debian/Ubuntu production; Vagrant/Docker development); web app in supported browsers. The mobile review queue is out of scope for this repository (spec assumption); the server provides the API, events and push payloads it needs.

**Project Type**: Web application — Django backend and TypeScript frontend in one repository, plus API/help documentation and Puppet-managed production services

**Performance Goals**: No additional database query on send when a channel's policy is `off`; at most one cached group-membership lookup otherwise. Review queue page of 100 items in a constant number of queries, verified with `assert_database_query_count`. Classifier verdict applied within 15 seconds of send (SC-008). Queue opens and updates as fast as the scheduled-messages and drafts overlays with 1,000 pending items (SC-011).

**Constraints**: Zero disclosure of held or rejected content outside the sender and those allowed to review (SC-002). No state change from an HTTP GET (SC-005). Delivered content always equals the approved version (SC-006). Classifier requests cannot reach internal destinations without operator approval (FR-041). Behaviour identical to today when the feature is off (FR-055). Each commit passes lint and tests and is deployable on its own (`AGENTS.md`). API changes are documented with the double-entry changelog. No message content in audit logs.

**Scale/Scope**: Organizations up to Zulip Cloud scale (tens of thousands of users, thousands of channels); up to 20 pending items per sender and on the order of 1,000 pending items per reviewer. Scope: 4 new models, about 20 new columns, about 17 new API endpoints, 2 new event types, 2 email templates and 1 logged-out page, 1 queue worker, 1 periodic service, 1 overlay and 1 settings section in the web app, 3 help center articles.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template
(placeholder principle names only), so it defines no gates. This plan does
not invent a constitution; running `/speckit-constitution` is a separate
step. The gates below are taken from the repository's binding contributor
rules instead: `AGENTS.md` and `.claude/rules/*.md`.

| # | Gate (source) | Pre-research | Post-design |
|---|---|---|---|
| G1 | Understand before coding; cite verified code (`AGENTS.md` "Understand before coding") | PASS — send path, channel permissions, attachments, outgoing HTTP, confirmation links, audit log, analytics and events code were read; symbols are named in research.md | PASS |
| G2 | Consistent with existing patterns; no duplicated access control (`AGENTS.md` "Understand the Code Style") | PASS | PASS — one hold predicate, one access function family, one capability function; group settings reuse `stream_permission_group_settings` |
| G3 | Commits are minimal, coherent, individually deployable; moves separate from changes ("Commit Discipline") | PASS | PASS — commit sequence under "Implementation sequence" below; each step leaves the feature off or complete |
| G4 | Tests with every server change; ~98% coverage; node tests for web code ("Testing Requirements") | PASS | PASS — test modules listed per area; visibility suite for SC-002 |
| G5 | API changes documented with the double-entry changelog (`.claude/rules/api-changelog.md`) | PASS | PASS — every endpoint, field and event in `contracts/` goes into `zulip.yaml` with a `tools/create-api-changelog` entry; `API_FEATURE_LEVEL` not edited by hand |
| G6 | UI changes verified visually; no silent UX decisions ("Manual Testing for UI Changes", "What Not To Do") | PASS | PASS WITH NOTE — UX choices made without a designer are listed in research R-22 for confirmation |
| G7 | Help center updated for user-facing changes ("Help Center Documentation") | PASS | PASS — three articles planned (R-21) |
| G8 | Python rules: no unjustified `Any`, no string-formatted SQL, no N+1 (`.claude/rules/python.md`) | PASS | PASS — queue query plan in R-19 |
| G9 | "When to Pause and Discuss": security-sensitive code, migrations, unspecified API design, several subsystems at once | **FLAGGED** | **FLAGGED** — all four apply. Nobody was available; per the planning instructions the decisions were made and recorded (R-22, Complexity Tracking). They must be reviewed by maintainers before merge; this gate does not block planning |

No unjustified violations. G9 is a required human review, tracked below.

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
│   ├── email-actions.md
│   └── classifier-webhook.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

New files are marked `+`; all others are existing files that change.

```text
zerver/
├── models/
│   ├── held_messages.py              + HeldMessage, HeldMessageHistory, HeldMessageEmailLink, HeldMessageReviewerNotice
│   ├── __init__.py                     export new models
│   ├── streams.py                      review_policy, two group settings, classifier fields, trusted_senders_group
│   ├── realms.py                       enable_message_review, default classifier, message_review_enabled()
│   ├── users.py                        two notification settings, last_review_digest_at
│   ├── messages.py                     Attachment.held_messages
│   └── realm_audit_logs.py             new AuditLogEventType values
├── migrations/                       + five migrations (data-model.md §12)
├── lib/
│   ├── message_review.py             + hold predicate, access functions, capabilities, serializers, reviewer-set helper
│   ├── message_review_classifier.py  + URL validation, request/response handling, effective classifier
│   ├── message_review_email.py       + link creation/lookup, digest and waiting-email context
│   ├── attachments.py                  reviewer access; unclaimed query
│   ├── streams.py                      content-access rule for review settings; API fields; defaults
│   ├── events.py, event_types.py, event_schema.py   register state and new events
│   ├── exceptions.py                   new ErrorCode values and error classes
│   ├── export.py, import_realm.py      table classification; field remapping
│   ├── onboarding_steps.py             intro_message_review_banner
│   └── push_notifications.py           review-queue push
├── actions/
│   ├── held_messages.py              + do_hold_messages_for_review, edit, withdraw, claim, release, hand_off,
│   │                                   do_approve_held_message, do_reject_held_message, expiry, retention, trust
│   ├── message_send.py                 held_for_review on SendMessageRequest; diversion in do_send_messages; SentMessageResult
│   ├── message_edit.py                 FR-017 checks in check_update_message
│   ├── scheduled_messages.py           handle held result
│   ├── streams.py                      setting changes, audit, archive → reject pending items
│   ├── user_groups.py, users.py        queue release_ineligible_review_claims; deactivation cleanup
│   └── realm_settings.py               default classifier
├── views/
│   ├── held_messages.py              + sender, reviewer, bulk, claims endpoints
│   ├── held_message_email.py         + logged-out GET/POST action page
│   ├── message_send.py                 MESSAGE_HELD_FOR_REVIEW response
│   ├── streams.py                      new parameters; classifier test endpoint
│   └── realm.py                        default classifier; test endpoint
├── worker/
│   ├── message_review_classifier.py  + queue worker
│   └── deferred_work.py                release_ineligible_review_claims
├── management/commands/
│   ├── process_held_messages.py      + periodic loop (R-15)
│   └── change_realm_message_review.py + rollout switch per organization
├── openapi/zulip.yaml                  endpoints, fields, events
└── tests/
    ├── test_message_review.py                + hold predicate, send routes, sender edit/withdraw, FR-017
    ├── test_message_review_queue.py          + access, claims, hand-off, approve/trust/reject, bulk, concurrency, history
    ├── test_message_review_email_actions.py  + links, GET-is-inert, role limits, revocation, headers
    ├── test_message_review_classifier.py     + URL rules, verdict application, retry, test endpoint, rate limit
    ├── test_message_review_visibility.py     + SC-002 suite
    ├── test_message_review_jobs.py           + lapse, expiry, retention, emails, digest limits
    └── (existing) test_message_send, test_message_edit, test_scheduled_messages, test_email_mirror,
        test_subs, test_events, test_attachments, test_import_export, test_audit_log, test_openapi

analytics/
├── lib/counts.py                       held_messages::day, held_messages_resolved::day
├── views/stats.py                      chart data incl. median time to resolution
└── tests/

templates/zerver/
├── held_message_email_action.html    + confirmation / result / status page
└── emails/
    ├── held_message_waiting.{html,txt,subject.txt}        +
    └── held_messages_review_digest.{html,txt,subject.txt} +

zproject/
├── urls.py                             routes
├── default_settings.py                 MESSAGE_REVIEW_ENABLED, MAX_PENDING_HELD_MESSAGES_PER_USER, HELD_MESSAGE_EXPIRY_DAYS,
│                                       HELD_MESSAGE_REJECTED_RETENTION_DAYS, MESSAGE_REVIEW_CLASSIFIER_INTERNAL_HOSTS,
│                                       MESSAGE_REVIEW_CLASSIFIER_ALLOW_WITHOUT_PROXY, rate-limit rules
├── computed_settings.py                logging for the new command; queue
├── dev_settings.py, test_extra_settings.py
└── prod_settings_template.py           documented operator settings

web/
├── src/
│   ├── held_messages.ts              + sender-side state, feed rows, edit/withdraw, restore to compose
│   ├── review_queue_data.ts          + reviewer state, count, reviewer-ness computation
│   ├── review_queue_overlay_ui.ts    + overlay, actions, bulk, history, hand-off picker
│   ├── stream_edit.ts, stream_create.ts, stream_settings_components.ts, settings_components.ts,
│   │   stream_types.ts, stream_events.ts        Review section
│   ├── left_sidebar_navigation_area.ts, hashchange.ts, hash_parser.ts, overlays.ts   entry, count, #review-queue
│   ├── compose.ts / transmit.ts / echo.ts / message_list_view.ts                      held response and feed rendering
│   ├── message_edit.ts                 FR-017 client-side affordances
│   ├── server_events_dispatch.js, state_data.ts, server_event_types.ts               events and state
│   ├── settings_notifications.ts, settings_org.ts                                     user settings; default classifier
│   ├── onboarding_steps.ts             suggestion banner
│   └── stats/stats.ts                  chart
├── templates/
│   ├── review_queue_overlay.hbs, review_queue_item.hbs, held_message_status.hbs       +
│   ├── stream_settings/channel_review_settings.hbs                                    +
│   └── left_sidebar.hbs, stream_settings/channel_permissions.hbs
├── styles/                             review_queue.css +, small additions elsewhere
├── tests/                              held_messages.test.cjs, review_queue_data.test.cjs, dispatch.test.cjs, stream_*.test.cjs
└── e2e-tests/                          message-review.test.ts +

tools/
├── run-dev                             start process_held_messages
└── message-review-test-classifier    + sample classifier for manual and e2e tests

puppet/zulip/templates/supervisor/zulip-once.conf.template.erb   process_held_messages service
api_docs/                               unmerged.d/ZF-*.md changelog entries; sidebar_index.md; mobile-notifications.md
starlight_help/src/content/docs/        message-review.mdx, review-held-messages.mdx, messages-waiting-for-review.mdx +
docs/production/                        classifier destinations (deployment.md); settings
docs/subsystems/sending-messages.md     held-message branch of the send path
```

**Structure Decision**: The feature is built inside the existing Zulip
layout rather than as a separate package: models in `zerver/models/`,
pure/query helpers in `zerver/lib/`, state-changing functions in
`zerver/actions/`, endpoints in `zerver/views/`, background work in
`zerver/worker/` and `zerver/management/commands/`, web code in
`web/src/` + `web/templates/` + `web/styles/`, with tests beside existing
ones. This is the structure described in
`docs/subsystems/directory-structure.md` and used by the closest existing
analogue, scheduled messages (`zerver/models/scheduled_jobs.py`,
`zerver/actions/scheduled_messages.py`, `zerver/views/scheduled_messages.py`,
`web/src/scheduled_messages*.ts`).

## Security design summary

The spec's deviations from the PRD are all security decisions. This table
maps each to the mechanism that implements it, so `/speckit-tasks` can
generate a test for every row.

| Requirement | Mechanism | Where |
|---|---|---|
| Held content invisible to others (FR-010, SC-002) | Separate table; events only to sender and computed reviewer set; attachments gated; tables excluded from exports | R-01, R-12, R-21, `contracts/events.md` |
| No notifications before approval (FR-011) | No `Message`/`UserMessage` until approval | R-11 |
| Holding never accepts what sending would refuse (FR-007) | Predicate runs last in `check_message`; edits and approval re-run `check_message` | R-02, R-09 |
| Access checked on every view and action (FR-019) | `access_held_message_for_review` is the only accessor; no cached reviewer sets | R-05 |
| Nobody reviews their own message (FR-036) | Sender excluded inside the accessor and the reviewer-set helper; hand-off target check; email link check | R-05, R-07, R-14 |
| Decision applies to the version seen (FR-028, SC-006) | `expected_version` + row lock on every route incl. email and classifier | R-06 |
| Exactly one of simultaneous actions wins (FR-023) | `select_for_update` in a durable transaction | R-06 |
| Approve & trust cannot add to arbitrary groups (FR-031) | Allowed only for the server-created dedicated group or where the reviewer already has add-member permission; never role or anonymous groups; never by hand-off recipients; never adopt by name | R-10 |
| Hand-off gives limited, temporary access (FR-024, FR-025) | `claim_via_handoff` + content-access check; access ends with the claim | R-05, R-07 |
| Email links cannot be escalated (FR-047) | Role stored server-side per recipient; `action` in the URL is only a hint; tokens stored hashed | R-14 |
| Opening a link changes nothing (FR-048, SC-005) | GET is read-only; state changes only on CSRF-protected POST | R-14 |
| Links die with the right (FR-049) | Capabilities recomputed on GET and POST | R-14 |
| Link pages do not leak (FR-052) | `no-referrer`, `no-store`, no third-party or upload fetches, rate limit by IP | R-14 |
| Classifier cannot be used to reach internal services (FR-041, FR-042) | `OutgoingSession` through Smokescreen; no redirects; https unless operator-listed host; fail closed without proxy; body cap; plain-text preview; per-user rate limit on Test | R-13 |
| Classifier failure never delivers (FR-040) | Only a valid `approve` verdict for the current version on an unclaimed pending item delivers | R-13 |
| Private channels do not leak to an org-chosen classifier (FR-037) | Inheritance needs explicit confirmation by someone with content access | R-13 |
| Review settings on private channels need content access (FR-004) | Added to the content-access-required set in the channel update view | R-04 |
| Sender sees no reviewer data (FR-014) | Separate sender serializer and sender-only events | R-09 |
| Review cannot be bypassed by edit or move (FR-017) | Checks in `check_update_message` using the same predicate | R-18 |
| Audit without content (FR-053) | `extra_data` holds IDs, route, old/new setting values, classifier host only | R-08 |

## Implementation sequence

Ordered so that each commit passes tests and is safe to deploy alone
(`AGENTS.md` "Commit Discipline"). Until step 3 the switch cannot be turned
on; until the relevant step each capability is simply absent. This is the
input for `/speckit-tasks`, not a task list.

1. **Prep refactors (no behaviour change)**: make
   `SentMessageResult.message_id` handling explicit at all callers; extract
   the content-access check for channel settings so non-group settings can
   use it.
2. **Rollout switch and channel settings (backend + API docs)**: realm
   flag, server settings, `Stream` fields and both group settings with
   migrations, validation, audit entries, events, import/export.
3. **Hold and decide (US1 backend)**: models; hold predicate; diversion in
   send; sender and reviewer accessors; approve/reject; history; events;
   attachments; send response; FR-017; visibility test suite.
4. **Sender edit/withdraw, cap, outcome notices (US2 backend)**.
5. **Web app for US1/US2**: Review section in channel settings; held
   messages in the feed; minimal Review queue overlay with approve/reject;
   left sidebar entry and count. Help article for senders and
   administrators.
6. **Queue collaboration (US3)**: claims, lapse, release (incl. admin),
   hand-off, bulk; periodic command and supervisor/run-dev wiring; UI.
7. **Approve & trust (US4)**: dedicated group, permission rule, UI.
8. **Email (US5)**: user settings; link model; logged-out page; sender
   waiting email; reviewer digest; push; content-free variant.
9. **Classifier (US6)**: URL validation and settings; worker; verdict
   application; Test endpoints; organization default; UI; operator docs.
10. **Oversight (US7)**: expiry and retention jobs (if not already added in
    6), statistics and chart, onboarding suggestion, remaining help center
    and subsystem docs.

Each UI step ends with the `visual-test` skill and the checklist in
`.claude/rules/ui-testing.md`; the branch ends with the `/self-review`
skill before a PR is proposed.

## Risks and pre-mortem

| Risk | Mitigation |
|---|---|
| A send route is missed and delivers unreviewed | Single choke point in `do_send_messages`; `message_id` made optional so mypy flags every caller; tests per route (API, scheduled, reminder, email gateway, webhook, outgoing-webhook reply, embedded bot) |
| A message surface leaks held content | Held content is not in message tables; visibility suite enumerates surfaces; attachment branch is the only new read path and has its own tests |
| Hot-path regression on send | Early return when policy is `off`; query-count assertions in `test_message_send` unchanged for unreviewed channels |
| Claim or approval race | Row lock + durable transaction; tests that interleave two actors |
| Email link abuse or scanner pre-fetch | GET inert; role stored server-side; hashed tokens; tests for every action hint on every role |
| Classifier used for server-side request forgery | Proxy enforcement, no redirects, fail closed; tests with loopback, RFC 1918, link-local, redirect and IP-literal URLs |
| Pending attachments deleted by the weekly cleanup | `get_old_unclaimed_attachments` updated in the same commit that adds the relation, with a test |
| Migration on a large `zerver_stream` | Three-step nullable → batched backfill → not-null pattern; `./tools/test-migrations` |
| Feature needs to be reverted | Turning the switch off restores today's behaviour; pending items still expire; no existing table loses data on rollback of later commits |
| Legacy clients confused by the held response | Error text says the message was received and not to resend; cap of 20; documented in the API changelog |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution exists to violate. The entries below record gate G9
(`AGENTS.md` "When to Pause and Discuss") and the places where the design
is more complex than the simplest thing that could work.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Proceeding without the maintainer discussion that `AGENTS.md` asks for (security-sensitive code, migrations, new API design, several subsystems) | Planning instructions: nobody is available; decide and record | Stopping would produce no plan; every such decision is listed in research R-22 for review before merge |
| Separate `HeldMessage` table instead of a flag on `Message` | FR-010 / SC-002 need invisibility that does not depend on every query remembering a filter | A flag is less code up front but one forgotten query discloses held content |
| Dedicated `HeldMessageEmailLink` model instead of `Confirmation` | Per-recipient, per-role, revocable-by-entitlement, hashed tokens (FR-047–FR-049) | `Confirmation` stores keys in clear text and has no notion of role or of validity tied to current permissions |
| Both a queue worker and a periodic loop | Classifier calls must not block sends (10 s timeout); time-based rules (30 min, 15 min, 10 min, 30 s, 14 d, 30 d) need a clock | One mechanism cannot do both: a worker has no clock; a loop alone would add up to its interval to every classifier verdict |
| Two serializers for one entity | FR-014: sender must never receive reviewer fields | One serializer with a flag makes a leak a one-line mistake |
| Server setting plus per-organization flag | Scenario 7.5 names both "server or organization" | A server setting alone cannot stage the design-partner rollout |
