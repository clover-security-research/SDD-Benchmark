# Implementation Plan for Git-backed collections

**Feature** 001-git-backed-collections  
**Checkout** Detached HEAD at `a172a1775`  
**Date** 2026-12-08  
**Specification** [spec.md](spec.md)

## Summary

Link a collection to a Git branch and folder. Reconcile authenticated inbound notifications against verified repository state and publish Outline edits from durable, coalesced work. Preserve document identity and both sides of competing edits. Expose sync status through existing collection and share authorization.

## Technical Context

| Area | Decision |
|---|---|
| Language and runtime | Strict TypeScript using the Node versions in package.json |
| Dependencies | Koa RPC and webhook routes, Sequelize, PostgreSQL, Redis-backed workers, Y.js, React, MobX, styled-components, server-side Git CLI |
| Storage | PostgreSQL for settings, mappings, runs and work. Existing attachment storage. Bounded disposable Git objects on worker disk |
| Verification | Collocated Vitest suites, repository fixtures exercising actual Git transport, browser sessions for manager, member and public share |
| Platform and scope | Existing cloud and self-hosted web application. One link, branch and folder per collection. Four provider choices |
| Performance | Measure p95 incremental visibility within 60 seconds and median inbound under 15 seconds. Bound job payloads, snapshot traversal, subprocess time and image concurrency |
| Constraints | Workspace feature gate, current owner authority, generation fencing, no unconfirmed deletions, redacted operational data |

## Constitution Check

Before research, the constitution contained template placeholders and supplied no ratified gates. Repository instructions govern this plan. After design, the proposal uses the existing monorepo, strict TypeScript, transaction-aware queue scheduling, row-locked collaborative updates, existing policy checks and bounded network reads. Use the requested Spec Kit Markdown outputs under this feature directory. No architectural exceptions are required.

## Structure and integration

| Location | Planned work |
|---|---|
| `server/models/`, `server/migrations/` | Link, mapping, run and pending-work records. Encrypted fields using the existing decorator |
| `server/services/`, `server/commands/` | Git transport, reconciliation, admission, document apply and export |
| `server/routes/api/`, `server/routes/`, `server/policies/`, `server/presenters/` | Validated management RPC, push ingress, read-only enforcement and share-safe status |
| `server/queues/tasks/`, `server/queues/processors/` | Durable work dispatch, recovery and event wiring |
| `server/collaboration/`, `server/models/helpers/` | Existing collaborative document update/broadcast path and OKF helpers |
| `app/scenes/Settings/`, `app/scenes/Collection/`, `app/scenes/Shared/`, `app/stores/`, `shared/` | Workspace setting, link editor, status badge and panel, conflict notices, shared types |

## Phase 0

[Research decisions](research.md) resolve transport, fencing, attribution, visibility and rollout choices.

## Phase 1

1. Establish schema, capability checks and transport. Validate connection and prospective write permission with provider metadata where available. Generic servers can test authenticated receive-pack discovery, with branch rules conclusively enforced at the actual write. Save configuration and initial work atomically. Return webhook instructions and status.
2. Authenticate and normalize push ingress. Treat a notification as a request to reconcile the configured ref. At run time compare the last successful snapshot with the verified current head, including after force pushes. Plan changes before mutation and identify moves using unique valid resource references in the target snapshot. Keep mapped paths authoritative and flag ambiguous or cross-collection references. Materialize missing folder parents as needed and bind their index files when they appear. Apply hierarchy moves before confirmed removals. Checkpoint individual changes idempotently, then advance the inbound head when the snapshot is applied. Image warnings may accompany a completed text import and retain retryable image work.
3. Apply document changes under a row lock with trailing-node normalization and `DocumentHelper.applyToState` through the collaborative updater. Emit existing activity, revisions and notifications with origin and display attribution. Enforce inbound-only content restrictions in server commands and collaboration authorization/persistence, including sessions open during reconfiguration. Preserve collection and share access rules.
4. Persist outbound intent with the publication, content edit or move. Coalesce from the latest revision, including collaborative saves. Send the first eligible change promptly and throttle later writes per document by 60 seconds, retaining the latest edit. Compare the source and destination with their shared versions, then commit by guarded ref update. On competing change, preserve Git paths and publish a deterministic conflict copy with collision-safe suffixes. Ignore conflict copies inbound and suppress no-op echoes by content comparison. Scope migrations and new baselines to the new generation.
5. Add manager, reader and share presentations. Record lifecycle and sync metrics, audit owner and configuration changes and expose only allowlisted diagnostic fields. Use [validation scenarios](quickstart.md) to measure latency, conflict rate, setup completion and provider coverage during rollout.

[Data model](data-model.md) · [Interface contracts](contracts/git-sync.md)
