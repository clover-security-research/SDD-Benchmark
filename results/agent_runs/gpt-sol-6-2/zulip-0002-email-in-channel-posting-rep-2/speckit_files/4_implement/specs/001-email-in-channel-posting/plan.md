# Implementation Plan — Email-In Channel Posting

**Feature** `001-email-in-channel-posting` · **Checkout** detached HEAD · **Date** 2026-11-27 · [Specification](spec.md)

## Summary

Extend Zulip's incoming email gateway so verified senders can post as themselves and reply to channel notifications. Use the normal message and upload pipelines for authorization, topic policy and attachment access. Add channel controls, a restricted realm catch-all, bounded image processing and private operational records. Keep the existing configured gateway routes available under their established rules.

## Technical Context

| Area | Design |
| --- | --- |
| Languages | Python 3.10+ per `pyproject.toml`, TypeScript, Handlebars and MDX |
| Dependencies | Django, PostgreSQL, RabbitMQ, existing SMTP/MIME tooling, Zulip Markdown, local/S3 upload backend and libvips thumbnail workers |
| Storage | Additive Django migrations for settings, routes and delivery state. Restricted raw storage with seven-day lifecycle. Existing upload backend for published files. |
| Testing | Django backend suites, Node web suites, browser checks and a configured staging gateway with controlled SMTP, image and feedback fixtures |
| Target | Zulip Cloud pilot and Linux-based self-hosted Zulip Server 15.0 |
| Performance | Durable intake and queue scheduling outside image retrieval and thumbnailing. Bound MIME, uploads, image jobs and sender rate. Measure queue delay, terminal latency and eligible success in pilot. |
| Constraints | Verified exact mailbox, live permission and enablement checks, redacted feedback, tenant isolation, retry-safe publication |
| Scope | Channel routes and channel notification replies, attachment/image import, catch-all and audit. Existing notification eligibility and DM routing apply. |

## Constitution Check

The constitution file is the unratified Spec Kit template and defines no project-specific gates. Before research, use the supplied Zulip contribution guidance for existing architecture, compatibility, permissions, migrations, documentation and verification.

Post-design review passes those planning gates. The design reuses existing gateway, authorization, queue, message, settings and file systems. New persistent state supports reply lifetime, deduplication, settings and retention. The external contracts cover opt-in defaults and restricted disclosure. Implementation verification should include compatibility with existing routes, migration review, API double-entry changelog, and the checks in [quickstart](quickstart.md).

## Project Structure

```text
specs/001-email-in-channel-posting/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── mail.md
│   └── settings.md
└── quickstart.md
```

| Concern | Repository locations |
| --- | --- |
| Ingress, notifications and workers | `zerver/lib/email_mirror_server.py`, `zerver/lib/email_mirror.py`, `zerver/lib/email_notifications.py`, `zerver/worker/email_mirror.py`, `zerver/worker/thumbnail.py` |
| Persistent state and posting | `zerver/models/`, `zerver/migrations/`, `zerver/lib/message.py`, `zerver/lib/streams.py`, `zerver/actions/message_send.py`, `zerver/lib/upload/` |
| Settings | `zerver/views/{streams,realm}.py`, corresponding actions and event serialization, `zproject/{default_settings,prod_settings_template}.py`, `web/src/{stream_edit,stream_events,settings_org}.ts`, `web/templates/stream_settings/` |
| Contracts and help | `zerver/openapi/zulip.yaml`, `api_docs/unmerged.d/`, `docs/production/email-gateway.md`, existing email help articles under `starlight_help/src/content/docs/` |
| Verification | `zerver/tests/`, `web/tests/`, deployment smoke tests |

## Phase 0 — Research

[Research decisions](research.md) resolve ingress capabilities, namespace precedence, reply anchoring, permission reuse, MIME and upload handling, isolated image retrieval, recovery and rollout.

## Phase 1 — Design

1. Add opt-in configuration and persistent state in the existing Django project. Preserve legacy tokens and establish stable canonical addresses for managed channels. Read addresses on demand under content-access and administration checks. Revalidate realm catch-all configuration before use. Covers FR-001, FR-008 and FR-011.
2. Classify actual envelope recipients at ingress, enforce bounded intake and record a durable delivery. Verify exact From binding, resolve the destination realm and user, and apply sender limits using the existing rate-limiter infrastructure. Treat reserved address failures as final. Covers FR-002, FR-008 and FR-009.
3. Issue new reply routes for eligible notification sends and resolve the anchor at processing time. Lock the reference when reading its destination for final publication, using the established message access helper and compatible lock ordering. Run normal message preparation and sending for both route types. Recheck current settings, identity, message access and posting authorization after any asynchronous work. Covers FR-003, FR-004 and FR-011.
4. Prepare bounded MIME and stage files. Resolve eligible remote images in isolated workers before final rendering, with a deadline that permits the rest of the message to proceed. Insert only ordinary local upload references and enqueue ordinary previews. Validate final topic/content and cumulative limits before transactional publication. Covers FR-003, FR-005 and FR-006.
5. Commit the message, attachment claims and delivery outcome together. Persist work and feedback intents for recovery, suppress duplicate terminal sends, collect restricted audit outcomes and purge raw content on schedule. Covers FR-007, FR-009 and FR-010.
6. Validate legacy compatibility, opt-in defaults, UI access and end-to-end staging. Measure SC-001 by activated pilot realms, SC-002 by distinct policy-eligible deliveries and exactly one correct post, SC-003 by byte and preview parity against in-app uploads, and SC-004 by first-attempt post and reply completion per participant. Capture eligibility and results without copying content or secrets into telemetry.

[Data model](data-model.md) · [Mail contract](contracts/mail.md) · [Settings contract](contracts/settings.md) · [Validation guide](quickstart.md)

## Design risks

- Concurrency testing should cover duplicate queue deliveries, worker failure after commit, channel disablement while queued, and message moves or deletion during reply preparation.
- Privacy testing should cover settings data, private routing failures, feedback, image previews, raw storage and diagnostics. Confirm disabled deployment and nonpilot realms fail closed for the new namespaces.
- Deploy additive schema and workers before issuing new addresses. Disable the feature switch to stop new posts during rollback. Keep route and delivery records through rollback so re-enablement preserves addresses and replay protection.
