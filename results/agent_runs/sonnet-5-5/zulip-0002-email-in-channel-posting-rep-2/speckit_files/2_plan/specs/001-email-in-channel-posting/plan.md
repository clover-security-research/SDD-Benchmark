# Implementation Plan: Email-In Channel Posting

**Branch**: `001-email-in-channel-posting` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-email-in-channel-posting/spec.md`

## Summary

Extend Zulip's existing email gateway (`zerver/lib/email_mirror.py`,
`email_mirror_server.py`, the `email_mirror` queue worker) so that mail to a
per-channel inbound address is posted **as the verified sender**, instead of as
the fixed `ChannelEmailAddress.sender` (today: the creator or the email gateway
bot). The approach, detailed in [research.md](./research.md):

- A new per-channel address model with a regenerable secret token and an
  enabled flag (existing per-user `ChannelEmailAddress` rows keep working).
- Sender verification from the `Authentication-Results` header written by the
  operator's trusted MTA (SPF/DKIM/DMARC), never from `From` alone; reply-token
  mail is verified by the token's binding to the user.
- Reuse of the existing missed-message reply path, extended with expiry and
  an access re-check, with tokens for notifications about any channel message.
- Remote images fetched in a new background queue worker through the existing
  `OutgoingSession`/Smokescreen proxy plus an explicit public-IP check,
  then fed into the existing upload and thumbnail pipeline.
- Failure notices to verified senders only, via the existing email-sending
  queue, rate-limited; unmatched mail recorded in an admin-only table and
  audit log; Message-ID deduplication; 7-day raw-MIME retention.

## Technical Context

**Language/Version**: Python 3.12+ (Django, mypy-strict), TypeScript for the channel settings UI

**Primary Dependencies**: Django ORM, `aiosmtpd` (existing SMTP receiver), `email` stdlib, `markdownify`/`lxml` HTML conversion already used by `extract_html_body`, `requests` via `zerver.lib.outgoing_http.OutgoingSession`, `pyvips` (existing thumbnailing), RabbitMQ queues, Handlebars templates

**Storage**: PostgreSQL (new tables/columns via Django migration); raw MIME in a file/queue-adjacent store readable only by the server user, pruned by a cron job

**Testing**: `./tools/test-backend` (`zerver.tests.test_email_mirror`, new `test_email_in_*` modules), `./tools/test-js-with-node` for settings UI, `./tools/lint`

**Target Platform**: Linux server (Zulip Server 15.0 + Zulip Cloud)

**Project Type**: Web application (Django backend + TypeScript web client + public REST API)

**Performance Goals**: post visible within 60 s for 95% of mail (SC-001); SMTP `RCPT`/`DATA` path stays O(1) DB lookups, with image fetching off the request path (FR-024/025)

**Constraints**: no SSRF (SC-006); no secrets or bodies in logs (FR-028); no backscatter (FR-020); identical permission checks to in-app posting (FR-011)

**Scale/Scope**: realm-level rate limits (existing `RATE_LIMITING_MIRROR_REALM_RULES`) plus new per-sender rules; ~1 new model each for address, inbound record, unmatched mail; 1 migration set

All items resolved in [research.md](./research.md); no `NEEDS CLARIFICATION` remain.

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so there are
no ratified project-specific gates. The binding project rules are therefore
`AGENTS.md` and `.claude/rules/*`, and the gates applied are:

| Gate (source) | Status |
|---|---|
| Understand existing code first; reuse email mirror, upload, thumbnail, rate-limit (AGENTS.md) | Pass: reuse documented in research.md |
| Minimal coherent commits, tests in same commit (AGENTS.md) | Pass: commit ordering in research.md §Commit plan |
| API changes documented via double-entry changelog + `API_FEATURE_LEVEL` bump (`.claude/rules/api-changelog.md`) | Pass: see [contracts/rest-api.md](./contracts/rest-api.md) |
| Help-center docs updated for user-facing change | Pass (planned) |
| Pause for discussion on migrations / security-sensitive code (AGENTS.md "When to Pause") | **Flagged**: both apply. No one is available, so the decision is recorded in research.md and the migration is additive-only (new tables, no backfill, no locks on large tables). Needs maintainer review. |
| Tests: ~98% backend coverage, no bypass of permissions | Pass (planned) |

Post-design re-check: unchanged. No complexity violations to justify.

## Project Structure

### Documentation (this feature)

```text
specs/001-email-in-channel-posting/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   └── inbound-mail.md
└── tasks.md             # Created later by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/
├── models/streams.py                    # ChannelInboundAddress
├── models/scheduled_jobs.py             # MissedMessageEmailAddress: expiry helpers
├── models/email_in.py                   # InboundEmailRecord, UnmatchedInboundEmail
├── migrations/08xx_email_in_*.py        # additive tables
├── lib/email_mirror.py                  # route, verify, attribute, notify
├── lib/email_in_sender_verification.py  # Authentication-Results parsing
├── lib/email_in_images.py               # public-host-only image fetcher
├── lib/email_mirror_server.py           # reject unverified at RCPT/DATA where possible
├── lib/email_mirror_helpers.py          # address encode/decode for channel token
├── actions/channel_inbound_address.py   # enable/disable/regenerate + audit log
├── views/streams.py                     # GET/PATCH/POST inbound-address endpoints
├── worker/email_in_images.py            # new queue: remote image fetch + rewrite
├── worker/email_mirror.py               # carry raw-MIME retention, failure notices
├── management/commands/                 # prune_inbound_email, list_unmatched_email
├── openapi/zulip.yaml, openapi/python_examples.py
└── tests/test_email_mirror.py, test_email_in_*.py
zproject/default_settings.py, computed_settings.py   # instance settings, rate rules
web/src/stream_edit.ts, web/templates/stream_settings/*.hbs
starlight_help/src/content/docs/message-a-channel-by-email.mdx   # update
api_docs/changelog.md, version.py
puppet/zulip/.../cron.d                              # retention prune job
```

**Structure Decision**: Single Django monorepo; add focused library modules next to
`email_mirror.py` rather than growing it, and a new queue worker for network I/O.

## Complexity Tracking

No constitution violations. The one structural cost, a separate per-channel
address model alongside `ChannelEmailAddress`, is justified in research.md R1.
