# Implementation Plan: Email-In Channel Posting

**Branch**: `001-email-in-channel-posting` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-email-in-channel-posting/spec.md`

## Summary

Add a channel-level inbound address that posts mail as the uniquely matched Zulip account, supports authenticated replies to notification mail, and obeys the channel's current posting permissions. Extend Zulip's existing queued email gateway, MIME parsing, attachment upload, notification-reply records, channel settings/API, and message-send actions. Put gateway identity validation before account lookup and posting; add channel and organization controls, sender rate limits, an audit/idempotency record, trusted-host image handling, and safe error delivery.

## Technical Context

**Language/Version**: Python 3.10+ (CI currently covers 3.10–3.14), TypeScript, Django.

**Primary Dependencies**: Django ORM and views, PostgreSQL, Redis queue/rate limiting, `aiosmtpd`, Python `email` package, Zulip message-send actions, existing upload/Markdown processing.

**Storage**: PostgreSQL for channel/realm settings, reply context, and delivery metadata; a separate access-restricted raw-message store with automatic expiry no later than seven days; Redis and the existing `email_mirror` queue for transient delivery work; uploaded content uses Zulip's existing file storage.

**Testing**: Django backend tests in `zerver/tests/test_email_mirror.py` and related stream/settings test modules; TypeScript/Node tests for channel settings; end-to-end/manual UI verification for channel settings and email address sharing.

**Target Platform**: Zulip Cloud and self-hosted Linux servers with a configured inbound email gateway and a trusted identity-verification ingress.

**Project Type**: Django web application with TypeScript web client and asynchronous SMTP/queue worker.

**Performance Goals**: Keep SMTP acceptance and queueing asynchronous. Preserve the existing gateway's realm-level abuse protection and add a configurable per-sender limit before posting. Keep remote-image retrieval bounded by per-request time, redirect, and byte limits. Meet the spec's 98% valid direct-delivery and 99% valid-reply success goals, excluding explicitly rejected messages.

**Constraints**: An email `From` header is user-controlled and is not authentication. The existing SMTP and IMAP paths do not provide verified mailbox identity. A trusted ingress must authenticate sender identity and pass it to Zulip through a protected boundary; absent or invalid identity assertions are rejected. Gateway hosts must resolve a realm so unknown addresses can select that realm's catch-all channel. The channel token is a routing secret only and never grants membership or posting rights. Remote image fetches must defend against SSRF and follow organization trust policy.

**Scale/Scope**: Existing inbound email queue and message-send throughput; one inbound-address configuration per channel, one organization-level email-in policy/catch-all configuration, one durable outcome record per delivery attempt, and per-sender rate limits. No new public message API is needed; authenticated HTTP settings endpoints and SMTP address contracts are extended.

## Constitution Check

The repository's `.specify/memory/constitution.md` is the untouched Spec Kit template: its principles and governance sections are placeholders, so there is no ratified feature constitution to evaluate. Apply the repository guidance in `AGENTS.md`: follow existing Django/TypeScript structures, centralize user-visible message writes through Zulip actions, cover security and failure paths in backend tests, document API and help-center changes, and manually verify UI changes. The proposed design follows those gates. The trusted-ingress requirement is a deployment prerequisite and security boundary, not a constitution violation.

**Gate result**: Pass with no constitution-defined gates. Repository-specific implementation and verification gates are listed above and in [quickstart.md](quickstart.md).

## Project Structure

### Documentation (this feature)

```text
specs/001-email-in-channel-posting/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── channel-email-settings.md
│   └── inbound-email.md
└── tasks.md                 # Phase 2; not created by this plan
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── streams.py           # channel address/settings relation
│   ├── realms.py            # organization-wide enablement/catch-all/trusted hosts
│   └── scheduled_jobs.py    # existing per-user/per-message reply context
├── actions/
│   └── streams.py           # channel email-in state changes and event behavior
├── views/
│   ├── streams.py           # channel address and enable/disable endpoints
│   └── realm.py             # organization gateway configuration
├── lib/
│   ├── email_mirror.py      # route, authenticate, parse, post, reply, log
│   ├── email_mirror_server.py # trusted ingress boundary and queue handoff
│   ├── email_mirror_helpers.py # address encoding/decoding
│   └── email_notifications.py # reply address generation
├── management/commands/
│   ├── email_server.py
│   └── email_mirror.py
├── migrations/              # schema and data migration for the selected model
└── tests/
    ├── test_email_mirror.py
    └── related stream/realm/API test modules
web/
├── src/stream_edit.ts       # address display and channel email-in controls
└── tests/                   # channel settings unit tests
zerver/openapi/zulip.yaml    # settings API contract
api_docs/unmerged.d/         # API changelog entry
starlight_help/src/content/docs/message-a-channel-by-email.mdx
docs/production/email-gateway.md
```

**Structure Decision**: Extend the existing Zulip server application. Keep SMTP receipt, parsing, queueing, and sending in the email-mirror subsystem; use existing stream/realm settings, message actions, notification context, upload code, and frontend channel settings patterns. Introduce focused helpers/models only where the current email-mirror module or data model cannot express trusted identity, channel-level enablement, audit/idempotency, or safe image fetching cleanly.

## Complexity Tracking

No constitution violations require justification. The trusted ingress, channel-level routing state, and durable delivery record are necessary to meet explicit identity, administration, and audit requirements while retaining the existing queued gateway.

## Design Gates After Phase 1

- **Security**: No post is created from a raw `From` value alone. A trusted ingress assertion must pass validation; the address must map to exactly one eligible account in the resolved realm; the account must pass current channel posting rules immediately before message creation. Reply context must match both verified sender and referenced message.
- **Routing**: Route channel addresses by opaque per-channel token and channel identifier. Resolve the realm from the gateway host before applying that realm's catch-all. A known but disabled or revoked channel address is a hard failure and never falls through to catch-all.
- **Compatibility**: Keep existing email-mirror parsing and generated-address behavior isolated from the new channel-level address path during rollout. When the organization enables the new authenticated feature, no legacy sender-selection route may bypass verified sender identity for a channel covered by the feature. Preserve the existing public API contract where possible; document any changed `sender_id` semantics and introduce new settings endpoints/parameters compatibly.
- **Delivery**: Use the existing email queue and message-send actions. Enforce per-sender rate limits in the worker after identity resolution. Use a unique delivery key and a database uniqueness constraint to make retries idempotent. Keep audit metadata separate from raw content; restrict raw-message access and expire it within seven days.
- **Content**: Reuse current plain-text/HTML extraction, subject cleanup, and attachment upload. Add CID inline-image handling and only fetch remote images from realm-approved hosts using SSRF-safe URL resolution, redirect/IP checks, strict size/time budgets, and normal upload validation. Attachment/message-limit failures must not leave a partial channel post.
- **Administration/API**: Expose the address only to users with current channel access to post. Limit channel enable/disable and realm catch-all/trust configuration to the corresponding channel or organization administrators. Update OpenAPI and the double-entry API changelog for all public API changes.
- **UI/docs**: Add controls to existing channel settings and organization settings, update the existing “Message a channel by email” help article and gateway administration docs, and verify permission, disabled, empty, long-string, keyboard, narrow-screen, translated-string, and theme states manually.

**Post-design constitution check**: Pass. Phase 1 maintains the repository's existing architecture and adds no unnecessary independent service or framework. No complexity exception is required.
