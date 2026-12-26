# Implementation Plan: Live Data Tables

**Branch** 001-live-data-tables (Spec Kit identifier, detached checkout) · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Publish a read-only ProseMirror block backed by an authorized server retrieval service. Store configuration in document history, bind it to independently verified authority and deliver selected snapshots through a separate batched RPC. Share retrievals across equivalent tables while preserving manual snapshots and reader isolation.

## Technical Context

- TypeScript 7, Node.js 22/24/26 within package.json engine ranges, Yarn, React 19, styled-components, MobX, ProseMirror and Y.js.
- Koa RPC, Sequelize/PostgreSQL, Redis, Bull, node-fetch, @fast-csv/parse and Google Sheets values API. No new runtime framework.
- Responsive web client, self-hosted and cloud services, anonymous shares and offline exports. Vitest with collocated tests and mocked external services.
- Budget 15 seconds and 10 MB per retrieval, 5,000 rows, 50 preview rows. Target median warm-page overhead ≤50 ms, ≥90% reuse and one healthy automatic retrieval for 30 concurrent equivalent documents.

## Constitution Check

Before research — Pass. The constitution contains only template placeholders and establishes no ratified gates. Apply AGENTS.md conventions and the feature’s explicit Spec Kit Markdown exception.

After design — Pass. Existing stack, scoped policy checks, encrypted storage, bounded network reads, transaction fencing, collaborative repair and focused verification are covered below. No exceptions requiring complexity tracking.

## Project Structure

### Documentation

[Phase 0 research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [validation guide](quickstart.md) live alongside this plan under specs/001-live-data-tables/.

### Repository layout

| Area | Planned responsibility |
|---|---|
| shared/editor/nodes, plugins and shared/utils | node registration, repair, Markdown pair parsing, shared projection/sort/filter |
| app/editor/menus/block.tsx, app/editor, app/stores | insertion, node view and request coalescing |
| app/scenes/Settings and plugins/google | connections, ownership and member consent |
| server/models, server/migrations, server/policies | durable records, indexes and authority |
| server/routes/api, server/commands, server/presenters | validated RPC, binding reconciliation, delivery and redaction |
| server/utils, server/queues/tasks, server/services/cron.ts | transport, retrieval, scheduled work and expiry |
| server/models/helpers/DocumentHelper.tsx, server/routes/api/documents, server/queues/tasks/ExportDocumentTreeTask.ts | common static projection for direct and queued exports |

## Phase 0

Research resolved transport scope, grant separation, scheduling, persistence and portability. See the decision record above. No outstanding clarifications.

## Phase 1 design

### Configuration and publication (FR-001–005, 013–016)

Add Settings → Data with member summaries, admin-only details, replacement secrets and test status. Audit creation, edits, deletion and reach changes with actor/team and safe IDs. Add Settings → Integrations → Google Sheets with separate read-only OAuth. Use row-scoped approvals and ownership transitions from the data model. Check current team, document edit rights and collection eligibility before new selection and preview. Permit unchanged bound sources after moves.

Offer /data with From a connection, From a link and From Google Sheets. Preview drafts separately, choose array, reorder/rename checked fields, choose cadence and save through normal editor transactions. Reconcile server bindings after persistence and on demand before reads. Never infer approval from Y.js attributes. Handle paste, duplication, templates and restore through the same validation path.

### Retrieval (FR-003–007, 018)

Use one bounded GET pipeline for tests, previews and reads. Tests omit reader identity. Personalized previews use the actual authenticated requester only. Rebuild headers and auth query parameters after validating every destination. Append relative paths below the base directory, reject ambiguous encoding, traversal, absolute overrides and origin or segment-boundary escapes. Validate normalized path and exact scheme/host/port again on redirects and pagination. Quick links never inherit workspace credentials. Restrict Sheets tokens to the fixed Google API origin.

Apply reach policy to all resolved addresses and socket connections, including IPv4-mapped addresses. Always deny host-local, loopback, link-local and metadata endpoints. Permit private networks only with reach enabled and, in cloud, operator-approved gateways. Recheck policy, current authority and feature gate before every hop. Abort on revocation. Keep unrelated fetch callers unchanged.

Share one deadline and 10,000,000-byte streamed budget across hops, including decoded content. Abort and destroy streams on excess. Follow at most five redirects per page and 20 pages, preferring Link rel=next then next then links.next resolved against the response URL. Track visited addresses. Repetition, remaining pages or excess rows mark incomplete. Timeout, rejected hops, excess redirects, malformed responses or missing selections fail without publishing partial results. Parse JSON root/nested arrays, quoted CSV and Sheets header rows. Reject ambiguous headers, identify missing fields, pad blank Sheet cells and render empty datasets as “No rows”. Capture only protected diagnostics per contract.

### Freshness and concurrency (FR-009–012, 014)

Batch visible block reads. Serve fresh PostgreSQL pointers immediately. Use KeyedCoalescedFetch client-side and Redis.ephemeralClient leases with a transactional PostgreSQL lease and fence per digest across workers. Recheck freshness after acquisition. Waiters reload the winner and retry on expired lease. Forced calls during automatic work await a follow-up even on failure. Preview never publishes. Manual insertion and force pin immutable successes independently.

Each five-minute sweep pages due active audiences, groups by digest and uses the shortest automatic interval among bindings viewed in seven days. Fan out a success to still-compatible active automatic pointers. Resume inactive audiences on authorized open. Public activity can qualify a shared binding for a later sweep. Revalidate the original activity’s access path including share validity or reader membership. Skip personalized jobs without a verified current reader. On completion compare lease fence, current node, generations, permissions and rollout before committing or serving. Suppress stale completions and retry failed scheduled work next sweep. Invalidate client state on access, source or rollout changes via existing WebSocket events carrying IDs only.

### Reading and distribution (FR-008, 012, 016–018)

Use ordinary table styles with horizontal scrolling, accessible sort buttons, labeled filters and paged rendering over all rows. Keep view controls local and report relative success time, incomplete data and dated stale results. Show “Source removed”, “Data not loaded yet”, sign-in and editor recovery actions as appropriate. Gate CSV separately. Reuse the saved-only resolver across shares and exports. Preserve normal tables and PDF edition restrictions.

### Release and measurement (FR-019–020)

Add LIVE_DATA_TABLES_ENABLED in server/env.ts default true. Require both switch and team rollout eligibility. Start with design partners on 1 March 2027 and expand by release configuration targeting 27 April 2027. Disabling hides controls, stops jobs and delivery and clears client rows while retaining node parsing and settings. Deploy schema and compatible readers before enabling writes.

Log one structured lookup event with table ID, source type, outcome, duration, bytes, rows and reuse category. Exclude URLs, payloads and secrets. Report failures by source, p95 retrieval duration, reused views/all views and support-required failures/all loads (<2%). Compare tagged tickets per 1,000 tables separately and stale-ticket counts across the full quarters before and after launch (≥50% drop). Measure distinct creating teams among teams over 50 members at GA +60 days (≥25%). Validate latency, scheduling and usability per quickstart.
