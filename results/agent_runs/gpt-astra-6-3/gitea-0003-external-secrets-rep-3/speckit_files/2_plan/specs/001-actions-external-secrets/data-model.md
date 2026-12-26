# Phase 1 data model

Use XORM IDs and repository time conventions. Register new tables and indexes with additive migrations. Existing jobs without proven provenance remain eligible only for ordinary secrets.

| Record | Fields and relationships | Invariants |
|---|---|---|
| Connection | ID, org ID, normalized name, provider, HTTPS origin, region, encrypted auth configuration, passthrough flag, revision, status, checked time, deleted time | Unique org/name, initially no grants and passthrough off. Encrypt via modules/secret with setting.SecretKey. Bindings map repo ID and optional environment to provider identity. |
| Grant | ID, connection ID, all-current flag, selected repo IDs, optional environment names, exact path and field, revision | One path/field pair per grant. Store sets as validated JSON. Either all or a nonempty selection. Empty environment set means unrestricted. Check membership live. |
| Job authority | Job ID, original run and event, caller repo and org IDs, source repo ID, commit, actor, requested environment, approving owner and approval time | Immutable origin copied on rerun. Approval unique to job, commit and environment. Absence distinct from any name. |
| Request | Task ID, job ID, attempt, connection and grant IDs and revisions, environment, path, field, mode, alias, observed version | Transient. Bind to the claimed task. No plaintext results in workflow payload storage. |
| Access | ID, task and job IDs, repo and org IDs, environment, connection and grant revisions, mode, state, encrypted revocation handle, expiry, next action, worker claim deadline, revision | Separate per attempt and authority. Index by state/next action, task and connection/grant. Never store a bearer token. |
| Audit event | ID, UTC time, actor, org, repo, job/task, environment, connection, grant, approved reference label, operation, safe reason, outcome, fresh/reused, lease action, changed non-sensitive fields | Append only, indexed by org/time and job. Denials before authorization use request ordinal. Preserve IDs after deletion. |

## State transitions

- Connection starts unchecked, then reachable, unreachable or policy denied. Ignore stale probe results after edits. Deletion blocks access immediately. Keep encrypted cleanup configuration by revision until outstanding releases finish, then purge.
- Job waits for required approval, then claims a task. Create pending access before acquisition. Move to active only after final checks. On crash during acquisition, reconcile by non-authorizing correlation ID or bounded provider expiry. Never redeliver the lost result.
- Renew active access under a conditional revision update and expiring worker claim. A withdrawal transaction invalidates affected rows and schedules cancellation. A concurrent renewal cannot reactivate them. Recheck active rows on startup, transfer, policy changes and before each renewal.
- End active or pending access through releasing to released, or retry pending until confirmed release or expiry. Retry with bounded backoff. Retain a safe failure event. Clear handles at terminal state. Repeated cancellation and release are idempotent.
