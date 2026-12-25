# Contract: Git Sync Events

**Feature**: `001-git-collection-sync` | **Date**: 2026-12-24 | **Research**: R15

Events are written to the `events` table and published on the event bus like the other model events in `server/types.ts`. No credential, token or credential-bearing URL is included in any event (SC-008).

## Link events

| Name | When | `modelId` | `collectionId` | `data` |
|---|---|---|---|---|
| `gitSync.created` | Link created | link ID | collection ID | `{ provider, branch, direction }` |
| `gitSync.updated` | Branch, folder, direction, token or owner changed | link ID | collection ID | `{ changed: string[] }`, field names only |
| `gitSync.deleted` | Link unlinked | link ID | collection ID | `{}` |

`actorId` is the user who performed the action. `authType` is `AuthenticationType.APP` for web and API calls, consistent with other events.

## Run event

| Name | When | `modelId` | `collectionId` | `data` |
|---|---|---|---|---|
| `gitSync.run` | A run reaches a terminal status | run ID | collection ID | `{ linkId, kind, status, afterCommit, filesChanged: number, durationMs }` |

Emitted once per run, after commit, so that the activity feed and audit trail reflect each sync (FR-035, FR-036).

## Document events

Each document changed by a run emits the existing document events (`documents.create`, `documents.update`, `documents.move`, `documents.archive`) through the normal command paths, with `actorId` set as described in research R11. A Git-originated change carries `data.git = { via: "git", authorName }` when the author is not a matched workspace member.

Outbound commits do not emit additional document events. They are a side effect of an existing edit event.

## Ordering

Run events are emitted in the order the runs complete. Because runs for a link are serialized (R5), `sequence` on the run gives the order for a link.
