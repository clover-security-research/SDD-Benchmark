# Implementation Plan: Email-In Channel Posting

**Branch**: `001-email-in-channel-posting` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-email-in-channel-posting/spec.md`

**Note**: This plan was produced by the `/speckit-plan` command. Phase 0 output is in [research.md](research.md); Phase 1 output is in [data-model.md](data-model.md), [contracts/](contracts/), and [quickstart.md](quickstart.md).

## Summary

Extend Zulip's existing email gateway (`zerver/lib/email_mirror.py`, the SMTP front end in `zerver/lib/email_mirror_server.py`, and the `email_mirror` queue worker) so that:

1. Each channel gets one inbound address (FR-001 to FR-004), replaceable and disableable by channel administrators, shown in channel settings.
2. Inbound mail is attributed to the active realm user whose email matches the `From` address, **but only when the receiving mail system's sender-authentication result for that address passed** (FR-006 to FR-011). This is the largest departure from today's code; see Decision 2.
3. Replies to existing notification emails are accepted only from the user the reply address was issued to, and only after the same authentication check (FR-017 to FR-019).
4. Refusals and successes produce bounces (for authenticated senders only) and an audit record for every inbound email (FR-016, FR-028 to FR-031, FR-037).
5. Attachments and inline images reuse the in-app upload and thumbnail paths; remote linked images are fetched through a new SSRF-guarded fetcher (FR-022 to FR-026).

The feature is off by default behind a server-level switch and per-channel enablement (FR-039).

## Technical Context

**Language/Version**: Python 3 (the version pinned by the repository's `pyproject.toml`/`tools/`), TypeScript for the channel settings UI (`web/src/`).

**Primary Dependencies**: Django and the Django ORM, `aiosmtpd` (already used by the SMTP server), `talon` (quote extraction, already used), the existing markdown/HTML-to-Markdown converter (`zerver/lib/markdown/from_html.py`), libvips-based thumbnailing (`zerver/lib/thumbnail.py`), the existing RabbitMQ-backed queue (`zerver/lib/queue.py`), and Zulip's `RateLimitedObject` (`zerver/lib/rate_limiter.py`). No new third-party dependency is planned; if the remote image fetcher needs an HTTP client, use the one the codebase already depends on (to be confirmed in research.md, R-6).

**Storage**: PostgreSQL (new models and fields, with migrations), the configured upload backend (local or S3) for attachments and images, and PostgreSQL for raw-mail retention (see data-model.md, decision D-7).

**Testing**: Backend tests with `./tools/test-backend zerver.tests.test_email_mirror` and new test modules under `zerver/tests/`; mypy via `./tools/run-mypy`; web unit tests with `./tools/test-js-with-node`; visual check via the `visual-test` skill for the channel settings UI; manual checks in `.claude/rules/ui-testing.md`.

**Target Platform**: Linux servers (self-hosted Zulip Server 15.0) and Zulip Cloud (Q1 2027).

**Project Type**: Web application (Django backend, TypeScript frontend) with a separate SMTP ingress process and queue worker. Matches the existing layout; no new service.

**Performance Goals**: SC-001: 98% of authenticated mail to valid channel addresses posted within 1 minute of receipt. Remote image fetches are bounded by a per-image time limit (SC-004 is the render target, not a latency budget).

**Constraints**:
- Mail is never posted under a user's name unless sender authentication passed (FR-006, SC-002).
- No bounce for unauthenticated mail, automated notices, or bounces (FR-030).
- Remote image retrieval must not reach loopback, link-local, or private addresses unless the host is on the approved list (FR-025). Enforced on resolved IP addresses, and re-checked on every redirect hop.
- Raw mail retained 7 days, admin-only access (FR-038).
- Sizes and limits match in-app posting (FR-036); per-sender default 30 accepted mails per hour (FR-035).
- SMTP-time rejects must not discard mail without a record (FR-016). See Decision 4 about what is checked at RCPT time.

**Scale/Scope**: Per realm, one inbound address per channel plus one reply address per notification email. Rate limits bound per-sender and per-realm volume. Scope excludes DM-by-email, changes to outbound notification content beyond adding reply addresses, and a visible email marker on posts (spec Assumptions).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders such as `[PRINCIPLE_1_NAME]`). It defines no principles, sections, or gates, so no gate can be evaluated against it. Recorded as **N/A: constitution not ratified**. The repository's own rules apply instead: `AGENTS.md` (understand → propose → implement → verify; minimal coherent commits; pause for discussion on security-sensitive changes and on migrations). Those are addressed in the Complexity and Decisions sections below, not as gates.

**Re-check after Phase 1**: same result (N/A). The repository-rule items that need explicit reviewer sign-off are listed under "Items for human review".

## Decisions

Decisions made without a human available to answer. Each is recorded so a reviewer can overturn it. The spec's own "Needs review" items are carried over unchanged.

**D-1. Channel-level address is a new model, not the existing per-sender token.**
Today's `ChannelEmailAddress` (`zerver/models/streams.py`) is keyed by (channel, creator, sender) and the worker posts as the address's `sender` (`zerver/lib/email_mirror.py` `process_stream_message`), with no check of the `From` header. The spec needs one address per channel (FR-001), replaceable (FR-004), and disableable (FR-003), with attribution from `From`. Decision: add a new channel-level inbound address model and leave the existing `ChannelEmailAddress` path intact, so existing users of `get_stream_email_address` are not broken. Rationale: changing the meaning of existing tokens would silently change who existing addresses post as. Alternative rejected: reuse `ChannelEmailAddress` with `sender` set to the gateway bot and add fields; rejected because the token scheme and the "one per (creator, sender)" uniqueness would conflict with "one per channel" and make the two paths hard to reason about.

**D-2. Sender authentication is read from the `Authentication-Results` header added by our own receiving MTA.**
The SMTP server (`zerver/lib/email_mirror_server.py`) does not verify DKIM or SPF itself; no such check exists in the repository (`git grep -n "DKIM\|Authentication-Results"` in `zerver/` finds nothing). Decision: the receiving MX (the host running the Zulip SMTP listener or the MTA in front of it) adds `Authentication-Results`, and the worker trusts only the header whose `authserv-id` equals a new server setting. A pass counts when `dkim=pass` with `header.d` aligned to the `From` domain, or `spf=pass` for the `From` domain, as the spec's examples describe. Without a configured `authserv-id`, all mail is treated as unauthenticated (fail closed). **This is security-sensitive and AGENTS.md asks for discussion; it is recorded as an item for human review before rollout.**

**D-3. Reply addresses reuse `MissedMessageEmailAddress`; only the check changes.**
`create_missed_message_address` already issues one unique token per (message, user), which satisfies FR-017 and FR-019 (no expiry found in the repository). Topic follows the referenced message's current topic already (`mm_address.message.topic_name()`), satisfying FR-013. What is missing is FR-018: the current reply path (`process_missed_message`) does not check who sent the mail. Decision: for mail to a reply address, require sender authentication and require the authenticated sender's account to be the address's `user_profile`. **This changes behavior for existing users**, because today a reply from any mail client with the token is accepted. To avoid breaking self-hosted servers that do not configure `authserv-id`, the stricter check is applied only when the new email posting switch is on (see D-6). Flagged for review.

**D-4. SMTP-time checks stay minimal; all authorization happens in the worker.**
`ZulipMessageHandler.handle_RCPT` currently calls `validate_to_address`, which rejects at RCPT time for disabled, inactive, or no-permission channels. The sender is unknown at RCPT time (auth and `From` are only available after DATA), so a RCPT-time rejection cannot send a bounce that names the reason (FR-028) and cannot be recorded with the sender (FR-037). Decision: for the new channel address path, RCPT accepts an address that decodes to a known enabled channel address, plus the existing rate-limit check. Permission, disabled-channel, and replaced-address checks move into the worker, which can bounce and audit. Unknown addresses are still rejected at RCPT (nothing to bounce, nothing to attribute). Rationale: FR-016 requires every email to end in a recorded outcome.

**D-5. Catch-all and multi-recipient rules are enforced in the worker.**
`ZulipMessageHandler.handle_message` already fans out one queue event per `X-RcptTo`. For multiple channel recipients (FR-014) the handler cannot know all targets' outcomes in isolation, so it publishes a single event with the full recipient list and the worker refuses it when more than one channel address is present. Catch-all (FR-032 to FR-034) is a worker-side fallback for unknown addresses when the realm setting names an existing channel.

**D-6. Server switch and per-channel enablement.**
New server setting `EMAIL_POSTING_ENABLED` (default `False`) in `zproject/default_settings.py`, and a per-channel boolean `email_posting_enabled` on the new channel address model, default `False`. Both must be on (FR-039). Setting `EMAIL_POSTING_ENABLED` also gates the stricter reply-address check in D-3. Additional new server settings: `EMAIL_GATEWAY_AUTHSERV_ID` (D-2), `EMAIL_POSTING_RATE_LIMIT_PER_SENDER` (default 30 per hour, FR-035), and `EMAIL_POSTING_REMOTE_IMAGE_HOSTS` (approved internal image hosts, FR-025, an admin-maintained list). The approved hosts list is also exposed as a realm-independent server setting for self-hosted admins; it is not editable in the UI (the spec's "maintained by an administrator" is read as server administrator).

**D-7. Raw mail retention and audit record live in new tables, not `RealmAuditLog`.**
`RealmAuditLog` (`zerver/models/realm_audit_logs.py`) records admin configuration changes and is not designed for per-message, high-volume, 7-day-expiring records with raw content. Decision: a new `InboundEmailEvent` table (outcome, sender address, resolved user, target channel, Message-ID, time, and raw mail with a 7-day cleanup job). Raw mail is stored in the database as a `BinaryField` for the 7-day window, so no new storage backend is introduced. Alternative rejected: storing raw mail in the upload backend; rejected because it would make raw mail visible to the message attachment access model. **Storage size is a risk; see pre-mortem.**

**D-8. Remote image fetching is a new module using server-side resolution checks.**
No remote fetcher exists. `zerver/lib/thumbnail.py` only thumbnails `/user_uploads/` images, and `zerver/lib/camo.py` only rewrites URLs for browser display. Decision: a new module (`zerver/lib/email_mirror_remote_images.py`) that resolves each host, rejects loopback, link-local, and private addresses unless the host is in `EMAIL_POSTING_REMOTE_IMAGE_HOSTS`, validates on every redirect hop, enforces a size and time limit, and hands accepted bytes to the existing `upload_message_attachment` and thumbnail path. Failures are replaced by a note (FR-026).

**D-9. Bounce mail uses the existing `send_email` mechanism with new templates.**
Bounces are sent with `zerver/lib/send_email.py` `send_email`, from `FromAddress.NOREPLY`-style gateway identity (spec Assumptions: "bounces come from the gateway identity"; English only). New templates under `templates/zerver/emails/` (`email_posting_bounce.{txt,html,subject.txt}`). The existing `send_to_postmaster` path is not reused for bounces.

**D-10. Phase order: ship in P1 → P2 → P3 user-story order, each behind the same switch.**
P1 (User Stories 1, 2) is the minimum viable product; P2 (3, 4, 5) and P3 (6) follow. Each phase ends with a shippable state.

## Items for human review (before rollout)

These are the spec's "Needs review" items plus items this plan adds. Per `AGENTS.md`, security-sensitive and migration work should be discussed before merge.

1. **Sender authentication design (D-2)** — the trust model for `Authentication-Results`, and which MX deployment is assumed. Security-sensitive.
2. **Remote image fetching (D-8)** — SSRF guard design, approved-host list ownership. Security-sensitive.
3. **Reply-address behavior change (D-3)** — existing users may see replies rejected once the switch is on.
4. **Migrations (D-1, D-6, D-7)** — new tables and fields. See `docs/subsystems/schema-migrations.md`.
5. **External partner accounts and billing (spec Assumptions)** — not verified in code; product decision.
6. **Raw mail storage in the database (D-7)** — size and retention cost.

## Project Structure

### Documentation (this feature)

```text
specs/001-email-in-channel-posting/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output (/speckit-plan)
├── data-model.md        # Phase 1 output (/speckit-plan)
├── quickstart.md        # Phase 1 output (/speckit-plan)
├── contracts/           # Phase 1 output (/speckit-plan)
│   ├── inbound-mail.md          # Inbound routing and sender-authentication contract
│   ├── channel-inbound-address-api.md  # REST API for channel address management
│   └── bounce-notice.md         # Bounce notice content contract
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks; NOT created by /speckit-plan)
```

### Source Code (repository root)

Existing files to extend (paths are project-relative):

```text
zerver/lib/email_mirror.py              # Routing, attribution, posting, bounces, catch-all
zerver/lib/email_mirror_helpers.py      # Address encode/decode for the new channel address
zerver/lib/email_mirror_server.py       # RCPT checks (D-4), multi-recipient handling (D-5)
zerver/lib/email_mirror_remote_images.py  # NEW: SSRF-guarded remote image fetch (D-8)
zerver/worker/email_mirror.py           # Worker entry point (unchanged signature)
zerver/models/streams.py                # New channel inbound address model (D-1)
zerver/models/scheduled_jobs.py         # MissedMessageEmailAddress (reused, D-3)
zerver/models/                          # NEW: InboundEmailEvent (D-7), placed beside email models
zerver/migrations/                      # New migrations for the above and realm catch-all setting
zerver/views/streams.py                 # New channel address endpoints (contracts/)
zerver/lib/send_email.py                # Bounce sending (D-9)
templates/zerver/emails/                # NEW: bounce templates (D-9)
zerver/lib/thumbnail.py                 # Reused for inline and remote images
zerver/lib/upload/__init__.py           # Reused for attachments
zproject/default_settings.py            # New server settings (D-6)
zproject/computed_settings.py           # Rate-limit rule wiring if needed
zerver/openapi/zulip.yaml               # New endpoints and fields (api-changelog rules apply)
web/src/stream_edit.ts                  # Channel settings: show, copy, disable, replace (UI)
web/tests/                              # Unit tests for the UI logic
starlight_help/src/content/docs/        # Help center article for channel email addresses
docs/production/email-gateway.md        # Admin setup: switch, authserv-id, approved image hosts
```

Tests:

```text
zerver/tests/test_email_mirror.py                # Extend: attribution, reply auth, bounces, catch-all
zerver/tests/test_email_mirror_remote_images.py  # NEW: SSRF guard, redirects, size/time limits
zerver/tests/test_email_posting_channel_address.py  # NEW: address management API and permissions
zerver/tests/test_message_notification_emails.py    # Extend: reply address still issued
```

**Structure Decision**: Extend the existing `email_mirror` modules rather than create a separate gateway service, because the SMTP listener, queue, and worker already exist and the spec describes changes to them. The one new library module is `email_mirror_remote_images.py`, because remote fetching is a separate security boundary and should be testable on its own. The new models sit in `zerver/models/` beside the existing email address models.

## Commit plan

Minimal coherent commits (AGENTS.md "Commit Discipline"). Each commit passes lint and tests on its own. Exact content is refined in tasks.md.

1. Prep: move nothing yet; add the empty settings with tests (no behavior change).
2. Model and migration for the channel inbound address, plus unit tests for token encode/decode.
3. Channel address management API (+ openapi and changelog entries) and tests.
4. Worker: sender authentication check (D-2) and attribution (FR-006 to FR-011), with tests.
5. Bounce templates and sending (D-9), with tests.
6. Reply-address authentication (D-3), with tests.
7. Audit and raw mail retention (D-7), with cleanup job and tests.
8. Multi-recipient refusal and catch-all (D-5), with tests.
9. Remote image fetch module (D-8), separate commit with its own tests.
10. Channel settings UI (web), with tests and visual check.
11. Help center and admin documentation.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New channel address model alongside `ChannelEmailAddress` (D-1) | Spec needs one replaceable address per channel and attribution from `From`; existing tokens are per sender and post as the token owner | Changing `ChannelEmailAddress` would silently change who existing addresses post as |
| New `InboundEmailEvent` table (D-7) | Per-email outcome, 7-day raw mail, admin-only access | `RealmAuditLog` is for admin config changes and has no raw-content retention |
| New remote-image module with IP checks (D-8) | Spec requires SSRF-safe fetching with an approved list | Reusing camo would not fetch the image server-side; no existing fetcher is safe for this |

## Pre-mortem

- **Spoofed attribution.** If the trusted `authserv-id` is misconfigured or another MTA can inject the header, a forged `From` could post as a VP. Mitigation: fail closed without `authserv-id`; header trusted only from the configured ID; tests with forged headers.
- **Existing replies silently rejected.** D-3 changes reply acceptance. Mitigation: gated by `EMAIL_POSTING_ENABLED`; release note; tests for both states.
- **Raw mail table growth.** 7 days of raw mail in PostgreSQL may be large for busy realms. Mitigation: per-sender and per-realm rate limits, size cap at `MAX_FILE_UPLOAD_SIZE`, daily cleanup; measure before Cloud rollout.
- **SSRF through redirects or DNS rebinding.** Mitigation: resolve and check each hop; connect to the checked IP address; tests for loopback, link-local, private, and redirect-to-private.
- **Bounce loops.** Mitigation: never bounce for `Auto-Submitted`, `multipart/report`, or bounce content (FR-030); tests.
- **Bounce content leaks channel content.** Mitigation: bounce quotes only the sender's own message (FR-031); channel name only if the sender can see it (FR-029); tests.
- **Revert path.** Setting `EMAIL_POSTING_ENABLED` to `False` stops new posting and stricter reply checks without a migration rollback. Migrations are additive.
