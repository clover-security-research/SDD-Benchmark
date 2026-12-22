# Implementation Plan: Email-In Channel Posting (Inbound Mail Gateway)

**Branch**: `001-email-in-channel-posting` | **Date**: 2026-11-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-email-in-channel-posting/spec.md`

## Summary

Extend Zulip's existing inbound email mirror so that:

1. Each channel can have one canonical, regenerable inbound address
   (`channel+<id>+<token>@<gateway>`) that is enabled per channel.
2. Mail to that address is posted **as the sending Zulip user only when DKIM/SPF/DMARC
   authentication passes**. Otherwise it is posted as the Email Gateway bot, labeled with the unverified sender.
3. Channel notification emails carry limited `reply+<token>` reply addresses (30 days / 10 uses, permissions rechecked on every use).
4. Attachments, inline `cid:` images and (through Smokescreen only, in the background) public remote images are stored as normal uploads.
5. Authenticated senders get rate-limited error replies that don't reveal private information.
6. Organizations can opt into catch-all routing to a private channel.

The technical approach reuses the existing pieces: `aiosmtpd`
`email_server` → `email_mirror` queue → `MirrorWorker` →
`zerver/lib/email_mirror.py`. It extends the existing `ChannelEmailAddress`
and `MissedMessageEmailAddress` models. Authentication is added in the SMTP
server, which is the receiving MTA in standard deployments, with the
`authheaders` library. The result travels in the queue event, never in
headers. All design decisions are in [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.10+ (server; matches the repo's `pyproject.toml` / `dnspython<2.9.0` constraint) and TypeScript (web app)

**Primary Dependencies**: Django; aiosmtpd (`email_server`); talon + `zerver.lib.markdown.from_html` (body extraction); RabbitMQ queue workers (`email_mirror`, `deferred_work`); Smokescreen via `zerver.lib.outgoing_http.OutgoingSession`; **new**: `authheaders` (with `dkimpy`, `authres`, `publicsuffix2`) and `pyspf` for DKIM/SPF/DMARC (R2, needs maintainer approval)

**Storage**: PostgreSQL. Three schema migrations (new columns on `Stream`, `Realm`, `MissedMessageEmailAddress`; a column plus a constraint swap on `ChannelEmailAddress`). Uploads go through the existing `zerver.lib.upload` backends (local/S3).

**Testing**: Django test runner via `./tools/test-backend` (`zerver/tests/test_email_mirror.py`, `test_subs.py`, `test_realm.py`, `test_events.py`, `test_openapi.py`, `test_message_notification_emails.py`, `test_migrations.py`); `responses` for HTTP mocking; node tests via `./tools/test-js-with-node`; `visual-test` skill for UI

**Target Platform**: Linux server (Ubuntu/Debian production installs managed by puppet; Zulip Cloud)

**Project Type**: Web service + web app (monorepo: Django backend `zerver/`, frontend `web/`)

**Performance Goals**: SC-006, 95% of inbound messages posted within 30 s of receipt. `MirrorWorker.MAX_CONSUME_SECONDS = 5` stays met because remote image fetching moves to `deferred_work`. DNS-based authentication runs in `email_server` with a 5 s timeout and doesn't block the event loop.

**Constraints**: No requests to internal networks (SC-004): fetching fails closed with no proxy, `allow_redirects=False`, IP-literal pre-filter. Error replies only to authenticated, non-auto-submitted senders (SC-007). Rate limits: per realm (existing), per sender 30/10 min, error replies 5/h, catch-all 60/h. Email-in is off by default at server, channel and catch-all level. Raw MIME is never stored.

**Scale/Scope**: Zulip Cloud (many realms) and self-hosted. About 10 backend files changed, 3 migrations, 1 new email template, 2 REST changes + 1 new endpoint, channel and organization settings UI, 2 help center pages and 1 production doc.

No `NEEDS CLARIFICATION` items remain. Each is resolved in [research.md](./research.md) (R1–R14).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template. **[Decided]** The project's
real governing principles are in `AGENTS.md` (loaded through `.claude/CLAUDE.md`) and
`.claude/rules/*.md`, so the gates below come from those.

| # | Gate (source) | Pre-research | Post-design | Notes |
|---|---------------|--------------|-------------|-------|
| G1 | Understand before coding: existing code, docs and history read (AGENTS.md "Understand before coding") | PASS | PASS | Existing pipeline mapped in research.md "Findings". Commit `7efd59b6d7` (upstream removal of reply limits) found and handled (R6). |
| G2 | Be consistent with existing code, with no parallel subsystems (AGENTS.md "Code Style") | PASS | PASS | Reuses `ChannelEmailAddress`, `MissedMessageEmailAddress`, `RateLimitedObject`, `OutgoingSession`, `deferred_work`, `send_email`, `upload_message_attachment`, `do_update_message`. No new model or queue. |
| G3 | Avoid duplicating access-control logic (AGENTS.md "Keep everything well factored… especially where access control… is involved") | PASS | PASS | All posting goes through `access_stream_for_send_message` / `check_send_message` / `internal_send_stream_message`. Channel admin checks use the existing `can_administer_channel_group` helpers. |
| G4 | Testing: about 98% coverage, with tests in the same commit (AGENTS.md "Testing Requirements", `.claude/rules/testing.md`) | PASS | PASS | Test plan in research R14 and quickstart §1. Each SC maps to tests. |
| G5 | API changes use the double-entry changelog (`.claude/rules/api-changelog.md`) | PASS | PASS | contracts/rest-api.md. The `ZF-` placeholder flow is specified. |
| G6 | User-facing changes update the help center (AGENTS.md "Help Center Documentation") | PASS | PASS | FR-037 pages plus `docs/production/email-gateway.md`. |
| G7 | UI changes are visually verified (`.claude/rules/ui-testing.md`) | PASS | PASS | quickstart §3. |
| G8 | Commit discipline: minimal coherent commits, with moves/refactors separate (AGENTS.md) | PASS | PASS | Commit sequence below. |
| G9 | "When to Pause and Discuss": security-sensitive code, migrations, new dependencies, behavior across subsystems | **FLAG** | **FLAG** | All four apply. They don't block *planning*, but the plan must be reviewed by maintainers before implementation, and the PR must call them out. Justified in Complexity Tracking. |
| G10 | Don't make design/UX decisions silently (AGENTS.md "What Not To Do") | PASS | PASS | Every decision that goes beyond the spec is marked **[Decided]** in research.md and listed under "Decisions needing review" below. |

**Gate result**: PASS with G9 flagged for maintainer discussion. There are no unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-email-in-channel-posting/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R14
├── data-model.md        # Phase 1: model changes, states, constraints
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── inbound-email-addresses.md   # address grammar, acceptance, auth, rendered content
│   ├── rest-api.md                  # /register, channel, realm, email_address endpoints
│   ├── queue-events.md              # email_mirror + deferred_work payloads
│   └── error-reply-email.md         # when/what error replies send
├── checklists/requirements.md       # (from /speckit-specify)
└── tasks.md             # Phase 2 (/speckit-tasks — not created here)
```

### Source Code (repository root)

```text
zproject/
├── default_settings.py        # EMAIL_IN_ENABLED, EMAIL_GATEWAY_TRUSTED_AUTHSERV_IDS,
│                              # EMAIL_GATEWAY_CATCH_ALL_REALMS, EMAIL_IN_REPLY_TOKEN_LIFETIME,
│                              # EMAIL_IN_REPLY_TOKEN_MAX_USES, EMAIL_IN_MAX_REMOTE_IMAGES,
│                              # MAX_EMAIL_IN_TOTAL_ATTACHMENT_BYTES, EMAIL_IN_ERROR_REPLY_EXCERPT_LENGTH
├── computed_settings.py       # RATE_LIMITING_MIRROR_SENDER_RULES, _EMAIL_IN_ERROR_REPLY_RULES,
│                              # _EMAIL_IN_CATCH_ALL_RULES (next to RATE_LIMITING_MIRROR_REALM_RULES)
└── prod_settings_template.py  # documented commented-out settings

zerver/
├── models/streams.py          # Stream.email_in_enabled; ChannelEmailAddress.is_channel_address + constraints
├── models/realms.py           # Realm.email_in_catch_all_channel, email_in_remote_images_enabled
├── models/scheduled_jobs.py   # MissedMessageEmailAddress.expires_at
├── models/realm_audit_logs.py # CHANNEL_EMAIL_ADDRESS_REGENERATED
├── migrations/08xx_*.py       # one migration per model change
├── lib/email_mirror_helpers.py   # parse/encode channel+ and reply+ addresses
├── lib/email_mirror.py           # authentication evaluation, attribution, reply tokens,
│                                 # cid/remote image handling, error replies, catch-all,
│                                 # new RateLimitedObject subclasses, outcome logging
├── lib/email_mirror_server.py    # DMARC check at DATA; per-sender RCPT limit; new event keys
├── lib/email_notifications.py    # Reply-To uses reply+ token for channel messages
├── lib/send_email.py             # Auto-Submitted header support for error replies
├── lib/events.py / actions/realm_settings.py / actions/streams.py   # new settings & events
├── views/streams.py              # email_in_enabled param; channel_email_address; regenerate endpoint
├── views/realm.py                # catch-all + remote-image settings
├── worker/email_mirror.py        # pass new event keys through
├── worker/deferred_work.py       # email_mirror_fetch_remote_images handler
├── management/commands/email_mirror.py              # IMAP path: header-trust auth
├── management/commands/delete_expired_reply_tokens.py  # daily cleanup (new)
├── openapi/zulip.yaml
└── tests/test_email_mirror.py (+ test_subs, test_realm, test_events, test_message_notification_emails, fixtures/emails/*)

zproject/urls.py                  # POST streams/<id>/email_address/regenerate
templates/zerver/emails/email_in_error.{subject.txt,txt,html}
puppet/zulip/files/cron.d/        # schedule for delete_expired_reply_tokens
api_docs/unmerged.d/ZF-*.md

web/src/stream_edit.ts, stream_settings_ui.ts, settings_org.ts, settings_config.ts, state_data.ts (types)
web/templates/stream_settings/*.hbs, web/templates/settings/organization_settings_admin.hbs
web/tests/*.test.cjs

starlight_help/src/content/docs/message-a-channel-by-email.mdx
starlight_help/src/content/docs/using-zulip-via-email.mdx
docs/production/email-gateway.md
pyproject.toml, uv.lock          # authheaders, pyspf
```

**Structure Decision**: Zulip's existing monorepo layout. The backend logic stays in
the existing email-mirror modules (`zerver/lib/email_mirror*.py`). Models,
actions, views, workers and frontend follow the directories in
`docs/subsystems/directory-structure.md`. No new top-level packages.

## Processing pipeline (post-design)

```text
SMTP (email_server)                               IMAP (manage.py email_mirror)
  RCPT: parse address → feature gate → realm/sender rate limit → early ACL
  DATA: authheaders DMARC check (peer IP, HELO, MAIL FROM)
  queue email_mirror {rcpt_to, msg_base64, mail_from, sender_authentication}
                         │
MirrorWorker → process_message(message, rcpt_to, mail_from, sender_authentication)
  1. classify address: reply+ | channel+ | mm (legacy) | legacy channel | unknown
  2. auth = event result or trusted Authentication-Results (else unauthenticated)
  3. per-sender rate limit (IMAP path)
  4. reply+   → token valid? → sender mismatch? → check_send_message as token user
     channel+ → enabled? → attribute (auth + unique active realm user) → permission → post
     unknown  → catch-all realm mapped? enabled? private? rate limit → post as gateway bot
     legacy   → unchanged code path
  5. content: body → cid rewrite → attachments (size checks) → remote images as links
  6. post; if remote images → deferred_work email_mirror_fetch_remote_images
  7. on failure → maybe_send_error_reply (FR-027 rules)
  8. log_inbound_outcome (exactly once)
```

## Planned commit sequence (for tasks.md)

Each commit passes lint and tests on its own. Earlier commits don't depend on later ones.

1. `email_mirror: Extract outcome logging into log_inbound_outcome.` A no-op refactor so that each message gets exactly one log line.
2. `requirements: Add authheaders and pyspf.` Separate from the code that uses them.
3. `email_mirror: Authenticate inbound senders in email_server.` Adds the queue keys and the trusted-authserv header path. No behavior change yet beyond logging the result.
4. `models: Add Stream.email_in_enabled and canonical ChannelEmailAddress.` Adds the migration, the action, the API param/field, the events and the server flag in `/register`.
5. `email_mirror: Accept channel+<id>+<token> addresses with sender attribution.`
6. `streams: Add endpoint to regenerate the channel email address.`
7. `email_mirror: Add per-sender inbound rate limit.`
8. `email_mirror: Issue expiring reply+ tokens for channel notification emails.` Adds the migration, the cleanup command and cron.
9. `email_mirror: Upload inline cid images and enforce attachment size limits.`
10. `email_mirror: Fetch remote images in the background through Smokescreen.` Adds the realm setting and migration.
11. `email_mirror: Send error replies to authenticated senders.` Adds the template and the send_email header support.
12. `email_mirror: Add opt-in catch-all routing to a private channel.` Adds the realm setting.
13. `stream_settings: Add email-in toggle, address display and regenerate.` (web)
14. `settings_org: Add email-in catch-all and remote image settings.` (web)
15. `help: Document email-in channel posting.` Covers the help center and production docs.

## Decisions needing maintainer review

These are recorded here because nobody was available to answer questions. All are detailed in research.md:

- New dependencies `authheaders` / `pyspf` (R2).
- `dmarc=pass` is strictly required for attribution, and `dmarc=none` isn't accepted (R2).
- Legacy channel addresses aren't gated by `email_in_enabled` (R5).
- Reply limits apply only to new `reply+` tokens. Legacy `mm` tokens stay unlimited, as decided upstream in `7efd59b6d7` (R6).
- Remote image fetching is turned off whenever there is no outbound proxy (R7). Fetched images are applied as a recorded message edit (R7).
- Catch-all realm mapping comes only from the explicit `EMAIL_GATEWAY_CATCH_ALL_REALMS` server setting (R9).
- Audit records are log lines rather than a table, and raw MIME is never kept (R11).

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New third-party dependencies (`authheaders`, `pyspf`) | Without DKIM/SPF/DMARC verification, sender attribution would be trivially forgeable (Security Decision 1), and Zulip's aiosmtpd server is the receiving MTA, so nothing upstream verifies mail | Trusting `Authentication-Results` alone is forgeable without a trusted MTA. Reinstalling Postfix + OpenDKIM/OpenDMARC reverses the decision to remove Postfix. A custom DKIM verifier means writing security-critical crypto ourselves. |
| Three schema migrations | New per-channel, per-realm and per-token state is required by FR-003, FR-018, FR-026 and FR-030 | Storing the state in settings or Redis would lose per-channel admin control and auditability. All new columns use `db_default`/nullable fields, so no large-table rewrites. |
| Security-sensitive changes across several subsystems (SMTP server, workers, notifications, channel and realm settings, web UI) | The PRD's user goals span all of them | Splitting into separate PRs is planned (commit sequence above). The sequence can be split into PRs after commits 3, 8 and 12. |
