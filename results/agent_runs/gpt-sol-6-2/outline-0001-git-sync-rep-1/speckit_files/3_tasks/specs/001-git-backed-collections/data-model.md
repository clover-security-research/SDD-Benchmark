# Git sync data model

All foreign keys use canonical UUIDs. Store timestamps in UTC and use text fields for Git object IDs after validating their format in the transport adapter.

| Entity | Fields and relationships | Constraints |
|---|---|---|
| Workspace preference | Workspace, Git sync enabled | Default true at general availability. Beta enrollment uses the existing rollout gate |
| Git link | UUID, collection FK, owner FK, provider, sanitized repository URL, branch, normalized folder, direction, encrypted token and webhook secret, visibility, generation, status and pause reason, last successful inbound head and time | Unique collection. Validate manager and workspace, exact branch ref, HTTPS origin and canonical relative folder |
| Document mapping | Link FK, document FK, active repository-relative path, stable resource URL derived from document identity, shared blob ID or absent marker, last applied Git snapshot, optional conflict state | Unique live path and document per link. Validate normalized path under configured folder and collection membership. Retain shared baselines for pending edits and moves |
| Sync run | Link and generation, initiating event, direction, base/head or resulting commit, timestamps, changed-file count, result, progress, redacted diagnostic code and safe message | Index recent runs by link and start time. Limit retained history. Store safe status separately from manager diagnostics |
| Pending sync work | Link and generation, work kind, desired branch reconciliation or document/revision and editor, due time, next attempt, prepared commit and expected remote head, outcome | Unique outstanding reconciliation per link and export per document and generation. Index due work. Acknowledgment compares revision so a concurrent edit stays pending |
| Conflict record | Link, mapping, source version, competing Git version, prepared copy path and commit, timestamp | Uniqueness by link, document, Outline revision and competing version. Copy paths are excluded from inbound eligibility |
| Git attribution | Existing revision and event records carry Git origin, commit provenance, safe display name and optional verified member ID | Owner authorizes the mutation. Git attribution never grants access. Expose provenance according to viewer scope |

## State transitions and concurrency

- Link save transitions to importing, then active on completed import. Recoverable errors keep retry available and preserve the last applied checkpoint. Loss of owner authority pauses work. Eligible takeover revalidates and creates a new generation. Branch or folder changes establish a fresh baseline without archiving old-scope documents. Unlink removes credentials and invalidates work while preserving documents.
- Runs transition from queued to running to succeeded, succeeded with warnings, failed or canceled. Stage image retries against the same source reference and document version so they cannot overwrite a newer edit.
- Serialize admitted remote writes with disable and unlink. A management operation acknowledges success after prior admitted writes drain and future admission is closed. Use bounded calls, persisted prepared commits and head verification to recover unknown outcomes. Check current generation, feature gate and owner authority before admitting further work.
- Apply each inbound mutation and its mapping checkpoint together. Resolve identity across the target snapshot before archiving. A synthetic folder parent may acquire an index mapping without changing its document ID. Ignore duplicate or invalid resource hints and report ambiguous mapping without overwriting an existing document.
- A successful outbound write updates shared versions for its affected paths. A conflict records the copy and leaves the competing Git file and prior shared version intact until reconciliation. Preserve both sides of an already-detected conflict when inbound processing races an unpublished local edit.
