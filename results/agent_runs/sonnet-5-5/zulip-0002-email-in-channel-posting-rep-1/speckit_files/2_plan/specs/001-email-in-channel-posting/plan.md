# Implementation Plan: Email-In Channel Posting

**Branch**: `001-email-in-channel-posting` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-email-in-channel-posting/spec.md`

## Summary

Make email a first-class way to post: a mail to a channel's clean, shareable
inbound address (or a reply to a notification email) is posted **as the
sender**, but only when the receiving MTA's sender-authentication evidence
(`Authentication-Results`) shows the mail really came from that address.
The work extends the existing email mirror (`zerver/lib/email_mirror.py`,
`email_mirror_server.py`, the `email_mirror` queue worker) instead of
building a parallel gateway:

- a new per-channel `ChannelInboundEmailAddress` (routing secret + enabled
  flag) that identifies the channel only; authorization is always the
  authenticated sender's normal posting permission (`access_stream_for_send_message`);
- sender resolution in the recipient's realm, behind a server switch
  (`EMAIL_IN_SENDER_ATTRIBUTION_ENABLED`, default off) and a trust setting for
  the authserv-id;
- `MissedMessageEmailAddress` gains expiry (30 days) and a use limit, and
  reply addresses exist for every channel message notification;
- HTML-to-Markdown hardening, inline (`cid:`) images stored as uploads, and
  remote images fetched asynchronously by the thumbnail worker through
  `OutgoingSession` (Smokescreen) with additional in-app IP checks;
- rate-limited, authenticated-only error emails; an `EmailInboundAuditRecord`
  per outcome; 7-day operator-only raw-mail retention;
- a channel-settings UI, one REST endpoint pair, OpenAPI docs and help-center
  updates.

## Technical Context

**Language/Version**: Python 3.12 (Django, `zerver/`), TypeScript (`web/src/`), Handlebars templates

**Primary Dependencies**: Django ORM/migrations, `aiosmtpd` (existing `email_server`), stdlib `email`, existing HTML→Markdown code in `zerver/lib/email_mirror.py` (`extract_html_body`), `requests`-based `OutgoingSession` (Smokescreen), pyvips (thumbnails), RabbitMQ queues, Redis rate limiter (`RateLimitedObject`)

**Storage**: PostgreSQL (two new tables, one altered); local/S3 upload backend for attachments; raw-mail files under the existing server log/var area (operator-only)

**Testing**: `./tools/test-backend` (`zerver.tests.test_email_mirror`, `test_thumbnail`, `test_streams`, `test_openapi`), `./tools/test-js-with-node`, `./tools/lint`, `./tools/run-mypy`; 100% backend coverage convention

**Target Platform**: Zulip Server 15.0 (Linux), Zulip Cloud

**Project Type**: web-service (Django backend + web app frontend in one repo)

**Performance Goals**: Post visible ≤30 s after delivery for 95% of mail (SC-009); error email ≤2 min (SC-007); remote images never block the post (FR-023)

**Constraints**: Worker `MirrorWorker.MAX_CONSUME_SECONDS = 5` (so no network fetch in the mirror worker); no private-network egress (FR-022); no message bodies in audit records (FR-031); existing behaviour unchanged with the switch off (FR-028)

**Scale/Scope**: Per-sender, per-channel and per-realm rate limits; existing realm limit `RATE_LIMITING_MIRROR_REALM_RULES` retained; ~1 audit row per inbound mail

No NEEDS CLARIFICATION remain; decisions are in [research.md](./research.md).

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so the
governing principles are those in `AGENTS.md` / `.claude/rules/`.

| Gate | Status | Notes |
|---|---|---|
| Understand existing code/docs first | PASS | Existing mirror, `ChannelEmailAddress`, `MissedMessageEmailAddress`, thumbnail worker reviewed (see research.md) |
| Reuse existing patterns, minimal new machinery | PASS | Extends mirror intake/queue; reuses `access_stream_for_send_message`, `OutgoingSession`, `RateLimitedObject`, thumbnail queue |
| Same permissions as the app | PASS | Delivery-time `access_stream_for_send_message` for the resolved sender |
| Security-sensitive / migrations → pause and discuss | FLAGGED | Touches impersonation and SSRF surfaces and needs 2 migrations + 1 alter. Justified by the spec; recorded in Complexity Tracking so reviewers confirm before merge |
| Tests with every change, ~100% coverage | PASS | Per-commit tests planned (see Structure) |
| API changes via double-entry changelog; help center docs | PASS | `api_docs/changelog.md`, `zulip.yaml`, `starlight_help` updates planned |
| Minimal coherent commits | PASS | Ordering proposed in research.md §Commit sequence |

**Post-design re-check**: PASS. Design adds no catch-all routing, never trusts
the routing secret as authorization, and never falls back to the gateway bot.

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
│   ├── email-gateway.md
│   └── settings-and-events.md
├── checklists/requirements.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/models/streams.py                    # ChannelInboundEmailAddress
zerver/models/scheduled_jobs.py             # MissedMessageEmailAddress: expiry/limits
zerver/models/email_inbound.py (new)        # EmailInboundAuditRecord
zerver/migrations/08xx_*.py (new)           # tables / fields
zerver/lib/email_mirror.py                  # sender resolution, auth check, dedupe, dispatch
zerver/lib/email_mirror_helpers.py          # clean address encode/decode
zerver/lib/email_inbound_auth.py (new)      # Authentication-Results parsing/trust
zerver/lib/email_inbound_audit.py (new)     # audit + raw-mail retention
zerver/lib/email_inbound_errors.py (new)    # error-email policy and rate limits
zerver/lib/email_mirror_server.py           # strip untrusted auth headers, store raw mail
zerver/lib/email_notifications.py           # reply address for every channel notification
zerver/lib/remote_images.py (new)           # public-host-only fetch helpers
zerver/worker/email_mirror.py               # no network I/O; enqueue image jobs
zerver/worker/thumbnail.py                  # remote-image job handler
zerver/actions/streams.py                   # enable/disable/regenerate actions + events
zerver/views/streams.py                     # GET/PATCH/POST email-in endpoints
zerver/management/commands/                 # purge_inbound_email (retention)
zproject/default_settings.py, computed_settings.py, puppet cron   # switches, limits, retention
zerver/openapi/zulip.yaml, api_docs/changelog.md, version.py      # API docs
web/src/stream_edit.ts, web/templates/stream_settings/            # settings UI
starlight_help/src/content/docs/message-a-channel-by-email.mdx,
  using-zulip-via-email.mdx, email-notifications.mdx              # help center
docs/production/email-gateway.md            # operator trust setting, retention
zerver/tests/test_email_mirror.py (+ test_streams, test_thumbnail, test_email_notifications)
web/tests/stream_edit.test.cjs
```

**Structure Decision**: Single Django monolith; all backend logic stays in
`zerver/lib` next to the existing mirror, new models in `zerver/models`, and
UI in the existing channel-settings code.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| New table instead of columns on `Stream` | Avoids a unique-column backfill on the very large `zerver_stream` table; supports lazy creation | Unique `email_token` column with callable default needs a multi-step migration |
| Separate audit table | FR-031 requires queryable per-outcome records without bodies | Log lines are not queryable and are redacted |
| Second SSRF layer (in-app IP check) on top of Smokescreen | Self-hosted servers may run without Smokescreen; FR-022 must hold regardless | Relying only on the proxy fails when it is not deployed |
| Security-sensitive + migrations | Inherent to the spec (impersonation defence, SSRF) | None; flagged for maintainer review per AGENTS.md |
