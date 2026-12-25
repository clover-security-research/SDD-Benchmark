# Implementation Plan: Email-In Channel Posting

**Branch**: `001-email-in-channel-posting` (feature directory name; no git branch was created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-email-in-channel-posting/spec.md`

**Note**: This plan was produced by `/speckit-plan`. Design artifacts: [research.md](./research.md), [data-model.md](./data-model.md), [contracts/inbound-email.md](./contracts/inbound-email.md), [quickstart.md](./quickstart.md).

## Summary

Email-in posting already exists in Zulip in a narrower form. Each channel can
have a token-based address, and mail sent to it is posted by a configured
"sender" user, with the posting identity **not** taken from the From header.
Per-notification reply addresses already post replies into the same topic. This
feature extends that path so that:

1. Every channel, public and private, has one inbound address with a channel
   identifier and a routing token, which can be disabled per channel and
   regenerated (FR-001 to FR-004).
2. The posting identity comes from the From header, matched case-insensitively
   to exactly one active user, and is accepted only with sender-authentication
   evidence from the trusted receiving MTA (FR-006 to FR-011). The same gate
   applies to reply addresses, which today post as the token owner with no From
   check (FR-016). **This closes an identity gap in the current code.**
3. Mail that cannot be posted produces a bounce that quotes the content and
   states the reason, and every outcome is audited (FR-027 to FR-037).
4. HTML bodies are converted to Zulip Markdown. Inline and remote images are
   fetched under an SSRF policy and stored with the same pipeline as uploads
   (FR-019 to FR-026).
5. Mail to unmatched gateway addresses goes to a per-realm default channel,
   `#email` by default (FR-032, FR-033).

The approach reuses the existing SMTP ingress, the `email_mirror` queue, the
upload and thumbnail pipeline, channel access checks, and the topic and body
helpers. Research decisions are in [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.10+ (`requires-python = ">=3.10"` in `pyproject.toml`) for the server; TypeScript for the web app.

**Primary Dependencies**: Django and its ORM; the existing RabbitMQ-backed queue (`zerver/lib/queue.py`, `zerver/worker/base.py`); `markdownify` and BeautifulSoup through `zerver/lib/markdown/from_html.py`; libvips through `zerver/lib/thumbnail.py`; the aiosmtpd-based SMTP listener in `zerver/lib/email_mirror_server.py`. The HTTP client for remote image fetches is to be chosen during implementation (see research R9). It must support pinning the connection to a validated IP address. Before reusing any fetch helper already in the repository (for example under `zerver/lib/url_preview/`), confirm that it blocks private and metadata addresses; this has not been verified.

**Storage**: PostgreSQL for the new models (`ChannelInboundAddress`, `ChannelInboundEmailLog`, `FailedInboundEmail`) and two new realm fields. Uploads go through the existing upload backend (local or S3). Failed raw mail is stored as a private file there, not in the database.

**Testing**: Django test runner via `./tools/test-backend` (`zerver/tests/test_email_mirror.py` as the base); `./tools/test-js-with-node` for web-app unit tests; `./tools/run-mypy` for types; `./tools/lint`; the visual test skill for UI changes.

**Target Platform**: Linux servers, for Zulip Server 15.0 (self-hosted) and Zulip Cloud (Q1 2027 rollout).

**Project Type**: Web service (Django backend, web app frontend, SMTP ingress worker, help center docs, and public API docs).

**Performance Goals**: Permitted mail is posted within 60 seconds of receipt for 95% of messages (SC-003). Bounces are sent within 5 minutes for 95% of rejections (SC-006). Remote image work is bounded to 10 seconds of wall-clock time per email (FR-025).

**Constraints**:
- Receipt at the SMTP ingress is never blocked by posting, fetching, or thumbnailing (FR-035). The existing queue already provides this.
- Remote fetches never reach loopback, link-local, or metadata addresses (FR-023). Private hosts require an administrator allowlist.
- No outcome is silent: each produces one audit row, and each failure keeps the raw mail for 7 days (SC-002, FR-036).
- Attribution never falls back to the gateway identity (FR-011).
- Server gate and realm gate both default off (FR-005, FR-039).

**Scale/Scope**: Zulip Cloud has many realms. The per-realm mirror limits (50 per minute, 120 per 5 minutes, 600 per hour) and a new per-sender limit apply (research R12). Expected scope is about 3 new models, 2 realm fields, about 6 new or extended backend modules, 2 to 3 new API endpoints, 1 email template, admin and channel-settings UI changes, and help-center updates.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Finding**: `.specify/memory/constitution.md` is still the unfilled Spec Kit template. It declares no principles, sections, or governance rules, so no constitution gate can be evaluated. It is recorded here as a **gap**, not as a pass. Ratifying a constitution is outside this step.

In place of constitution gates, this plan applies the project's own rules from `AGENTS.md` and `.claude/rules/`. Those rules are the gate set used below.

| Gate (source) | Status | Notes |
|---|---|---|
| Understand before coding (AGENTS.md) | PASS | Existing code and docs reviewed. Findings in research.md "Starting point" and "Findings that change the spec's assumptions". |
| Commit discipline and independent fixes split into PRs (AGENTS.md) | PASS with plan | Reply-path identity fix is separable and is planned as its own PR (see Structure Decision). |
| Tests for every server change (AGENTS.md, testing rules) | PASS with plan | Each module has a planned test file; coverage gaps are handled by `fix-backend-coverage`. |
| Help center for user-facing changes (AGENTS.md) | PASS with plan | `message-a-channel-by-email` article and an admin article are planned. |
| Pause for discussion: security-sensitive code | **PAUSE ITEM (recorded)** | Sender authentication (R1), remote fetch SSRF policy (R9), and bounce backscatter (R11). Decisions are recorded; WG review is required before merge. |
| Pause for discussion: database migrations | **PAUSE ITEM (recorded)** | Three new models and two realm fields (data-model.md). Follow `docs/subsystems/schema-migrations.md`. |
| Pause for discussion: API change | **PAUSE ITEM (recorded)** | New admin endpoint (C12) and reply-address endpoint (C13). Follow `docs/processes/api-design.md` and `.claude/rules/api-changelog.md`. |
| Pause for discussion: change in several subsystems | **PAUSE ITEM (recorded)** | Touches email mirror, reply path, channel settings, realm settings, admin UI, and notifications. |
| Performance unclear | Resolved | Bounded by FR-025 caps, the existing queue, and the per-realm and per-sender rate limits (R9, R12). |
| Feature design not fully specified | Resolved for planning | Open decisions are listed in research.md and are defaults, not blockers. |

**Result**: No gate **fails**. Four pause items are recorded. The plan proceeds with recorded decisions, as the feature request asked, and each pause item must be cleared by the WG and maintainers before merge.

**Post-design re-check (Phase 1)**: The data model, contracts, and quickstart introduce no new violation. The same four pause items remain. No new complexity needs justification beyond the table below.

## Project Structure

### Documentation (this feature)

```text
specs/001-email-in-channel-posting/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output (/speckit-plan)
├── data-model.md        # Phase 1 output (/speckit-plan)
├── quickstart.md        # Phase 1 output (/speckit-plan)
├── contracts/
│   └── inbound-email.md # Phase 1 output (/speckit-plan)
├── checklists/
│   └── requirements.md  # Existing requirements checklist
└── tasks.md             # Phase 2 output (/speckit-tasks, not created here)
```

### Source Code (repository root)

This is a single Django project with a web frontend, so it uses the existing
"web application" layout of the repository, not a new top-level structure.

```text
zproject/
├── default_settings.py      # New: CHANNEL_INBOUND_EMAIL_ENABLED, _TRUSTED_AUTHSERV_ID,
│                            #      _QUOTE_LIMIT, _FAILED_RETENTION_DAYS, EMAIL_GATEWAY_IMAGE_HOST_ALLOWLIST
└── computed_settings.py     # New: sender rate-limit rules (default equal to mirror rules)

zerver/
├── models/
│   ├── streams.py           # New: ChannelInboundAddress
│   ├── realms.py            # Changed: channel_inbound_email_enabled, channel_inbound_email_default_channel
│   └── inbound_email.py     # New: ChannelInboundEmailLog, FailedInboundEmail
├── migrations/              # New migration(s) for the above
├── lib/
│   ├── email_mirror.py          # Changed: dispatch to new form; channel inbound posting;
│   │                            #          sender gate on reply path; catch-all routing
│   ├── email_mirror_helpers.py  # Changed: encode and decode for channel.<id>.<token>;
│   │                            #          shared subject-to-topic helper
│   ├── email_mirror_server.py   # Changed: RCPT checks for the new form and gates
│   ├── email_mirror_sender_auth.py      # New: Authentication-Results evaluation (R1)
│   ├── email_mirror_remote_images.py    # New: SSRF-safe remote image fetch (R9)
│   ├── email_mirror_bounce.py           # New: bounce composition, suppression, sending (R11)
│   ├── email_mirror_audit.py            # New: single record_outcome helper (R14)
│   └── email_notifications.py           # Changed: include reply address on notification (FR-015)
├── actions/
│   └── streams.py           # Changed: enable, disable, regenerate channel inbound address
├── views/
│   ├── streams.py           # Changed: return channel inbound address to channel members
│   ├── inbound_email.py     # New: admin audit log endpoint (C12)
│   └── messages.py          # Changed: reply-address endpoint (C13)
├── urls.py                  # Changed: new routes
├── worker/
│   └── email_mirror.py      # Unchanged: existing queue worker is reused
└── tests/
    ├── test_email_mirror.py                 # Extended: reply-path sender gate, shared helpers
    ├── test_email_mirror_inbound.py         # New: channel posting, auth, catch-all, bounces, audit
    ├── test_email_mirror_remote_images.py   # New: IP policy, pinning, redirects, caps
    ├── test_channel_inbound_address.py      # New: address form, enable, regenerate, gates
    └── test_inbound_email_log.py            # New: admin endpoint

templates/zerver/emails/
└── channel_inbound_email_bounce.{txt,html}  # New bounce template

web/src/
├── settings_org.ts          # Changed: realm gate toggle and default channel picker
├── admin.ts                 # Changed: audit log page wiring
└── (channel settings module, verified during implementation)  # Changed: address and copy control

starlight_help/src/content/docs/
├── message-a-channel-by-email.mdx     # Changed: channel inbound address and reply flow
└── (admin article for email-in, new)  # New: enable, default channel, allowlist

docs/
└── subsystems/email.md      # Changed: authentication-results requirement, operator notes

zerver/openapi/zulip.yaml    # Changed: C12 and C13 endpoints
```

**Structure Decision**: Extend the existing email-mirror modules rather than
creating a parallel package. Existing modules are flat under `zerver/lib/`, so
new modules use the `email_mirror_*` prefix. Three new modules hold the
self-contained concerns: sender authentication, remote images, and bounces. Each
has its own tests.

**Commit and PR split** (AGENTS.md commit discipline). Each item is one
self-contained commit. The tasks phase will expand them.

- **PR A, separate and merged first** (independently useful security fix): reply path requires the sender gate (C7). Adds a test showing a reply from a non-matching From is bounced, not posted. Makes the existing reply path safe before the feature lands. Needs WG sign-off because it changes behavior for existing users.
- **PR B, feature**, in this order:
  1. Prep: extract shared subject-to-topic and body-posting helpers, no behavior change.
  2. Prep: extract user lookup for sender resolution, no behavior change.
  3. Models and migration: `ChannelInboundAddress`, realm fields.
  4. Settings and address encode/decode for `channel.<id>.<token>`, with dispatch order tests.
  5. Sender authentication module with tests.
  6. Remote image module with tests (standalone).
  7. Inbound posting path, catch-all routing, bounces, audit, failed-mail store.
  8. Channel address display and admin actions (enable, disable, regenerate).
  9. Reply-address endpoint and notification change.
  10. Admin audit endpoint, with OpenAPI and changelog.
  11. Web app UI and visual tests.
  12. Help center and operator docs.
  13. Failed-mail cleanup command and its test.

## Decisions recorded (made without clarification)

Full rationale is in [research.md](./research.md). Each decision is a default for
the WG to confirm.

1. Sender authentication uses `Authentication-Results` from a configured trusted authserv-id, with `dmarc=pass` or aligned `dkim=pass` (R1).
2. New address form `channel.<id>.<token>`, distinguished from legacy and reply forms by dot count (R2).
3. New `ChannelInboundAddress` model, one per channel (R3).
4. Server and realm gates, both default off (R4).
5. Sender matched on `delivery_email`, case-insensitively, and only among active users (R5).
6. Topic reuses `strip_from_subject` and the existing default topic string (R7).
7. HTML preferred for the new path, with plain-text fallback (R8).
8. Remote images: IP pinning, unconditional block of loopback, link-local, and metadata, private hosts only by server-level allowlist, caps of 10 images, 10 MiB, 10 seconds (R9).
9. Reply addresses keep the existing `mm` format and expire only with access loss (R10).
10. Bounces include quoted content truncated at 3000 characters, name a channel only to users who can access it, and are rate-limited per sender address (R11).
11. Per-sender rate limit defaults to the mirror rules (R12).
12. Failed raw mail is kept 7 days in private file storage (R13).
13. Audit in a dedicated table, viewable by admins (R14).
14. Catch-all default channel is per realm, `#email` by default (R15).

## Pause items (must be cleared before merge)

These are the recorded pause-for-discussion items. Each is an open question for
the WG or maintainers, not something this plan resolves.

1. **Sender authentication and trusted MX**: the feature is only as strong as the receiving MTA's `Authentication-Results`. A bare internet-facing SMTP listener verifies nothing, so every mail bounces. The operator guide must say so. (R1)
2. **Remote-image SSRF policy**: review the allowlist scope and the default caps. (R9)
3. **Bounce backscatter**: bounces go to unauthenticated From addresses. (R11)
4. **Schema migrations**: three models and two realm fields. (data-model.md)
5. **Public API**: two new endpoints. (contracts C12 and C13)
6. **Raw mail storage and privacy**: failed mail holds personal data for 7 days. (R13)
7. **Catch-all scope**: per realm versus server-wide. (R15)
8. **Audit retention**: no automatic deletion is planned yet. (R14)

## Risks and pre-mortem

- **Legitimate mail bounces because the MX is misconfigured.** Operators who forward mail through a relay that does not add `Authentication-Results`, or that adds it with a different authserv-id, will see every mail bounced. Mitigation: a dry-run admin view of the recent audit log, the operator doc, and a clear `no_authentication_evidence` bounce text.
- **Replies start failing after PR A.** Existing users may reply from a mail client whose From differs from their account address. Mitigation: PR A ships with release notes and a changelog entry, and the bounce explains the reason.
- **Remote fetch becomes an SSRF vector through redirects or DNS rebinding.** Mitigation: IP pinning, re-validation on every hop, and tests that cover redirect-to-private and rebinding-style resolution.
- **Bounces amplify spam.** Mitigation: suppression rules (C8), per-sender rate limit, and no private data in bounces.
- **Raw mail retention exceeds policy.** Mitigation: expiry column, cleanup command with a test, and a check in the quickstart (S11).
- **Two address forms confuse senders.** Mitigation: the legacy form continues to work, and the new form is the only one shown in the new UI.
- **Revert.** PR B can be reverted as a unit because the new models and fields are additive. PR A reverts cleanly as its own change, which is why it is separate.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

No gate fails, so there is no violation to justify. The table records the
complexity this plan adds, with the reason for each.

| Complexity added | Why needed | Simpler alternative rejected because |
|---|---|---|
| Second address form beside the legacy one | Legacy addresses cannot carry a channel ID, and FR-012 requires one | Migrating legacy addresses breaks existing senders (ticketing integrations) |
| Three new models and two realm fields | Spec Key Entities require per-channel address state, per-message audit, and failed-mail retention | Reusing `ChannelEmailAddress` or `RealmAuditLog` conflates meanings and mixes high-volume rows into administrative logs (research R3, R14) |
| Private file storage for failed raw mail | FR-036 requires troubleshooting retention of raw mail | Storing raw mail in a database column is too large for a query-friendly table |
| Remote image fetcher with IP pinning | FR-022 to FR-025 require server-side fetching of sender-hosted images | The camo proxy does not store an upload or render a thumbnail (FR-026) |
