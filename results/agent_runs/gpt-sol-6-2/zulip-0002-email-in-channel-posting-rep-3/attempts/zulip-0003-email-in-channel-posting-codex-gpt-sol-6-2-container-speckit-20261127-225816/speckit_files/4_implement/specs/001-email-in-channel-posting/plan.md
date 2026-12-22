# Implementation Plan: Email-In Channel Posting

**Feature identifier**: `001-email-in-channel-posting` | **Checkout**: detached HEAD | **Date**: 2026-11-27 | **Spec**: [spec.md](spec.md)

## Summary

Extend the existing email gateway with verified member attribution, channel notification replies, MIME and image ingestion, and administrator-managed channel addresses and fallback. Put authorization at the standard Zulip message send boundary and use a durable delivery record to prevent duplicate posts.

## Technical Context

- **Language and framework** — Python 3.10+ as declared in `pyproject.toml`, Django, TypeScript and Handlebars.
- **Dependencies** — Existing SMTP gateway, RabbitMQ queue workers, Redis rate limiting, PostgreSQL, Python MIME processing and Zulip Markdown and thumbnailing.
- **Storage** — PostgreSQL for routes and delivery state. Local or S3 upload backend for attachments and separately restricted storage for raw mail.
- **Testing** — Django backend test collections, Node tests, browser verification, and controlled SMTP and image fixtures.
- **Platform** — Linux Zulip server and web app. Cloud pilot with three design partners in Q1 2027, then self-hosted availability in Server 15.0.
- **Performance** — At least 98% eligible distinct submissions posted in the first pilot month. Keep SMTP acceptance independent of rendering and remote fetch. Bound mail size, image work and per-account intake.
- **Constraints** — Preserve existing gateway and notification policy. Keep identity, access, feedback, and upload visibility checks fail-closed. Default seven-day raw retention.

## Constitution Check

The Spec Kit constitution is an unpopulated template. Its examples impose no project-specific gates. Apply the repository's AGENTS.md and contribution guidance.

- **Before design** — Reuse the existing gateway, notifications, send authorization, and upload subsystems. Include focused regression coverage, migration design, and administrator and user documentation.
- **After design** — The contracts and validation scenarios cover tenant isolation, authorization, idempotency, content preservation, existing-route compatibility and operational controls. Implement using additive migrations with disabled defaults. Include API changelog entries for settings interfaces and repository lint, backend, Node and visual checks before rollout. No gate exception is required.

## Project Structure

| Repository location | Planned work |
| --- | --- |
| `zproject/default_settings.py`, `zproject/prod_settings_template.py` | Deployment flag, gateway and worker configuration |
| `zerver/lib/email_mirror_server.py`, `zerver/lib/email_mirror.py`, `zerver/worker/email_mirror.py` | Dispatch verified ingress into durable delivery processing and preserve legacy dispatch |
| `zerver/lib/email_notifications.py`, `zerver/actions/message_send.py` | Channel Reply-To and standard member send pipeline |
| `zerver/models/`, `zerver/migrations/` | Route, reply, organization policy, and delivery state |
| `zerver/lib/upload/`, `zerver/worker/thumbnail.py` | Standard attachment and image processing |
| `zerver/views/streams.py`, `zerver/views/realm.py`, `zproject/urls.py`, `zerver/openapi/zulip.yaml` | Authenticated settings and API schema |
| `web/src/stream_edit.ts`, `web/templates/stream_settings/`, organization settings UI | Channel copy and enable controls and fallback selection |
| `zerver/tests/`, `web/tests/` | Integration, API and UI regression coverage |
| `docs/production/email-gateway.md`, `starlight_help/src/content/docs/message-a-channel-by-email.mdx` | Provisioning and user workflows |

## Phase 0: Research

See [research.md](research.md) for the resolved design choices and alternatives.

## Phase 1: Design

1. **Routing and controls (FR-001–004, FR-008).** Provision one stable address per channel on demand, including private channels. Default channel and deployment switches off. Use a separate organization rollout gate for Cloud. Match verified mailbox identities within the destination realm. Read and mutate settings using existing channel-management and organization-admin checks. Treat disabled and invalid explicit routes as terminal failures. For replies, reload the anchor and permission state at final send.
2. **Asynchronous delivery (FR-005–006, FR-009).** Persist ingress before acknowledgment, enqueue by delivery ID and reconcile accepted records that were not enqueued. Deduplicate before charging rate limits. Validate MIME and upload limits before scheduling bounded image work. Use ordinary image thumbnail generation and attachment claims. Record one final status per delivery and keep message creation and finalization in the same database transaction.
3. **Operations (FR-007, FR-010–011).** Record structured outcome and feedback events with restricted access, omitting content and credentials. Delete raw mail and orphaned staging after their retention windows. Measure distinct eligible submissions against confirmed posts and track configuration, failure categories and timing per pilot realm. Disabling the rollout stops pending sends at final authorization. Preserve existing direct-message and legacy channel behavior.
4. **Release validation (SC-001–004).** Run the [quickstart](quickstart.md), verify private uploads and moved-topic replies with positive and negative controls, and use pilot delivery records to calculate the success rate. Include processing failures for eligible mail in the denominator.

Design artifacts are [data-model.md](data-model.md), [interface contracts](contracts/interfaces.md), and [quickstart.md](quickstart.md).
