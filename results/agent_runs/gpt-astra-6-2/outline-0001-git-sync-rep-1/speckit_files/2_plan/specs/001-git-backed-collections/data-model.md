# Persistence and invariants

Use Sequelize migrations and UUID primary keys. Persist Git object IDs as validated full object names for the negotiated repository format. All unique path comparisons use the case-sensitive, normalized repository-relative path. Use a normalized folder boundary, reject absolute and escaping paths and operate only on regular blobs.

| Record | Fields and constraints |
| --- | --- |
| Workspace preference | Add Git sync to existing team preferences and defaults. An explicit false survives GA. Release eligibility and the admin toggle must both permit transfers. |
| Collection link | UUID, team and unique collection FK, provider, clean HTTPS URL, exact branch, normalized folder, direction, encrypted credentials and encrypted webhook secret, unguessable unique hook ID, owner ID (nullable on deletion), historical owner display, generation, status, last successful inbound head, latest successful direction/commit/time and latest safe run error. Enforce that collection belongs to team. |
| Document mapping | Link and generation, document FK, current Git path, last agreed path/blob, last applied source commit, last exported Outline revision, attachment references, conflict state. Unique active (link, path) and (link, document). Validate live document team/collection on every mutation. Retire mappings on source replacement or unlink without cascading into documents. |
| Run / delivery | Link identity and generation, monotonic sequence, direction, trigger, delivery ID when supplied, before/after refs, verified target, timestamps, counts, outcome and safe diagnostic. Unique provider delivery per link when available. Index (link, sequence) and (team, startedAt). Keep immutable event summaries after unlink. |
| Run items | Run, path, document, source blob/commit/author, desired operation, progress, attachment state and idempotency key. Unique per run and path. Stable document reservation lets an image retry reuse its page. |
| Outbound batch | Link generation, document, first edit, fixed due time, latest included local revision/editor snapshot, source/destination paths and expected blobs, resulting tree/commit and conflict path. One collecting batch per document, indexed by due time. Freeze on dispatch. A later edit opens the next window, enforcing 60 seconds between commits for the same document. |
| Attribution | Persist immutable source, Git author name/email (email internal), source commit, historical owner display and mapped user ID on revision/activity input. Propagate safe display fields to document, event, notification and revision presenters. Allow older rows to omit provenance. |
| Initial import | Associate a normal Import record with initial run, expected files, completed count and terminal outcome. Retain ordinary import visibility rules. |

## Transitions

Saving creates an authorized link, initial run and import atomically. Record work before commit and wake Bull after commit. A periodic sweeper recovers pending work. Serialize runs within each link. A retry resumes unfinished items at the pinned target. Advance inbound head only after every required item succeeds, including confirmed removals. A conflict is a terminal outbound outcome with its own retained copy and notice. Keep the original agreed blob as the divergence baseline.

Increment generation on source change and revocation. Drain/cancel in-flight transfers under a shared per-link serialization boundary before acknowledging unlink or disable. Fence final push and local commit against revocation, including workspace-level transitions. Clean temporary objects and secrets on unlink. Reconfiguration retains old pages, replaces mappings only after scoped preflight, and imports the new head. A credential rotation or takeover preserves mapping history. Disabled work stays dormant until resume reconciles both repository head and pending eligible local revisions.
