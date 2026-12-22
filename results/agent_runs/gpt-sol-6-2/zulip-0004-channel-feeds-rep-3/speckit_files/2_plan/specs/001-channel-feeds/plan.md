# Implementation Plan: Channel Feeds

**Feature** — `001-channel-feeds` (Spec Kit identifier, detached checkout)  
**Date** — 2026-12-08  
**Input** — [Channel Feeds specification](spec.md)

## Summary

Add organization-owned inbound subscriptions and session-independent Atom and JSON Feed links to Zulip. Beta covers preview, delivery, maintenance and reader links. GA adds administrative OPML transfer. Use the existing web application, API, workers, message actions and deployment settings.

## Technical Context

| Area | Design |
| --- | --- |
| Language and dependencies | Python >=3.10 per repository metadata, Django 5.2, TypeScript, Handlebars, Requests, defusedxml, cryptography and existing Markdown tooling |
| Storage and execution | PostgreSQL for definitions, seen items and link authority. Existing RabbitMQ worker and periodic-job conventions for poll scheduling, with the existing server cache for short-lived rendered bodies. |
| Platform | Zulip web and Linux deployments, with anonymous readers and versioned REST clients |
| Testing | Django backend, Node, browser end-to-end and visual checks, OpenAPI and migration validation |
| Load goals | 300 active sources and 300 readers of a hot channel refreshing every minute. Reader p95 ≤1 s, messaging p95 increase ≤10%, and normal inbound delivery within configured interval plus one minute. |
| Constraints | Five redirects, 10 s total and 2 MB decoded inbound response. Up to 50 outbound items and a five-minute representation reuse ceiling. Enforce current permissions on each request. |
| Release | Beta target 2027-03-29 for Cloud Standard/Plus and self-hosted deployments. GA target 2027-06-07 with OPML. Enable Cloud by explicit entitlement and exclude separately classified Standard Free unless it has the entitlement. |

## Constitution Check

The constitution is an unratified template. Before research, use the applicable gates from `AGENTS.md`, repository contribution guidance and the approved feature spec. Fit existing code patterns, plan compatible schema changes and feature-level documentation, apply shared authorization, and define verification before implementation.

Post-design review passes those planning gates. The design uses additive schema, existing job and message paths, scoped access and redacted projections, and both automated and manual validation. Implementation review must verify egress enforcement in each deployment, migration compatibility with the previous release, and the access and concurrency cases in the quickstart. No constitution exceptions are required.

## Project Structure

```text
specs/001-channel-feeds/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── api.md
│   └── web-and-reader.md
└── quickstart.md
```

| Repository area | Planned changes |
| --- | --- |
| `zerver/models/`, `zerver/migrations/` | Add subscription, seen item, actor link generation, link and topic reference state. Use online-safe additive migrations and idempotent internal bot provisioning. |
| `zerver/lib/`, `zerver/actions/`, `zerver/worker/`, `puppet/` | Feed parsing and delivery, scheduled dispatch and workers, secret storage, topic continuity, user deactivation and audit hooks. |
| `zproject/`, `zerver/views/`, `zerver/openapi/`, `api_docs/` | Deployment settings, feature availability, REST and reader routes, feature-level documentation and changelog. |
| `zerver/lib/events.py`, `web/src/`, `web/templates/` | Targeted event invalidation, channel and organization settings, view menus, personal reset. |
| `starlight_help/src/content/docs/` | Setup, reader links, maintenance, internal source requirements, GA transfer and migration from the registered RSS integration. |
| `zerver/tests/`, `web/tests/`, `web/e2e-tests/` | Policy, parser, delivery, authorization, contract and UI coverage. |

## Phase 0: Research

[Research decisions](research.md) resolve the transport policy, parsing, protected settings, concurrent delivery, view identity, cache and rollout choices. Upstream [RSS integration request](https://github.com/zulip/zulip/issues/36824) provides migration context. The feature spec governs behavior for repeated item identities.

## Phase 1: Design

- **Inbound, FR-001–011** — Centralize request authorization and the safe settings projection. Preview is stateless. Save independently fetches and commits the initial delivery and seen history with the subscription. Use a bounded minute dispatcher and per-subscription lease/version to make queue redelivery and concurrent edits safe. Persist failure state and notice reference. Provision Feed Bot per organization and use existing channel access, bot subscription and message permission actions.
- **Outbound, FR-012–015** — Issue opaque authority tied to a validated canonical narrow. Update durable topic references within complete topic operations. Resolve the current user and fresh narrow visibility on refresh, reuse authorized rendering, and compute conditional response status after authorization. Preserve identifiers through edits and supported moves.
- **Transfer and rollout, FR-016–017** — Use operator and entitlement gates for beta and a separate GA gate for transfer. Gate protected writes on available encryption keys. Re-evaluate imported settings against target realm policy. Validate replacement delivery from the web before the operator disables the legacy RSS process.
- **Interfaces and telemetry, FR-018–019** — Share actions across web and API. Audit actor, action and changed field names. Record aggregate counts and typed failure causes, with cache hit/miss and request counts independent of link or credential values. Use Zulip feature-level negotiation, OpenAPI and the double-entry API changelog.

See the [data model](data-model.md), [API contract](contracts/api.md), [web and reader contract](contracts/web-and-reader.md), and [validation guide](quickstart.md).
