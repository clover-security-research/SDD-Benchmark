# Implementation Plan — Channel Feeds

**Feature branch** `001-channel-feeds` (Spec Kit identifier, checkout at detached HEAD)  
**Date** 2026-12-08  
**Input** [Channel Feeds specification](spec.md)

## Summary

Add organization-owned inbound subscriptions and Atom/JSON feeds for Zulip narrows. Inbound delivery uses the existing message pipeline and durable scheduling state. Outbound delivery uses Zulip's current message visibility and narrow semantics on every request. Ship both in the March 29, 2027 beta. Add OPML import and export for June 7, 2027 GA.

## Technical context

- **Languages and framework** — Python ≥3.10, Django 5.2, PostgreSQL, TypeScript and Handlebars. Use existing RabbitMQ workers, memcached and deployment configuration.
- **Dependencies** — Reuse the repository's HTTP, safe XML, JSON, Markdown rendering and signing primitives. See [research](research.md) for transport and cache design.
- **Platform** — Zulip Linux server and browser UI. External readers need only an organization URL.
- **Scope** — Cloud Standard and Plus, all self-hosted plans, server-wide enable switch defaulting on. Apply entitlement at every entry point, including background dispatch. Gate OPML independently until GA.
- **Limits** — Five redirects, 10-second end-to-end fetch budget and 2 MB decoded response cap. Three preview and seed items, ten regular item posts plus one overflow notice, and up to fifty outbound entries.
- **Performance** — At 300 five-minute subscriptions and 300 readers polling once per minute, target p95 read under one second and p95 fetch start within one minute of due time. Measure authorized serialized response reuse separately from HTTP 304s.
- **Verification** — Targeted Django tests, web Node tests, browser checks and controlled load scenarios in [quickstart](quickstart.md).

## Constitution check

The constitution is an unfilled template. Use AGENTS.md and the repository guidance for permission reuse, migration safety, narrowly scoped commits, tests, API changelog and help documentation. Pre-research gate passes because the feature fits the existing web/server architecture. Post-design gate passes with additive schema, centralized authority checks, durable deduplication and authorization before response reuse. Deployment and load targets require implementation-time verification.

## Project structure

| Area | Repository integration |
| --- | --- |
| Persistence and writes | `zerver/models/`, `zerver/migrations/`, `zerver/actions/`; add feed-specific modules and extend organization permission and account revocation paths |
| Fetch and dispatch | `zerver/lib/outgoing_http.py`, feed-specific library, `zerver/worker/`, `zerver/management/commands/`, deployment cron and queue configuration |
| Reader and management endpoints | `zproject/urls.py`, `zerver/views/`, `zerver/lib/narrow.py`, `zerver/lib/url_decoding.py`, `zerver/actions/message_edit.py` |
| Events and API | `zerver/lib/events.py`, `zerver/lib/event_types.py`, `zerver/openapi/zulip.yaml`, `api_docs/` |
| UI and help | `web/src/`, `web/templates/`, `starlight_help/src/content/docs/`, RSS integration help |
| Validation and reporting | `zerver/tests/`, `web/tests/`, `web/e2e-tests/`, `analytics/` |

## Phase 0 — Research

[Research decisions](research.md) resolve scheduling, policy, signing, topic continuity, serialization and rollout.

## Phase 1 — Design and delivery sequence

1. Introduce additive persistence, the creation group and entitlement checks. Add the Feed Bot through the existing system-bot provisioning path for existing and new organizations as appropriate. Make audit records contain identifiers and changed field names.
2. Build a shared authorized source validation, parsing and formatting path for preview, initial save and scheduled polling. Keep network waits outside write transactions and revalidate before committing results. Add due dispatch, atomic delivery and failure handling.
3. Add management endpoints, permission-filtered events and settings screens. Implement the RSS migration handoff using the same review and save flow. Cover subscription requirements FR-001–013 and FR-022.
4. Integrate feed signing, revocation, topic continuity and narrow query reuse. Ship in the same beta as inbound, with common release availability. Cover FR-014–018.
5. Add admin OPML mapping and portable export at GA. Apply the shared release gate and publish telemetry and documentation for FR-019–023.

The [data model](data-model.md), [management](contracts/management.md) and [reader](contracts/reader.md) contracts define the interfaces. [Quickstart](quickstart.md) covers end-to-end validation.
