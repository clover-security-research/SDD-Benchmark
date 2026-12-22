# Implementation Plan for Live Data Tables

**Feature** `001-live-data-tables` | **Date** 2026-12-09 | [Specification](spec.md)

## Summary

Add a versioned ProseMirror live-table block and a server-side result service. Editors configure sources and projections through /data. Document readers receive authorized projected rows separately from collaborative content. Public shares and exports use saved results exclusively.

## Technical Context

- **Language and runtime** TypeScript on the Node versions in package.json, using Yarn.
- **Stack** React, Vite, MobX and styled-components on the client. Koa RPC, Sequelize/PostgreSQL, Redis/Bull and cancan on the server. Shared ProseMirror/Yjs and Markdown codecs.
- **Persistence** Document JSON/Yjs for configuration, PostgreSQL for bindings, encrypted credentials, results and attempts. Redis coordinates fetches and rate limits.
- **Testing** Targeted collocated Vitest suites and browser validation against a local workspace, PostgreSQL, Redis and controlled source fixtures.
- **Platform** Cloud and self-hosted Outline, including mobile web and custom-domain public shares.
- **Performance** Batch saved-result lookups after document load. Measure median page-load overhead ≤50 ms, normal reuse ≥90%, and one ordinary fetch for 30 equivalent active documents per refresh interval.
- **Limits** Preview 50 rows, saved projection 5,000 rows, 20 pages, 5 redirects per HTTP request, 15 seconds per fetch chain, 10 MB per response and 64 KB per safely disclosed excerpt. Separate preview and manual limits of 20 per user per minute.

## Constitution Check

**Before research** The constitution is an unfilled template and defines no enforceable project gates. Apply repository guidance on typed validation, policies, transactions, editor compatibility, bounded network reads and colocated tests.

**After design** The design uses existing application boundaries, separates credentials from document data, rechecks permissions for each result consumer and bounds outbound work. No stand-alone service or dependency upgrade is required. The design artifacts are scoped to this planning request.

## Project Structure

- `app/editor` and `app/actions` for the editor node view, slash entry and configuration dialog. `app/scenes/Settings`, `app/routes` and `app/stores` for connection settings, grant ownership and batched result state.
- `shared/editor` and `shared/types` for the node, portable Markdown encoding and shared contracts.
- `server/models`, `server/migrations`, `server/policies`, `server/commands`, `server/routes/api` and `server/presenters` for persistence, authorization and RPCs.
- `server/utils` for destination validation, parsing and shared result resolution. `server/queues/tasks` for reconciliation, refresh and retention. Use document rendering, sharing and export entry points to resolve saved results.
- [Research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [validation guide](quickstart.md) live alongside the spec.

## Design sequencing

1. Build persistence, authorization and the bounded source reader. Land connection settings, audit records and preview under rollout gating (FR-001–003, FR-005, FR-007–008, FR-013–015).
2. Wire the collaborative node, bindings, result resolution, Redis coordination and recently viewed refresh. Validate copy, moves, history and import isolation (FR-003–006).
3. Integrate Google consent, owner revalidation, offboarding and reassignment (FR-009–010).
4. Integrate read-only shares and static exports, including personal-result restrictions. Validate rendering, CSV download authorization and round trips (FR-011–012).
5. Capture creation/adoption, reuse, source error rate, p95 latency and terminal load outcomes. Measure support escalation and stale-data ticket trends with tagged support reports. Use the December 18 review, January 29 and February 19 checkpoints, March 1 beta, April 2 freeze and April 27 GA for rollout verification.

Gate admission and execution with the instance kill switch, default enabled, and workspace design-partner eligibility during phased rollout. Apply the same decision to APIs, workers, rendering and settings.
