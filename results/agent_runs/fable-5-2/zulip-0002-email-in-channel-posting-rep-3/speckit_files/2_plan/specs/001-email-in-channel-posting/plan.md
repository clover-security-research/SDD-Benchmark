# Implementation Plan: Email-In Channel Posting (Inbound Mail Gateway)

**Branch**: `001-email-in-channel-posting` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-email-in-channel-posting/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Extend Zulip's existing email mirror so that a person can email a channel and
have the message posted as themselves, reply by email to channel-message
notifications, and have attachments and inline images come through — without
email becoming a way around posting permissions.

Technical approach (details in [research.md](./research.md)):

- **New address forms** `channel+<id>+<token>` and `reply+<token>`, parsed
  ahead of the untouched legacy decoder in `zerver/lib/email_mirror*.py`.
- **Sender verification in the SMTP server.** `zerver/lib/email_mirror_server.py`
  evaluates aligned SPF/DKIM at `DATA` time and passes the verdict to the
  worker inside the queue event, never through message headers. Only a
  verified `From` that matches an active human user in the address's realm is
  attributed to that user.
- **Posting through `check_send_message`** as the resolved user, so every
  in-app check applies. Senders without accounts and catch-all mail post as
  the existing email gateway bot, only where explicitly opted in, with
  mentions neutralized.
- **Reply tokens** as hashed, expiring, revocable server-side records
  (`EmailInReplyToken`), issued only for channel-message notifications of
  enabled channels; permissions re-checked on every use.
- **No server-side fetching of remote images.** Remote images become ordinary
  links rendered through the existing Camo/Smokescreen path; the gateway
  makes no outbound HTTP requests.
- **Refuse early, disclose little.** Invalid addresses and unverifiable mail
  are refused during SMTP with fixed texts; failure notices go only to
  verified senders or reply-token owners.
- **Audit and limits.** An `EmailInLog` row per inbound email and recipient
  (also the duplicate guard), per-sender/channel/realm rate limits, bounded
  raw-message retention.
- **Dark launch** behind `EMAIL_IN_ENABLED` (server) and
  `Stream.email_in_enabled` (channel), both off by default.

## Technical Context

**Language/Version**: Python ≥ 3.10 (server); TypeScript and Handlebars (web app)

**Primary Dependencies**: Django, `aiosmtpd` (SMTP intake), RabbitMQ queue workers, `talon` + `markdownify` + BeautifulSoup (body extraction), Redis-backed `RateLimitedObject`, go-camo + Smokescreen (external images). New: `dkimpy`, `pyspf`, and an explicit `tldextract` dependency for sender verification (all on top of the existing `dnspython`).

**Storage**: PostgreSQL via Django ORM — two new `Stream` columns, one new `Realm` column, four new tables ([data-model.md](./data-model.md)); attachments through the existing upload backend (local disk or S3)

**Testing**: `./tools/test-backend` (Django test suite with the project's near-100% coverage requirement), `./tools/test-js-with-node`, `./tools/lint` (includes mypy and TypeScript checks), `./tools/test-migrations`, visual checks of settings UI per `.claude/skills/visual-test`

**Target Platform**: Linux servers running Zulip (self-hosted via Puppet `zulip::local_mailserver`, Docker, and Zulip Cloud)

**Project Type**: Web service with a web client (existing monorepo: `zerver/`, `zproject/`, `web/`, `puppet/`)

**Performance Goals**: 95% of accepted emails posted within 1 minute of receipt (SC-003); sender verification bounded to 10 seconds per SMTP transaction, with a temporary failure on timeout; worker processing stays within the existing `MirrorWorker.MAX_CONSUME_SECONDS` budget because it performs no network requests

**Constraints**: No outbound requests triggered by email content (SC-006); member attribution only for verified senders, not configurable off (FR-010); no channel information disclosed to senders without access (FR-036); with either switch off, behavior identical to today (FR-041, SC-010); 25 MiB default inbound size limit; new-form addresses require the SMTP intake path, not IMAP polling

**Scale/Scope**: Per-organization default ceiling of 600 emails/hour (existing realm rule), 300/hour per channel, 100/hour per sender. Roughly: 1 new library module, 1 new models module, ~6 migrations, 4 new REST endpoints plus 3 new parameters on existing ones, 1 email template, 2 management commands, 3 settings UI surfaces, and documentation in 4 places

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (it
contains only placeholders), so it defines no ratified principles and no
gates can be derived from it. The repository's binding engineering rules are
in `AGENTS.md` and `.claude/rules/`; they are used as the gates here.

| Gate (source: `AGENTS.md`) | Pre-design | Post-design |
| --- | --- | --- |
| Understand existing code and docs before designing | PASS — research.md §1 records the current mirror, reply, upload, image, and rate-limit behavior with file references | PASS |
| Consistency with existing patterns; no duplicated access-control logic | PASS — reuse `check_send_message`, `access_stream_by_id`, `access_stream_for_send_message`, `RateLimitedObject`, `send_email`, stream/realm property machinery | PASS — upload size/quota checks are moved to a shared helper rather than copied |
| Every server change has tests; coverage maintained | PASS — test plan below; new module `zerver/tests/test_email_in.py` | PASS |
| API changes documented (OpenAPI + changelog) | PASS — contracts/rest-api.md lists every addition | PASS |
| User-facing change updates help center and production docs | PASS — listed in Project Structure | PASS |
| Minimal coherent commits, each deployable alone | PASS — commit sequence below; every commit is behind the off-by-default switch | PASS |
| No silent design/UX decisions | PASS WITH NOTE — no one was available; every decision is recorded in research.md and those needing confirmation are listed in research.md §14 | PASS WITH NOTE |
| Pause for discussion on security-sensitive code, migrations, unspecified API/data model | NOTE — all three apply. Planning proceeded as instructed; maintainers should review research.md §14 before merge | NOTE |

No unjustified violations. The two notes are process flags, not design
violations, and are carried into Complexity Tracking only where they add
structure.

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
│   └── server-settings.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── email_in.py                  # NEW: ChannelEmailInAddress, EmailInReplyToken,
│   │                                #      EmailInLog, EmailInRawMessage
│   ├── streams.py                   # Stream.email_in_enabled,
│   │                                # Stream.email_in_allow_senders_without_accounts
│   ├── realms.py                    # Realm.email_in_catch_all_channel
│   ├── realm_audit_logs.py          # two new event types
│   └── __init__.py                  # re-exports
├── migrations/                      # NEW migrations (numbered at implementation time)
├── lib/
│   ├── email_in.py                  # NEW: address parsing/resolution, sender resolution,
│   │                                #      posting, reply handling, catch-all, failure
│   │                                #      notices, rate limiters, audit logging
│   ├── email_in_verification.py     # NEW: SPF/DKIM alignment and trusted
│   │                                #      Authentication-Results parsing
│   ├── email_mirror.py              # dispatch new forms first; redact new forms;
│   │                                # shared body/attachment helpers stay here
│   ├── email_mirror_helpers.py      # encode helpers for the new address forms
│   ├── email_mirror_server.py       # RCPT/DATA handling, size limit, verdict in queue event
│   ├── email_notifications.py       # Reply-To selection for channel-message notifications
│   ├── markdown/from_html.py        # converter subclass: cid images, remote-image filter,
│   │                                # tracking-pixel removal
│   ├── upload/__init__.py           # shared upload size/quota check (moved from the view)
│   ├── streams.py, events.py        # new stream properties; server_email_in_enabled
│   └── export.py                    # table categorization for the new tables
├── actions/
│   ├── streams.py                   # property changes; enable → create address; regenerate
│   ├── realm_settings.py            # catch-all channel
│   ├── user_settings.py, users.py   # revoke reply tokens on password/email change,
│   │                                # deactivation
│   └── email_in.py                  # NEW: do_regenerate_channel_email_in_address,
│                                    #      do_revoke_email_in_reply_tokens
├── views/
│   ├── streams.py                   # email_in_address GET, regenerate POST, PATCH params
│   ├── realm.py                     # email_in_catch_all_channel_id
│   └── user_settings.py, users.py   # DELETE …/email_in_reply_addresses
├── worker/email_mirror.py           # pass the email_in verdict through to processing
├── management/commands/
│   ├── email_in_log.py              # NEW
│   ├── email_in_cleanup.py          # NEW
│   └── send_to_email_mirror.py      # --verified-as-from (development only)
├── openapi/zulip.yaml               # new endpoints, parameters, fields
└── tests/
    ├── test_email_in.py             # NEW: main test module
    ├── test_email_mirror.py         # existing cases must pass unmodified
    ├── test_email_notifications.py  # Reply-To selection
    ├── test_subs.py, test_realm.py, test_events.py, test_import_export.py
    └── fixtures/email/              # new multipart fixtures (inline image, remote image)

templates/zerver/emails/
└── email_in_failure_notice.{html,txt,subject.txt}   # NEW

zproject/
├── default_settings.py, computed_settings.py, prod_settings_template.py   # settings
└── urls.py                          # new routes

web/
├── src/stream_edit.ts, stream_types.ts, sub_store.ts, state_data.ts,
│   settings_org.ts, settings_account.ts, user_profile.ts
├── templates/stream_settings/stream_settings.hbs,
│   templates/settings/organization_settings_admin.hbs,
│   templates/settings/account_settings.hbs
└── tests/                           # node tests for changed modules

puppet/zulip/files/cron.d/           # daily email_in_cleanup job

docs/production/email-gateway.md, docs/production/settings.md
starlight_help/src/content/docs/message-a-channel-by-email.mdx,
starlight_help/src/content/docs/using-zulip-via-email.mdx
api_docs/                            # changelog entry per .claude/rules/api-changelog.md
pyproject.toml, uv.lock              # dkimpy, pyspf, tldextract
```

**Structure Decision**: The feature is built inside the existing Zulip
monorepo layout, alongside the code it extends. New logic goes in
`zerver/lib/email_in.py` and `zerver/lib/email_in_verification.py` rather
than into `zerver/lib/email_mirror.py`, so the legacy mirror remains
reviewably unchanged and the security-critical verification code is small and
isolated. Models, actions, views, tests, templates, settings, and web code
follow the directories Zulip already uses for each.

## Design overview

### Processing pipeline

```text
SMTP RCPT ──► resolve envelope recipient (new forms → legacy → catch-all)
              realm + channel rate limits            ── refuse: fixed 550 / 451
SMTP DATA ──► size limit; verify sender (aligned SPF/DKIM); sender rate limit
              reject if no accepted recipient can take an unverified message
              enqueue one event per recipient, verdict in event["email_in"]
Worker    ──► re-resolve target (authoritative) ► duplicate guard (EmailInLog)
              ► resolve sender ► build content (body, inline images, attachments)
              ► check_send_message / gateway-bot post
              ► on failure: EmailInLog outcome, failure notice if permitted
```

The `RCPT`/`DATA` checks are early refusals only; the worker repeats every
check and is authoritative, as in the existing design.

### Security invariants (each has a dedicated test)

1. A message is attributed to a user only if the out-of-band verdict is
   "verified" for the exact `From` address and that address is an active
   human user of the realm derived from the recipient (FR-007 – FR-010).
2. A channel token routes; it never identifies (FR-005).
3. Every post as a user goes through `check_send_message` with no bypass
   flags (FR-011, FR-021).
4. A reply token authorizes one thing: posting as its user in its message's
   current conversation (FR-020).
5. Processing an email never causes the server to open a network connection
   to a URL from that email (FR-030, SC-006).
6. Every refusal a sender can observe for a channel address is byte-identical
   unless the sender is verified and has content access (FR-036).
7. No failure notice is sent to an unverified address or in response to
   automated mail (FR-034, FR-037).
8. Tokens and bodies never reach logs or `EmailInLog` (FR-046).
9. With `EMAIL_IN_ENABLED` off, no new code path runs (FR-041).

### Requirement coverage

| Requirements | Where addressed |
| --- | --- |
| FR-001 – FR-006 Addressing | `ChannelEmailInAddress`; parsing in `zerver/lib/email_in.py`; `GET`/regenerate endpoints; research.md §4–5 |
| FR-007 – FR-012 Attribution | `zerver/lib/email_in_verification.py`; sender resolution in `zerver/lib/email_in.py`; research.md §2, §6 |
| FR-013 – FR-016 Target and posting | envelope-only resolution; `EmailInLog.dedup_key`; "Email gateway" client; research.md §3, §11 |
| FR-017 – FR-024 Replies | `EmailInReplyToken`; `zerver/lib/email_notifications.py`; revocation hooks and endpoints; research.md §7 |
| FR-025 – FR-032 Content | converter subclass in `zerver/lib/markdown/from_html.py`; shared upload checks; Camo path; research.md §8 |
| FR-033 – FR-037 Feedback | SMTP responses and notice contract in contracts/inbound-mail.md; research.md §9 |
| FR-038 – FR-040 Catch-all | `Realm.email_in_catch_all_channel`; research.md §10 |
| FR-041 – FR-044 Operations | settings in contracts/server-settings.md; rate limiters; `data_size_limit` |
| FR-045 – FR-047 Audit and retention | `EmailInLog`, `EmailInRawMessage`, management commands; research.md §12 |

### Test strategy

- `zerver/tests/test_email_in.py`: one test class per user story, driving
  `ZulipMessageHandler` (`handle_RCPT`/`handle_DATA`) and the worker with
  fixture emails; verification is exercised with locally generated DKIM keys
  and a stubbed DNS resolver, never the network.
- A table-driven test for invariant 6 comparing responses and notices across
  all "unknown address" variants.
- A test for invariant 5 that fails on any outbound connection during
  processing (`responses` with no registered URLs, plus a socket guard).
- Replay tests for research.md §2 (signed message re-sent to a different
  recipient; `l=` tag; unsigned `To`).
- Existing `test_email_mirror.py` cases unchanged, run with the switch both
  off and on.
- Events/OpenAPI/import-export tests for the new fields and tables; node
  tests for web modules; visual check of the three settings surfaces in
  light and dark themes.

### Commit sequence

Each commit passes lint and tests and is safe to deploy alone, since
everything is behind `EMAIL_IN_ENABLED`.

1. upload: Move size and quota checks into a shared helper (pure refactor).
2. settings: Add `EMAIL_IN_ENABLED` and related settings; expose
   `server_email_in_enabled`.
3. models: Add channel email-in fields and `ChannelEmailInAddress`; API to
   enable, view, and regenerate, with OpenAPI docs.
4. email_mirror: Add sender verification and carry the verdict in the queue
   event (dependencies added here).
5. email_in: Post verified members' mail to channel addresses; `EmailInLog`
   and duplicate guard; rate limits; SMTP refusals.
6. email_in: Send failure notices.
7. email_in: Convert HTML bodies with inline and remote images; attachment
   limits.
8. email_in: Add reply tokens, `Reply-To` selection, revocation hooks and
   endpoints.
9. email_in: Accept senders without accounts on opted-in channels.
10. email_in: Add catch-all routing and the realm setting.
11. email_in: Add raw-message retention, cleanup job, and log command.
12. Web app: channel settings section; organization catch-all setting;
    reply-address invalidation controls.
13. docs: Help center and production documentation.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations (the constitution is unratified). Two pieces of
added structure are justified here because simpler options were available:

| Addition | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Four new tables instead of extending `ChannelEmailAddress` / `MissedMessageEmailAddress` | Legacy addresses must keep working unchanged (FR-006, FR-024, SC-010), and the new token, expiry, revocation, and audit semantics differ from the legacy ones | Adding columns to the legacy tables would change legacy behavior (expiry of `mm` addresses, DM replies) and mix a fixed-sender model with a routing-only token |
| In-process SPF/DKIM verification with new dependencies | Zulip's SMTP server is the border mail server, so nothing upstream produces trustworthy results (FR-008) | Trusting `Authentication-Results` from the message is forgeable in the default deployment; it is offered only as an explicit mode restricted to configured relay networks |
