# Implementation Plan: Git-Backed Collections

**Branch** `001-git-backed-collections` (Spec Kit identifier, detached checkout at `a172a1775`) | **Date** 2026-12-23 | **Spec** [Git-backed collections](spec.md)

## Summary

Connect one collection to one HTTPS branch folder. Reconcile confirmed Git trees into existing Outline documents and serialize eligible local publications into conditional Git commits. Preserve document identity, pending versions and the last fully successful inbound checkpoint independently.

## Technical Context

- Strict TypeScript 7, Node.js per package.json engines, Koa RPC, Sequelize, PostgreSQL, Redis/Bull, React, MobX, styled-components, ProseMirror and Yjs. Use js-yaml and native Git as detailed in [research](research.md).
- Cloud and self-hosted web application with responsive and public share views. Use collocated Vitest tests, repository lint, formatting and type checks.
- One link per collection across four provider choices. Stream bounded reads, paginate trees and history, limit parallelism across links and serialize within each link. No repository-wide blob download. Initial imports have no timing target.
- Target median push visibility below 15 seconds and full incremental delivery within 60 seconds. Track outbound deadline tension separately per research. Beta conflict target below 2 per 1,000 runs. No duplicate revisions, unauthorized changes or secret disclosures.

## Constitution Check

Before research, pass. The constitution is an unratified placeholder with no enforceable principles. Apply repository instructions and the feature specification. After design, pass. The design uses existing application layers, scoped policies, encrypted storage, transactional persistence and focused validation. No constitutional exceptions. Native Git packaging and provider capability tests remain deployment work.

## Project Structure

### Documentation

Under specs/001-git-backed-collections/ keep [spec.md](spec.md), plan.md, [research.md](research.md), [data-model.md](data-model.md), [contracts/git-sync.md](contracts/git-sync.md) and [quickstart.md](quickstart.md). Task generation is separate.

### Source code

| Path | Responsibility |
| --- | --- |
| shared/types, shared/schema.ts, shared/validations.ts | Preferences, DTOs, import service and path rules |
| server/models, server/migrations, server/policies | Link lifecycle, durable work records, document and collection checks |
| server/routes/api, server/presenters, server/middlewares | Thin Git RPC, raw hook validation, role-specific status |
| server/commands, server/models/helpers, server/utils | Reconciliation, OKF conversion, scoped Git and image transports |
| server/queues/tasks, server/queues/processors | Import, catch-up, export, recovery and event handling |
| app/stores, app/scenes/Settings, app/scenes/Collection/components/Header.tsx, app/components | MobX status, setup, import progress, share badge and conflict notice |

Keep core enforcement in Outline because collaboration, imports and permissions span providers. Leave existing Git preview plugins unchanged.

## Execution design

1. **Control and access (FR-001–007, 018–019).** Implement the [contracts](contracts/git-sync.md) and [state transitions](data-model.md). Persist configuration, initial Import and run together. Schedule after commit with nonfatal enqueue and recovery scanning. Recheck workspace, generation, owner membership, collection Manage and document rights under lock before each mutation and final remote dispatch. Invalidate affected jobs on membership, group, team or collection changes. Use Redis.ephemeralClient for request limits and short locks. Keep database state authoritative.
2. **Inbound (FR-008–013).** Resolve branch independently. Ignore already-covered ancestors. Require a verified fast-forward from checkpoint. Use the reachable push endpoint when ordered, catch up gaps from checkpoint and compare verified endpoints for generic notices. Union per-commit touched paths including both move endpoints, then reconcile final tree against base. Skip net no-ops. Reprocess only changed blobs and dependents of changed images. Track latest confirmed touching commit per file.
3. Parse bounded UTF-8 YAML with safe schema, reject malformed or duplicate keys and excessive nesting. Derive readable titles from filenames. Resolve all resource claims against collection-scoped published eligible documents before path fallback. Reject unknown, foreign, duplicate or occupied claims without fetching foreign pages. Plan parents first, moves before removals, freeze ambiguous groups. Copy commit-relative images and public web images into validated attachments, checking MIME and decoded size. Rewrite stable redirects and clean staged failures. Never forward repository auth. Missing assets fail the affected path.
4. Use documentCreator, documentMover, documentUpdater and contextual archive operations. Lock document through save, apply withTrailingNode and DocumentHelper.applyToState, and propagate through active collaboration sessions. Persist receipts and origin alongside edits. Preserve restrictions and revision history. Carry separate authorized owner and credited actor through revisions, last editor, events and notifications. Do not create accounts. Reject changes that would alter unrelated or more restricted descendants.
5. **Outbound (FR-014–016).** Capture local publications, saves and moves transactionally including collaborative snapshots. Exclude Git-origin changes and unchanged Yjs echoes by receipt/version. Check effective inherited readership, publication and owner rights again at send. Skip drafts, restricted content and out-of-scope moves. Enforce From Git only in document policies, bulk and ancestor operations, collaboration authentication, session reauthorization and delayed saves. Allow comments and unmapped edits.
6. Serialize latest frozen version with canonical OKF resource, latest editor name/email and Outline committer. Retain existing path unless moved, derive new paths from safe slugs and stable IDs, and move mapped descendants atomically where eligible. Include eligible local images as relative files without signed URLs. Compare old and destination blobs to shared base. On competing edits, moves or deletion, preserve pending snapshot before inbound application and write a sibling .outline-conflict.md then .outline-conflict-2.md and up using create-only checks. Exclude reserved copies from import. Record returned SHA and exact path hashes to suppress only own changes. Recover ambiguous writes by checking remote history for the recorded attempt before retry.
7. **Visibility and rollout (FR-017, 020).** Emit sanitized lifecycle and run events with link, provider, outcome, commit, direction, duration and file count. Retain normal document events. Aggregate active links per team, distinct daily commits by direction, push-to-visible latency and conflict ratio. Keep paths and emails out of metrics. Validate January 2027 beta before enabling by default for existing and new teams in 1.14 on March 16. Disable through preference for rollback while retaining data.
