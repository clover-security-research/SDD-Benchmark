# Implementation Plan: Message Review

**Branch**: `001-message-review` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-message-review/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Message Review lets a channel hold some senders' channel messages until a reviewer
approves them. A held message is stored in a **new `HeldMessage` table, not as a
`Message` row**. It becomes an ordinary `Message` only when it is approved, and then
only through the existing send pipeline (`check_message` → `do_send_messages`, with
`forged_timestamp` set to the original send time). Because of this, every existing
read path (feeds, search, unreads, *Inbox*, *Recent conversations*, `GET /messages`,
message events, mention/push/email notifications, digests, retention, exports) leaves
held content out with no changes to those paths. That is how the plan meets the
spec's central privacy requirement (FR-010, FR-036, SC-002), and it copies the proven
`ScheduledMessage` pattern (`zerver/models/scheduled_jobs.py`,
`zerver/actions/scheduled_messages.py`, `web/src/scheduled_messages_feed_ui.ts`).

Around that core, the plan adds:

- New **channel settings**: `message_review_policy`, plus the group permission
  settings `can_review_messages_group` and `can_skip_message_review_group`, and a
  classifier mode.
- A **review queue** state machine. Claim, release, lapse, hand-off and resolve all
  run under `SELECT … FOR UPDATE` and carry a version number, so exactly one
  transition out of `pending` can succeed.
- **Per-recipient, role-bound one-click links**: 256-bit tokens stored as hashes, and
  a confirmation step on POST.
- An optional **organization classifier**, called from a queue worker through
  `OutgoingSession` (Smokescreen).
- A supervisor-run `process_held_messages` loop for claim lapse, expiry, classifier
  retries and reviewer/sender emails, plus a daily cron that purges rejected content.
- **Two new event types**, `held_messages` (sent to the sender) and `review_queue`
  (sent to reviewers), each carrying only what its audience may see.
- Audit-log entries, analytics `CountStat`s, user notification settings, web-app UI
  (channel settings, feed label, Review queue view, left-sidebar entry), email
  templates, API documentation with a changelog entry, and help center pages.

## Technical Context

**Language/Version**: Python 3.12 for the backend (Django); TypeScript plus Handlebars templates for the web app. The repo targets Zulip 14.0-dev at API feature level 526; the new level is assigned by `tools/merge-api-changelogs`.

**Primary Dependencies**: Django ORM and migrations; Zulip's event system (`send_event_on_commit`, Tornado, `zerver/lib/event_types.py`); RabbitMQ queue workers (`zerver/worker/`); `zerver/lib/outgoing_http.OutgoingSession` (Smokescreen proxy); the Markdown processor (`zerver/lib/markdown`); the group-permission framework (`GroupPermissionSetting`, `zerver/lib/user_groups.py`); the email system (`zerver/lib/send_email.py`, `templates/zerver/emails/`); push notifications (`zerver/lib/push_notifications.py`); analytics (`analytics/lib/counts.py`); jQuery, Handlebars and Zod in the web app.

**Storage**: PostgreSQL. New tables: `zerver_heldmessage`, `zerver_heldmessageevent`, `zerver_heldmessageactiontoken`, `zerver_reviewernotificationstate`, and the M2M `zerver_attachment_held_messages`. New columns go on `zerver_stream`, `zerver_realm` and the user notification settings (`UserBaseSettings`). The data migration for existing channels has no downtime: `off` is the default and the review group is copied from `can_administer_channel_group`.

**Testing**: `./tools/test-backend` (Django `ZulipTestCase`; new modules `zerver/tests/test_message_review*.py`; OpenAPI validation through `zerver/openapi/test_curl_examples.py` and `zerver.tests.test_openapi`; event schema checks through `zerver.tests.test_events`); `./tools/test-js-with-node` (new `web/tests/held_messages*.test.cjs` and `web/tests/review_queue*.test.cjs`); `./tools/lint` (mypy, tsc, eslint, ruff, stylelint); Puppeteer tests for the end-to-end web flows; the `visual-test` skill for UI checks.

**Target Platform**: Linux server, both self-hosted and Zulip Cloud; the web app in current desktop and mobile browsers. Mobile (Flutter) uses the same API and ships separately (spec Assumptions).

**Project Type**: Web service with a web client, plus a public REST/events API (single monorepo).

**Performance Goals**: No measurable change for channels with review `off`. The send path only adds a check of a field already loaded on `Stream`. For held sends, the extra cost is one Markdown render (already done for normal sends) and one `HeldMessage` insert. Queue listing uses an index on `(realm_id, state, stream_id, date_sent)` and is bounded by pagination (oldest first, 100 per page). Bulk resolve handles at most 50 items. The `process_held_messages` loop wakes every 60 s and uses indexed queries (`state=pending` partial indexes).

**Constraints**: Hard privacy invariant: held content never reaches anyone except the sender and the item's reviewers (FR-010/FR-028). Exactly one transition out of `pending` (FR-023, SC-010). Classifier calls have a 10 s timeout, go through Smokescreen, and retry once after 30 s. Claims lapse after 30 minutes and items expire after 14 days. Reviewer emails go out at most once per 10 minutes. One-click tokens are at least 256 bits. Bulk resolve is capped at 50. A sender may have at most 20 pending items by default (a server setting).

**Scale/Scope**: Organizations of up to roughly 100k users and channels with high message rates. Pending items per realm are expected in the hundreds, and at most 20 per sender. Code size: about 10 new backend modules, about 8 new web modules, 4 email templates, 2 Jinja pages, around 12 API endpoints, 2 event types, and help center docs.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template. Its
placeholders define no principles. The project's actual governing rules are in
`AGENTS.md` (imported by `.claude/CLAUDE.md`) and `.claude/rules/*.md`, so those are
used as the constitution for this gate.

| Gate (source) | Status | How the plan satisfies it |
|---|---|---|
| Understand before coding; follow existing patterns (AGENTS.md "Understand before coding", "Be consistent with existing code") | PASS | The design is modeled on `ScheduledMessage` (storage, feed display, delivery through `check_message`), the existing channel group-permission settings, `Confirmation`-style links, `OutgoingSession`, `LoggingCountStat`, and `RealmAuditLog`. See research.md R1–R20. |
| Commit discipline: minimal coherent commits that each pass tests (AGENTS.md "Commit Discipline") | PASS (planned) | The Project Structure section defines layered slices: models/migrations, then settings, then hold-on-send, and so on. Each slice ships with its own tests. `tasks.md` (next step) must keep this ordering. |
| Testing: ~98% backend coverage; tests in the same commit (AGENTS.md "Testing Requirements", `.claude/rules/testing.md`) | PASS (planned) | Every endpoint, state transition, race and visibility path has a backend test (quickstart.md). Node tests cover the new web modules. `test_events` covers the new event schemas. |
| API changes documented with the double-entry changelog (`.claude/rules/api-changelog.md`) | PASS (planned) | `zerver/openapi/zulip.yaml` plus `api_docs/unmerged.d/ZF-*.md` through `tools/create-api-changelog`. `API_FEATURE_LEVEL` is never edited by hand. See contracts/rest-api.md. |
| Help center updated for user-facing changes (AGENTS.md "Help Center Documentation") | PASS (planned) | A new `starlight_help/src/content/docs/message-review.mdx` and updates to `channel-permissions.mdx` and `moderating-open-organizations.mdx`. A production docs note covers Smokescreen `allow_addresses` for internal classifiers (FR-047). |
| "When to Pause and Discuss": security-sensitive code, DB migrations, multi-subsystem changes, API design (AGENTS.md) | JUSTIFIED (see Complexity Tracking) | Nobody is available to discuss, as the user instructed. The decisions are recorded in research.md, and the spec's "Decisions that refine the PRD" are adopted as-is. They must be confirmed with maintainers before any PR. |
| Don't make UX decisions silently (AGENTS.md "What Not To Do") | PASS | Each UI choice not fixed by the spec is listed in research.md (R16, R18) as a decision to confirm. |

**Post-design re-check (after Phase 1)**: PASS. The data model, contracts and
quickstart add no violations beyond those already justified. No unresolved
`NEEDS CLARIFICATION` remain (research.md).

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
│   ├── classifier.md
│   └── one-click-links-and-notifications.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── held_messages.py          # NEW: HeldMessage, HeldMessageEvent, HeldMessageActionToken,
│   │                             #      ReviewerNotificationState, enums
│   ├── __init__.py               # export new models
│   ├── streams.py                # + message_review_policy, can_review_messages_group,
│   │                             #   can_skip_message_review_group, message_review_trusted_senders_group,
│   │                             #   message_review_classifier_mode/_url; StreamMessageReviewPolicyEnum
│   ├── realms.py                 # + message_review_classifier_url
│   ├── users.py                  # + enable_review_queue_{push,email}_notifications (UserBaseSettings)
│   ├── messages.py               # Attachment.held_messages M2M; is_claimed() includes held
│   └── realm_audit_logs.py       # + HELD_MESSAGE_* event types (11xx range)
├── migrations/                   # NEW: schema migration + data migration (review group copy)
├── lib/
│   ├── message_review.py         # NEW: policy evaluation (should_hold_message), reviewer/access
│   │                             #      checks (FR-006/FR-028), serialization, mention extraction
│   ├── message_review_classifier.py # NEW: payload build, OutgoingSession call, verdict parsing
│   ├── streams.py                # permission helpers; stream_to_dict fields
│   ├── attachments.py            # held-message attachment access + cleanup exclusions
│   ├── event_types.py            # held_messages / review_queue event models
│   ├── events.py                 # fetch_initial_state_data + apply_event
│   ├── export.py                 # export HeldMessage* (realm export only)
│   └── retention.py              # exclude held-referenced attachments
├── actions/
│   ├── message_review.py         # NEW: do_hold_message, do_edit_held_message, do_withdraw,
│   │                             #      do_claim/release/lapse/hand_off, do_resolve_held_message,
│   │                             #      do_bulk_resolve, do_apply_classifier_verdict, auto-reject
│   ├── message_send.py           # branch in send path after permission checks (FR-008/009)
│   ├── streams.py                # review settings changes + audit + events; archive → auto-reject
│   ├── users.py                  # deactivate → auto-reject; role change → claim release
│   ├── user_groups.py            # membership change → claim release sweep trigger
│   └── realm_settings.py         # classifier URL setting
├── views/
│   ├── message_send.py           # held response shape
│   ├── message_review.py         # NEW: /held_messages*, /review_queue* endpoints, classifier test
│   └── message_review_links.py   # NEW: unauthenticated one-click link GET/POST pages
├── worker/
│   └── message_review_classifier.py # NEW: queue worker "message_review_classifier"
├── management/commands/
│   ├── process_held_messages.py  # NEW: supervisor loop (lapse, expiry, retries, emails, pushes)
│   └── purge_held_message_content.py # NEW: daily cron (30-day rejected-content purge)
├── openapi/zulip.yaml            # all new endpoints, params, events
└── tests/
    ├── test_message_review.py           # hold/approve/reject/visibility/races
    ├── test_message_review_settings.py  # channel/realm settings, audit, permissions
    ├── test_message_review_queue.py     # claim/hand-off/bulk/lapse
    ├── test_message_review_classifier.py
    ├── test_message_review_links.py     # one-click links
    └── test_message_review_notifications.py
templates/zerver/
├── emails/held_message_waiting.{subject.txt,txt,html}        # sender email
├── emails/review_queue_digest.{subject.txt,txt,html}         # reviewer email
└── message_review_action.html                                 # one-click confirmation page
zproject/
├── urls.py                       # rest_path entries + one-click routes
├── default_settings.py           # MAX_PENDING_HELD_MESSAGES_PER_USER,
│                                 #   MESSAGE_REVIEW_ENABLED_REALM_SUBDOMAINS
└── computed_settings.py          # queue registration if needed
puppet/zulip/
├── templates/supervisor/zulip-once.conf.template.erb  # process_held_messages program
└── manifests/app_frontend_once.pp                     # zulip::cron purge-held-message-content
analytics/lib/counts.py           # LoggingCountStats for held/resolved
web/src/
├── held_messages.ts              # NEW: sender's pending items state (from register + events)
├── held_messages_feed_ui.ts      # NEW: render "Waiting for review"/"In review" in conversation
├── review_queue.ts               # NEW: reviewer-side data model, counts
├── review_queue_ui.ts            # NEW: Review queue view (list, claim, resolve, hand-off, bulk)
├── stream_settings_*.ts          # Review section in channel permissions
├── left_sidebar_navigation_area.ts # Review queue entry + live count
├── echo.ts                       # skip local echo when sender will be held; handle held response
├── server_events_dispatch.js     # dispatch held_messages / review_queue events
├── settings_config.ts / settings_notifications.ts # reviewer notification settings
└── state_data.ts / *_types.ts    # Zod schemas for new register fields
web/templates/                    # held_message_feed.hbs, review_queue*.hbs, stream settings review section
web/styles/                       # review queue + held label styles
web/tests/                        # held_messages*.test.cjs, review_queue*.test.cjs
web/e2e-tests/message_review.test.ts # Puppeteer end-to-end
starlight_help/src/content/docs/message-review.mdx (+ channel-permissions.mdx, moderating-open-organizations.mdx)
docs/production/deployment.md     # allowing an internal classifier address via [http_proxy] allow_addresses
api_docs/unmerged.d/ZF-*.md        # API changelog
```

**Structure Decision**: Zulip is a single monorepo. The backend lives in `zerver/`
(models / lib / actions / views / worker / management) and the web app in `web/`.
The new code follows that layout exactly: a `message_review` module in each backend
layer, plus web modules named after the existing `scheduled_messages*` modules. No
new top-level directories or projects.

Suggested commit and PR slices, each self-contained and tested:

1. Models and migrations, including the attachment M2M.
2. Channel and realm review settings, with API, audit log and events.
3. Holding on send, visibility for the sender, approve/reject/expire, and the queue
   API with claim, lapse and races. This is the MVP: US1 and US2.
4. Sender edit and withdraw, and the sender email (US3).
5. Hand-off and bulk actions (US4).
6. Approve & trust (US5).
7. Reviewer notifications and one-click links (US6).
8. Classifier (US7).
9. Mention display (US8).
10. Audit history, analytics and retention (US9).

The web UI for each slice comes in a separate commit right after its backend
commit, and help center docs land with the UI. FR-045, the open sign-up suggestion,
is its own small slice.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Proceeding with security-sensitive design, DB migrations and multi-subsystem changes without a maintainer discussion (AGENTS.md "When to Pause and Discuss") | The user said nobody is available and asked for every decision to be made and recorded | Stopping would block the Spec Kit pipeline. Instead, each decision is recorded in research.md with alternatives, so maintainers can review it before implementation lands. |
| New supervisor-run loop (`process_held_messages`) next to a new queue worker | Claim lapse, expiry, classifier retry after 30 s, and email throttling are all time-based. Zulip queue workers have no delayed delivery | Computing state lazily at read time can't push live "lapsed" events to senders (FR-011, US3 AS4). A Celery-style scheduler isn't used in Zulip. `deliver_scheduled_messages` is the established precedent. |
| Separate `HeldMessage` table instead of a flag on `Message` | Guarantees FR-010 by construction | A flag on `Message`/`UserMessage` would need a filter on every read path: search, narrow, unreads, Inbox, Recent, events, notifications, digests, exports, retention and soft-deactivation catch-up. Missing any one of them leaks content, and SC-002 requires zero leaks. |
| New token model rather than `confirmation.Confirmation` | FR-037 requires at least 256-bit secrets bound to a recipient and a role | `Confirmation.confirmation_key` is 120 bits (`generate_key` uses `secrets.token_bytes(15)`), is stored in plaintext, and has no role or recipient binding. |
