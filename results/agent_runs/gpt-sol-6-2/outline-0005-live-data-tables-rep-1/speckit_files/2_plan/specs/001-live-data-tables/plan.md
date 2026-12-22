# Implementation plan — Live Data Tables

**Feature** — `001-live-data-tables` (Spec Kit branch identifier, detached Git checkout)  
**Date** — 2026-12-09  
**Specification** — [Live Data Tables](spec.md)

## Summary

Add a collaborative `/data` block for managed HTTP, public CSV/JSON and private Google Sheets. Use Koa RPCs for configuration, inspection and batched result reads. Persist source authorization, versions and last successful results in PostgreSQL, with Redis coordination and worker refresh through the existing queue system.

## Technical context

| Area | Plan |
|---|---|
| Language and platform | TypeScript in Outline's Node.js runtime and responsive browser client. Use the supported Node versions in `package.json` and Yarn. |
| Dependencies | React, MobX and styled-components for UI, ProseMirror and Yjs for documents, Koa, Zod and Sequelize for the API and persistence, existing queue and OAuth infrastructure. |
| Storage | PostgreSQL for grants, configuration, results, retention and diagnostics. Ephemeral Redis for request coalescing, draft diagnostics and rate limits. |
| Testing | Collocated Vitest tests for editor roundtrips, query and authorization rules, destination policy, concurrency and lifecycle. Use existing server DB/Redis harness and controlled upstream fixtures. |
| Performance | Stored reads independent of origin latency. Target median document load within 50 ms of ordinary tables and at least 90% stored result reuse. Batch table reads and bound scheduler scans. |
| Constraints | Read-only v1, 50-row preview, 5,000-row/20-page fetch limits, five redirects per request, 15 seconds per response and 10 MB aggregate per cycle. Preview and manual refresh have separate 20/minute editor limits. |

## Constitution check

The constitution file contains template placeholders and no ratified gates. Before research, apply the repository guidance on typed schemas and policies, Sequelize transactions, encrypted credentials, bounded input handling and editor collaboration. After design, the proposed components use the existing application boundaries and retain those controls. No constitution exceptions are required.

## Project structure

| Existing path | Planned responsibility |
|---|---|
| `app/scenes/Settings/`, `app/editor/`, `app/stores/` | Data settings, slash command, editor and reader views, batched fetching and display state |
| `shared/editor/` | Node schema, identity repair and portable Markdown parsing/serialization |
| `server/routes/api/`, `server/policies/`, `server/presenters/` | Authenticated RPCs, public share resolution, validated safe payloads |
| `server/models/`, `server/migrations/`, `server/commands/` | Durable entities, encrypted fields and transactional authorization/lifecycle updates |
| `server/utils/`, `server/queues/tasks/`, `server/services/cron.ts` | Outbound transport, refresh workers, retention and scheduling |
| `server/models/helpers/`, `server/converters/`, `server/queues/tasks/` | Document export projection and import rebinding |
| `server/env.ts`, `server/logging/` | Instance/workspace rollout gates and operational instrumentation |

## Phase 0 — Research

[Research decisions](research.md) resolve document versioning, public rendering, outbound retrieval, refresh coordination, Google consent and rollout.

## Phase 1 — Design

1. Establish the [data model](data-model.md) and eligibility resolver. Reconcile occurrence bindings from committed ProseMirror state for collaborative and server writes. Freeze eligible rows at a deletion or offboarding event and enforce expiry at read time.
2. Implement the common retrieval pipeline. Validate destination and authorization at each hop, enforce stream and time limits, parse into normalized source fields and rows, and record a sanitized diagnostic independent of last success. Require operator approval and workspace admin enablement for internal services. Use origin-bound protected headers and query credentials, suppress forwarding when origin changes, and apply HTTPS to sensitive requests.
3. Resolve row partitions by workspace, source authorization and reader or grant context. Use Redis to coalesce each canonical fetch, recheck authorization and fence publication in PostgreSQL. Queue initial reads for authorized signed-in users, scan recent eligible contexts every five minutes, compute the shortest active automatic interval and leave manual-only contexts out of recurring work. Treat a 24-hour interval as elapsed time.
4. Integrate the [interface contracts](contracts/interfaces.md) across editor, settings and read-only share views. Preserve valid existing bindings after same-workspace moves/copies, and route new selections through collection availability. Use existing share and download authorization on every result or export read.
5. Validate the [quickstart scenarios](quickstart.md). Instrument adoption, stored result reuse, error rates and p95 fetch duration with low-cardinality metrics. Record operational attempt metadata and audit connection and internal reach changes. Measure support-ticket outcomes against pre-release baselines outside the request path.

## Post-design gate review

Authorization is derived from the current document or share, source binding and actor. Google grant and connection mutations are serialized with durable invalidation, and workers recheck eligibility before outbound access and publication. Secrets stay in encrypted server records. New editor behavior follows local change and repair conventions. Validation covers persistence, concurrency, policy and exports in normal entry points.
