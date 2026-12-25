# Implementation Plan: Message Review

**Branch**: `001-message-review` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-message-review/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Channels get a review policy (`off`, `guests`, `new_members`, `everyone`). A channel message
from a sender the policy covers is **held**: stored outside the message tables, visible only
to its sender and the people entitled to review it, and delivered as an ordinary message only
when approved. Reviewers work one queue across channels with claims, hand-off and bulk actions,
can approve, approve & trust or reject from the web app or from per-recipient email links, and
an organization's own classifier can decide first.

Technical approach, from [research.md](./research.md):

- **Held messages are a new table, not `Message` rows** (R-1), so every existing surface that
  reads messages cannot show them. Delivery on approval re-runs `check_message` and
  `do_send_messages`, the way scheduled messages are sent (R-7).
- **The hold decision is made in `check_message` after all existing checks and enforced in
  `do_send_messages`** (R-2), the two functions every user-originated send passes through, so
  API, scheduled, email-gateway and bot sends are all covered and none can bypass it.
- **One module owns entitlement** (`zerver/lib/message_review.py`, R-5). REST endpoints, bulk
  actions, email links, the classifier, event recipients and attachment access all call it.
- **State changes lock the held-message row; approval delivers in the same transaction; an
  approval names the version it saw** (R-6).
- **Review groups reuse the channel group-permission framework** (R-4); **Approve & trust**
  only ever adds to a group that confers nothing else (R-11).
- **Email links are per recipient, role fixed server-side, hashed at rest, and act only on a
  confirmed POST** (R-15). **Classifier calls go through the server's outgoing proxy with no
  redirects** (R-14).

## Technical Context

**Language/Version**: Python ≥ 3.10 (server); TypeScript 6 and Handlebars (web app); Jinja2 (server-rendered pages and emails)

**Primary Dependencies**: Django 5.2, pydantic (`@typed_endpoint`, event models), Tornado (event delivery), RabbitMQ queue workers, `requests` via `OutgoingSession` (Smokescreen proxy), jQuery (web app). No new third-party dependency.

**Storage**: PostgreSQL through the Django ORM: three new tables (`HeldMessage`, `HeldMessageHistory`, `HeldMessageActionLink`), new columns on `Stream`, `Realm`, `UserBaseSettings`/`UserProfile`, and a new `Attachment` many-to-many relation; see [data-model.md](./data-model.md). File storage unchanged (existing upload backends).

**Testing**: `./tools/test-backend` (Django test cases, `zerver/tests/`), `./tools/test-js-with-node` (`web/tests/`), `./tools/test-api` and OpenAPI validation, `./tools/lint` (includes mypy and TypeScript checks), Puppeteer visual checks (`visual-test` skill)

**Target Platform**: Zulip server on Linux (self-hosted and Zulip Cloud); web app in current browsers; server-rendered email action pages usable on phone browsers. Mobile clients are a separate repository and consume the documented API (spec A-1).

**Project Type**: Web application: Django backend and TypeScript frontend in one repository

**Performance Goals**: No additional database query when sending to a channel whose policy is `off` (SC-011); held label visible to the sender within 2 s and claim status within 5 s (SC-007); queue count correct within 5 s of any change (SC-008); classifier verdict or visible error within 60 s for ≥ 95% of held messages (SC-009)

**Constraints**: Zero disclosure of held content outside sender and entitled reviewers on any surface (SC-002); exactly-once delivery, and only of the approved version (SC-003); no self-approval and no extra permission from trust (SC-004); classifier timeout 10 s with one retry after 30 s; outbound requests only through the existing proxy protections; server test coverage stays complete; every commit passes lint and tests on its own (`AGENTS.md`)

**Scale/Scope**: Organizations up to Zulip Cloud scale (tens of thousands of users, thousands of channels); at most 20 waiting messages per sender; bulk actions on at most 50 items; 58 functional requirements, 7 user stories; roughly 15 new server modules, 8 migrations, 12 new REST endpoints, 2 new event types, 2 server-rendered pages, 3 email templates, about 10 new web modules

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template and defines no
principles (research R-22). The gates below are therefore taken from the repository's binding
contributor guidance, `AGENTS.md`, and the rules it loads from `.claude/rules/`. Running
`/speckit-constitution` later may replace them.

| # | Gate (source in `AGENTS.md`) | Before research | After design | How the design meets it |
|---|------------------------------|-----------------|--------------|-------------------------|
| G1 | Understand before coding; follow existing patterns | PASS | PASS | Design follows `ScheduledMessage`, the stream group-setting framework, `OutgoingSession`, scheduled-message events and the supervisor job pattern; each is cited in [research.md](./research.md). |
| G2 | Easy to understand, hard to make dangerous mistakes; do not duplicate access control | PASS | PASS | Held content lives outside `Message` (R-1); one entitlement module (R-5); the hold cannot be skipped by any send path (R-2). |
| G3 | Commit discipline: minimal coherent commits, each passing tests, no regressions in between, moves separate from changes | PASS | PASS | See [Commit and delivery sequence](#commit-and-delivery-sequence): the feature is dark behind `MESSAGE_REVIEW_ENABLED` until complete, so each commit is deployable. |
| G4 | Tests: ~98% server coverage, tests in the same commit as the code | PASS | PASS | Test modules are listed under Project Structure; [quickstart.md](./quickstart.md) lists the commands. |
| G5 | API changes documented with the double-entry changelog; never edit `API_FEATURE_LEVEL` by hand | PASS | PASS | [contracts/](./contracts/) define the changes; R-17 specifies `tools/create-api-changelog`. |
| G6 | User-facing changes: help center updated; UI verified by the UI testing checklist | PASS | PASS | Help articles listed under Project Structure (FR-058); visual checks in quickstart. |
| G7 | No silent design or UX decisions; pause for security-sensitive code, migrations, unspecified API/data model, multi-subsystem changes | **PASS WITH FLAGS** | **PASS WITH FLAGS** | Nobody was available, as the invocation states. Every such decision is recorded in research.md and listed in [Items to confirm with maintainers](#items-to-confirm-with-maintainers). Justified in Complexity Tracking. |
| G8 | Do not weaken existing behaviour; pre-mortem | PASS | PASS | With the switch off, or policy `off`, the send path is unchanged (SC-011). Pre-mortem in [Risks](#risks-and-pre-mortem). |

No gate fails. G7 is the only one needing justification, in
[Complexity Tracking](#complexity-tracking).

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
│   ├── classifier-webhook.md
│   └── email-action-links.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

`(new)` marks files to create; the others are existing files to change.

```text
zerver/
├── models/
│   ├── held_messages.py                  (new) HeldMessage, HeldMessageHistory, HeldMessageActionLink
│   ├── streams.py                        review_policy, two group settings, trusted_senders_group, classifier fields
│   ├── realms.py                         default_review_classifier_url
│   ├── users.py                          reviewer notification settings
│   ├── messages.py                       Attachment.held_messages
│   ├── realm_audit_logs.py               HELD_MESSAGE_RESOLVED
│   └── __init__.py
├── migrations/                           (new) schema + back-fill of can_review_messages_group
├── lib/
│   ├── message_review.py                 (new) policy evaluation, entitlement, queue queries, serializers
│   ├── message_review_classifier.py      (new) payload, OutgoingSession call, verdict parsing, test request
│   ├── message_review_emails.py          (new) sender/reviewer emails, action-link issue and lookup
│   ├── message.py                        SendMessageRequest.review_required
│   ├── streams.py                        validation of review settings; content-access rule
│   ├── attachments.py                    reviewer access branch; unclaimed-attachment query
│   ├── events.py, event_types.py         held_messages / review_queue state and events
│   ├── exceptions.py                     new error codes
│   ├── push_notifications.py             review_queue push payload
│   ├── onboarding_steps.py               one-time suggestion (FR-055)
│   ├── export.py, import_realm.py        new tables
│   └── user_groups.py                    helper reuse for "group used elsewhere"
├── actions/
│   ├── message_review.py                 (new) hold, edit, withdraw, claim, release, hand off, approve,
│   │                                           approve & trust, reject, expire, purge
│   ├── message_send.py                   check_message / do_send_messages / SentMessageResult
│   ├── scheduled_messages.py             held outcome of a scheduled send
│   ├── streams.py                        review settings changes; auto-reject on archive; claim clean-up
│   ├── users.py                          auto-reject and claim clean-up on deactivation
│   ├── user_groups.py                    claim clean-up and queue events on membership change
│   └── uploads.py                        linking attachments to held messages
├── views/
│   ├── message_review.py                 (new) REST endpoints of contracts/rest-api.md
│   ├── message_review_links.py           (new) GET/POST /review/link/<token>
│   ├── message_send.py                   held response
│   ├── streams.py                        new settings; classifier endpoints
│   └── realm.py                          /realm/message_review
├── worker/
│   └── message_review_classifier.py      (new) queue worker
├── management/commands/
│   └── process_message_review.py         (new) lapse, emails/pushes, expiry, purge
├── openapi/zulip.yaml                    endpoints, events, changed objects
└── tests/
    ├── test_message_review.py            (new) hold, edit, withdraw, claims, hand-off, resolve, bulk, trust
    ├── test_message_review_visibility.py (new) FR-011: every surface, for non-entitled users
    ├── test_message_review_email_links.py(new)
    ├── test_message_review_classifier.py (new)
    ├── test_message_review_settings.py   (new)
    └── test_events.py, test_message_send.py, test_scheduled_messages.py, test_upload.py,
        test_subs.py, test_import_export.py, test_push_notifications.py, test_migrations.py

analytics/lib/counts.py                   new LoggingCountStats (FR-057)
zproject/
├── default_settings.py, prod_settings_template.py   MESSAGE_REVIEW_* settings, rate-limit rule
├── urls.py                               REST routes and /review/link/<token>
└── computed_settings.py                  only if needed for the new queue
puppet/zulip/                             supervisor entry for process_message_review; queue worker list
templates/zerver/
├── emails/held_message_waiting.*         (new) sender email (html, txt, subject)
├── emails/review_queue_digest.*          (new) reviewer email
└── message_review/action_link.html       (new) confirmation / result page

web/
├── src/
│   ├── held_messages.ts                  (new) sender state; held rows in message lists
│   ├── review_queue_data.ts              (new)
│   ├── review_queue_ui.ts                (new) queue view, claim/hand-off/resolve/bulk, history
│   ├── echo.ts, transmit.ts, message_list_data.ts, message_edit.ts   held responses and rows
│   ├── left_sidebar_navigation_area.ts   Review queue entry with live count
│   ├── stream_edit.ts, stream_settings_components.ts, stream_types.ts, sub_store.ts   Review section
│   ├── settings_notifications.ts, settings_config.ts                 reviewer notification settings
│   ├── server_events_dispatch.ts, server_event_types.ts, state_data.ts
│   └── hashchange.ts, hash_util.ts       #review route
├── templates/                            (new) review queue, held row label, settings section, modals
├── styles/                               (new) review_queue.css
└── tests/                                (new) held_messages.test.cjs, review_queue.test.cjs; dispatch tests

api_docs/unmerged.d/ZF-*.md               (new, via tools/create-api-changelog)
starlight_help/src/content/docs/          (new) message-review.mdx, review-messages.mdx,
                                                configure-message-review.mdx; links from
                                                moderating-open-organizations.mdx, channel-posting-policy.mdx
docs/subsystems/sending-messages.md       where the hold happens
docs/production/                          approving an internal classifier destination (http_proxy allow-list)
```

**Structure Decision**: The repository's existing layout for a web application is used
unchanged: Django models, `lib`, `actions`, `views`, `worker` and `tests` under `zerver/`;
TypeScript, templates, styles and tests under `web/`; settings and routes in `zproject/`. The
feature adds one module per layer named `message_review*` so that `git grep message_review`
finds all of it, and edits the shared send path only at `check_message` and
`do_send_messages`.

## Design overview

Full reasoning is in [research.md](./research.md); schema in [data-model.md](./data-model.md);
interfaces in [contracts/](./contracts/).

### Send path

```text
POST /messages │ scheduled │ email gateway │ webhooks │ bots
        └──────────────┬───────────────────────────────┘
                 check_message()            all existing checks first (unchanged, same errors)
                       │                    then: review_required = message_review_required(...)
                 do_send_messages()
            ┌──────────┴───────────┐
   review_required            not required
            │                       │
   do_hold_message()          Message row, events, notifications (unchanged)
   HeldMessage + history
   events: sender, reviewers
   classifier queue (if any)
```

### Security-relevant invariants

These are the properties the implementation and tests must hold. Each maps to requirements and
to a test module.

| # | Invariant | Requirements | Enforced by |
|---|-----------|--------------|-------------|
| I-1 | Held content appears only in `HeldMessage`, in events addressed by the entitlement module, and in emails/pages for the sender or an entitled reviewer | FR-011, FR-034, SC-002 | Separate table; `test_message_review_visibility.py` walks every surface as a non-entitled user |
| I-2 | Every read or action on a held message goes through `access_held_message_for_review` / `access_held_message_as_sender`; "not entitled" equals "not found" | FR-023 | Single module; views contain no own checks |
| I-3 | Review never lets through a message the sender could not post; approval re-checks | FR-009, FR-032 | Policy evaluated last in `check_message`; approval calls `check_message` again |
| I-4 | Approval delivers exactly once and only the version named | FR-031, FR-033, SC-003 | Row lock, `version`, delivery in the same transaction |
| I-5 | Nobody approves their own message (including through their bot or as their owner's bot) | FR-027, SC-004 | Check in the shared approve function, used by queue, bulk and email |
| I-6 | Trust adds a sender only to a group that grants nothing else, or with the actor's existing permission; never for hand-off claimers or role groups | FR-035, SC-004 | Conditions of research R-11, evaluated at action time |
| I-7 | Hand-off never gives held content to someone who could not read the channel, nor to the sender | FR-026 | Recipient checks; re-checked on each access |
| I-8 | Who can read held content is changed only by people who can already read the channel | FR-006 | Content-access requirement on review group, classifier, and policy `off`→on |
| I-9 | An email link has exactly the power stored for it on the server; a GET changes nothing | FR-049, FR-050 | Role on the link row; action in a CSRF-protected POST; token hashed at rest |
| I-10 | Email actions are attributed to the individual recipient | FR-053 | Actor = link recipient, `via = email` |
| I-11 | Classifier requests cannot reach internal destinations unless the server administrator allowed them; no redirects; failures never approve | FR-044, FR-045 | `OutgoingSession` + scheme check + `allow_redirects=False`; verdict parser defaults to error |
| I-12 | Classifier addresses and reasons are disclosed only to those entitled (configurers; reviewers for reasons) | FR-008, FR-018, FR-043 | Not in `API_FIELDS`, `/register` or events; sender serializer omits classifier data |
| I-13 | Attachments of a held message are readable only by the sender and entitled reviewers, and a reference grants nothing the sender did not have | FR-020 | Link only files passing `validate_attachment_request(sender, …)`; no public flags until approval |
| I-14 | The only ways to skip review for a covered sender are the two internal parameters of `check_message` | FR-005, FR-009 | Keyword-only parameters not reachable from request data; caller-audit test |

### Commit and delivery sequence

Each step is one or a few commits that pass lint and tests alone. The feature stays invisible
until `MESSAGE_REVIEW_ENABLED` is turned on, so no step makes Zulip worse on its own. This is
input for `/speckit-tasks`, ordered by the spec's priorities.

1. **Preparation (no behaviour change)**: settings and the `message_review_enabled` helper;
   any pure refactor of `SentMessageResult` callers needed for an optional `message_id`.
2. **Channel settings (Story 6, P1)**: `review_policy` and the two group settings with
   migrations, validation, events, audit log, API documentation; then the web settings UI.
3. **Hold and resolve (Story 1, P1)**: models; entitlement module; hold in the send path;
   sender and reviewer state and events; claim-and-resolve approve/reject; automatic rejection
   on deactivation and archive; rejection notice; attachments; export. Then the web held row,
   Review queue and sidebar entry.
4. **Sender control (Story 2, P2)**: edit, withdraw, versions, per-sender limit, status label,
   sender email.
5. **Team work (Story 3, P2)**: claims with lapse, release, hand-off, bulk, history view,
   clean-up hooks, periodic job.
6. **Email and push (Story 4, P3)**: action links and pages, reviewer email, reviewer push,
   notification settings.
7. **Trust (Story 5, P3)**: Approve & trust and the trusted-senders group.
8. **Classifier (Story 7, P4)**: settings endpoints, worker, Test, production documentation.
9. **Rollout**: statistics, onboarding suggestion, help center, changelog.

### Items to confirm with maintainers

`AGENTS.md` asks to pause for these; nobody was available, so each was decided and recorded,
and should be confirmed in review before or during implementation.

| Item | Decision taken | Where |
|------|----------------|-------|
| Spec decisions D-1 to D-7 that differ from the PRD | Planned as the spec requires; none reopened | spec.md Assumptions |
| Database migrations on `Stream` (large table) | Three-step add / back-fill / non-null pattern, batched | data-model.md §4 |
| Default review group is a copy of the channel's administrators, not a live reference | Copy, plus content-access requirement to turn review on | research R-4 |
| `POST /messages` success without `id` when held; `SentMessageResult.message_id` optional | As FR-010 requires; older clients covered by the spec's edge case | contracts/rest-api.md §1, research R-2 |
| New email-link table instead of the `confirmation` app | Dedicated table with hashed tokens and roles | research R-15 |
| Rollout switch as server settings rather than a `Realm` field | `MESSAGE_REVIEW_ENABLED` + `MESSAGE_REVIEW_BETA_REALMS` | research R-16 |
| Servers with the outgoing proxy turned off get no destination protection, as for all other outbound requests | Documented; no extra control added | research R-14 |
| Review group grants channel metadata access | Added to the metadata-access list | research R-4 |
| Audit log stores classifier addresses without user-info and query string | Redacted, since addresses may carry a secret | research R-14 |
| A bot is exempt only through its owner's rules, not by adding the bot itself to the skip-review group | As FR-005 states | research R-3 |

### Risks and pre-mortem

| What could go wrong | Prevention |
|---------------------|------------|
| A new send path or message surface is added later and ignores review | The hold sits in `check_message`/`do_send_messages`; held data is not in `Message`, so new surfaces are safe by default |
| A new caller passes `review_exempt` | Caller-audit test fails when the set of callers changes |
| A held message is delivered twice under concurrent approvals | Row lock and single transaction; concurrency test with two approvers |
| Approved message has an older `date_sent` than later messages and confuses clients | Accepted in spec A-14; uses the existing `forged_timestamp` path; noted in API documentation |
| Back-fill migration is slow on large installations | Batched, non-atomic, resumable; follows earlier group-setting migrations |
| Classifier outage fills the queue for people | By design (FR-044); error is visible to reviewers; worker is isolated on its own queue |
| Reviewer emails become a way to leak content | Content omitted where the organization forbids it; one link per recipient and item; links die on resolution |
| Trusted-senders group is later reused for another permission | Trust falls back to the normal "can add members" check when the group is used elsewhere (R-11) |
| Need to revert | Turning `MESSAGE_REVIEW_ENABLED` off stops holding at once; waiting items can still be resolved by a management command or expire; schema additions are inert |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| G7: security-sensitive design, migrations and API shape decided without the discussion `AGENTS.md` asks for | The planning step was run with nobody available and with the instruction to decide and record; the feature cannot be planned without these decisions | Stopping would leave no plan; instead every decision is recorded with alternatives in research.md and listed under "Items to confirm with maintainers" so review can overrule any of them before code is merged |
| Three new tables and a new queue worker rather than reusing `Message`, `Confirmation` and `deferred_work` | Isolation of unapproved content (I-1), link roles and hashed tokens (I-9), and isolation of slow outbound calls | Reuse would make the central promise depend on filters in every message query, put a stronger capability in a shared clear-text key table, and let a slow classifier delay unrelated deferred work (research R-1, R-15, R-13) |
