# Persistence and invariants

Use Sequelize UUID keys, timestamps and PostgreSQL migrations generated with Yarn Sequelize CLI. Register models and associations in the existing model registry. Keep secrets out of default scopes, job inputs and event snapshots.

| Record | Fields and constraints |
| --- | --- |
| Team | Git sync preference with missing value enabled at GA, monotonic enablement epoch. Beta availability gated separately. |
| GitCollectionLink | Unique active collectionId, teamId, ownerId, provider, clean repository URL, branch, canonical folder, direction, encrypted credential and webhook secret BLOBs, unique random hook ID, generation, state, pause reason, checkpoint SHA, last success time, latest run ID. Validate team and collection together. |
| GitPageMapping | Link, document, canonical resource identity by stable URL ID, relative path, parent mapping, synthetic flag, base commit/blob, shared document version, last export time, image dependency paths and hashes. Unique active (link, path) and (link, document). Index image paths for reverse lookup. |
| GitPendingChange | Unique link and document, generation, first edit, due time, latest editor ID, immutable version snapshot reference, source and desired paths, expected blob or absence, attempt ID and proposed commit. Index due time. Allow unmapped publications. Retain in-flight snapshot separately when a newer edit arrives. |
| GitSyncRun | Link identity, team, generation, direction, trigger, sequence, starting/ending SHA, actor evidence, timestamps, duration, changed count, progress, outcome, safe code and manager-only sanitized context, optional Import ID. Index link and sequence, team and start time. |
| GitSyncChange | Link, generation, target commit, path, operation, blob, document/version, actor and result. Unique by link, generation, commit, path and operation. Persist successful receipts with document writes. |
| GitConflict | Mapping, pending version, competing SHA/blob, copy path, resulting SHA, time. Unique link and copy path, unique mapping and pending version. Keep notices until explicitly superseded by reconciliation. |

Use protected snapshot storage with document-equivalent access. Delete obsolete pending data on unlink. Preserve nonsecret audit IDs after link removal. Add Git as an Import service with typed link/run input and progress only. Follow Import.activeStates and terminalStates under row lock including cancellation and late callbacks. Canceling first import pauses the link. Never enqueue ZIP processing for Git.

## Transitions

- Save starts importing. Successful completion sets active and advances checkpoint. A run moves from queued to running to succeeded, failed, canceled, ignored or conflict. A preserved conflict completes the outbound attempt without declaring the original file shared. Keep the original base until reconciled.
- Serialize per link by database sequence and a renewable worker lease with fencing token checked on writes. Skip stale generations. Advance the inbound checkpoint only across fully accounted changes. Retry unresolved receipts against the same target before processing later heads. Outbound commits never skip unseen inbound history.
- Missing branch, divergent history or lost authority pauses the link. Resume by manager-confirmed fresh baseline for divergence, takeover for invalid owner, or catch-up after enablement. Never infer deletions from an incomplete listing. Unlink revokes hook and generation, clears secrets, detaches mappings and preserves pages and repository.
- Normalize paths to repository-relative POSIX segments. Reject ambiguous encodings, traversal outside scope, absolute paths, control characters, symlinks, submodules and normalization collisions. Use a virtual root and map root index.md to a top-level page. Reuse synthetic parents when an index arrives. Retain containers with children on index removal to avoid cascading archives. Never archive an unrelated descendant.
