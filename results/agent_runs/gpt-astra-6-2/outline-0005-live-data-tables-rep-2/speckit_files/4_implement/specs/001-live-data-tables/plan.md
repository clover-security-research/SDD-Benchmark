# Implementation Plan: Live Data Tables

**Spec Kit feature** `001-live-data-tables` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Keep a live table’s source and presentation in the document. Resolve its rows through a separate authorized RPC backed by durable snapshots. This lets thirty documents share one upstream read while preserving document permissions, viewer-specific results and revision history.

## Technical Context

Use the checkout’s TypeScript 7, supported Node versions from package.json, Yarn 4, React, MobX, styled-components, ProseMirror/Yjs, Koa RPC, Sequelize/PostgreSQL and Redis workers. Target self-hosted and cloud Outline, responsive web, shared pages and existing export surfaces. Use collocated Vitest suites, real PostgreSQL/Redis for cross-worker tests and controlled HTTP/Sheets fixtures. Keep the fresh-document median load delta within 50 ms. Target at least 90% reuse and a single retrieval for thirty simultaneous equivalent opens. Enforce limits across each entire retrieval, including Sheets.

## Constitution Check

Before research, the constitution in .specify/memory/constitution.md contains only unratified template fields. There are no project-specific constitutional gates. Apply the supplied repository rules on permission checks, typed schemas, collaborative repair, database transactions, bounded reads and focused tests.

After design, the interfaces authorize each separate read, retrieval is bounded, index and result publication have explicit consistency checks, and the acceptance guide covers concurrent loads and export round trips. Both reviews pass. No exception is required.

## Project Structure

| Area | Integration |
|---|---|
| shared/editor/nodes, shared/editor/plugins, shared/utils | Versioned node, repair, marker parser/serializer, view transforms and CSV escaping |
| app/editor, app/scenes, app/stores | Slash picker, node view, settings and member grant flow, request coalescing |
| server/models, server/migrations, server/policies | Connection, grant, result and occurrence records, audit and policy |
| server/routes/api, server/commands, server/presenters | Validated RPCs, binding reconciliation, source adapters and result projection |
| plugins/google | Member OAuth flow separate from login |
| server/queues/tasks, server/services, server/utils | Scheduler, cleanup, distributed locks and bounded HTTP |
| server/models/helpers, server/queues/tasks | Individual and archive exports |
| specs/001-live-data-tables | [Research](research.md), [data model](data-model.md), [RPC and editor contract](contracts/rpc.md), [validation guide](quickstart.md) |

## Implementation sequence

1. Register the block schema for all deployments, including when disabled. Add additive migrations for the [records and indexes](data-model.md). Centralize eligibility as operator enabled (default true) and either GA reached or design-partner team flagged on/after March 1, 2027. Use midnight UTC for both dates, with GA on April 27. Expose the resolved capability to the client. Check every entry point including queued work, exports and snapshot reads.
2. Build admin connection settings, collection selectors and internal-access preference (initially self-hosted on, cloud off). Confine managed paths beneath the normalized base including after resolution. Reject traversal, URL credentials and unauthorized overrides of transport or identity headers. For managed requests reject hops outside the authorized origin/base subtree. Quick links can follow validated public redirects without credentials, subject to the workspace network preference. Revalidate network policy before each page and redirect. Attach authenticated identity only when enabled. Implement member Sheets connect/disconnect, owner approvals and handover as described in the contract.
3. Share a retrieval pipeline between preview, initial load and refresh. Accept a root array or selected nested array; CSV uses the first row for headers. Follow rel=next, then next, then links.next, resolving relative links against the response URL. Detect cycles. Budget 20 pages, five total redirects, 15 seconds and 10 MB over the whole operation. Show truncation when another page or row exceeds the page/5,000-row cap. Time, byte, malformed-response and mapping failures preserve the previous snapshot. Preview returns at most 50 rows and makes no durable writes. Mask credentials in URLs, headers, bodies and diagnostics before retention, cap the sanitized excerpt at 64 KB, and derive cURL from the same sanitized representation.
4. Resolve saved reads from the canonical document and current occurrence. Check team, share or member policy and audience before reading even a hot cache. Update last-view activity on authorized signed-in opens. Use indexed due occurrences and the shortest scheduled equivalent interval. Scan every five minutes for activity in the past seven days. For personalized work use active viewer-specific bindings with recent eligible views. Recheck membership, current document permission, source state and connection policy before dispatch and publication. Blocked, removed or expired grants cannot serve new reads upstream. Lock the canonical request across processes, recheck successful version after acquisition, renew while running, and let waiting opens reuse the winner. Coalesce simultaneous forced refreshes against their starting version. During Redis failure serve durable authorized saved rows and defer upstream work until coordination recovers.
5. Wire picker and node controls to the contract. Repair absent or duplicate IDs deterministically in document order using RepairPlugin, retaining the first valid occurrence, assigning fresh UUIDs to subsequent ones. Generate fresh IDs for pasted occurrences. Track copies by (documentId, blockId). Reconcile authoritative server-side bindings on supported document write paths. In particular, allow moves to retain an existing binding while rechecking workspace, collection and grant authorization on a new binding. Authorized transfer updates document content and collaborative state under a document row lock. Keep local sort/filter ephemeral. Use the same projection and CSV escaping for headers and visible values in downloads.
6. Resolve export results in batches under the requesting audience without source I/O. HTML, Markdown and print/PDF render static rows or the appropriate placeholder. Keep JSON live configuration. In Outline Markdown pair a versioned credential-free metadata marker with the adjacent static table. Parse in one pass, handle list/blockquote indentation and preserve static content if metadata is invalid. Print from an explicitly saved-only view. Preserve the community edition PDF RPC entitlement and route licensed rendering through the same projection where available.
7. Record admin changes and aggregate source outcomes. Log occurrence ID, source kind, status, duration, byte/row counts and reuse outcome, excluding raw requests and rows. Count reuse and errors by source type and measure the duration distribution. Validate operations and rollout against the quickstart before enabling the cohort.

## Complexity Tracking

No constitutional violations identified.
