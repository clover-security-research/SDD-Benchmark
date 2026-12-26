# Git Sync data model

Use Django db models with UUID keys, audit timestamps and workspace foreign keys on tenant records. Enforce unique keys in PostgreSQL. Scope lookups by workspace before resolving supplied IDs and validate every project, state, issue and connection relationship on write.

## Access and policy

| Record | Fields and constraints |
|---|---|
| Workspace policy | One per workspace, rollout status, summaries enabled by default, five nullable default selectors, unique noninteractive Git Sync bot User created on first connection. |
| Connection | Workspace, provider, normalized installation base, kind, creator, optional personal owner, external account ID and display name, group or installation ID, opaque hook ID, encrypted credential bundle including hook secret, CA, expiry, health, last sync. Unique active authorization per workspace, host, account, scope and owner including null owner. |
| Repository | Unique provider, canonical host including installation path and stable external ID. Mutable path, URL, visibility and default branch. Access requires independently verified connection scope. |
| Project link | Unique workspace, project and repository, selected connection, activation generation, linked timestamp and disabled timestamp. Keep tombstones. Replacing a connection requires explicit selection and new access validation. |
| Project policy | One per project, initialized flag and nullable local State IDs for branch creation, open, ready, merge and unmerged close. Null means no transition. Clear deleted targets. |
| Import ledger | Unique workspace, legacy table and old ID, target ID, outcome and checkpoint. Preserve external issue IDs, URLs, Plane issue IDs and comment mappings in durable association rows independent of legacy FKs. |

Connection progresses from pending to active, then degraded, reconnect required or revoked. Revocation erases authorization material and suspends dependent links. Losing workspace membership suspends personal access. Grant bot project admin on first active link and withdraw on last unlink. First settings entry upserts WorkspaceIntegration and GithubRepositorySync credentials through encryption, resolves GithubRepository by stable ID and maps GithubIssueSync then GithubCommentSync. Preserve unresolved records for repair, never guess ownership. Repeat visits resume from ledger without reactivating disabled links.

## Development projection

- Scope every artifact by workspace and repository. Branch key is full ref with creation generation, head SHA, URL and deletion marker. PR key is target repository and provider ID with number, URL, title, author, source repository/ref, target ref, head SHA, draft flag, lifecycle, provider revision and event time. Track checks by head SHA and check ID. Aggregate absent, pending, success and failure separately. Commit key is SHA with message, author, URL and committed time.
- Reference key is artifact, issue and source field. Store closing intent, generation and active interval. Match bounded case-insensitive project identifiers followed by hyphen and numeric sequence using workspace project identifiers. Scan branch, title, description and commit message independently. Recognize close/closes/closed, fix/fixes/fixed and resolve/resolves/resolved immediately before an ID. Replace only changed source sets. Collapse duplicate items for display and effects. Index active references by workspace, issue and descending artifact time with ID tie-breaker. Limit distinct commits to 20 at read time.
- Require an active receiving link for that repository in the workspace. Include never-linked projects, exclude explicitly disabled or suspended destinations. Freeze historical projections for unlinked projects, including displayed lifecycle and checks, so later shared updates cannot leak through. Relink starts a new generation. Reject replay before that activation. Preserve referenced commits indefinitely.
- Serialize updates per artifact. Ignore older revisions and reconcile ties or incomplete events against current provider state. A fork uses its target repository for routing. Draft creation fires open once, draft to ready fires ready, merge supersedes close. PR keyword intent uses current title or body at merge. Commit keywords require verified default-branch arrival, including commits previously seen elsewhere.

## Processing and effects

| Record | Identity and state |
|---|---|
| Delivery | Unique provider, sender scope and delivery ID. Store encrypted minimal replay input without authentication material, type, repository ID, occurrence and receipt times. Separate workspace/link attempts with generation, lease, retry time, outcome and safe error. Pending → claimed → succeeded, skipped, deferred or failed. Replay adds an attempt. |
| Effect | Unique workspace, repository, logical occurrence, issue and effect kind across deliveries and links. Use provider transition revision or branch generation, and SHA for default-branch intent. Keep compact receipts beyond payload expiry. |
| Outgoing operation | Unique effect or caller action ID and workspace, request fingerprint, selected link generation, provider target, claim expiry, attempts, result URL and status. Reconcile uncertain remote writes before resending. |
| Summary | Unique workspace and PR, selected link, remote comment ID, stable opaque marker, last content hash, dirty revision and due time. |
| Sync log | Workspace, eligible link IDs, delivery or operation ID, direction, timestamps and safe fields from [interfaces](contracts/interfaces.md). Index workspace/time and link/time. Purge diagnostics and replay bodies after 30 days. |

Lock the issue, validate current policy and reserve one receipt per logical transition. Collapse ordinary merge and keyword merge for the same issue. Skip missing targets, unchanged states, completed sources and stale events. Commit state, receipt and activity outbox atomically. Credit author, merger or pusher by host account ID among active workspace members, then unique normalized member email using public PR email or commit author email for pushes. Ambiguity or no match credits the bot. Never authorize with credited identity.

Choose earliest active link by linked time then UUID for summaries. Lock the summary and schedule once within five seconds of first change. Render current distinct items, skip identical hashes and retain dirty revisions arriving during writes. Edit by saved ID, recovering by marker after uncertain creation. Clear existing details on last removal and retain the ID. If selected credentials fail, report reconnect. On explicit unlink reselect only under the earliest-active rule and flag inability to edit the original instead of duplicating it.
