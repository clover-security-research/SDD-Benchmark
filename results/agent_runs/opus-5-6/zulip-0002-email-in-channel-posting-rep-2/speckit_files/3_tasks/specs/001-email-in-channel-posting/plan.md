# Implementation Plan: Email-In Channel Posting

**Branch**: `001-email-in-channel-posting` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-email-in-channel-posting/spec.md`

## Summary

People will be able to email a channel, or reply to a channel notification, and have the message appear as them.

Zulip's current gateway treats an address as a credential: whoever has it can post. This feature instead treats the address as only a destination, and the **verified sender** as the identity. The main new parts are:

1. **Sender verification** using SPF and DKIM, during SMTP delivery.
2. **One decision function**, run during delivery and again just before posting, which hands the final permission check to the same code the API uses.
3. **A separate queue and worker**, so that mail content stays out of logs and slow image fetches do not delay existing mail.
4. **A restricted image fetcher** that connects only to addresses it has checked.

Existing generated addresses and replies keep their own code path. Everything is behind `EMAIL_IN_ENABLED`, which is off by default.

## Technical Context

**Language/Version**: Python 3.10+ (server), TypeScript and Handlebars (web app), Puppet (deployment)

**Primary Dependencies**: Existing: Django, `aiosmtpd`, `dnspython`, `requests`, `pyvips`, `talon`, `markdownify`. New: `dkimpy`, `pyspf`, `authres`, and `tldextract` as a direct dependency ([research R1](research.md#r1-proving-who-sent-the-email))

**Storage**: PostgreSQL (three new tables and one new `Realm` column); existing upload backend; Redis for rate limits; RabbitMQ (one new queue)

**Testing**: `tools/test-backend`, `tools/test-js-with-node`, `tools/lint` (including mypy). All tests run offline.

**Target Platform**: Self-hosted Zulip servers and Zulip Cloud, with direct SMTP delivery or IMAP polling

**Project Type**: Web application in a single repository, with a Django server and TypeScript web app

**Performance Goals**: 95% of accepted emails posted within 1 minute (SC-003). Verification at most 10 seconds. Image fetching at most about 40 seconds per email.

**Constraints**: No behavior change while the setting is off. No forged post, no request to an unapproved internal host, and no disclosure of a hidden channel (SC-004, SC-007, SC-008).

**Scale/Scope**: Bounded by the existing limit of 600 emails per hour per organization. Three API endpoints, one queue, two management commands, two settings screens.

No unknowns remain. The choices made are in [research.md](research.md).

## Constitution Check

`.specify/memory/constitution.md` is still an unfilled template, so it sets no gates. As in the spec, `AGENTS.md` is used instead.

| Gate from `AGENTS.md` | Before research | After design |
| --------------------- | --------------- | ------------ |
| Understand existing code first | Pass | Pass: findings are listed in research |
| Follow existing patterns; avoid duplicating access control | Pass | Pass: access checks use `check_message`, `access_message`, and `access_stream_by_id` |
| Minimal, coherent commits, each safe to deploy | Pass | Pass: see the order below |
| Independent fixes in separate PRs | Pass | Pass: the `X-RcptTo` fix is separate |
| Tests for all server changes, working offline | Pass | Pass: DNS and HTTP are faked |
| API changes documented with changelog | Pass | Pass: [contract](contracts/rest-api.md) |
| No silent design decisions | Pass | Pass: five are listed for confirmation in [research](research.md#decisions-for-maintainers-to-confirm) |
| Pause for security-sensitive code and migrations | **Needs review** | **Needs review** |

The last gate applies: this feature handles identity and adds migrations. Nobody was available during planning, so work continued as instructed. Before merging, maintainers should review sender verification, image fetching, the migrations, and the five decisions above. The spec also asks the PM and engineering lead to sign off its departures from the PRD. Neither blocks generating tasks.

## Project Structure

### Documentation (this feature)

```text
specs/001-email-in-channel-posting/
├── plan.md                     # This file
├── research.md                 # Decisions and reasons
├── data-model.md               # Tables, fields, states
├── quickstart.md               # How to validate
├── contracts/
│   ├── rest-api.md             # Endpoints and register fields
│   ├── email-processing.md     # Addresses, SMTP replies, decisions, message formats
│   ├── server-settings.md      # Operator settings and commands
│   └── ui.md                   # Web app
└── tasks.md                    # Created later by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── email_in.py                     # NEW: InboundEmail, EmailInActivity
│   ├── streams.py                      # ChannelEmailInSettings
│   ├── realms.py                       # email_catch_all_channel
│   └── realm_audit_logs.py             # Address-replaced event
├── lib/
│   ├── email_authentication.py         # NEW: SPF, DKIM, alignment
│   ├── email_in.py                     # NEW: parsing addresses, evaluate_delivery, posting
│   ├── email_in_content.py             # NEW: body, embedded images, attachments
│   ├── email_in_images.py              # NEW: restricted image fetcher
│   ├── email_in_errors.py              # NEW: reasons and error emails
│   ├── email_mirror.py                 # Issue rt tokens; redact new addresses
│   ├── email_mirror_server.py          # Envelope recipients; DATA handling
│   ├── email_notifications.py          # Reply-To for channel messages
│   ├── mention.py                      # silence_mentions
│   ├── markdown/__init__.py            # external_previews option
│   ├── send_email.py                   # Auto-Submitted option
│   ├── upload/__init__.py              # Shared size check
│   ├── events.py, event_types.py, event_schema.py
│   └── export.py, import_realm.py
├── actions/
│   ├── email_in.py                     # NEW: change settings, replace address
│   ├── message_send.py                 # Pass external_previews through
│   ├── realm_settings.py, streams.py   # Catch-all setting; clear on archive
├── views/
│   ├── email_in.py                     # NEW: three endpoints
│   └── realm.py                        # Catch-all setting
├── worker/email_in.py                  # NEW
├── management/commands/
│   ├── clean_up_email_in.py            # NEW
│   ├── email_in_activity.py            # NEW
│   ├── email_mirror.py                 # Raw bytes, several recipients, retry
│   └── send_to_email_mirror.py         # Development options
├── migrations/                         # Three new
├── openapi/zulip.yaml
└── tests/                              # test_email_authentication, test_email_in,
                                        # test_email_in_server, test_email_in_images,
                                        # test_email_in_settings
templates/zerver/emails/email_in_error.*          # NEW: html, txt, subject.txt
web/src/stream_email_in.ts                        # NEW
web/src/{stream_edit,stream_ui_updates,settings_org,settings_components,admin,state_data}.ts
web/src/server_events_dispatch.js
web/templates/stream_settings/channel_email_in.hbs  # NEW
web/templates/settings/organization_settings_admin.hbs
web/tests/stream_email_in.test.cjs                # NEW
zproject/{default_settings,computed_settings,prod_settings_template}.py, urls.py
puppet/zulip/manifests/{app_frontend_base,app_frontend_once}.pp
puppet/kandra/files/nagios4/conf.d/services.cfg
scripts/lib/check_rabbitmq_queue.py
pyproject.toml, uv.lock, version.py               # Dependencies, provision version
docs/production/email-gateway.md
starlight_help/src/content/docs/                  # Three articles
api_docs/unmerged.d/
```

**Structure Decision**: new behavior goes in new `email_in*` modules, and legacy files change only where the two meet. The legacy path has the opposite security rule (address as credential), so keeping them apart makes it hard to apply the wrong one by accident.

## Processing Flow

```text
SMTP DATA ──────┐
(peer IP, raw)  │   verify sender ──> evaluate_delivery ──┬─> refuse (550) + record
IMAP polling ───┘                     per destination     ├─> drop or defer + record
(raw)                                                     └─> store raw + pending row ──> queue
                                                                                           │
   ┌───────────────────────────────────────────────────────────────────────────────────────┘
   └─> worker: evaluate_delivery again
        ─> build text with plain links ─> check_message (dry run)
        ─> fetch images, upload files
        ─> one transaction: claim dedupe key, send, mark posted
        on refusal: record, and email the sender if allowed
```

No attachment is stored and no image requested before the dry run succeeds (FR-014). The final send runs `check_message` again on the finished text.

## Order of Work

Each step is one or more commits that can be deployed alone. Nothing is visible to users until the setting is turned on.

1. **Separate PR**: take SMTP recipients from the envelope.
2. **Preparation, no behavior change**: shared upload size check; `external_previews`; `silence_mentions`; `Auto-Submitted` option.
3. **Foundation**: dependencies, settings, models, migrations, `email_authentication.py`, activity recording, cleanup and inspection commands.
4. **Stories 1 and 2 (P1)**: addresses, `evaluate_delivery`, SMTP and polling entry points, worker, rate limits, API, channel settings UI. Text only. This is the first usable version.
5. **Story 3 (P2)**: reply addresses.
6. **Story 4 (P2)**: attachments and embedded images, then remote images.
7. **Story 6 (P3)**: error emails. Before this step, verified senders whose mail fails get the SMTP `550`, so nobody is left without a response.
8. **Story 5 (P3)**: outside mail.
9. **Story 7 (P3)**: catch-all.
10. **Documentation**: each step updates its own; this one covers rollout guidance for operators.

Step 7 comes before Story 5 because error emails matter more to the first users. Until step 6, a post notes any attachments it left out.

## Main Risks

| Risk | Response |
| ---- | -------- |
| Genuine mail fails verification, missing SC-002 | Record why; test each design partner's mail system on staging first |
| A flaw in verification allows impersonation | One small module, a forged-mail test suite, and a separate security review |
| `pyspf` is unmaintained | Used only behind `email_authentication.py`, with our own DNS lookup |
| A mail server handles `452` poorly | Affects only emails sent to both a legacy and a new address; covered by a server test |
| Problems after launch | Turn off `EMAIL_IN_ENABLED`; legacy mail is unaffected and no data is lost |

## Complexity Tracking

| Addition | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Third-party mail libraries (`dkimpy`, `pyspf`, `authres`) | Zulip cannot verify senders today | Trusting `From` allows impersonation; writing our own SPF and DKIM is riskier |
| Separate queue and raw-mail table | Keep content out of error files; allow slow fetches | The existing queue has a 5-second limit and writes failed events to disk |
| Own IP checks as well as Smokescreen | FR-030 must hold whatever proxy is configured | Smokescreen may be replaced, disabled, or set to allow internal hosts |
