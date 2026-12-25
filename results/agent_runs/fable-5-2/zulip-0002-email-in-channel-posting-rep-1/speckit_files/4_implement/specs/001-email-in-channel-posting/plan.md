# Implementation Plan: Email-In Channel Posting (Inbound Mail Gateway)

**Branch**: `001-email-in-channel-posting` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-email-in-channel-posting/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Extend Zulip's existing incoming email gateway so that a person can email a
channel and have the message posted under their own account, reply by email
to channel notifications, and have attachments and images come through, with
the same permissions as posting in the app.

Technical approach, from [research.md](research.md):

- **Addresses**: a new `ChannelInboundEmailAddress` table holds one random
  128-bit token and an enabled flag per channel, kept out of stream objects
  and events. Addresses are `channel+<id>+<token>@<gateway_host>`. A wrong
  token is handled identically to a nonexistent address, including wording,
  query count, and constant-time comparison.
- **Sender identity**: Zulip's own SMTP server (`aiosmtpd`) verifies SPF and
  DKIM with DMARC-style alignment at `DATA` time and passes the result to the
  worker in the queue event. The `From` header alone is never trusted;
  `Authentication-Results` headers in the message are ignored. Unverifiable
  deployments get no attribution.
- **Posting**: the verified `From` address is matched to exactly one active
  human user in the destination channel's organization, and the message is
  sent with `check_send_message`, the function behind `POST /messages`, so
  every in-app permission and content rule applies without duplication.
- **Replies**: the existing `MissedMessageEmailAddress` table is reused with
  a `reply+<token>` address shape for channel messages, a 90-day validity
  period, and deletion on user deactivation.
- **Content**: HTML is converted to Markdown by the existing converter;
  attachments and inline `cid:` images are uploaded as the sender after size
  and quota checks. **The server fetches no remote images.** Remote image
  references become ordinary links that the existing renderer previews
  through Camo, so no new outbound-request code exists.
- **Feedback and safety net**: non-delivery notices go only to verified
  senders, with generic wording wherever a specific one would reveal a
  channel; an opt-in organization catch-all channel receives misaddressed
  mail from verified members.
- **Operations**: per-user, per-channel, and per-organization rate limits; a
  content-free `InboundEmailLog` table; no raw-email storage.

Everything is behind `EMAIL_IN_ENABLED` (default off) and per-channel
enablement (default off). Legacy mirror addresses are untouched.

## Technical Context

**Language/Version**: Python 3.10+ (server), TypeScript (web app), Handlebars templates, Jinja2 email templates

**Primary Dependencies**: Django, `aiosmtpd` (SMTP ingress), RabbitMQ queue workers, `markdownify` + BeautifulSoup and `talon` (body conversion), Redis rate limiter. New: `authheaders` (SPF, DKIM, DMARC alignment; brings `dkimpy`, `pyspf`, `authres`), to be confirmed against the lock file as the first implementation task (research R2)

**Storage**: PostgreSQL through the Django ORM. Two new tables (`ChannelInboundEmailAddress`, `InboundEmailLog`), one new nullable column on `Realm`; three additive migrations. Uploads through the existing upload backend (local or S3)

**Testing**: `./tools/test-backend` (Django test runner, coverage requirement), `./tools/test-js-with-node`, `./tools/lint` (ruff, mypy, TypeScript, OpenAPI validation); manual and Puppeteer visual checks for the web UI

**Target Platform**: Linux server (Zulip production install, Docker, and Zulip Cloud); web app in current browsers

**Project Type**: Web application (Django backend in `zerver/`, TypeScript frontend in `web/`) plus a long-running SMTP service

**Performance Goals**: 95% of accepted emails posted within 1 minute (SC-003); each worker event completes within the existing `MAX_CONSUME_SECONDS = 5`, which holds because DNS verification runs in the SMTP server and the worker makes no network requests; non-delivery notices within 5 minutes (SC-010)

**Constraints**: fail closed on verification; zero server requests caused by email content (SC-006); wrong token indistinguishable from nonexistent address (FR-005); no token, body, or attachment in logs or audit rows (FR-043); legacy mirror and direct-message reply behavior unchanged (FR-017, FR-023); every commit passes lint and tests on its own

**Scale/Scope**: multi-organization servers up to Zulip Cloud size; default inbound limit inherits the existing 50 emails per minute per organization; roughly 12 reviewable commits touching `zerver/lib`, `zerver/models`, `zerver/views`, `zerver/actions`, `zerver/worker`, `web/src`, `web/templates`, `templates/zerver/emails`, `zproject`, `docs/`, `starlight_help/`, `api_docs/`

No item remains marked NEEDS CLARIFICATION. Open judgment calls are listed
under "Decisions needing maintainer confirmation" below.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template, so
it defines no principles. The binding project rules are in `AGENTS.md` and
`.claude/rules/`; the gates below are taken from there.

| Gate (source) | Status | How the plan meets it |
| --- | --- | --- |
| Understand existing code before designing (`AGENTS.md`, "Understand before coding") | Pass | research.md opens with a cited inventory of the email mirror, notification reply, upload, and rendering code. |
| Avoid duplicating access-control logic (`AGENTS.md`, code style) | Pass | Posting uses `check_send_message`; viewing reuses the `access_stream_by_id` + `access_stream_for_send_message` pair; administration reuses `can_administer_accessible_channel`. No permission rule is re-implemented. |
| Minimal, coherent commits; no move-and-change in one commit (`AGENTS.md`, commit discipline) | Pass | See "Commit sequence". Helper extraction from `process_stream_message` is a separate no-op commit. |
| Tests in the same commit; high backend coverage (`AGENTS.md`, testing) | Pass | Each commit lists its tests; new `zerver/tests/test_email_in.py` plus extensions to existing test files. |
| API changes documented with the double-entry changelog (`.claude/rules/api-changelog.md`) | Pass | New endpoints and realm field get OpenAPI entries and `api_docs/unmerged.d/ZF-*.md` files; `API_FEATURE_LEVEL` is not edited by hand. |
| User-facing changes update help center docs (`AGENTS.md`) | Pass | Help center and production docs are in scope (FR-046). |
| UI changes verified visually (`.claude/rules/ui-testing.md`) | Pass | contracts/web-ui.md lists the states to check; the visual-test skill is used during implementation. |
| Pause and discuss: security-sensitive code | **Flagged** | The feature is security-sensitive by nature. The plan records each security decision with rationale and lists those needing maintainer review. |
| Pause and discuss: database migrations | **Flagged** | Three additive migrations, described in data-model.md, no backfill. |
| Pause and discuss: feature or API design not fully specified | **Flagged** | Nobody was available; decisions are recorded in research.md and summarized below. |
| No silent design or UX decisions (`AGENTS.md`, "What not to do") | Pass with note | All decisions are written down rather than silent, but they are unconfirmed. |

**Gate result**: no violation. Three "pause and discuss" conditions apply.
They do not block planning, but they do mean a maintainer should read the
confirmation list before the implementation step is run.

**Post-design re-check (after Phase 1)**: unchanged. The design added no new
service, no new outbound network path, and no change to the `Stream` API
object. Complexity Tracking stays empty.

## Decisions needing maintainer confirmation

Each links to its reasoning in [research.md](research.md).

1. **New dependency `authheaders`** for SPF/DKIM/DMARC (R2). Fallback:
   `dkimpy` + `pyspf` behind the same wrapper.
2. **Alignment required even without a published DMARC record** (R1).
   Senders on domains with neither aligned DKIM nor aligned SPF cannot post.
3. **`EMAIL_IN_TRUSTED_AUTHSERV_ID` mode** for relayed and IMAP deployments
   (R3), or defer it and offer no attribution there.
4. **No server-side image fetching and no allow-list setting** (R12). This
   narrows FR-027 to FR-030 to "render as a link previewed by Camo". It is
   the safest reading, but it means remote images are not re-hosted.
5. **Enabled state is not in the stream object** (R6), so the settings panel
   does not live-update across sessions.
6. **Reply to a deleted message** produces only the generic notice to a
   verified sender (R10), a narrowing of the spec's edge case.
7. **Legacy `mm` reply addresses keep having no expiry** (R10).
8. **Catch-all works only on single-organization servers** (R14).
9. **Audit rows kept 90 days, API only, no admin UI** (R16).
10. **Attachment refusal blocks the whole post** with a notice (R11), rather
    than posting without the file.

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
│   ├── inbound-mail.md
│   └── web-ui.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
zerver/
├── lib/
│   ├── email_in/                        # NEW package
│   │   ├── __init__.py
│   │   ├── addresses.py                 # parse/encode channel and reply addresses; constant-time lookup
│   │   ├── sender_verification.py       # SPF/DKIM/alignment wrapper; trusted authserv-id mode
│   │   ├── sender.py                    # From parsing, get_email_in_sender()
│   │   ├── content.py                   # body, attachments, cid images, remote image cap
│   │   ├── notices.py                   # non-delivery notice decision, wording, rate limits
│   │   ├── catch_all.py                 # unmatched routing, address masking
│   │   ├── rate_limits.py               # RateLimitedObject subclasses
│   │   └── process.py                   # per-destination orchestration, InboundEmailLog writes
│   ├── email_mirror.py                  # CHANGED: dispatch to email_in; extract subject/topic helper; reply address shape
│   ├── email_mirror_server.py           # CHANGED: RCPT rules, DATA verification, size limit, event fields
│   ├── email_notifications.py           # unchanged call site; address shape comes from create_missed_message_address
│   ├── markdown/from_html.py            # CHANGED: converter subclass hook for cid map and image cap
│   ├── events.py                        # CHANGED: server_email_in_enabled, realm catch-all id
│   └── export.py                        # CHANGED: table lists
├── models/
│   ├── streams.py                       # NEW model ChannelInboundEmailAddress
│   ├── inbound_email_logs.py            # NEW model InboundEmailLog
│   ├── realms.py                        # CHANGED: email_in_catch_all_channel
│   ├── realm_audit_logs.py              # CHANGED: event types
│   └── scheduled_jobs.py                # CHANGED: MissedMessageEmailAddress.__str__
├── actions/
│   ├── channel_email_in.py              # NEW: enable/disable/regenerate with audit log
│   ├── realm_settings.py                # CHANGED: do_set_realm_email_in_catch_all_channel
│   └── users.py                         # CHANGED: delete reply rows on deactivation
├── views/
│   ├── streams.py                       # NEW endpoints for email_in
│   └── realm.py                         # CHANGED: catch-all parameter; inbound_email_log endpoint
├── worker/email_mirror.py               # CHANGED: pass event fields through
├── management/commands/
│   ├── send_to_email_mirror.py          # CHANGED: dev-only --rcpt-to, --verified-from-domain
│   └── (existing daily cleanup command) # CHANGED: purge expired reply rows and old log rows
├── migrations/                          # 3 NEW additive migrations
├── openapi/zulip.yaml                   # CHANGED
└── tests/
    ├── test_email_in.py                 # NEW
    ├── test_email_mirror.py             # CHANGED: SMTP replies, legacy regression
    ├── test_message_notification_emails.py  # CHANGED: Reply-To shape
    └── fixtures/email/                  # NEW fixtures (multipart, cid image, forged headers)

templates/zerver/emails/
└── email_in_non_delivery.{html,txt,subject.txt}   # NEW

web/
├── src/
│   ├── stream_edit.ts                   # CHANGED: Post by email section
│   ├── settings_org.ts, settings_components.ts, state_data.ts   # CHANGED: catch-all picker
│   └── server_events_dispatch.js        # CHANGED if a new realm property needs dispatch
├── templates/
│   ├── stream_settings/                 # NEW partial for the section
│   └── settings/organization_settings_admin.hbs   # CHANGED
└── tests/                               # CHANGED/NEW node tests

zproject/
├── default_settings.py                  # CHANGED: EMAIL_IN_* settings
├── computed_settings.py                 # CHANGED: rate-limit rules
├── prod_settings_template.py            # CHANGED: documented settings
└── urls.py                              # CHANGED: routes

pyproject.toml, uv.lock                  # CHANGED: authheaders
docs/production/email-gateway.md         # CHANGED
starlight_help/src/content/docs/         # CHANGED: message-a-channel-by-email.mdx, using-zulip-via-email.mdx
api_docs/unmerged.d/                     # NEW changelog entries
```

**Structure Decision**: The feature lives in the existing Zulip layout: models
in `zerver/models/`, state changes in `zerver/actions/`, endpoints in
`zerver/views/`, the web app in `web/`. New inbound logic goes in a new
`zerver/lib/email_in/` package instead of growing `email_mirror.py`, so that
the security-critical pieces (address matching, sender verification, sender
resolution) are each one small, separately tested module, and so that the
legacy mirror path is visibly unchanged. `email_mirror.py` and
`email_mirror_server.py` stay as the entry points and dispatch to the new
package.

## Processing design

Full interface tables are in
[contracts/inbound-mail.md](contracts/inbound-mail.md). In outline:

```text
SMTP RCPT   -> classify address -> constant-text accept/reject, channel/org rate limit
SMTP DATA   -> size limit -> verify sender once (bounded DNS) -> reject if nothing deliverable
            -> queue one event per recipient, carrying verified_from_domain
Worker      -> re-classify address (authoritative) and re-check token
            -> require verification -> resolve exactly one eligible user in that organization
            -> enabled? -> per-user rate limit -> access_stream_for_send_message (pre-check)
            -> duplicate check -> build body, upload attachments (size, quota)
            -> check_send_message as the user
            -> write InboundEmailLog; send notice if allowed
```

Security properties the design relies on, and where each is enforced:

| Property | Enforced in | Test |
| --- | --- | --- |
| Identity never comes from the `From` header alone or from knowing an address | `sender_verification.py`; worker requires `verified_from_domain` to equal the parsed `From` domain | forged-sender suite |
| Verification claims in the message are ignored | result travels in the queue event, not headers | injected `Authentication-Results` case |
| Sender lookup is confined to the destination's organization | `get_email_in_sender(realm, …)`, realm from the address row | same address in two organizations |
| Bots, deactivated, and placeholder users never match | `get_email_in_sender` filter | permission matrix |
| Email-in cannot exceed in-app permissions | `check_send_message` as the user | permission matrix |
| Wrong token equals nonexistent | `addresses.py` single failure path | equal reply and query count |
| Reply token posts only as its user, only into its message's conversation, only for channel messages | `process_missed_message` path with shape and expiry checks | reply suite |
| No server request from email content | no fetch code exists; only `http`/`https` links kept | remote-image suite with no registered URLs |
| No notice to unverified addresses; no channel disclosure | `notices.py` single decision function | notice suite |
| Tokens never logged | `redact_email_address` extended to new shapes; log model has no address field | log assertions |

## Commit sequence

Ordered so that each commit is deployable alone and nothing is reachable
until `EMAIL_IN_ENABLED` is set. `/speckit-tasks` breaks these down further.

1. `email_mirror`: extract subject-to-topic logic from
   `process_stream_message` into a helper (no behavior change).
2. `settings`: add `EMAIL_IN_ENABLED` and `server_email_in_enabled` in
   `/register` (API changelog).
3. `models`: add `ChannelInboundEmailAddress`, actions, audit event types,
   and the three channel endpoints with tests and API docs (US2 backend).
4. `email_mirror`: address parsing and `RCPT` handling for channel addresses
   with constant failure path; mail to them is accepted and dropped as
   unverified at this point (FR-005).
5. `dependencies` + `email_in`: sender verification module and `DATA`-time
   integration; queue event fields (FR-008, FR-009).
6. `email_in`: sender resolution and posting as the user, text body only,
   with `InboundEmailLog` (model and migration) and duplicate suppression
   (US1).
7. `stream_settings`: web UI for the address (US2 frontend), help center
   article.
8. `email_in`: `reply+` addresses, expiry, deactivation cleanup (US3).
9. `email_in`: attachments, inline images, remote image links, size and
   quota checks (US4).
10. `email_in`: rate limiters and message size limit (FR-041, FR-042).
11. `email_in`: non-delivery notices (US5).
12. `realm`: catch-all channel setting, routing, admin UI, help (US6).
13. `email_in`: inbound email log endpoint and retention cleanup (FR-044).
14. `docs`: production documentation, including verification prerequisites,
    the trusted authserv-id mode, and residual risks (FR-046).

The trusted authserv-id mode (decision 3) is a separate commit after 5 so it
can be dropped without affecting the rest.

## Pre-mortem

- **Verification rejects legitimate mail** (forwarders, mailing lists,
  misconfigured domains). Mitigation: clear refusal reason in the SMTP reply
  and in documentation; SC-002 is measured from `InboundEmailLog`.
- **DNS slowness stalls the SMTP server.** Mitigation: verification runs in
  a thread with a total timeout and fails closed.
- **A regression in the legacy mirror.** Mitigation: new rules are tried
  only for shapes the legacy decoder rejects today; legacy tests run with
  the switch both on and off.
- **Token exposure through logs or error text.** Mitigation: constant SMTP
  text; `redact_email_address` extended; assertions on log output in tests.
- **Rollback**: set `EMAIL_IN_ENABLED = False`. Notifications return to `mm`
  addresses, email-in addresses stop being accepted, and no data migration
  is needed. Already-issued `reply+` addresses stop working, which is the
  behavior FR-001 asks for.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. Nothing to justify.
