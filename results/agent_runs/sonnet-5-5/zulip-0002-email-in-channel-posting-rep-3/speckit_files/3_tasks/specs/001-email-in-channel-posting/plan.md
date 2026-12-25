# Implementation Plan: Email-In Channel Posting (Inbound Mail Gateway)

**Branch**: `001-email-in-channel-posting` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-email-in-channel-posting/spec.md`

## Summary

Extend Zulip's existing email gateway (`zerver/lib/email_mirror.py`,
`email_mirror_server.py`, the `email_mirror` queue worker) so that
people can post to channels by email *as themselves*, safely:

- A new per-channel inbound address (unguessable, regenerable, default
  off) stored on `Stream`. Sender identity comes from the `From`
  address **only if** upstream sender authentication evidence
  (RFC 8601 `Authentication-Results` from a trusted authserv-id) shows
  the domain authorized the message; permissions are the same as
  in-app posting (`access_stream_for_send_message`), checked at delivery.
- Reply addresses (`MissedMessageEmailAddress`) gain a configurable
  lifetime (default 90 days), a sender-must-match-user check, and
  invalidation on deactivation.
- Unmatched mail is rejected and audited, never routed to a catch-all
  channel; bounces go only to authenticated senders and are
  rate-limited; automated mail is dropped silently.
- Attachments/inline images reuse `upload_message_attachment` (same
  quotas and thumbnailing); remote images are fetched in a new
  background worker through the Smokescreen-backed `OutgoingSession`
  plus an application-level private-address guard.
- Channel settings UI shows/copies the address, toggles email-in and
  the external-sender opt-in, and regenerates the address.

## Technical Context

**Language/Version**: Python 3.12 (Django), TypeScript for the web app, Handlebars templates

**Primary Dependencies**: Django, aiosmtpd (existing `email_server`), RabbitMQ queue workers (`zerver/worker`), `requests` via `zerver/lib/outgoing_http.py` (Smokescreen proxy), pyvips thumbnailing (existing), Markdown converter (existing HTML→Markdown for email bodies). No new third-party dependency in this plan (see research R2 for DKIM, deferred).

**Storage**: PostgreSQL (new `Stream` columns, new `MissedMessageEmailAddress` index use; one migration), Redis (dedupe keys, rate limits), file/S3 upload backend (existing)

**Testing**: `./tools/test-backend` (`zerver/tests/test_email_mirror.py`, new `test_email_mirror_authentication.py`, `test_channel_email_in.py`, worker tests in `test_queue_worker.py`, OpenAPI tests via `test_openapi`), `./tools/test-js-with-node` for settings UI, `./tools/lint`

**Target Platform**: Linux server (Zulip Cloud and self-hosted), web app

**Project Type**: Web application (Django backend + TypeScript frontend, single repo)

**Performance Goals**: 95% of posts without remote images appear within 1 minute of gateway delivery (SC-009); SMTP-time checks stay O(1) DB lookups

**Constraints**: Remote fetch limited in size, time, redirects; no contact with non-public addresses; gateway never trusts `From` alone; no message bodies or full tokens in logs; same size/quota limits as in-app

**Scale/Scope**: Three Cloud design partners first, then self-hosted (Server 15.0); per-realm rate limit reuses `RATE_LIMITING_MIRROR_REALM_RULES`

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template (no ratified
principles), so the gates below are taken from the repository's
`AGENTS.md`, which is the binding project guidance.

| Gate (AGENTS.md) | Status | Notes |
|---|---|---|
| Understand → propose → implement → verify | PASS | Research (R1–R12) documents existing code reviewed |
| Backend tests with each change; ~98% coverage | PASS | Test plan in quickstart.md; every new branch gets a test |
| Minimal coherent commits | PASS | Suggested commit sequence in research R12 |
| API changes documented via double-entry changelog, feature level bump | PASS (planned) | contracts/rest-api.md; `zulip.yaml` + `api_docs/changelog.md` + `version.py` |
| Help center docs for user-facing change | PASS (planned) | New/updated article under `starlight_help/src/content/docs/` |
| Security-sensitive code → pause and discuss | **FLAG** | Sender authentication, SSRF guard, and bounce policy are security-sensitive; the plan records decisions but a maintainer should review before merge |
| DB migrations → pause and discuss | **FLAG** | One additive migration (nullable-safe defaults, no data rewrite); see data-model.md |
| No silent design/UX decisions | PASS | All deviations from the PRD are in spec Assumptions; UI choices listed in research R10 |

Post-design re-check: unchanged; the two FLAG items remain the only
items requiring maintainer sign-off. No complexity violations to
justify.

## Project Structure

### Documentation (this feature)

```text
specs/001-email-in-channel-posting/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── inbound-email.md     # Gateway behavior contract (SMTP/IMAP/worker)
│   ├── rest-api.md          # REST/event additions
│   └── settings.md          # Server settings & operator contract
└── tasks.md                 # Created later by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/
├── models/streams.py                    # Stream: email_in_* fields; token generation
├── models/scheduled_jobs.py             # MissedMessageEmailAddress: expiry helpers
├── migrations/08xx_stream_email_in.py   # additive migration
├── lib/email_mirror.py                  # route new-style addresses; reply checks; attribution
├── lib/email_mirror_helpers.py          # new address encode/decode
├── lib/email_mirror_auth.py             # NEW: sender-authentication evidence (Authentication-Results)
├── lib/email_mirror_bounce.py           # NEW: bounce policy, per-recipient rate limit
├── lib/email_mirror_images.py           # NEW: inline/remote image handling, URL safety guard
├── lib/email_mirror_server.py           # SMTP-time reject (generic response, audit log)
├── lib/streams.py, actions/streams.py   # enable/disable/regenerate actions + events
├── views/streams.py                     # PATCH fields, regenerate endpoint
├── worker/email_mirror.py               # unchanged contract; dedupe
├── worker/email_remote_images.py        # NEW: background remote image fetch
├── management/commands/                 # cleanup of expired reply addresses
├── openapi/zulip.yaml                   # API docs
├── tests/test_email_mirror.py (+ new test modules)
web/
├── src/stream_edit.ts, stream_settings_ui, stream_data/types
├── templates/stream_settings/           # address row, toggles, regenerate
└── tests/                               # node tests
api_docs/changelog.md, version.py
docs/production/email-gateway.md, docs/production/system-configuration.md
starlight_help/src/content/docs/        # channel email article(s)
zproject/default_settings.py, zproject/prod_settings_template.py
```

**Structure Decision**: Single Zulip repository; extend the existing
gateway modules and add small focused modules (`email_mirror_auth`,
`email_mirror_bounce`, `email_mirror_images`) rather than growing
`email_mirror.py` (already ~600 lines) further. New background work
uses the existing queue-worker framework.

## Complexity Tracking

No constitution violations requiring justification.
