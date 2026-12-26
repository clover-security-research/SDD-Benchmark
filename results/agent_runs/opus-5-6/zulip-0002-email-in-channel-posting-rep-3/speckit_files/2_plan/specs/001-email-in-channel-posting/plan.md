# Implementation Plan: Email-In Channel Posting

**Branch**: `001-email-in-channel-posting` | **Date**: 2026-12-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-email-in-channel-posting/spec.md`

## Summary

Let people post to channels and answer notifications by email under their own name, with the same permissions as in the app.

The work extends Zulip's existing incoming email gateway. The mail server checks the sender's DKIM signature before accepting a message, so forged mail is refused without generating new email. A queue worker then resolves the channel and sender, applies the normal `check_message` rules, and posts. New addresses use separate formats and code paths, so existing generated and reply addresses keep working unchanged.

## Decisions to confirm before implementation

Nobody was available to answer questions, so these were decided during planning. They come on top of the six PRD departures already listed in the spec.

| Decision | Effect | Research |
| --- | --- | --- |
| Senders need a DKIM signature from their own domain; SPF alone is not enough | Some domains, including Microsoft 365 tenants without DKIM set up, cannot use email-in | R1 |
| The channel must be in `To` or `Cc` | Mail using `Bcc` or a forwarding alias is refused. This stops a copied email from being replayed into a channel | R2 |
| Misaddressed mail is collected only on servers with one organization | User Story 7 will not work on Zulip Cloud, where the design partners are | R12 |
| Processing records are kept for 90 days | The spec sets no period; records contain email addresses | R17 |
| The outbound proxy denies two more address ranges by default | Affects all outgoing requests, not just email | R9 |

Check the first two against the three design partners' domains first. If a partner's mail is not signed, the feature will not work for them.

## Technical Context

**Language/Version**: Python 3.10+ on the server; TypeScript and Handlebars in the web app

**Primary Dependencies**: Django, aiosmtpd, dnspython, talon, markdownify and pyvips (existing); `dkimpy`, `pyspf` and `publicsuffixlist` (new)

**Storage**: PostgreSQL (two new tables, two new columns); Redis for rate limits; RabbitMQ (one new queue); the existing upload backend; a private local directory for short-term raw mail

**Testing**: `tools/test-backend`, `tools/test-js-with-node`, `tools/lint` (includes mypy). Tests must work offline

**Target Platform**: Zulip Cloud and self-hosted Linux servers, for direct mail delivery and IMAP polling

**Project Type**: Web application (Django server and web client)

**Performance Goals**: 95% of accepted mail without remote images posted within 1 minute

**Constraints**: 20 seconds for verification; 60 seconds for all of an email's images; 32 MB per message; no change in behaviour while the feature is off

**Scale/Scope**: Three design partners first, then all self-hosted servers in 15.0. Existing limit of 600 emails per hour per organization

No unknowns remain; see [research.md](research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The constitution is an unfilled template, so the gates come from `AGENTS.md`, as the spec assumes.

| Gate | Before research | After design |
| --- | --- | --- |
| Understand existing code first | Pass | Pass: findings are listed in research.md |
| Follow existing patterns | Pass | Pass: reuses the gateway, `check_message`, `OutgoingSession`, the rate limiter and the `moderation_request_channel` pattern |
| Small commits that each work alone | Pass | Pass: see Delivery Order |
| Tests in the same commit, working offline | Pass | Pass: real-provider and proxy checks are separate staging steps |
| API changes documented and compatible | Pass | Pass: additions only |
| No silent design decisions | Pass | Pass: listed above and in research.md |
| Pause for security-sensitive code, migrations and new API design | Applies | **Open**: all three apply. Planning may finish, but maintainers should review this plan before implementation |

## Project Structure

### Documentation (this feature)

```text
specs/001-email-in-channel-posting/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── smtp.md
│   ├── http-api.md
│   └── settings-and-ui.md
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/
├── lib/
│   ├── email_in/                      # New
│   │   ├── addresses.py               # Parse, classify and create addresses
│   │   ├── verification.py            # DKIM, alignment, recipient binding
│   │   ├── receive.py                 # Shared by SMTP and polling: verify, limit, record, queue
│   │   ├── process.py                 # Worker: resolve, authorize, post
│   │   ├── content.py                 # Body, embedded images, files, mention silencing
│   │   ├── remote_images.py           # Fetch through the outgoing proxy
│   │   └── notices.py                 # Reasons and failure notices
│   ├── email_mirror.py                # Existing behaviour; helpers reused
│   ├── email_mirror_server.py         # RCPT classes, DATA on original bytes
│   ├── email_notifications.py         # Choose the reply address format
│   ├── events.py, event_types.py, event_schema.py
│   └── export.py, import_realm.py
├── actions/
│   ├── channel_email_settings.py      # New: enable, replace, external senders, audit
│   ├── realm_settings.py, streams.py
│   └── users.py                       # Clear external permission on deactivation
├── models/
│   ├── inbound_email.py               # New
│   └── streams.py, scheduled_jobs.py, realms.py, realm_audit_logs.py
├── migrations/                        # After 0818
├── views/streams.py, views/realm.py
├── worker/
│   ├── base.py                        # Redact raw mail in error logs
│   ├── email_mirror.py
│   └── email_in_slow.py               # New
├── management/commands/
│   ├── clean_up_inbound_email.py      # New
│   └── email_mirror.py, send_to_email_mirror.py
├── openapi/zulip.yaml
└── tests/test_email_in.py, test_email_in_verification.py, test_email_in_images.py  # New
templates/zerver/emails/email_in_refused.*, email_in_misaddressed.*                 # New
web/src/stream_edit.ts, settings_org.ts, settings_components.ts, admin.ts, state_data.ts
web/templates/stream_settings/, web/templates/settings/organization_settings_admin.hbs
web/tests/
zproject/default_settings.py, computed_settings.py, prod_settings_template.py, urls.py
puppet/zulip/                          # Worker, cleanup job, proxy deny ranges
starlight_help/src/content/docs/message-a-channel-by-email.mdx, using-zulip-via-email.mdx
templates/zerver/integrations/email.md # Kept in step with using-zulip-via-email.mdx
docs/production/email-gateway.md
```

**Structure Decision**: Use Zulip's existing layout. New mail logic goes in its own package, `zerver/lib/email_in/`, so that verified and unverified paths cannot be confused and the security-critical part can be reviewed alone. `email_mirror.py` keeps today's behaviour.

## Design

### Receiving

1. At `RCPT TO`, classify the address. Existing addresses follow today's path. All others are accepted without revealing whether they exist.
2. At `DATA`, verify the sender on the original bytes. Unverified mail gets `550`, and temporary problems get `451`.
3. Apply rate limits, write one record per recipient, queue the work and reply `250`.

Polling calls the same code. It leaves a message in the mailbox wherever SMTP would reply `451`.

### Processing

The worker follows the ordered steps in [contracts/smtp.md](contracts/smtp.md#worker-order). Three properties matter most:

- **Permissions are not reimplemented.** Members' mail goes through `check_message` as that member, with no bypass flags.
- **Nothing is stored or fetched for refused mail.** A full check runs before any upload or image request, and again when posting.
- **Mail is posted once.** The message and its outcome commit in the same transaction.

### Threats and defences

| Threat | Defence |
| --- | --- |
| Forged `From` | Aligned DKIM signature required |
| Genuine email replayed to a channel | Recipient binding, 5-day window, duplicate detection |
| Added or repeated headers | Repeated headers refused; key headers must be signed |
| Forwarded notification used to impersonate | Reply address accepts only the user it was issued to |
| Leaked channel address | Grants nothing by itself, and can be replaced |
| Probing for private channels | Identical replies and notices |
| Email that makes the server fetch internal pages | Proxy checks every connection; no proxy, no fetch |
| Zulip used to send spam | Notices only to verified senders, limited, without the body |
| Mail loops | Automated mail never triggers a notice; notices are marked automated |
| Mention spam from outside | Mentions silenced, then checked after rendering |
| Hostile or huge mail | Size, part and depth limits, plus timeouts |
| Raw mail left in logs | Events redacted in worker error files and Sentry |

## Delivery Order

Each step can be merged alone, and the feature stays off until an operator enables it. Tests and documentation ship with the step they describe.

1. **Groundwork**: proxy deny ranges (a separate PR, since it is useful alone), worker event redaction, new dependencies.
2. **Verification**: `addresses.py` and `verification.py` with the full test matrix. No callers yet.
3. **Models and administration**: tables, settings, audit events, API endpoints.
4. **Channel posting** (US1): receiving, records, member posts, rate limits. Attachments get a "not included" note until step 7. Includes basic failure notices, because refusals must be reported from the start.
5. **Channel settings interface** (US3).
6. **Replies** (US2): new reply addresses, expiry and current-location lookup.
7. **Files and images** (US4): embedded files first, then remote images with the slow queue.
8. **External senders** (US5).
9. **Remaining notices and cleanup** (US6): limits, retention, pending record sweep.
10. **Misaddressed mail** (US7).

Do not enable the feature in production before step 9, which completes the abuse and retention controls. Steps 1 to 6 are the P1 stories and suit internal testing.

## Main Risks

| Risk | Response |
| --- | --- |
| Partners' mail lacks a usable DKIM signature | Test their domains before starting step 4 |
| Verification slows the mail server | Bounded thread pool and 20-second limit; watch `451` rates |
| `pyspf` is old | Used for one check only; can be removed (R4) |
| An operator uses a proxy that does not block internal addresses | Documented requirement; cannot be detected reliably |
| DNS answers are forged | Recommend a local validating resolver in the server documentation |

## Complexity Tracking

No gate is violated. These additions go beyond the minimum:

| Addition | Why needed | Simpler alternative rejected because |
| --- | --- | --- |
| New `email_in_slow` queue | Slow image hosts would delay all incoming mail | The existing queues would delay other work or wait behind exports |
| Three dependencies | Signature, SPF and domain-suffix rules are error-prone to write | Trusting upstream headers depends on each operator's mail setup |
| Separate `ChannelEmailSettings` table | Keeps verified addresses apart from unverified ones | Reusing `ChannelEmailAddress` risks applying the weaker rules |
