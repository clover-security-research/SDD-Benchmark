# Implementation Plan: Email-In Channel Posting

**Branch**: `001-email-in-channel-posting` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-email-in-channel-posting/spec.md`

## Summary

Extend Zulip's existing inbound email gateway so a channel has one revocable, channel-scoped address and the gateway attributes accepted posts to the verified sender. Keep legacy addresses routable; when an old address names a human sender, require its authenticated email to match that user, while existing bot/service integration routes keep their non-person service attribution. Require identity matching for old channel notification reply tokens while retaining existing direct-message reply behavior. Add a first-class, channel-only external participant identity for authorized senders without Zulip accounts; bind replies to their original message and participant. Add realm-wide and channel-level controls, a configured catch-all, per-address rate limiting, a restricted delivery audit trail, and bounded safe content conversion by reusing Zulip's MIME, Markdown, upload, and message-send machinery.

The design keeps SMTP/IMAP as transport and puts routing, sender authentication, permissions, conversion, posting, and audit in the shared `zerver.lib.email_mirror` processing path. Sender identity comes only from trusted ingress authentication results plus a unique verified account address or a confirmed channel-scoped external address. The visible `From` header is never sufficient evidence. External participants are not represented as guest or mirror-dummy accounts; message serialization gains an explicit external sender representation while preserving the existing `Message.sender` service-user relation for compatibility.

## Technical Context

**Language/Version**: Python 3.12 in the current checkout; TypeScript/JavaScript for web app changes.

**Primary Dependencies**: Django 5.2, Zulip's existing `aiosmtpd` SMTP gateway and IMAP polling command, PostgreSQL, Redis-backed queue and rate limiter, existing Markdown/email parsing and upload libraries.

**Storage**: PostgreSQL for realm/channel settings, inbound addresses, external identities, reply tokens, and delivery audit metadata; Redis for rate limits and queued inbound work; existing upload storage for accepted attachments/images. Raw message content will not be persisted for troubleshooting by default.

**Testing**: Zulip backend tests (`zerver/tests/`, especially `test_email_mirror.py`), Node frontend tests (`./tools/test-js-with-node`), migration tests where data migrations are needed, lint/type checks, and manual UI verification under the repository's UI-testing checklist.

**Target Platform**: Zulip Server 15.0 and Zulip Cloud Q1 2027; Linux Django deployment with either local SMTP delivery or the existing IMAP polling gateway.

**Project Type**: Existing Django web service and TypeScript web application.

**Performance Goals**: Preserve asynchronous queued processing for SMTP delivery and existing gateway throughput limits. Add a per-sender-address limiter without removing the realm-level limiter. Bound MIME size, attachment processing, and remote-image request duration so one email cannot monopolize a worker.

**Constraints**: Enforce current channel ACLs at delivery time; trust only sender-authentication results from configured ingress; avoid exposing private-channel content or account data; keep legacy channel addresses and old reply tokens routable; use online-safe Django migrations for Cloud's rolling deploy; maintain public API compatibility for ordinary message senders; apply existing upload limits and safe URL-fetch rules.

**Scale/Scope**: Applies to each enabled realm and channel, existing inbound gateway traffic, channel message notifications, authorized outside collaborators, and administrators reviewing delivery outcomes. Retain the existing realm rate limit (documented as 50/minute, 120/5 minutes, and 600/hour) in addition to configurable per-sender limits.

## Constitution Check

The Spec Kit constitution at `.specify/memory/constitution.md` is an uncustomized placeholder and contains no ratified project principles. Use the repository's `AGENTS.md` and Zulip contribution conventions as the operative gates:

- **Security and authorization**: PASS for this design. Email addresses do not grant access; trusted sender authentication, confirmed ownership, unique identity resolution, and current channel permissions are required. A first-class external identity is scoped to one channel and cannot log in or read channel history.
- **Existing architecture and compatibility**: PASS. Extend the current gateway pipeline and preserve old address and reply-token decoding during rollout.
- **Schema and deployment safety**: PASS WITH DESIGN REQUIREMENT. Additive migrations must work with the previous Cloud release during rolling deployment; do not make existing message sender fields nullable as part of this feature.
- **Tests and documentation**: PASS WITH IMPLEMENTATION REQUIREMENT. Add backend, migration, frontend, and security-focused coverage; update OpenAPI/changelog documentation for message sender serialization and the channel address API; update help-center and production gateway documentation.
- **Scope and complexity**: PASS WITH JUSTIFICATION below. External identity display and restricted access require a message/API identity extension, but this avoids creating full user accounts or granting guest-level access.

**Post-design gate**: PASS. The data model remains additive; any compatibility-sensitive message representation is exposed as an optional sender variant, and raw inbound content is not retained. No unresolved specification questions remain in this plan.

## Project Structure

### Documentation (this feature)

```text
specs/001-email-in-channel-posting/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── email-gateway.md
```

### Source Code (repository root)

```text
zerver/
├── models/                 # Realm, Stream, message, external identity, address, and audit models
├── migrations/             # Additive, online-safe schema migrations
├── lib/
│   ├── email_mirror.py     # Shared inbound routing, identity checks, conversion, and posting
│   ├── email_mirror_helpers.py
│   └── email_mirror_server.py  # SMTP recipient acceptance and queued transport
├── actions/                # Identity authorization/revocation and message write operations
├── views/                  # Channel/realm settings and restricted audit endpoints
├── management/commands/    # Existing IMAP gateway entry point and retention maintenance if needed
└── tests/                  # Gateway, permission, audit, identity, API, and migration coverage
web/src/                    # Channel and realm settings; external sender rendering
web/tests/                  # Frontend unit coverage
templates/                  # Channel email and external notification templates
zerver/openapi/zulip.yaml   # Message and settings API contract changes
api_docs/                   # Double-entry API changelog
starlight_help/src/content/docs/  # User help updates
docs/production/email-gateway.md  # Administrator configuration and deployment requirements
```

**Structure Decision**: Extend the existing Django application and web app in place. Keep SMTP and IMAP transport entry points converged on `process_message`; put writes in `zerver/actions/`, persistence in `zerver/models/`, and test through established `zerver/tests/` and `web/tests/` layouts.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|--------------------------------------|
| Add a channel-scoped external sender identity to message serialization and display | Zulip messages currently reference a `UserProfile`; external collaborators must be visible as senders without acquiring a full account or broad realm access. Preserve `Message.sender` as the gateway service identity for external posts and add an explicit external sender relation/serialization variant. | A guest or mirror-dummy `UserProfile` can access or activate into broader account behavior and is not channel-only. Putting the external address in message text does not provide correct sender attribution or reply identity. |
| Trusted-ingress sender-authentication integration | The existing gateway does not verify SPF/DKIM/DMARC or authenticate `From`; safe identity attribution and safe bounces require a trusted result from the configured ingress. | Trusting raw `From` or an untrusted `Authentication-Results` header enables spoofed attribution and content disclosure. |
