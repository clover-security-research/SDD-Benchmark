# Implementation Plan for Directory Sync

**Feature** — `001-scim-directory-sync`  
**Checkout** — Detached HEAD at `a172a1775`  
**Date** — 2026-12-09  
**Specification** — [Directory Sync](spec.md)

## Summary

Add SCIM 2.0 user and group provisioning to Outline 1.16. Use a workspace-scoped connection, direct workspace links, transactional writes to existing accounts and groups, and a settings experience for administrators and delegated operators. Enforce immediate durable suspension and bounded access revocation across all application entry points.

## Technical context

| Area | Design |
| --- | --- |
| Languages and stack | Repository TypeScript and supported Node versions from package.json. Koa, Sequelize, React, MobX, styled-components and Vitest. |
| Storage | PostgreSQL for authoritative connection, bindings, lifecycle, events and diagnostics. Redis ephemeral client for token rate limits and existing queue and realtime infrastructure for delivery. |
| Deployment | Existing Outline cloud and self-hosted services and web client. Cloud preview March 15, 2027 for flagged design partners and GA June 1, 2027 for Business and Enterprise. Self-host defaults on with an opt-out. |
| Targets | 50 requests/second/token, 25 requests/second bursts without throttling, 9,000-user Entra cycle under 40 minutes, atomic 1,000-member writes, logs visible within one second, policy updates within one minute. Deactivation median under five seconds, p99 under 60 seconds, with all tested access paths closed within 60 seconds. |
| Boundaries | Reuse SSO linking and safe avatar ingestion. Keep role and group effects local, preserve documents, and support existing data and mixed deployments. |

## Constitution check

Pre-research gate passes. The constitution is an unfilled template, so the repository's AGENTS.md provides actionable conventions. The plan uses the expressly requested Spec Kit Markdown deliverables within this feature directory.

Post-design gate passes. The design uses existing app and server layers, scoped policies and validation, Sequelize transactions and indexes, bounded untrusted input, and collocated tests. Credential issuance is one-time disclosure, diagnostic data is redacted before persistence, and background delivery follows commit. The public SCIM path uses bearer authorization and the existing RPC path retains normal APP authentication and CSRF handling.

## Project structure

| Location | Planned change |
| --- | --- |
| `server/services`, `server/routes`, `server/middlewares` | Mount SCIM on the web service with route-local negotiation, request limits, authentication, redaction and SCIM errors. Add validated APP-authenticated settings RPCs and a dedicated sign-in route. |
| `server/models`, `server/migrations`, `server/commands`, `server/policies` | Persist directory metadata, compose lifecycle and access policies, check managed fields on existing write paths, and execute identity, profile and membership updates transactionally. |
| `server/queues`, `server/emails`, `server/collaboration`, `server/logging` | Deliver durable welcome and email-change notices, close active connections, run handover and retention maintenance, and publish operational metrics. |
| `server/presenters`, `shared` | Present managed state and profile title. Define shared settings payloads and role and provider enums. |
| `app/scenes/Settings`, `app/stores`, `app/components` | Add Authentication enablement and link controls, Members delegation and managed badges, Directory sync Overview/Roles/Log, and managed-group and profile display behavior. |
| Existing collocated tests | Verify SCIM contracts and database writes, settings authorization, lifecycle and credential revocation, redaction, and targeted UI behavior. |

## Phase 0 decisions

[Research](research.md) records protocol, scope, data consistency, security, limits and delivery decisions.

## Phase 1 design

1. Add additive schema and indexes, central eligibility and scoped authorization. Keep newly migrated existing accounts and groups locally managed until bound. Serialize rotation, disablement and provisioning against the same connection state so requests cannot commit using revoked authorization. Recheck link approvals and eligibility inside writes.
2. Build the dedicated SCIM pipeline and resource contracts. Resolve the verified token before workspace attribution, apply distributed token limits, validate and normalize provider payloads, then execute transaction-backed commands and return committed representations. Use stable indexed pagination and SQL-side workspace filtering before projection.
3. Resolve bindings by external identity and exact case-insensitive email, validate all identity conflicts before changes and lock affected accounts in deterministic order. Apply cross-workspace changes atomically with audit events and durable side-effect intent. Use bounded batches of SQL for group updates under a consistency lock. Recompute roles from current policy and memberships, including on group deletion and reactivation.
4. Route access checks through existing auth and collaboration entry points. Enforce suspended state for web, API keys, OAuth access and refresh, collaboration handshakes, realtime subscriptions and live connections. Use durable invalidation for old sessions and grants so reactivation cannot resurrect them. Attach asynchronous revocation delivery and email scheduling after commit, with a recovery worker for outstanding work.
5. Expose settings, verification and logs. Record directory connection as the provisioning actor and the actual human for operator changes. Measure status counts and latency by provider, end-to-end time to access cutoff and eligible-playbook adoption. Track offboarding support trends through the existing support reporting process.
6. Exercise the acceptance scenarios and provider validators in [Quickstart](quickstart.md), using the [data model](data-model.md), [SCIM contract](contracts/scim-v2.txt) and [settings contract](contracts/settings.txt).

## Requirement coverage

| Requirements | Design coverage |
| --- | --- |
| FR-001–002, FR-016 | Eligibility, APP capability, settings controls, credential rotation and provider guidance |
| FR-003–006 | SCIM surface, identity normalization, profile updates and provider-specific compatibility |
| FR-007–010 | Sign-in lifecycle, revocation, admin integration transfer and direct workspace scope |
| FR-011–012 | Managed field enforcement, role policy and group membership transactions |
| FR-013–015 | Diagnostics, retention, export, audit actors and operational measurements |
