# Implementation Plan: Email-In Channel Posting (Inbound Mail Gateway)

**Branch**: `001-email-in-channel-posting` | **Date**: 2026-11-27 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-email-in-channel-posting/spec.md`

## Summary

This feature extends Zulip's existing incoming email gateway
(`zerver/lib/email_mirror*.py`, `email_server`, `MirrorWorker`). It
adds:

- posting **as the sender** when the `From` address is verified, either
  by the gateway's own DKIM/SPF check with DMARC alignment, or by an
  operator-trusted `Authentication-Results` header;
- reply-by-email for channel notifications, with expiring, revocable,
  server-side `reply+<token>` addresses;
- inline `cid:` images, and remote images fetched in the background
  through the outbound proxy (Smokescreen);
- `channel+<id>+<token>` addresses, with regeneration and per-channel
  enablement;
- an unverified-sender policy per channel;
- bounce notices only for verified senders, with rate limits;
- an opt-in catch-all to a private channel;
- new rate limits and structured audit logs.

Everything new sits behind the `EMAIL_IN_ENABLED` server setting. Legacy
addresses keep working. The schema stays close to today's: the existing
`ChannelEmailAddress` and `MissedMessageEmailAddress` models are reused,
and four columns are added (two on `Stream`, two on `Realm`). The
decisions and their rationale are in [research.md](research.md).

## Technical Context

**Language/Version**:
- Python 3.10+ (`requires-python = ">=3.10"`), Django 5.2;
- TypeScript, Handlebars and CSS for the web app.

**Primary Dependencies**:
- existing: `aiosmtpd` (SMTP server), `talon` (quote stripping),
  `zerver.lib.markdown.from_html`, `dnspython`, `tldextract`, `requests`
  through `OutgoingSession` (Smokescreen), libvips thumbnailing,
  RabbitMQ queue workers, the Redis rate limiter;
- **new**: `dkimpy` and `pyspf`, for the built-in sender verification
  (research R1).

**Storage**: PostgreSQL. There are 2 schema migrations, using
`db_default` columns on `zerver_stream` and `zerver_realm`. Uploads use
the existing backends (local or S3). Rate limits use Redis. Audit
records go to `/var/log/zulip/email_mirror.log` and `RealmAuditLog`.

**Testing**:
- `./tools/test-backend`: Django test case classes, `ZulipTestCase`,
  `assertLogs`, `mock.patch` for DNS and HTTP, `responses` for HTTP
  mocking;
- `./tools/test-js-with-node`;
- `./tools/test-migrations`;
- `./tools/lint`, which includes mypy;
- OpenAPI validation through `test_openapi`;
- visual-test skill for UI.

**Target Platform**: Linux server (Ubuntu/Debian production via Puppet,
and Docker), using the local-delivery SMTP mode or the IMAP polling mode.

**Project Type**: An established web service (Django monolith) with a
web client in the same repository.

**Performance Goals**:
- 95% of verified emails are posted within 1 minute of arrival (SC-007);
- DNS checks are bounded at about 5 s each;
- worker `MAX_CONSUME_SECONDS` goes from 5 to 30;
- remote image fetching never delays posting (FR-029).

**Constraints**:
- No `From` may ever be trusted without aligned authentication (SC-003).
- No fetches to non-public destinations (SC-005).
- No backscatter (SC-008).
- No information disclosure through bounces or SMTP replies.
- With `EMAIL_IN_ENABLED` off, the old behavior must be byte-for-byte
  identical (FR-001).
- Tokens must never appear in full in logs.

**Scale/Scope**:
- Zulip Cloud has many realms sharing one gateway domain.
- Existing per-realm limit: 50/min, 600/h.
- About 15 backend modules are touched, plus 3 new ones, about 6 web
  modules, 2 help center pages and 1 production doc.

All Technical Context unknowns were resolved in research.md. None remain
marked NEEDS CLARIFICATION.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template. The
effective constitution for this repository is therefore `AGENTS.md`
together with the documents it references
(`docs/contributing/commit-discipline.md`, `.claude/rules/*.md`). The
gates below are taken from those documents.

| # | Gate (source) | Pre-research | Post-design |
|---|---------------|--------------|-------------|
| G1 | **Understand before coding**: read the existing code and docs (AGENTS.md "Understand before coding") | PASS. The existing mirror, models, SMTP server, worker, notification `Reply-To`, `OutgoingSession`, thumbnail worker and API docs were reviewed (research "Baseline"). | PASS |
| G2 | **Consistent with existing patterns**: no parallel systems | PASS. Extends `ChannelEmailAddress`, `MissedMessageEmailAddress`, `RateLimitedObject`, `property_types`, the realm channel-setting pattern (`moderation_request_channel`), `deferred_work` and `do_update_embedded_data`. | PASS. No new models. One new action, modeled on an existing one. |
| G3 | **Tests with every change, ~98% coverage (100% for `email_mirror*`)** (AGENTS.md "Testing Requirements", `.claude/rules/testing.md`) | PASS (planned) | PASS. The quickstart test matrix covers every FR and SC. Security cases (forgery, SSRF, backscatter) are explicit tests. |
| G4 | **Minimal coherent commits**, each passing tests and safe to deploy (commit discipline) | PASS (planned). See "Commit plan". | PASS |
| G5 | **API changes documented with the double-entry changelog** (`.claude/rules/api-changelog.md`) | PASS (planned) | PASS. [contracts/rest-api.md](contracts/rest-api.md) lists every endpoint and field change for `zulip.yaml` and `api_docs/unmerged.d`. |
| G6 | **User-facing docs updated** (AGENTS.md "Help Center Documentation") | PASS (planned) | PASS. FR-041 pages are listed in Project Structure. |
| G7 | **UI changes visually verified** (`.claude/rules/ui-testing.md`) | PASS (planned) | PASS (quickstart §2) |
| G8 | **Pause for discussion**: security-sensitive code, migrations, multiple subsystems, API design (AGENTS.md "When to Pause and Discuss") | **FLAGGED**. All four triggers apply. Nobody was available, so the decisions are recorded in research.md. They must be raised with maintainers before a PR is opened (see "Review items"). | **FLAGGED**, same items |
| G9 | **Don't make UX decisions silently** (AGENTS.md "What Not To Do") | FLAGGED. New settings, labels and button placement are proposals (research R13). | FLAGGED for review |
| G10 | **No regressions**: legacy addresses and DM replies keep working (FR-003, FR-025) | PASS. The parser keeps the legacy forms, and the `EMAIL_IN_ENABLED=False` path is unchanged. | PASS |

**Gate result**: PASS. There are no unjustified violations. G8 and G9
are process flags (discussion is required), not design violations.

### Review items, to raise before opening a PR

1. **Trust model for sender verification** (research R1): dkimpy and
   pyspf as new dependencies; relaxed alignment without requiring a
   DMARC record; trusting only the topmost header for IMAP setups.
2. **Content rewrite without edit history** for remote images (research
   R7).
3. **Catch-all realm resolution** on multi-realm servers (research R9).
4. **Migrations** on `zerver_stream` and `zerver_realm` (research R14).
5. **DM reply hardening** (expiry and `From` mismatch also apply to DM
   replies) (research R6). This slightly tightens FR-025's "exactly as
   today".
6. **UI placement and copy** for the new channel, organization and user
   settings (research R13).
7. Reply-token expiry is a **server** setting, not a realm setting as in
   the spec's Key Entities (research R6).

## Project Structure

### Documentation (this feature)

```text
specs/001-email-in-channel-posting/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R14
├── data-model.md        # Phase 1: models, fields, state transitions, queue events
├── quickstart.md        # Phase 1: validation guide and test matrix
├── contracts/
│   ├── rest-api.md      # REST endpoints and fields (→ zerver/openapi/zulip.yaml)
│   ├── inbound-email.md # Address grammar, SMTP responses, verification, decision table
│   └── bounce-notice.md # Bounce email conditions, headers, context
└── tasks.md             # Phase 2 (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
pyproject.toml, uv.lock                      # + dkimpy, pyspf
zproject/
├── default_settings.py                      # EMAIL_IN_ENABLED, EMAIL_GATEWAY_TRUSTED_AUTHSERV_IDS,
│                                            #   EMAIL_GATEWAY_REPLY_TOKEN_EXPIRY_DAYS, EMAIL_GATEWAY_MAX_MESSAGE_BYTES,
│                                            #   EMAIL_GATEWAY_REMOTE_IMAGE_LIMITS
├── computed_settings.py                     # new RATE_LIMITING_MIRROR_* rules
├── prod_settings_template.py                # documented settings
└── urls.py                                  # regenerate + revoke endpoints
zerver/
├── models/streams.py                        # Stream.email_in_enabled, email_in_unverified_sender_policy (+ enum)
├── models/realms.py                         # Realm.email_in_sender_attribution_enabled, email_in_catch_all_channel
├── models/realm_audit_logs.py               # CHANNEL_EMAIL_ADDRESS_REGENERATED, USER_EMAIL_REPLY_ADDRESSES_REVOKED
├── migrations/0819_…, 0820_…                # schema only
├── lib/email_mirror_helpers.py              # new-format encode/decode, reply address encode
├── lib/email_mirror.py                      # routing, attribution, policy, reply checks, cid images,
│                                            #   rate limiters, outcome logging, redaction of new formats
├── lib/email_mirror_authentication.py       # NEW: SenderVerification, trusted-header + DKIM/SPF/alignment
├── lib/email_mirror_bounce.py               # NEW: suppression rules, rate limit, queue bounce email
├── lib/email_mirror_remote_images.py        # NEW: safe fetch, limits, upload, content rewrite
├── lib/email_mirror_server.py               # pass peer_ip/helo/mail_from; generic 550 text; data_size_limit
├── lib/email_notifications.py               # reply+ Reply-To (via create_missed_message_address)
├── lib/events.py, lib/event_schema.py, lib/event_types.py   # new realm/stream fields, server_email_in_enabled
├── actions/streams.py                       # do_regenerate_channel_email_addresses; property changes
├── actions/realm_settings.py                # catch-all channel setter (+ auto-clear on archive/make-public)
├── actions/message_edit.py                  # do_update_message_content_for_email_images
├── actions/users.py (or user_settings.py)   # do_revoke_email_reply_addresses
├── views/streams.py                         # get_stream_email_address (new format), regenerate endpoint, PATCH params
├── views/realm.py                           # PATCH /realm params
├── views/users.py                           # DELETE /users/me/email_reply_addresses
├── worker/email_mirror.py                   # pass SMTP context; MAX_CONSUME_SECONDS=30
├── worker/deferred_work.py                  # email_mirror_fetch_remote_images handler
├── management/commands/delete_expired_email_reply_addresses.py   # NEW
├── openapi/zulip.yaml                       # all API changes
└── tests/
    ├── test_email_mirror.py                 # extended
    ├── test_email_mirror_authentication.py  # NEW
    ├── test_email_mirror_bounce.py          # NEW
    ├── test_email_mirror_remote_images.py   # NEW
    ├── fixtures/email/…                     # verified/forged fixtures
    └── test_subs.py, test_realm.py, test_events.py, test_message_notification_emails.py, test_queue_worker.py
templates/zerver/emails/email_mirror_bounce.{subject.txt,html,txt}   # NEW (+ compiled source per email pipeline)
puppet/zulip/files/cron.d/…                  # daily expired-reply-address cleanup
api_docs/unmerged.d/ZF-*.md                  # API changelog entries
web/
├── src/stream_edit.ts, src/stream_settings_components.ts, src/settings_org.ts,
│   src/settings_account.ts, src/state_data.ts, src/server_events_dispatch.js
├── templates/stream_settings/copy_email_address_modal.hbs, stream_settings.hbs, settings/*.hbs
└── tests/*.test.cjs
starlight_help/src/content/docs/message-a-channel-by-email.mdx, using-zulip-via-email.mdx
docs/production/email-gateway.md
```

**Structure Decision**: Use Zulip's existing monolith layout. Gateway
logic stays in `zerver/lib/email_mirror*.py`. Three new sibling modules
keep sender verification, bounces and remote images separately testable,
and keep `email_mirror.py` from growing past about 1,000 lines. Models,
actions, views, workers, OpenAPI, web and docs each go in their usual
directory.

## Commit plan (ordering for `/speckit-tasks`)

Each commit passes lint and tests and is safe to deploy on its own,
because every new behavior is gated by `EMAIL_IN_ENABLED` (default
off) until the docs commit.

1. `email_mirror: Pass SMTP peer, HELO and envelope sender to the worker.`
   This is a no-op prep commit.
2. `email_mirror: Use generic text for RCPT-time rejections.`
   This is an independently useful hardening fix, and a candidate for a
   separate PR.
3. `dependencies: Add dkimpy and pyspf.`
4. `email_mirror: Add sender verification module.` This is pure library
   code with its own tests.
5. `settings: Add EMAIL_IN_ENABLED and gateway settings.`
6. `email_mirror: Parse and generate channel+<id>+<token> and reply+<token> addresses.`
7. `models: Add per-channel email-in settings.` (migration, API, events,
   PATCH)
8. `models: Add realm email-in attribution and catch-all settings.`
   (migration, API, events)
9. `email_mirror: Attribute verified senders and apply the unverified-sender policy.`
10. `email_mirror: Harden notification reply addresses.` (expiry, access
    re-check, `From` mismatch, revoke endpoint, cleanup command)
11. `email_mirror: Upload inline cid: images in place.`
12. `email_mirror: Fetch remote images in the background.`
13. `email_mirror: Send rate-limited delivery-failure notices.`
14. `email_mirror: Add per-sender, per-address and catch-all rate limits.`
15. `email_mirror: Route unresolvable addresses to a catch-all channel.`
16. `email_mirror: Add structured outcome logging.` Alternatively, fold
    this into each commit as it lands. The tasks step should choose.
17. `streams: Add email address regeneration endpoint and audit log.`
18. `stream_settings: Show new email address with copy and regenerate.` (web)
19. `stream_settings: Add email-in toggle and unverified-sender policy.` (web)
20. `settings_org: Add attribution toggle and catch-all channel.` (web)
21. `settings_account: Add revoke email reply addresses button.` (web)
22. `docs: Document email-in channel posting.` (help center and production
    docs)

## Complexity Tracking

| Violation / added complexity | Why Needed | Simpler Alternative Rejected Because |
|------------------------------|------------|-------------------------------------|
| New dependencies (`dkimpy`, `pyspf`) | FR-011 requires the gateway's own authentication check. Local-delivery deployments receive mail directly from the internet. | Trusting upstream headers only would make attribution impossible for the recommended local-delivery setup, or would trust forgeable headers. |
| New action that rewrites content without edit history (`do_update_message_content_for_email_images`) | FR-029 requires posting first and fetching images in the background, while still storing images as uploads. | Synchronous fetching violates FR-029. Camo previews don't store or thumbnail the image. A regular edit would show "edited" on messages the user never edited. Flagged as review item 2. |
| Three new `email_mirror_*` modules | Separation of security-critical concerns, for focused tests and review | One large file would mix DNS, HTTP and email-sending concerns, and would be harder to audit. |
