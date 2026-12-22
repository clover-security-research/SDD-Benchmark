# Implementation Plan — Live Data Tables

**Spec Kit branch** `001-live-data-tables` (detached checkout) | **Date** 2026-12-09 | [Feature specification](spec.md)

## Summary

Add a ProseMirror live table block and Settings → Data to Outline. Resolve table data through authorized, asynchronous server retrieval and durable result reuse. Render the configured columns with freshness indicators in documents and eligible shares, and materialize eligible static rows for exports. Support managed HTTP, public HTTPS CSV/JSON, and member-authorized Sheets.

## Technical Context

| Area | Decision |
| --- | --- |
| Language and runtime | Strict TypeScript on a Node version supported by package.json |
| Frameworks | React, MobX, styled-components, ProseMirror/Y.js, Koa RPC, Sequelize, existing queue and OAuth plugin infrastructure |
| Storage | PostgreSQL bindings, authorizations, results and inspection. Redis ephemeral leases and rate limits |
| Tests | Collocated Vitest unit and integration tests with PostgreSQL, Redis, and controlled HTTP/OAuth fixtures |
| Platform | Responsive browser UI and Outline cloud/self-hosted services |
| Performance | Median reusable-result page load within 50 ms of ordinary tables. At least 90% production result reuse |
| Limits | HTTP retrieval 15 seconds, 10 MB cumulative response body, five redirects, 20 pages and 5,000 rows. Sheets capped at 5,000 rows. Preview 50 rows. Inspector excerpt 64 KB. Preview and refresh each 20/minute/user |
| Scope | Workspace connections, document blocks, share rendering, download/export, scheduling, Sheets consent and ownership, release metrics |

## Constitution Check

Before research and after design, the constitution file contains an unratified template with no project-specific gates. Apply the supplied repository conventions for TypeScript, layered RPC, policy checks, encrypted credentials, worker transactions, collaboration and targeted tests. The design uses the existing monorepo and service boundaries and requires no exception.

## Project Structure

- `shared/editor/` defines the node, identity repair, parsing and serializers. `shared/types/` carries safe DTO shapes where shared contracts are needed.
- `app/scenes/Settings/`, `app/routes/settings.tsx` and `app/stores/` own connection UI and cached client state. The existing BlockMenu and NodeViewRenderer integrate insertion and rendering. Editor and share integrations mount the table view with authorized context.
- `server/routes/api/`, `server/policies/`, `server/presenters/`, `server/models/`, `server/commands/` and `server/migrations/` own validation, authorization, persistence and multi-model changes.
- `server/utils/` hosts bounded retrieval and parsing. `server/queues/tasks/` hosts cron scanning, retrieval and expiry. `plugins/google/` supplies OAuth integration patterns.
- `server/models/helpers/`, `server/converters/` and document export tasks integrate static rendering and authorized configuration preservation.

## Phase 0 — Research

[Research decisions](research.md) resolve storage, coalescing, transport, Google authorization, publication and rollout.

## Phase 1 — Design

1. Define the [data model](data-model.md), migrate using the existing Sequelize workflow, index due and retention lookups, and add policy-backed Settings actions. Audit lifecycle and reachability changes in the same transaction.
2. Wire the [RPC and UI contracts](contracts/interfaces.yaml) to document configuration and existing share/download policy. Register the live block across editor, parse and serialization paths. Store document-local IDs and apply permission-aware redaction to public and export payloads. Canonicalize slug lookups before querying bindings.
3. Reconcile bindings after document commits and guard reads with current persisted content. Queue the first published retrieval through the normal saved-table path after save or eligible read. Authorize each read/fetch by source, canonical document and audience. Batch result lookups within the document load flow and render statuses independently of upstream response time.
4. Implement bounded parsing and retrieval, then worker deduplication and on-demand scheduling. Cron checks at least every five minutes for shared automatic tables viewed in the last seven days. Authenticated manual-only views never enqueue. Persist only successful rows, retaining success time on failure. Record sanitized attempts for editors.
5. Add Sheets connection, exact range consent and reassignment. Enforce owner and token generation checks before provider calls and before publishing results. Bind frozen rows and expiry to the prior authorized table and audience.
6. Materialize static rows through the normal DocumentHelper and DocumentConverter pipelines for HTML, Markdown and PDF and expose permission-checked CSV. Preserve safe Outline Markdown metadata and eligible JSON configuration. Verify nested Markdown round trips and validate imported bindings.
7. Validate with the [quickstart](quickstart.md). Use Event and Metrics to instrument duration p95, errors by source, bytes, rows and reuse. Compare warm page median to ordinary tables, track 25% adoption among workspaces over 50 members within 60 days, deduplicated incidents per 1,000 active tables per month below 20 and 50% quarterly stale-ticket reduction. Run the editor exercise with at least 90% completion.

