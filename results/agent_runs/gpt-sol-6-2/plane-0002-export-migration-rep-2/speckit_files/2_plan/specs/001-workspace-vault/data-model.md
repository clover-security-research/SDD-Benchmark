# Workspace Vault data model

| Entity | Fields and relationships | Invariants |
|---|---|---|
| Vault workspace policy | Workspace, eligibility, download permission setting and enabled capability slices | Deployment policy gates workspace enablement. Active membership is required for retrieval. |
| Vault job | UUID, workspace, requester, kind, status, progress, timestamps, lease generation, sanitized failure code, archive reference | Workspace-scoped lookups. Partial unique index on workspace for queued/running manual exports. A failed or canceled run releases the slot. |
| Archive | UUID, source workspace and instance, format revision, private object reference, ciphertext size, key reference, capture and expiry timestamps | Available only after finalization and before expiry. Private locators and wrapped keys stay outside job status responses. |
| Download authorization | Archive/job, workspace, actor, issued and expiry times | Ten minutes from issuance and current permission on every request. Bound to authenticated actor and unchanged archive identity. |
| Backup schedule and run | Workspace, UTC recurrence, next due time, retention, optional destination; run references schedule, job and scheduled instant | Unique schedule/instant. Default retention 30 days; record computed expiry with archive. |
| Destination and delivery attempt | Workspace, kind, endpoint and destination scope, credential reference, revision; attempt references run and destination revision | Separate attempt status and timestamps. No attempts after expiry. Endpoint credentials are secret-managed and constrained to the approved destination. |
| Import job and staging | UUID, mode, operator, target workspace for migration or creator scope for clone, source kind, private staging reference, lease generation, validation result and proposal revision | Authorization before intake and before publication. One active URL restore and five accepted per rolling hour per target workspace by default. Admission serialized on target workspace; rejected requests consume no accepted quota. |
| Restore mapping | Per import, entity type, archived ID, target ID and typed reference edges | Unique per entity and source ID. Clone maps every supported workspace record; migration preserves record IDs and checks collisions against target and global constraints. Account identity follows separate review. |
| Proposed access | Import and proposal revision, archived principal and scoped role/grants, target candidate, verification disposition, decision and reviewer | Approval is bound to exact proposal revision. Recheck verified matches and privileges at commit. Ambiguity stays pending. Approved unknown users enter invitation flow. |
| Audit event and dispatch | Event ID, workspace, job, actor where applicable, time, kind, outcome; delivery status per configured audit destination | Redacted metadata; unique event ID for replay and downstream deduplication. Record recovery case references with scope and approval. |

## Lifecycle and publication

- Export and backup run progress from queued to running to completed, failed or canceled. Fenced lease claims prevent a superseded worker from publishing. Archive lifecycle moves from staged to ready to expired, then purged. Purge retry metadata survives temporary storage failure.
- Delivery progresses from pending to running to succeeded or failed. Manual retry creates a new attempt for a retained archive. A stable delivery identifier allows receiver deduplication across transport retries.
- Import progresses from queued through validating and awaiting approval to publishing and completed. Failure or cancellation before commit ends the job without exposing staged data. A worker retry reconciles durable state and can resume only with a current lease.
- During publication, lock the target, recheck capability, approvals, IDs and scoped references, and write records, asset references, approved access, invitation outbox and completion state atomically. For clone, create the workspace and operator admin inside that transaction. Private staged objects are garbage collected after failure or lease abandonment.
- Entity registry rules distinguish live, soft-deleted and parent-dependent content. Uniqueness, referential integrity, permitted state and target ownership are checked against transformed data. Restored records are active.
