# Implementation Plan: Email-In Channel Posting

**Branch**: `001-email-in-channel-posting` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-email-in-channel-posting/spec.md`

## Summary

Add a second, identity-verified path beside Zulip's existing email mirror. Mail to `channel+<id>+<token>@…` and `reply+<token>@…` is authenticated during the SMTP exchange (aligned SPF or DKIM, verified by the gateway), stored briefly in PostgreSQL, and posted by a new `email_in` queue worker through the same `check_message` / `do_send_messages` path the app uses. The existing generated addresses and `mm…` reply addresses keep their code path and behavior.

The design rests on five decisions, detailed in [research.md](./research.md):

1. **Authenticate before accepting (R1–R4).** Unverified mail gets a `550` and nothing is stored, looked up, or emailed. The raw bytes from the wire are verified, never a re-serialized message.
2. **Accounts match on exact ASCII-normalized addresses (R5)**, so Unicode case folding cannot turn a look-alike domain into a colleague.
3. **One database row per email and target (R6)** is the log record, the duplicate guard, and the only store of raw content. The row is marked posted in the transaction that creates the message.
4. **Permission parity by reuse (R8).** `check_message` runs once before any upload and again when posting.
5. **Remote images are fetched after posting (R10)**, from an address the server resolved, checked and pinned itself, with Smokescreen as a second layer.

## Technical Context

**Language/Version**: Python ≥ 3.10 (server); TypeScript and Handlebars (web app); Puppet (deployment)

**Primary Dependencies**: Existing: Django 5.2, aiosmtpd 1.4.6, dnspython 2.8, talon, markdownify, pyvips, python-magic, requests/urllib3, pika, redis. New in the `prod` group: `dkimpy`, `pyspf`, `authres`, `tldextract` (the last is already locked as a development dependency). See R2.

**Storage**: PostgreSQL (three new tables, new columns on `Stream` and `Realm`); existing upload backend (local or S3); Redis for rate limits; RabbitMQ carries row IDs only

**Testing**: `./tools/test-backend`, `./tools/test-js-with-node`, `./tools/lint` (includes mypy); offline, with DNS and HTTP faked; `/visual-test` for UI

**Target Platform**: Linux servers, both self-hosted and Zulip Cloud; web/desktop app for settings

**Project Type**: Web service with web frontend, SMTP server, and queue workers

**Performance Goals**: 95% of accepted mail posted within 1 minute (SC-003). Sender verification has a 20-second overall deadline and must not block the SMTP event loop or legacy recipients.

**Constraints**: No behavior change to legacy addresses (SC-011). No email to unverified addresses (SC-007). No request to non-public hosts (SC-006). No database write or target lookup for unverified mail beyond its bounded log record.

**Scale/Scope**: Three design partners at launch; default limits of 10/minute and 100/hour per sender plus the existing per-organization limit. All 46 functional requirements are covered (see [Requirement coverage](#requirement-coverage)).

No NEEDS CLARIFICATION items remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template and defines no gates. As the spec records, `AGENTS.md` governs, so the gates below come from it.

| Gate (from `AGENTS.md`) | Before research | After design |
|---|---|---|
| Understand existing code; follow its patterns | Pass | Pass: reuses `check_message`, `upload_message_attachment`, `RateLimitedObject`, `do_set_realm_stream`, `StreamUpdateEvent`, `send_email`, `OutgoingSession` |
| Avoid duplicating access-control code | Pass | Pass: no permission rule is reimplemented (R8) |
| Minimal, coherent commits, each safe to deploy | Pass | Pass: see [Delivery order](#delivery-order); unreachable until `EMAIL_IN_ENABLED` is set |
| Tests with each change, offline | Pass | Pass: DNS and HTTP entry points are injectable |
| API changes use the double-entry changelog | Pass | Pass: `tools/create-api-changelog`; `API_FEATURE_LEVEL` untouched |
| User-facing change updates the help center | Pass | Pass: documentation listed below |
| Discuss security-sensitive code, migrations, API design, unapproved product decisions | **Flagged** | **Flagged**: see below |

The last gate asks for a pause to discuss. Nobody was available, so planning continued as instructed. **Before merging**, maintainers should review: sender verification (R1–R5), the image fetcher (R10), the migration ([data-model.md](./data-model.md)), and the API ([contracts/api.md](./contracts/api.md)). The six PRD departures in the spec's Assumptions still need PM and engineering confirmation.

## Project Structure

### Documentation (this feature)

```text
specs/001-email-in-channel-posting/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md           # REST endpoints, events, register data
│   ├── smtp.md          # Addresses, SMTP/IMAP behavior, delivery notices
│   └── settings.md      # Server settings and operator commands
└── tasks.md             # Created later by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/
├── lib/
│   ├── email_in/                     # NEW package
│   │   ├── addresses.py              # Parse, build and classify gateway addresses
│   │   ├── verification.py           # Author, SPF/DKIM, alignment, replay checks (no DB access)
│   │   ├── receive.py                # Limits, dedupe, store and enqueue; shared by SMTP and IMAP
│   │   ├── process.py                # Resolve target and account, authorize, post
│   │   ├── content.py                # Body, embedded images, attachments, placeholders
│   │   ├── remote_images.py          # Pinned-address image fetcher
│   │   └── notices.py                # Refusal reasons and delivery notices
│   ├── email_mirror.py               # Unchanged behavior; small helpers extracted for reuse
│   ├── email_mirror_server.py        # Route new-style recipients; override handle_DATA
│   ├── email_notifications.py        # Choose reply address type
│   ├── send_email.py                 # Pass through In-Reply-To and Auto-Submitted
│   ├── markdown/from_html.py         # Converter subclass hook for images
│   ├── streams.py, subscription_info.py, types.py
│   ├── events.py, event_types.py, event_schema.py
│   └── export.py                     # Exclude the new tables
├── actions/
│   ├── email_in.py                   # NEW: channel options, replace address, apply stored images
│   ├── realm_settings.py, streams.py
├── models/
│   ├── email_in.py                   # NEW: ChannelInboundAddress, ChannelReplyAddress, InboundEmail
│   ├── streams.py, realms.py, realm_audit_logs.py
├── migrations/0819_email_in.py       # Next free number when implemented
├── worker/
│   ├── email_in.py                   # NEW queue worker
│   └── embed_links.py                # New event type for remote images
├── management/commands/
│   ├── email_mirror.py               # Yield raw bytes; keep mail on temporary failure
│   ├── clean_up_inbound_email.py     # NEW
│   └── retry_inbound_email.py        # NEW
├── views/streams.py, views/realm.py
├── openapi/zulip.yaml
└── tests/test_email_in*.py           # NEW, plus fixtures/email_in/

templates/zerver/emails/email_in_notice.{subject.txt,txt,html}
web/src/{stream_edit,stream_data,stream_events,stream_types,stream_ui_updates,settings_org,settings_components,server_events_dispatch,state_data,admin}.*
web/templates/stream_settings/stream_settings.hbs
web/templates/settings/organization_settings_admin.hbs
zproject/{default_settings,computed_settings,prod_settings_template,urls}.py
puppet/zulip/manifests/{app_frontend_base,app_frontend_once}.pp
puppet/kandra/files/nagios4/conf.d/services.cfg
scripts/lib/check_rabbitmq_queue.py
docs/production/email-gateway.md
starlight_help/src/content/docs/{message-a-channel-by-email,using-zulip-via-email}.mdx
templates/zerver/integrations/email.md     # Mirrors using-zulip-via-email.mdx
```

**Structure Decision**: Extend the existing server and web app. New logic goes in a `zerver/lib/email_in/` package because its trust model is the opposite of `email_mirror.py`'s, where holding the address is sufficient. Separate modules make it hard to reach posting code without a verified sender. `verification.py` has no database access, so it can run in a worker thread and be tested alone.

## Processing Flow

```text
SMTP RCPT ── legacy address ─────────────► existing path, unchanged
   │ channel+/reply+/catch-all candidate (syntax only; never says whether it exists)
   ▼
SMTP DATA ─ source limit ─ verify author ─ replay checks ──fail──► 550 (temporary: 451)
   │ verified
   ▼
sender/organization limits (450) ─► insert InboundEmail (dedupe) ─► 250 ─► queue email_in {id}
   ▼
Worker: resolve target ─ match account ─ authorize ─ check sizes ──refuse──► notice, raw content deleted
   │ dry-run check_message passes
   ▼
upload files ─► ONE TRANSACTION {lock row, re-check, send message, mark posted, delete raw}
   ▼
queue embed_links {remote images} ─► fetch ─► replace placeholders once
```

`EMAIL_IN_ENABLED` is checked at RCPT and again in the worker. The organization and channel switches are checked in the worker and inside the final transaction.

## Delivery Order

Each step is one or more commits that pass lint and tests alone.

1. **Dependencies and settings.** Add packages, bump `PROVISION_VERSION` (minor), add settings defaulting to off.
2. **Models and migration.** Tables, columns, export exclusions, audit event type.
3. **Prep refactors, no behavior change.** Extract subject-to-topic and body helpers from `email_mirror.py`; make the IMAP command retain raw bytes; add optional headers to `send_email`.
4. **Addresses and sender verification**, with the adversarial test suite. Nothing calls it yet.
5. **Channel and organization settings API**, events and API documentation (User Story 2).
6. **Receiving and posting** over SMTP: text, attachments and embedded images; rate limits; worker, Puppet and monitoring entries (User Stories 1 and 4, partly).
7. **Delivery notices** (User Story 6). Until this lands, refusals are only logged, so do not enable the feature for users before it.
8. **Reply addresses** (User Story 3).
9. **External senders** (User Story 5).
10. **Remote images** (rest of User Story 4). Until this lands, a placeholder is shown.
11. **IMAP polling** support.
12. **Catch-all** (User Story 7).
13. **Cleanup and retry commands** with cron. Required before production use, because log retention and raw-content deletion depend on it.
14. **Web UI**: channel settings, then organization settings.
15. **Documentation**: help center and operator guide. API documentation ships with steps 5 and 12.

## Testing Strategy

- **Verification** (`test_email_in_verification.py`): sign real messages with `dkim.sign` and a key generated in the test, serving keys and SPF records from an in-memory DNS fake. Cover forged `From`, multiple `From`, display-name spoofing, Unicode look-alikes, forged `Authentication-Results`, `l=` tags, unsigned recipients, added headers, old dates, public-suffix alignment, and DNS timeouts.
- **Permission parity (SC-005)**: one table-driven test runs every channel permission setting and role through both `POST /messages` and email, and compares the results.
- **Image fetching (SC-006)**: unit-test address checks, redirects, and an address that changes between resolution and connection, using a local listener.
- **Leak checks (SC-007)**: for every refusal reason, assert on the full `mail.outbox` and SMTP reply.
- **Legacy (SC-011)**: `test_email_mirror.py` passes unmodified, and also with `EMAIL_IN_ENABLED=True`.
- **Frontend**: node tests for event dispatch and visibility rules; `/visual-test` in light and dark themes, narrow widths, and as administrator, member and guest.

## Requirement Coverage

| Requirements | Where designed |
|---|---|
| FR-001–003 | [settings](./contracts/settings.md), [data model](./data-model.md), R3 |
| FR-004–008 | [smtp](./contracts/smtp.md), [api](./contracts/api.md), R3, R7 |
| FR-009–013, 016 | R1, R2, R4, R5, R6 |
| FR-014, 015 | R8, [data model](./data-model.md), [api](./contracts/api.md) |
| FR-017–019 | R8 |
| FR-020–025 | R9 |
| FR-026–032 | R10, R11 |
| FR-033–038 | R12, [smtp](./contracts/smtp.md) |
| FR-039–041 | R13 |
| FR-042 | R14 |
| FR-043, 045 | R6, R15 |
| FR-044 | [data model](./data-model.md) |
| FR-046 | Delivery order, step 15 |

## Risks and Known Limits

- **Attachment size (SC-008).** The SMTP server keeps its present 32 MiB limit per email, about 24 MB of attachments after encoding, while in-app uploads default to 100 MB. SC-008 therefore holds only up to that size. Operators can raise `EMAIL_GATEWAY_MAX_MESSAGE_SIZE_MB`. The default stays low because this memory is spent before the sender is known.
- **SPF at shared providers.** SPF shows that a domain authorized a server, not which customer used it. A mail provider that lets one customer send as another's domain defeats it. This is inherent in the "SPF or DKIM" rule of FR-010 and is documented for operators.
- **Mail relays.** A relay in front of Zulip hides the real sending server. If it is not listed in `EMAIL_IN_TRUSTED_RELAYS`, SPF can wrongly reflect the relay. The operator guide must explain this prominently (R4).
- **Several recipients in one SMTP transaction.** New-style recipients are taken one at a time, so mail to several channels may arrive in stages, depending on the sender's retry behavior (R3).
- **Unsigned MIME headers.** Many senders do not sign `Content-Type`. Someone holding a genuine email could alter how it is parsed, but only by delivering it before the original, because of the duplicate guard (R4).
- **If this must be reverted:** set `EMAIL_IN_ENABLED = False`. New-style addresses are refused, new notifications use today's reply addresses, and no data migration is needed.

## Complexity Tracking

There are no constitution violations. These additions are justified because they increase maintenance cost:

| Addition | Why needed | Simpler alternative rejected because |
|---|---|---|
| Four runtime dependencies | SPF, DKIM, `Authentication-Results` parsing and the Public Suffix List are security-critical standards | Hand-written parsers are riskier; relying on an external mail filter fails for the recommended direct-delivery setup |
| Separate `email_in` queue | 30-second budget for uploads, and slow mail must not delay legacy mail | `email_mirror` allows 5 seconds and drops mail on timeout |
| Raw email in PostgreSQL | Large messages can exceed RabbitMQ limits; receipt and deduplication must be atomic | Queue payloads would also leave content in worker error files |
| Pinned-address HTTP adapter | FR-030 applies to the destination actually contacted, and FR-031 needs a list specific to images | Smokescreen alone can be disabled, and its allow list is shared with webhooks |
