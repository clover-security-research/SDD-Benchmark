# Implementation Plan: Live Data Tables

**Feature** `001-live-data-tables` · **Checkout** detached HEAD · **Date** 2026-12-24 · **Input** [feature specification](spec.md)

## Summary

Publish selected rows from HTTP connections, public links and member-owned Google Sheets in Outline documents. Keep the versioned block in the collaborative document. Resolve rows through the current document or share and keep the durable result, source credentials and editor diagnostics under separate server policies.

## Technical context

This checkout is Outline 1.13.0; the feature targets 1.15. Use the pinned Yarn 4.18.0 toolchain, supported Node 26 version from package.json, strict TypeScript 7, React 19, MobX 6, styled-components, ProseMirror/Yjs, Koa 3, Sequelize 6, PostgreSQL, Redis and Bull 4. Use collocated Vitest 4 tests and the existing Oxlint, oxfmt and TypeScript checks. Target responsive browsers, shared and custom-domain pages, and self-hosted and cloud services.

Budget one retrieval at 15 seconds and 10 MB across the whole chain, 20 pages, five redirects and 5,000 rows. Serve saved results without synchronous upstream work in document-info responses. Compare median saved-page load against ordinary tables (+50 ms maximum); count every lookup and target ≥90% reuse. Verify a 30-document burst with one upstream retrieval.

## Constitution check

Before research, `.specify/memory/constitution.md` contained an unratified template with no enforceable project-specific gates. The applicable engineering rules are in AGENTS.md. After design, the proposed changes use existing layers, scoped request policies, bounded stream reads, transaction-aware writes, collaborative repair and focused tests. All planning gates pass; implementation must validate those properties. No constitution changes or exceptions are required.

## Project structure

| Repository path | Planned responsibility |
|---|---|
| shared/editor/nodes, shared/editor/plugins, shared/types | Versioned block, Markdown schema/serializer and stable ID repair. |
| app/editor, app/scenes/Settings, app/models, app/stores | /data picker, preview/inspector, node view, integrations and admin screens. Deduplicate loads with KeyedCoalescedFetch. |
| server/models, server/migrations, server/policies | Connections, publication approvals, result/activity records, indexes and authorization. |
| server/routes/api, server/presenters, server/commands | Validated RPCs, document/share resolution and transactional publication/transfer commands. |
| server/utils, plugins/google | Feature-scoped filtered retrieval and separate per-user Sheets integration. |
| server/queues/tasks, server/services/cron.ts, server/logging | Refresh, purge, export projection, audit and metrics. |
| server/converters, server/editor, shared/editor | Static projection and portable definition round trips. |

Design artifacts: [research](research.md), [data model](data-model.md), [contracts](contracts/interfaces.md) and [validation guide](quickstart.md).

## Implementation sequence

1. **Establish authority before retrieval (FR-001–005, FR-012–015).** Add the schema, encrypted credentials, scoped policies and server publication bindings. Use transactions for multi-record updates and schedule optional work after commit. Implement connection scope selection, internal reach, owner consent, revocation and retention as described in the data model. Resolve document slugs before persisting references.
2. **Build one bounded retrieval service (FR-003–008, FR-018).** Share the transport across connection tests, preview, live reads and workers. Resolve a relative path beneath the configured base path; reject traversal, embedded credentials and origin overrides. Resolve relative continuations against their response URL. Revalidate scheme, resolved IP, workspace policy and installation limits before each connection. Reject origin changes for credentialed or personalized calls. On cloud, internal reach permits only approved gateways. For quick links reject auth material in URLs; use fresh outbound headers. Carry one deadline and byte/page/redirect/row counters; abort and destroy streams at limits. Prefer Link rel=next, then JSON next, then links.next. For row/page caps mark truncation only with evidence of additional rows/pages; time/byte/redirect overflow is a failed attempt. For Sheets request bounded row windows with lookahead. Parse literal arrays of records or header-first CSV, preserve key order and disambiguate duplicate/blank headers deterministically by position. Use first 50 rows for preview. Redact secret header/query fields, auth encodings, tokens, reader identity and echoes in headers, URL, body and parse messages before storage/logging. Limit sanitized body to first 64 KB; withhold uninspectable content. Generate shell-quoted cURL with placeholders from sanitized structure.
3. **Coordinate and schedule (FR-008–010, FR-014–016).** For automatic views return durable success immediately and enqueue a miss/expired fill. Manual-only inserts load once; subsequent loads only display saved data. Compute freshness from the shortest active automatic interval among equivalent authorized bindings (5/15 minutes, 1/6 hours or daily). Every five minutes scan indexed activity in the last seven days; recheck current document and reader permissions even for background reads. Coalesce by full scoped key. Capture attempt generation at request entry, acquire renewable Redis lease, then reread durable state. Concurrent forced requests observing the same generation join the same attempt, including its failure. A later force starts a new attempt. Allocate a monotonic writer fence in PostgreSQL, recheck live authority at dispatch and commit, and reject obsolete completions. Lease loss cancels the upstream stream; Redis outages allow saved-only reads and fail/defer new work. Apply backoff to failures without altering success age. Extend local and external cron dispatch/schema and cap scan batches.
4. **Integrate editor and readers (FR-005–006, FR-011–013, FR-016–018).** Implement the UI and interchange contracts. Hydrate blocks in batches, page or virtualize the interactive 5,000-row view and retain the full selected dataset for export. Bind persisted document changes from every write path, including first save, revision restore and duplication. Shared/editor serialization must work without a browser or live data access. Use the shared-document resolver and a saved-only projection for shares, single exports, revision exports and archive jobs. Historical definitions must also match current authority before including rows.
5. **Roll out and measure (FR-019–020).** Add DATA_TABLES_ENABLED (default true), operator TeamFlag.dataTables and server-side enforcement in requests, workers, retries and outbound dispatch. Render disabled blocks inert and preserve definitions. Enroll design partners March 1, 2027, freeze April 2 and target GA April 27 after reviewing acceptance metrics. Keep operator disable available at GA. Audit connection CRUD and internal reach changes; log table ID, source type, outcome/status, bytes, rows, duration and reuse with bounded sanitized fields. Extend Metrics with a retrieval duration distribution for p95; keep IDs out of metric labels. Measure eligible teams (>50 members) creating a table within 60 days of GA (≥25%), support-requiring loads (<2%), tickets per 1,000 tables and quarterly stale-table ticket reduction (≥50%). Validate inspector recovery with an editor unaided.
