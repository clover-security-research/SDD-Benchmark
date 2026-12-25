# Implementation Plan: Scheduled Backups

**Branch** `001-scheduled-backups` (Spec Kit identifier, detached HEAD) · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Add workspace backup administration and recovery to Outline. A worker resolves current collections, produces an independently verifiable JSON v2 ZIP and uploads it to customer S3-compatible storage. Recovery verifies the entire staged file before importing one collection or revising existing documents.

## Technical Context

- Strict TypeScript 7, Node per package.json engines, Yarn 4, React, MobX, styled-components, Koa RPC, Sequelize 6, PostgreSQL, Bull 4 and Redis. Reuse AWS SDK v3, Node crypto, ZIP helpers and Y.js. Target responsive web, hosted and self-hosted workers.
- Five-minute evaluation, one outstanding backup per schedule, 1–365 copies, 90-day history. Default compressed cap 20 GB, configurable for 40 GB. Budget worker disk for staged archives and expanded files, limit concurrent jobs by reserved disk and stream with backpressure.
- Vitest collocated tests, PostgreSQL concurrency tests, isolated S3 integration and browser exercises in [quickstart](quickstart.md). Target ≥95% success excluding pauses and median below three minutes for workspaces under 5 GB.

## Constitution Check

Before research, pass. The constitution is an unfilled template with no ratified gates. Apply AGENTS.md conventions for typed APIs, policies, transactions, streaming and focused tests. After design, pass. The design keeps the existing services, uses policy checks at execution, bounds archive work and specifies persistence and concurrency tests. The requested Spec Kit Markdown exception covers these artifacts.

## Project Structure

Documentation in `specs/001-scheduled-backups/` comprises this plan, [research](research.md), [data model](data-model.md), [RPC and UI](contracts/backups.md), [archive](contracts/archive.md) and [validation](quickstart.md).

### Source layout and delivery sequence

1. **Availability and storage (FR-01–09).** Add server/env.ts operator settings, shared/types contracts, server/migrations and server/models persistence. Centralize eligibility in server/policies and use authenticated, rate-limited validated server/routes/api/backups handlers with allowlisted server/presenters. Implement customer storage and checks in server/commands and server/utils. Cover denied roles, endpoint changes, redaction and cleanup before enabling writes.
2. **Scheduling and delivery (FR-10–18).** Register the sweep in server/services/worker.ts and add server/queues/tasks for admission recovery, backup and pruning. Extract JSON serialization from ExportJSONTask. Resolve scope in a consistent database snapshot, spool collection data, then stream referenced files outside the transaction. Fail on unavailable required bytes. Revalidate configuration before transfer. Record completion before retention. Use server/queues/processors for audit, notifications and collection-scoped WebSocket invalidation.
3. **Recovery (FR-19–24).** Stage uploads through authenticated streaming with a separate backup cap and expiring actor-bound handles. Share verification between discovery and execution. Adapt JSONAPIImportTask for isolated fresh-ID imports. For in-place writes lock affected collections and documents in stable UUID order, including trashed records. Recheck policies, identities and conflicts inside the transaction. Use documentUpdater conventions, save a pre-change revision, normalize with withTrailingNode and apply DocumentHelper.applyToState under lock. Rebuild collection navigation, remove moved nodes from former trees and append unrelated children in existing order. Emit contextual events after commit for search and collaboration. Clean staged blobs on rollback and resume retries from committed run state.
4. **Client and validation (FR-01–24).** Add app/scenes/Settings/Backups, app/stores and app/models, integrate app/hooks/useCollectionMenuAction.tsx and app/scenes/Collection/components/Overview.tsx. Use observable keyed state, accessible forms and localized strings. Exercise each story independently. Release server schema and readers before producers, then enable UI. On rollback stop admission, drain workers and retain keys, tables and customer objects.

### Outcomes

Measure terminal counts, latency, ZIP bytes, restore duration and check failures by provider without object names or IDs as metric labels. Compare active schedules to eligible hosted teams at GA +60 days (20%) and scheduled instances to consenting installations at +90 days (30%). Review broken-link tickets for two quarters (target zero). Track SC-05 and SC-06 as release tests.

## Complexity Tracking

No constitutional exceptions. Worker registration and durable ownership are justified in research.
