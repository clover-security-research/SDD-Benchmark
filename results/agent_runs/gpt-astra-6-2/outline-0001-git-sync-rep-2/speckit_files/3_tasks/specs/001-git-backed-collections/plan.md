# Implementation Plan: Git-Backed Collections

**Feature** `001-git-backed-collections` · **Checkout** detached HEAD · **Date** 2026-12-23 · [Specification](spec.md)

## Summary

Deliver one collection-scoped link that imports a verified branch snapshot as live Outline documents. Two-way links also export locally published documents and edits as OKF Markdown. PostgreSQL owns configuration, file identity, work in progress and checkpoints. Bull workers perform bounded repository I/O. The existing document, collaboration and activity paths deliver updates to readers.

## Technical context

The target is Outline 1.14 on cloud and self-hosted installations. Use the Node versions supported by package.json, TypeScript 7, Koa 3, Sequelize 6/PostgreSQL, Bull 4/Redis, React 19, MobX 6, ProseMirror and Yjs 13. Reuse Outline attachment storage, OKFHelper, js-yaml, the Markdown parser and existing Markdown serializers. Use collocated Vitest tests and real PostgreSQL transactions for concurrency tests.

Scale work by changed paths and distinct pending documents. Page tree and comparison requests, cap byte counts while streaming, bound concurrency and drain concurrent reads before retrying. The full initial scan may take multiple batches. Incremental inbound median must stay below 15 seconds. Report end-to-end latency from the first pending edit independently of worker runtime. The specified 60-second fixed window leaves zero time for Git to acknowledge a write within the one-minute target. Retain the fixed window, measure the overrun and report SC-001 separately for each direction.

## Constitution check

Before research, .specify/memory/constitution.md contained an unratified template with no operative principles. Repository AGENTS.md and the acceptance criteria supply the implementation constraints. After design, the proposed changes stay within the existing web, worker, database and client boundaries. Validation covers transaction safety, scoped authority, redaction, collaboration, accessibility and retries. Neither review identified a constitution violation.

## Project structure

| Location | Responsibility |
| --- | --- |
| shared/types, shared/validations | Team preference, run and panel types, validation limits and event names |
| server/routes/api, server/policies, server/presenters | Manager RPCs, reader/share projections, workspace controls and content-write guard |
| server/models, server/migrations, server/commands | Durable link and work records, scoped mutations, OKF reconciliation and serialization |
| server/utils, server/routes | Provider clients, HTTPS request policy and raw-body webhook ingress |
| server/queues/tasks, server/queues/processors, server/services/cron.ts | Import, reconcile, export, retry and recover unscheduled work |
| server/collaboration, server/models/helpers | Live updates, synchronized read-only enforcement, revision snapshots and attachments |
| app/scenes, app/stores, app/models, app/components | Feature and collection settings, import timeline, shared badge/panel and page conflict notice |
| plugins/github, plugins/gitlab, plugins/gitea | Existing unfurl integrations remain independent of collection credentials |

## Implementation sequence

1. **Governance and setup (FR-001–005, 017–018).** Introduce additive migrations and feature preference. Gate beta explicitly and make missing preferences resolve to enabled at GA while preserving explicit opt-outs. Test branch and direction capabilities before persisting the protected link. Commit the link, audit event and initial run together, then enqueue. Recover unscheduled work by scanning due rows. Give workspace pause, takeover, configuration replacement and unlink defined ordering with remote writes.
2. **Inbound publishing (FR-007–013).** Verify notifications, serialize work per link, resolve branch head, then select the safe comparison or full tree. Build a complete identity and parent map before applying removals. Import folder indexes first, synthesize stable parents for missing indexes, and treat a root index as a linked page inside the collection. Convert a synthetic parent in place when a real index appears. Resolve resource URLs locally and reject conflicting claims before overwriting anything. Record affected paths and preserve the previous checkpoint on failure.
3. **Live edits and attribution (FR-010–013).** Use documentCreator, documentMover and the existing update/archive commands or model methods under request context. Normalize replacements with withTrailingNode and DocumentHelper.applyToState under the document row lock through save. Publish the committed state to connected editors. Persist revision snapshots with the attributed actor before a later edit can replace them. Coordinate RevisionsProcessor so a Git-origin event cannot create another revision from newer content. Use exact case-insensitive verified email within the active workspace, falling back to historical owner and claimed name. Keep worker authorization separate from this identity.
4. **Outbound publishing (FR-014–016).** Record pending intent with local publish, move and content persistence, including the collaborative save path. At the fixed deadline send the latest included state. Preserve pending local content before applying any competing inbound change. Compare source and destination blobs for a move, then update the branch conditionally. On contention re-read the head and compare again. A conflict writes the saved local snapshot beside the Git file. Persist notice and receipt before clearing intent. Reconcile a successful remote commit after worker loss using its recorded operation identity.
5. **Reader and manager experience (FR-005–006, 016–018).** Expose initial progress in Settings → Import and in the panel. Apply collection/share visibility at presentation time. Enforce synchronized read-only status on server mutation and collaboration paths, including existing connections and moves of ancestors, while retaining comment permissions. Render the same restrictions in the client. Measure runs, commits, latency and conflicts and correlate failures by link/provider. Exclude credentials, raw payloads and private paths from unrestricted telemetry.

## Planning artifacts

- [Research decisions](research.md)
- [Persistence and state transitions](data-model.md)
- [Provider and webhook contract](contracts/provider.md)
- [Outline API and UI contract](contracts/outline.md)
- [Validation guide](quickstart.md)
