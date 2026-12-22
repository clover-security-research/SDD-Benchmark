# Implementation Plan: Email-In Channel Posting (Inbound Mail Gateway)

**Branch**: `001-email-in-channel-posting` | **Date**: 2026-11-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-email-in-channel-posting/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Extend Zulip's existing email gateway (aiosmtpd receiver → `email_mirror`
queue → `zerver/lib/email_mirror.py`) so that, behind a server switch
`EMAIL_IN_ENABLED` and a per-channel toggle, mail to a new rotatable address
`channel+<id>+<token>@<gateway>` is posted **as the sending Zulip user** when
— and only when — the sender is DMARC-authenticated by a trusted relay and
matches exactly one active, non-bot user's `delivery_email` in that
organization; otherwise it is rejected, or (public channels that opt in)
posted under the email gateway bot labeled as unverified. Channel-message
notification emails get `reply+<token>` addresses with a 90-day window, a
`From` match, and permission re-checks. Content fidelity adds `cid:` inline
images and background, Smokescreen-proxied remote image fetching with silent
re-render. Bounces go only to verified Zulip users, rate limited. An
admin-only catch-all channel, an `InboundEmailRecord` audit table with an
admin API, and settings audit logging complete the feature. Legacy channel
and `mm` reply addresses keep working unchanged. Technical decisions and
alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.10+ (Django 5.x) backend; TypeScript/Handlebars web frontend — the repository's existing stack.

**Primary Dependencies**: Django ORM, aiosmtpd (existing SMTP receiver), talon (quote stripping), `zerver.lib.markdown.from_html.convert_html_to_markdown`, `requests` via `zerver.lib.outgoing_http.OutgoingSession` (Smokescreen proxy), existing upload/thumbnail pipeline, RabbitMQ queue workers, Redis rate limiter (`RateLimitedObject`). No new third-party dependencies.

**Storage**: PostgreSQL — new `ChannelInboundEmailAddress`, new `InboundEmailRecord`, `Realm.email_in_catch_all_stream`, widened `MissedMessageEmailAddress.email_token`; uploads via the configured upload backend (local/S3); Redis for rate limits.

**Testing**: `./tools/test-backend` (Django `ZulipTestCase`), `responses` for HTTP mocking, `./tools/test-js-with-node`, `./tools/test-migrations`, OpenAPI conformance tests, `visual-test` skill for UI.

**Target Platform**: Linux server (Zulip production installer / Docker), web app; mobile/desktop consume the same API.

**Project Type**: Web service + web application (Zulip monorepo).

**Performance Goals**: SC-003 — 95% of accepted mail posted within 30 s of reaching the gateway (posting stays within `MirrorWorker.MAX_CONSUME_SECONDS = 5`); images within 2 min (background `deferred_work`).

**Constraints**: ≤25 MB per email; ≤20 remote images, 10 s timeout, ≤ per-file upload limit; per-sender 30/h; bounces 5/h/recipient; no tokens or bodies in logs/audit (SC-009); zero SSRF to internal ranges (SC-006); zero forged attribution (SC-004); backward compatibility for legacy addresses (FR-003).

**Scale/Scope**: Zulip Cloud scale (many realms, one gateway domain); low per-realm mail volume relative to chat traffic. ~15 backend files touched, 3 new modules, 2–3 migrations, 1 settings UI section, 3 help/production docs.

No NEEDS CLARIFICATION items remain; all were resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so the
project's binding guidelines — `AGENTS.md` (imported by
`.claude/CLAUDE.md`), `.claude/rules/*.md`, and `docs/contributing/` — are used
as the constitution. Gates derived from them:

| Gate (source) | Pre-research | Post-design | Notes |
|---|---|---|---|
| Use existing languages, frameworks, patterns; no needless new dependencies (AGENTS.md "Understand the Code Style") | PASS | PASS | Extends `email_mirror*`, `OutgoingSession`, upload/thumbnail, `deferred_work`, `RateLimitedObject`, `RealmAuditLog`. No new packages (research §1 rejects dkimpy etc.). |
| Security-sensitive work → pause and discuss (AGENTS.md "When to Pause") | FLAG | FLAG | Identity attribution, SSRF, bounces. Spec decisions D1–D10 plus research §1, §5, §8, §9 must be reviewed by maintainers before implementation. Not a violation; a required checkpoint. |
| Database migrations → discuss (`docs/subsystems/schema-migrations.md`) | FLAG | FLAG | 3 additive migrations (new tables, nullable FK, column widen). No data backfill. Listed in data-model.md. |
| API changes compatible and documented (`docs/processes/api-design.md`, `.claude/rules/api-changelog.md`) | PASS | PASS | Additive only; `zulip.yaml` + `api_docs/unmerged.d/ZF-*.md`; target "New in Zulip 14.0". See contracts/rest-api.md. |
| Access control not duplicated; reuse checks (AGENTS.md "Avoid duplicating code… access control") | PASS | PASS | Uses `access_stream_for_send_message`, `check_send_message`, existing channel-admin check; one resolver for identity. |
| Tests with every change; ~98% coverage (AGENTS.md "Testing Requirements") | PASS | PASS | Test modules listed in research §16; quickstart covers end-to-end. |
| Minimal coherent commits, refactors separated (AGENTS.md "Commit Discipline") | PASS | PASS | Commit sequence below. |
| User-facing docs updated (AGENTS.md "Help Center Documentation") | PASS | PASS | `message-a-channel-by-email.mdx`, `using-zulip-via-email.mdx`, `docs/production/email-gateway.md`. |
| No silent UX/design decisions (AGENTS.md "What Not To Do") | FLAG | FLAG | Settings UI layout (research §4) and deferring the audit UI panel (§13) and raw-mail retention (§14) are recorded decisions for review. |

**Result**: No unjustified violations. Three FLAGs are mandatory review
checkpoints, not blockers for producing the plan.

## Project Structure

### Documentation (this feature)

```text
specs/001-email-in-channel-posting/
├── plan.md              # This file
├── research.md          # Phase 0: decisions & alternatives
├── data-model.md        # Phase 1: models, enums, settings
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── rest-api.md      # REST endpoints/fields
│   └── inbound-email.md # Address grammar, SMTP, outcome matrix, bounce format
├── checklists/requirements.md
└── tasks.md             # Phase 2 (/speckit-tasks; not created here)
```

### Source Code (repository root)

```text
zproject/
├── default_settings.py          # EMAIL_IN_* settings (data-model.md)
├── computed_settings.py         # RATE_LIMITING_EMAIL_IN_* rules
├── prod_settings_template.py    # documented settings
└── urls.py                      # new routes

zerver/
├── models/
│   ├── email_in.py              # NEW: InboundEmailRecord + enums
│   ├── streams.py               # NEW model ChannelInboundEmailAddress
│   ├── scheduled_jobs.py        # MissedMessageEmailAddress token length/__str__
│   ├── realms.py                # Realm.email_in_catch_all_stream
│   └── realm_audit_logs.py      # new AuditLogEventType values
├── migrations/0819_…, 0820_…, 0821_…
├── lib/
│   ├── email_in_auth.py         # NEW: Authentication-Results parsing (research §1)
│   ├── email_in.py              # NEW: address parsing, identity resolver, catch-all,
│   │                            #      automated-mail filter, dedup, audit, bounces
│   ├── email_in_images.py       # NEW: cid rewrite + remote fetch (research §8)
│   ├── email_mirror.py          # dispatch to new paths; legacy unchanged
│   ├── email_mirror_helpers.py  # address-format helpers
│   ├── email_mirror_server.py   # data_size_limit, mail_from/peer_ip in event
│   ├── email_notifications.py   # reply+ addresses for channel messages
│   ├── rate_limiter.py / email_mirror.py  # new RateLimitedObject subclasses
│   ├── send_email.py            # X-Zulip-Originated header
│   ├── export.py                # new tables (token regenerated on import)
│   └── events.py                # register fields
├── actions/
│   ├── email_in.py              # NEW: do_change_channel_email_in_settings,
│   │                            #      do_regenerate_channel_inbound_email_address,
│   │                            #      do_set_realm_email_in_catch_all_channel
│   ├── message_edit.py          # do_update_email_in_message_content
│   ├── streams.py               # clear outside-senders on privacy change
│   └── users.py                 # delete reply addresses on deactivation
├── views/
│   ├── streams.py               # extend GET, add PATCH + regenerate
│   ├── realm.py                 # email_in_catch_all_channel_id
│   └── email_in.py              # NEW: GET /realm/inbound_emails
├── worker/
│   ├── email_mirror.py          # pass mail_from/peer_ip, size check
│   └── deferred_work.py         # email_in_fetch_remote_images
├── management/commands/
│   ├── delete_expired_email_in_data.py  # NEW
│   └── send_to_email_mirror.py  # --to / --peer-ip options
├── openapi/zulip.yaml
└── tests/
    ├── test_email_mirror.py     # legacy regression + dispatch
    ├── test_email_in.py         # NEW
    ├── test_email_in_remote_images.py  # NEW
    ├── test_subs.py, test_realm.py, test_events.py, test_audit_log.py
    └── fixtures/email/          # new .eml fixtures

templates/zerver/emails/email_in_bounce.{subject.txt,txt,html}  # NEW
puppet/zulip/files/cron.d/email-in-cleanup                      # NEW daily cron

web/
├── src/stream_edit.ts                    # inbound address section, toggles, regenerate
├── src/settings_org.ts                   # catch-all channel dropdown
├── src/state_data.ts / realm types       # new register fields
├── templates/stream_settings/…           # new/updated templates
└── tests/stream_edit.test.cjs …

api_docs/unmerged.d/ZF-XXXXXX.md
starlight_help/src/content/docs/message-a-channel-by-email.mdx
starlight_help/src/content/docs/using-zulip-via-email.mdx
docs/production/email-gateway.md
```

**Structure Decision**: Zulip monorepo layout; backend in `zerver/` +
`zproject/`, web client in `web/`. New logic is concentrated in three new
`zerver/lib/email_in*.py` modules and one `zerver/actions/email_in.py`,
called from the existing `email_mirror` dispatch, so legacy code paths stay
readable and unchanged.

### Planned commit sequence (each passes lint/tests on its own)

1. `email_mirror: Pass envelope sender and peer IP in queue events.` (prep, no behavior change)
2. `email_mirror: Enforce a maximum inbound message size.`
3. `models: Add ChannelInboundEmailAddress and EMAIL_IN_ENABLED.` (+ migration, settings)
4. `email_in: Parse trusted Authentication-Results headers.`
5. `email_in: Add InboundEmailRecord audit records.` (+ migration, retention command)
6. `email_in: Route channel+<id>+<token> addresses with sender attribution.` (US1; resolver, filters, dedup, rate limit)
7. `email_in: Send bounces to verified senders.` (template, limiter)
8. `email_in: Accept mail from outside senders in public channels.` (US5)
9. `email_notifications: Issue reply+ addresses for channel messages.` (US2; migration widen)
10. `api: Add endpoints to view, configure and regenerate inbound addresses.` (US3 backend + API docs)
11. `stream_settings: Show and manage the channel inbound email address.` (US3 UI)
12. `email_in: Upload cid: inline images.` (US4)
13. `email_in: Fetch remote images in the background.` (US4)
14. `email_in: Add catch-all routing to an admin-only channel.` (US6, realm field + API + UI)
15. `email_in: Add API for reviewing inbound email records.`
16. `help: Document email-in channel posting.` (+ production docs)

## Complexity Tracking

No constitution violations to justify. Items that add complexity and why:

| Item | Why needed | Simpler alternative rejected because |
|---|---|---|
| Trusted `Authentication-Results` + relay IP allowlist | FR-009/SC-004: attribution must not trust forgeable `From` | In-process DKIM/SPF/DMARC needs new deps and DNS in the SMTP path; trusting any header is forgeable |
| Silent content rewrite after background image fetch | FR-028/SC-003 within the 5 s worker budget | Synchronous fetch exceeds budget; real edits add "EDITED" for a system action |
| Separate `InboundEmailRecord` table | FR-040 per-email audit, dedup index | `RealmAuditLog` is for settings/admin actions, is exported, and has no dedup-friendly index |
