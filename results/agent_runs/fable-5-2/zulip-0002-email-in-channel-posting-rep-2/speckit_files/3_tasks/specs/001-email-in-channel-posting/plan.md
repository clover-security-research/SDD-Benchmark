# Implementation Plan: Email-In Channel Posting (Inbound Mail Gateway)

**Branch**: `001-email-in-channel-posting` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-email-in-channel-posting/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Extend Zulip's existing email mirror so that a person can email a channel
and have the message posted under their own account, reply by email to
channel-message notifications through a new address form, bring attachments
and images through, and so that administrators can manage a per-channel
address, an unverified-sender option and an organization catch-all channel.

Technical approach, from [research.md](research.md):

- Two new address shapes (`channel+<id>+<token>`, `reply+<token>`) are
  parsed inside the existing `EMAIL_GATEWAY_PATTERN` slot, ahead of the
  unchanged legacy parser, behind a server switch `EMAIL_IN_ENABLED` that is
  off by default.
- A post is attributed to a user only when the `From` header has exactly one
  address, that address belongs to exactly one active non-bot user of the
  channel's organization, and a `Authentication-Results` header from
  operator-designated infrastructure reports DMARC or strictly aligned DKIM
  pass for that domain. With default settings nothing is ever attributed.
- Attributed posts and replies go through `check_send_message` with no
  bypass flags, so email cannot do anything the user could not do in the
  app. The routing token only selects the channel.
- Reply addresses reuse `MissedMessageEmailAddress`; revocation deletes
  rows.
- The application server never fetches a URL taken from an email. Remote
  images stay links and are displayed through the existing Camo image
  proxy; catch-all posts disable previews.
- Unknown, mismatched and disabled addresses get one identical SMTP
  refusal. Failure notices go only to authenticated senders and name the
  channel only to users who can already see it.
- Intake stays the `aiosmtpd` server and the `email_mirror` queue; the
  queue event gains the peer address and envelope sender, taken from the
  SMTP session rather than from message headers.

## Technical Context

**Language/Version**: Python ≥ 3.10 (backend; `pyproject.toml`), TypeScript
(web app), Handlebars templates, Puppet (deployment)

**Primary Dependencies**: Django; `aiosmtpd` (SMTP intake); RabbitMQ queue
workers (`zerver/worker/`); `talon` and `markdownify`/BeautifulSoup (email
body extraction, already used by the mirror); Redis rate limiter
(`zerver/lib/rate_limiter.py`); go-camo image proxy. No new third-party
dependencies.

**Storage**: PostgreSQL through Django models (`zerver` app, migrations
from `0819`); Redis for rate-limit counters; the existing upload backend
(local or S3) for attachments

**Testing**: `./tools/test-backend` (Django test classes in `zerver/tests/`,
fixtures in `zerver/tests/fixtures/email/`), `./tools/test-js-with-node`,
`./tools/lint` (includes mypy and TypeScript checks), OpenAPI validation in
`zerver/tests/test_openapi.py`, Puppeteer visual checks through the
`visual-test` skill

**Target Platform**: Linux server (Zulip Cloud and self-hosted), web app in
current browsers

**Project Type**: Web application — Django backend and TypeScript frontend
in one repository

**Performance Goals**: 95% of accepted emails posted within one minute
(SC-002). `RCPT`-time validation stays a small constant number of indexed
queries. Each queue item stays within the worker's existing
`MAX_CONSUME_SECONDS = 5`, which holds because no network fetch happens
while processing.

**Constraints**: Server switch off ⇒ behavior identical to today's mirror
(FR-007). No outbound HTTP request from the application server caused by
email content (SC-005). No token, address or message body in logs, events,
channel objects or exports (FR-004, FR-046). ~98% backend test coverage
must be kept; `zerver/lib/email_mirror.py` currently has complete coverage.
Each commit must pass lint and tests on its own (AGENTS.md).

**Scale/Scope**: 48 functional requirements, 6 user stories. Roughly: 3 new
models and 3 new fields, 4 new endpoints and 3 changed ones, 7 server
settings, 6 rate-limit rules, 1 management command, 1 email template, 3 web
settings surfaces, 2 help-center articles and 1 production documentation
page. Rate-limit defaults: research R12; per-email limits:
[contracts/inbound-email.md](contracts/inbound-email.md).

No item remains marked NEEDS CLARIFICATION; all were resolved in
[research.md](research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template,
so it defines no principles. The gates below are taken from the
repository's binding contributor rules in `AGENTS.md` and `.claude/rules/`,
which is what this project uses in its place.

| Gate (source) | Status | How the plan meets it |
|---|---|---|
| Understand before coding (AGENTS.md "Understand before coding") | PASS | Existing mirror, intake server, worker, reply path, uploads, Camo and rate limiter were read; findings are in research.md. |
| Consistency with existing code; no duplicated access control (AGENTS.md "Understand the Code Style") | PASS | Posting uses `check_send_message`; address visibility reuses `access_stream_by_id` + `access_stream_for_send_message`; upload limits are factored into one shared helper rather than copied. |
| Minimal coherent commits; moves separate from changes (AGENTS.md "Commit Discipline") | PASS | Work is ordered as prep refactors, then one slice per user story (see "Commit ordering"). |
| Tests with every server change; ~98% coverage (AGENTS.md "Testing Requirements") | PASS | Each slice carries its tests; three suites map to SC-003, SC-004 and SC-005. |
| API changes documented with the double-entry changelog (`.claude/rules/api-changelog.md`) | PASS | Every endpoint and field in contracts/rest-api.md gets OpenAPI and `api_docs/unmerged.d/` entries. |
| User-facing changes update help center; UI changes are manually verified (AGENTS.md, `.claude/rules/ui-testing.md`) | PASS | Help-center and production docs are in scope (FR-048); UI verification is in quickstart.md. |
| No silent design or UX decisions (AGENTS.md "What Not To Do") | PASS with note | Nobody was available, so decisions were made and recorded in research.md; four are flagged "Needs human confirmation". |
| Pause for security-sensitive code, migrations, unspecified API/data model (AGENTS.md "When to Pause and Discuss") | PASS with note | This feature is all three. The plan cannot pause, so it records the items a maintainer must review before merge under "Review checkpoints" below. |
| Independently useful fixes go in separate PRs (AGENTS.md) | PASS | Two pre-existing issues are listed in research.md and kept out of the feature commits, except where the intake prep commit fixes one as a side effect. |

**Post-design re-check (after Phase 1)**: unchanged. The design adds no new
dependency, no new service and no new outbound-request path; it adds three
tables, which is justified in research R2 and R14. No violations to record
in Complexity Tracking.

### Review checkpoints (human decisions still owed)

1. The authentication acceptance rule and the trust settings (research R3).
2. Remote images as links displayed through Camo rather than fetched and
   re-uploaded (research R8).
3. Raw email stored in PostgreSQL, and the 90-day log retention (research
   R14).
4. The six spec assumptions that depart from the PRD (spec.md
   "Assumptions"), which the spec says must be confirmed before planning
   and which were not confirmed because nobody was available. The plan
   follows the spec.

## Project Structure

### Documentation (this feature)

```text
specs/001-email-in-channel-posting/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── rest-api.md
│   └── inbound-email.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
zerver/
├── lib/
│   ├── email_mirror.py              # routing, attribution, posting, notices, rate limiters
│   ├── email_mirror_helpers.py      # address grammar: encode/decode of new forms
│   ├── email_mirror_server.py       # RCPT-time checks; peer + envelope into queue event
│   ├── email_authentication.py      # NEW: Authentication-Results parsing and trust rule
│   ├── email_notifications.py       # Reply-To form for channel-message notifications
│   ├── markdown/from_html.py        # converter subclass for cid: images / no-link images
│   ├── upload/__init__.py           # shared size-limit + quota helper
│   ├── streams.py, subscription_info.py, events.py, export.py, import_realm.py
│   └── mention.py                   # helper to rewrite mentions to silent form
├── models/
│   ├── streams.py                   # Stream fields; ChannelInboundEmailAddress
│   ├── realms.py                    # email_in_catch_all_channel
│   └── inbound_email.py             # NEW: InboundEmailLog, InboundRawEmail
├── actions/
│   ├── streams.py                   # change email-in switches; regenerate address
│   ├── realm_settings.py            # catch-all channel
│   └── users.py / user_settings.py  # revoke reply addresses; call on deactivation
├── views/
│   ├── streams.py                   # address endpoints; PATCH parameters
│   ├── realm.py                     # catch-all parameter
│   └── user_settings.py, users.py   # reply-address revocation endpoints
├── worker/email_mirror.py           # pass peer/envelope to process_message
├── management/commands/
│   ├── email_mirror.py              # IMAP polling: mark events as polled
│   ├── send_to_email_mirror.py      # dev injection: recipient, peer, fixture
│   └── delete_old_inbound_emails.py # NEW: retention cleanup
├── migrations/                      # 0819+ (one per schema change)
├── openapi/zulip.yaml
└── tests/
    ├── test_email_mirror.py         # legacy behavior stays green; grammar tests
    ├── test_email_in.py             # NEW: attribution, permissions matrix, images, notices, catch-all
    ├── test_message_notification_emails.py
    ├── test_events.py, test_subs.py, test_realm.py, test_export.py
    └── fixtures/email/              # new fixtures

zproject/
├── default_settings.py              # EMAIL_IN_* settings; rate-limit rules
├── prod_settings_template.py        # documented operator settings
├── dev_settings.py, test_extra_settings.py
└── urls.py                          # new routes

templates/zerver/emails/             # NEW: email_in_failure_notice.{html,txt,subject.txt}

web/
├── src/
│   ├── stream_edit.ts, stream_settings_*.ts, stream_types.ts, sub_store.ts
│   ├── settings_account.ts          # reset reply addresses
│   ├── settings_org.ts              # catch-all channel picker
│   ├── user_profile.ts              # administrator revoke
│   ├── state_data.ts, server_events_dispatch.js
├── templates/stream_settings/, templates/settings/
└── tests/

puppet/zulip/manifests/app_frontend_base.pp   # zulip::cron for delete_old_inbound_emails

docs/production/email-gateway.md              # authentication setup, new settings, limits
docs/production/securing-your-zulip-server.md # trust model note
starlight_help/src/content/docs/
├── message-a-channel-by-email.mdx
└── using-zulip-via-email.mdx
api_docs/unmerged.d/                          # ZF-*.md changelog entries
```

**Structure Decision**: The feature lives inside the existing Zulip layout:
Django backend under `zerver/` and `zproject/`, web app under `web/`,
deployment under `puppet/`, documentation under `docs/`, `starlight_help/`
and `api_docs/`. No new top-level directory or package is introduced. The
only new backend modules are `zerver/lib/email_authentication.py`,
`zerver/models/inbound_email.py`, `zerver/tests/test_email_in.py` and one
management command; everything else extends files that already own the
behavior.

## Design notes for implementation

These bind the task breakdown; details and reasons are in research.md.

### Processing pipeline (worker)

```text
event {rcpt_to, msg_base64, peer?, mail_from?, polled?}
  → parse address (new forms only if EMAIL_IN_ENABLED, else legacy path)
  → loop/automation check            (drop; never post, never notify)
  → evaluate authentication          (trusted peer + trusted authserv-id)
  → resolve target                   (channel / reply token / catch-all realm)
  → choose identity                  (user | gateway | refuse)
  → sender-address rate limit
  → build body, uploads              (size limit + quota helper)
  → dedup insert + send              (one transaction)
  → log row (+ raw email)            (always, including refusals)
  → failure notice                   (only if authenticated and allowed)
```

### Security invariants (each needs a dedicated test)

1. No code path posts as a user from the `From` header without a trusted
   authentication result for that exact domain. (FR-009 to FR-011, SC-003)
2. User lookups are filtered by the resolved channel's realm. (FR-012)
3. Attributed posts and replies call `check_send_message` with no
   access-check bypass; a valid token for a private channel does not let a
   non-subscriber post. (FR-016, SC-004)
4. The channel id and token must match the same row; all failures share one
   exception and one SMTP reply; token comparison is constant-time.
   (FR-003)
5. The address endpoint requires both channel access and permission to
   post; tokens appear in no channel object, event, export or log. (FR-004,
   FR-046)
6. No `requests`/`OutgoingSession` call is reachable from email processing;
   the test suite patches the outgoing adapter to fail on any use. (FR-029,
   SC-005)
7. Peer address and envelope sender come from the SMTP session, never from
   `X-Peer`/`X-MailFrom`/`X-RcptTo` headers.
8. Failure notices are sent only to authenticated senders, never for
   automated or gateway-originated mail, and reveal the channel only to
   users with access. (FR-038 to FR-041)
9. Gateway-identity posts contain no effective mentions; catch-all posts
   also suppress previews and external notifications. (FR-017, FR-036)
10. With `EMAIL_IN_ENABLED = False`, the existing `test_email_mirror.py`
    suite passes unmodified. (FR-006, FR-007)

### Commit ordering

Prep commits that are no-op or independently valid, then one slice per user
story in priority order:

1. Intake: carry peer and envelope data in the queue event (no behavior
   change for legacy addresses).
2. Uploads: extract the size-limit and quota check into a shared helper
   used by the upload view (pure refactor).
3. Settings and models: `EMAIL_IN_*` settings, `Stream` fields,
   `ChannelInboundEmailAddress`, log models, with migrations.
4. US1: address grammar, authentication evaluation, attribution, posting,
   `RCPT` checks, rate limits, dedup, logging.
5. US2: `Reply-To` form, reply handling, revocation action and endpoints,
   deactivation hook.
6. US3: attachments through the shared helper, inline images, image
   reference limits.
7. US4: address and regenerate endpoints, `PATCH` parameters, events,
   OpenAPI, web channel settings.
8. US5: failure notice template, rules and rate limits.
9. US6: realm setting, realm identification, catch-all posting, web
   organization setting.
10. Retention command and cron; production and help-center documentation.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. Nothing to record.
