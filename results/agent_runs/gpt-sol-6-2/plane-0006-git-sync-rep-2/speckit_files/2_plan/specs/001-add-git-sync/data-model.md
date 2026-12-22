# Git Sync data model

Workspace-owned rows use existing Django workspace/project/issue relations and timestamps. Enforce scope in service validation and with database uniqueness wherever the fields are local to a row.

| Entity | Fields and invariants |
|---|---|
| Provider repository | Provider, canonical host identity and stable remote repository ID form a unique identity. Store display path, URL, default ref and visibility as mutable metadata. Authorize all access via workspace relations. |
| Connection | Workspace, provider/host, credential kind, account/group or installation identity, connected-by member, personal owner if applicable, share grants, destination policy/CA, capability and health status, encrypted credential and webhook secret with key version. Personal credentials remain owner-managed. Uniquely identify authorization attempts and opaque webhook routes. |
| Project repository link | Workspace, project, repository, connection, activation state, five nullable project state IDs and legacy source key. One active link per project/repository. Validate active grants and same workspace; every mapped state must currently belong to the project. Workspace defaults are copied and resolved to current project states at link creation, with unresolved mappings unset. |
| Development artifact | Workspace, repository, kind, native identity and authoritative freshness cursor. Branch identity uses full ref, PR/MR uses target repository and native number, commit uses SHA. Store normalized title, author, timestamp, URL, draft/lifecycle and CI state where applicable. Store freshness independently for CI and PR lifecycle. |
| Work-item reference | Workspace, issue, artifact, source fields and closing intent. One visible row per issue/artifact, with source-level evidence for recomputing edits. Mark preserved references on unlink. A relink can resume updates. |
| Delivery and attempt | Auth scope and provider delivery ID unique together, event type, repository, received time, encrypted replay input, status and retry timing. Workspace/project visibility uses explicit associated link scopes. Track attempts separately with outcomes and sanitized errors. Expire replay input at 30 days. |
| Effect and provider operation | Durable unique key per logical event/item transition, notification handoff or external operation. Track pending, leased, succeeded, retryable and failed outcomes. Save provider result identity for reconciliation. Use logical event keys across multiple ingress connections where the same provider action can arrive twice. |
| Managed summary | Unique provider repository/PR or MR identity, owner link and remote comment ID, publishable reference dependencies, content digest, due time and revision. Serialize writes per PR/MR. A five-second window coalesces eligible edits. |
| Publication approval | Workspace, issue, repository, audience and approving admin. Require current eligibility and explicit approval, including public/fork scope where applicable. Keep approval revisions for reevaluation. |
| Actor association | Use personal connection host/account IDs as first-match identities. Workspace bot has an explicit workspace membership and scoped mutation capability. Record resolved actor and origin on transition effects. |
| Migration journal and sync log | Journal unique by workspace and source row identity, with source-to-destination mapping, status and recoverable error. Outbound logs retain sanitized method, destination, headers, status, duration and response excerpt with viewer scopes. Keep legacy issue-sync rows readable through a legacy history query. |

## Processing and retention

- Connection health progresses from pending setup to active, then to unavailable on expiry or revocation. Reauthorization or replacement restores access. Removing a connection disables its links for new processing and keeps historical entries.
- A valid delivery becomes pending on commit, then processing, succeeded, retryable or failed. Replay requeues the same record with a new attempt and rechecks current authorization. A stale observation cannot roll back newer state.
- Serialize each item mutation with the work item and effect record. Validate the current state, active mapping and project permissions in the transaction. Skip a no-op or any transition from Completed to a different state group. Deliver activity and notification side effects through a durable, deduplicated handoff.
- Match case-insensitive identifiers with identifier boundaries and resolve only unambiguous live issues in the workspace. Recompute mutable PR/MR references on authoritative edits. Preserve linked commits after unlink. Garbage-collect unreferenced commits only after 90 days without active links.
