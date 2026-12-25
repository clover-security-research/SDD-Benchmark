# Data model

Use XORM models in `models/actions`, register with `db.RegisterModel`, and add an additive migration in `modelmigration/v29` registered in `modelmigration/migrations.go`. Deploy empty feature tables on existing installations. Existing runs and native secret rows require no conversion. Store times using repository conventions. Use IDs for joins and compare exact path, key and environment in Go as well as in queries so database collation cannot widen a grant.

## Organization policy

| Record | Fields and relationships | Invariants |
| --- | --- | --- |
| Connection | ID, organization ID, normalized name, provider, HTTPS endpoint, public profile parameters, authentication method, encrypted credential, passthrough flag, policy revision, created/updated times | Unique organization and name. Bind auth to this endpoint/generation. Encrypt credential material using `modules/secret.EncryptSecret` with `setting.SecretKey`. Keep it out of API and runner types. |
| Grant | ID, connection ID, exact canonical provider path, exact key, repository scope, revision | No wildcard expansion. Only a complete grant can authorize a request. Changes increment the parent policy revision in the same transaction. |
| Grant repository | Grant ID, repository ID | Unique pair. A selected grant must include one or more org-owned repositories. Recheck current ownership per resolution, including after transfer. |
| Grant environment | Grant ID, exact environment name | Unique pair. No rows means unrestricted. A missing job environment never satisfies a named restriction. |
| Health | Connection ID, probed revision, last checked time, reachability category | Zero checks is unknown. Update independently of policy revision. |

Grant writes atomically replace scope rows. Org deletion and connection removal deny access immediately, purge grant rows and schedule cleanup. Never widen a selected grant to all repositories when its last selected repository is deleted. Keep a retired connection generation only while required for cleanup, inaccessible to authorization queries.

## Job attempt

A reference descriptor contains the call type, connection name, literal key and path expression. After evaluation its runtime identity includes connection ID and revision, canonical path/key, organization and repository ID, environment or absence, run attempt, job and task ID. Persist only the unresolved workflow and sanitized decision metadata. Discard partial batches on any failure.

Use attempt-local volatile memory for the resolved value, scoped read credential, cache insertion time, authoritative version and expiry. Scope reuse to that task and reference. The earliest of configured TTL, job end, withdrawal and lease expiry bounds reuse. Reauthorize with the current provider and local policy; an unchanged local revision or TTL alone supplies no freshness evidence. A restart discards cached material.

## Lease and release

Persist a **separate restricted cleanup journal** keyed by an internal ID, bound to task, job/attempt, connection generation and affected reference. Include state, expiry, next retry, retry count and an encrypted revocation-only handle or accessor. Store no delivered password or bearer token. Index live work by expiry and next retry. Neither the internal journal nor its handles appear in audit or summaries.

1. Record acquisition intent before calling the provider. Require recoverable correlation through an attempt-specific parent authority with a revoke-only accessor or idempotent provider operation. A provider without a discoverable or bounded cleanup path cannot issue leases in this profile.
2. On acquisition, commit the handle and deadline before delivery. Renew against active task, current authorization and the unexpired provider lease. Use conditional state transitions so cancellation fences an in-flight renewal and schedules release of its result.
3. Terminal job, policy withdrawal, partial resolution or loss of authority moves the entry to release pending. A worker claims pending entries transactionally and resumes after process loss. Revoke idempotently through the original policy-checked destination; retain only the protected configuration needed for cleanup. On failure expose outstanding count, schedule bounded backoff before expiry and recheck. Distinguish confirmed release from natural expiry.
4. Clear handles after release or confirmed expiry. While the feature is disabled suspend all provider calls, count outstanding work, and require provider-enforced bounded expiry and job-side cutoff. Resume eligible release work if re-enabled.

## Events and measurements

Use a mandatory value-free event journal. Its configuration entries carry actor ID, org, connection/grant ID, operation, revision and timestamp, written transactionally with the mutation. Project those fields to existing org audit facilities when enabled. Gitea's general audit toggle must not suppress required feature records.

Resolution entries carry org, repository, job, attempt/task, environment, connection, requested path/key, decision time, stable outcome, cache disposition and lease event. Keep safe reference descriptors for denial; omit malformed raw strings and sensitive interpolation, provider errors, bodies, bearer IDs and cleanup handles. Index by job/task for authorized job summaries and by organization/time for review. Preserve names/IDs needed for history after policy deletion.

Count distinct participating orgs using live connection metadata, resolution outcomes and cache hits/misses from decisions, leases by lifecycle and outstanding state. Record rotation latency once per observed authoritative rotation generation when its first qualifying resolution serves that generation. Store the provider-sourced rotation time, served time and a non-secret generation marker; unknown rotation times are unmeasured. Bound Prometheus labels to provider, outcome and lifecycle categories. Keep repository names, paths, job IDs and keys in access-controlled event views only.
