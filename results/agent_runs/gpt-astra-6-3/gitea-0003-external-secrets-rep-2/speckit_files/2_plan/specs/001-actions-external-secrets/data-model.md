# Data model

Use additive XORM models with numeric IDs, Gitea timestamps and explicit organization-scoped queries. Register through modelmigration and test upgrades with existing local secrets. Existing jobs without provenance remain eligible for local secrets only.

| Record | Fields and invariants |
| --- | --- |
| Connection | ID, org ID, normalized unique name within org, provider, HTTPS origin, region where applicable, passthrough flag default false, revision, tombstone, last check time and reachability (unknown, reachable, unreachable, blocked). |
| Identity binding | Unique connection, repo ID and verified environment ID tuple. Reserve zero for verified absence. Store provider role identifier and encrypted authentication bundle using modules/secret with setting.SecretKey. Replace atomically. Disallow role sharing across scopes. |
| Grant | ID, connection ID, exact canonical path and key, all-current-repos flag. Unique grant/repo and grant/environment join rows. Selected scope requires nonempty same-org membership. Unrestricted environments require explicit selection. Never broaden scope when a target disappears. |
| Origin | Run and caller job IDs, original repo and owner IDs, event, source repo, immutable ref SHA, trust verdict and deployment approval evidence bound to job and revision. Copy lineage to each attempt. Missing evidence is unknown. |
| Resource state | Connection and opaque resource ID mapped to grant path, monotonically increasing generation, blocked flag, confirmed version, rotation report and first delivery times. Keep tombstones against stale updates. |
| Lease | Task, attempt, binding revision, grant, resource generation, provider non-bearer handle, kind, expiry, state, next retry and retry count. Index by state and due time. Retain cleanup metadata through connection deletion. |
| Audit event | Append-only ID, UTC time, org, actor or system, repo, environment, run/attempt/job/task when present, connection ID, opaque reference ordinal, decision, safe reason, reuse, lifecycle and correlation ID. Index org/time/ID. Preserve after deletion. |

A reference exists in memory as a slot, expression, evaluated scope, path, key, version and mode. A job-viewer projection stores only slot, connection label and outcome. Never store expanded inputs in this projection. No results, session tokens, renewal credentials or raw provider responses in SQL, queues, logs or traces.

## Transitions

- Connection edits increment revision and clear outdated health. Grant edits increment the same revision. Serialize changes against delivery, invalidate active authority and retain a cleanup-only binding until release. Transfers invalidate old ownership even if a name matches.
- Attempt moves from claimed to resolving to running or terminal failure. Roll back all acquired authority on any failure. Never replay a completed exchange.
- Reserve a lease record with a unique operation ID before issuance. Require idempotent lookup after interrupted issuance. Active leases renew before expiry while authorized. Any terminal signal or invalidation moves them to releasing, then released or confirmed expired. Retry failed releases with bounded exponential backoff until either outcome. On restart stop affected jobs and reconcile orphaned leases without recovering bearer material.
