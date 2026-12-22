# Data Model | Git-Backed Collections

Store UUID foreign keys and UTC timestamps using existing Sequelize conventions. Every link, mapping, run, and intent is scoped to the collection's workspace. Collection and document permissions remain on existing Outline models.

| Entity | Fields, relations, and constraints |
| --- | --- |
| Workspace settings | Optional sync preference defaults to true. Beta eligibility is operator controlled. Approved destinations contain normalized HTTPS origins and approved private address ranges. |
| Git link | Unique active collection ID, workspace ID, owner user ID, provider, sanitized HTTPS repository URL, branch, normalized folder, direction, encrypted repository and webhook credentials, generation, state, last successful inbound commit/time, last successful sync commit/time. |
| Document mapping | Link ID, document ID, normalized Git path, last common blob and commit, last synchronized Outline revision, last observed remote blob, mapping state and retry marker. Unique link/document and unique active link/path. Retain tombstones for removed identities and retry reconciliation. |
| Sync run | Link ID, generation, kind, state, verified commit, processed/total/failed file counts, source notification time, start/end timestamps, sanitized failure code and bounded manager summary. Index link and creation time for recent history. |
| Reconciliation intent | Link ID, generation, normalized path or scan scope, observed commit, latest desired action, failure code and retry time. Unique active intent per scope. Reevaluate against current head before retry. |
| Export intent | Unique active link/document, generation, first pending edit time, due time, latest authorized revision and editor, source and destination paths, optional conflict snapshot revision, candidate commit/parent and state. Keep a successor when edits arrive during an in-flight batch. |
| Conflict record | Mapping ID, source Outline revision, upstream blob or deletion, conflict copy path, push commit and creation time. Unique by mapping, Outline revision and upstream version. Publish the document notice after Git confirms the copy. |
| Attribution and audit | Persist source commit, display author and verified actor association with document events/revisions. Record link lifecycle and sync runs through structured audit events with bounded diagnostic codes. |

## Validation and lifecycle

- Default folder is `docs/` and default mode is two-way. Normalize folder and paths as repository-relative POSIX paths, reject escaping segments and invalid refs, and require HTTPS. Strip embedded credentials before persistence or display. A separate token wins.
- Links start importing, become active on initial reconciliation, and can report degraded status with retryable errors. Workspace disable or current owner revocation pauses work. Owner revocation requires explicit manager takeover and credential confirmation. Unlink invalidates the generation and removes secrets while preserving documents. A subsequent link has a fresh identity.
- Change generation for disable, unlink, takeover, connection edits, credential changes and applicable owner revocation. Reenable and reconfiguration reconcile trusted head. A ref or folder change starts a new baseline and preserves existing unmatched Outline documents.
- Runs transition from queued to running, then succeeded, partial, failed or canceled. A partial run advances the scan cursor only after successful mutations and unresolved path intents are durable. Keep the last fully successful sync marker separate. Checkpoint imports and make per-file actions idempotent.
- A mapping starts on successful import or export. Git removal archives a tracked document through the existing command. Restore the same identity when its valid resource URL returns. Foreign, unknown and duplicate identity claims create scoped errors and leave affected documents untouched. Conflict files reserve `*.outline-conflict.md` and numbered variants and are excluded from normal imports.
- Export intents move from pending to running to pushed, conflicted, retryable, or canceled. Retry checks the persisted candidate commit against branch history and current state. Conflict copy paths are allocated without overwriting existing copies.
