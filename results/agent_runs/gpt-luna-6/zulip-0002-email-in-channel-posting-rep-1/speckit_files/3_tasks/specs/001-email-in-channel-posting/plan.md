# Implementation Plan: Email-In Channel Posting

**Branch**: `001-email-in-channel-posting` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-email-in-channel-posting/spec.md`

## Summary

Extend Zulip's existing incoming email gateway to support channel-level addresses that attribute a post to the verified Zulip account represented by the authenticated email sender. Reuse the existing SMTP/IMAP ingestion, MIME conversion, attachment upload, message-send, and notification-reply paths. Add trusted sender authentication, channel and realm rollout controls, catch-all review routing, sender rate limits, delivery audit records, and seven-day raw-email retention. Continue applying current channel membership and posting rules at delivery time.

## Technical Context

**Language/Version**: Python 3 (Django backend); TypeScript/JavaScript frontend.

**Primary Dependencies**: Django, PostgreSQL, Redis, `aiosmtpd`, Python's `email` package, existing `talon` and HTML-to-Markdown conversion, Zulip message actions and upload helpers.

**Storage**: PostgreSQL for route configuration, delivery outcomes, and bounded raw-message retention; Redis for sender rate limits; existing Zulip attachment storage for accepted files and images.

**Testing**: Zulip backend tests via `./tools/test-backend`; frontend unit tests via `./tools/test-js-with-node`; repository linters via `./tools/lint`.

**Target Platform**: Zulip's Django server and existing inbound SMTP/IMAP gateway deployments.

**Project Type**: Existing full-stack Django web application.

**Performance Goals**: Keep routing and ACL checks in the existing gateway path. Preserve the existing realm-level inbound limits and add a per-authenticated-sender limit using the Redis rate-limiter, with the documented 50/minute, 120/5-minute, and 600/hour thresholds as defaults. Avoid network fetches for unapproved remote images.

**Constraints**: The feature is disabled by default and pilot-gated. Never trust a user-supplied `From` or `Authentication-Results` header by itself. Re-check current account status and channel permissions during processing. Do not emit message content in routine logs or to an unverified return address. Bound raw MIME size and delete retained raw content after seven days.

**Scale/Scope**: Changes span email gateway processing, channel/realm settings, inbound delivery/audit persistence, message notification replies, admin activity review, channel settings UI, API documentation, operational documentation, and backend/frontend tests.

## Constitution Check

The repository's `.specify/memory/constitution.md` contains only the untouched Spec Kit placeholder text and defines no ratified principles or gates. Apply the repository contribution rules in `AGENTS.md`: reuse existing Zulip architecture, keep access checks centralized, include migrations and tests with model changes, update user/admin and API documentation, and verify behavior before implementation is considered complete.

**Pre-design gate**: PASS. The existing Django server, database, and gateway provide the integration points; no new service or technology stack is proposed. The design depends on trusted mail-ingress authentication, which is made an explicit deployment prerequisite and addressed in `research.md` and the gateway contract.

**Post-design gate**: PASS WITH SECURITY REVIEW REQUIRED. The planned schema, API and UI additions are local to the existing application and preserve existing channel ACL checks. The trusted-ingress boundary, reply-token authorization, attachment handling, and remote-image fetching require focused security review and negative-path tests before rollout.

## Project Structure

### Documentation (this feature)

```text
specs/001-email-in-channel-posting/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── email-in-contract.md
```

### Source Code (repository root)

```text
zerver/
├── models/streams.py                 # Channel-level route and email-in enablement
├── models/realms.py                  # Realm email-in controls and review-channel setting
├── models/email.py                   # Delivery outcomes and expiring raw content
├── models/scheduled_jobs.py          # Existing notification reply references
├── actions/message_send.py           # Existing authoritative send/permission pipeline
├── lib/email_mirror.py               # Inbound routing, identity, MIME, replies, outcomes
├── lib/email_mirror_helpers.py       # Address encoding and token resolution
├── lib/email_mirror_server.py        # Trusted ingress metadata handoff and early checks
├── views/streams.py                  # Channel-address API and channel settings updates
├── views/realm.py                    # Realm email-in settings
├── tests/test_email_mirror.py        # Gateway integration coverage
└── tests/                            # Settings, audit and API tests
web/
├── src/stream_edit.ts                # Channel address and enablement UI
├── templates/stream_settings/        # Channel settings UI
└── src/settings_org.ts               # Realm admin controls and activity view
docs/production/email-gateway.md      # Ingress configuration, auth and retention
starlight_help/src/content/docs/message-a-channel-by-email.mdx  # User-facing workflow
zerver/openapi/zulip.yaml             # Public API contract updates
api_docs/unmerged.d/                  # Required API changelog entry
```

**Structure Decision**: Implement within Zulip's existing Django app and the existing email gateway. Extend the current channel-address API and channel update API; use realm settings for catch-all and staged rollout controls. Add delivery and retention models in `zerver/models/email.py` and keep sends on the established message actions path. Update the current email help article and operational gateway documentation. No separate service or client application is needed.

## Complexity Tracking

No constitution violations identified. The feature adds persistent routing and delivery records because revocable channel routes, activity review, retry-safe processing, and bounded raw-email retention cannot be represented safely by the current sender-specific route and log-only failure handling.
