# Implementation Plan: Email-In Channel Posting

**Branch** `001-email-in-channel-posting` (Spec Kit identifier; checkout detached at `3ed5a54415`)  
**Date** 2026-11-30  
**Spec** [Feature specification](spec.md)

## Summary

Add verified channel posting, notification replies, and optional recovery routing to Zulip's existing inbound email gateway. Deliver through Zulip's normal message and attachment paths as the resolved account. Add permission-scoped channel settings, restricted delivery audit and feedback, and a default-off rollout gate.

## Technical Context

- **Language and platform** — Python 3.10+ per `pyproject.toml`, Django, Python email parsing, TypeScript, Handlebars, Linux Zulip Server and Cloud.
- **Dependencies and storage** — Existing gateway and queues, PostgreSQL and Redis, existing attachment storage and thumbnail workers. Trusted mailbox assertion at ingress and a bounded image-fetch adapter are integration prerequisites.
- **Testing** — Django backend tests for ingress, authorization, retries, notification and storage; Node tests and browser validation for channel and organization settings.
- **Performance** — Queue ingestion decoupled from MIME processing and network requests. Bound worker time, sizes and concurrency. Measure the 98% eligible unique delivery target during the first pilot month.
- **Scope and constraints** — Public and private channels, existing notification eligibility, 90-day reply validity, seven-day restricted raw retention. Three Cloud design partners in Q1 2027 and self-hosted availability in Server 15.0.

## Constitution Check

**Before research** — The constitution contains template placeholders and supplies no ratified gates. Use repository guidance in `AGENTS.md` and `CONTRIBUTING.md` for structure, compatibility, review and testing.

**After design** — The design uses existing gateway, send, upload, queue and settings conventions. Additive migrations default to disabled. Implementation acceptance requires gateway and legacy regression tests, permission and retry tests, visual settings verification, migration review, and API feature-level and changelog documentation for new interfaces. No constitution violations identified.

## Project Structure

| Area | Existing repository paths |
| --- | --- |
| Gateway and delivery | `zerver/management/commands/send_to_email_mirror.py`, `zerver/lib/email_mirror.py`, `zerver/worker/`, `zproject/` |
| Data and posting | `zerver/models/`, `zerver/migrations/`, `zerver/actions/message_send.py`, `zerver/lib/upload/` |
| Notifications and settings | `zerver/lib/email_notifications.py`, `zerver/views/`, `web/src/stream_edit.ts`, `web/templates/stream_settings/` |
| Tests and documentation | `zerver/tests/`, `web/tests/`, `zerver/openapi/zulip.yaml`, `docs/production/email-gateway.md`, `starlight_help/src/content/docs/` |

Design artifacts are under `specs/001-email-in-channel-posting/`.

## Phase 0 — Research

[Research decisions](research.md) cover trusted ingress, routing, content, retries, administration and release.

## Phase 1 — Design

1. Ingress classifies the authoritative envelope, persists accepted data, and queues work by opaque delivery ID. Reserved routes fail closed. Workers resolve realm and identity, enforce throttles, and check permissions before processing content.
2. Workers preflight MIME and quotas, convert content and stage uploads. Recheck route, account, authorization and reply message context immediately before sending. Serialize finalization against duplicate workers and coordinate locks with route changes and original-message moves. Commit message ID, disposition and audit with the send. Reclaim staged orphan data after failure.
3. Issue recipient-bound Reply-To addresses at notification generation. Expose enablement and copy controls in channel settings and recovery selection in organization settings. Keep address credentials out of bulk API data and events.
4. Schedule raw retention cleanup, reconcile abandoned jobs and feedback, and operate with restricted audit access. For rollout measure unique eligible deliveries and visible expected posts, review failure reasons, and verify each partner has sent both an authorized channel post and a reply. Roll back by disabling the deployment flag and realm pilot admission while retaining audit and expiry processing.

See the [data model](data-model.md), [interface contracts](contracts/interfaces.md), and [validation guide](quickstart.md).
