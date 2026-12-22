# Research

## Capture and compatibility

**Decision**. Reuse action identifiers, event-time scope helpers and request attribution in `models/audit` and `services/audit`. Add an error-returning compliance capture API and dedicated compliance storage. Preserve legacy `RECORD_OUTPUT`, `RETENTION_DAYS`, and legacy audit views. Use a per-action typed projection with constrained values, recursive baseline and configured field masking, and independent validation of common fields. Audit configuration changes with safe prior and new values.

**Rationale**. Existing `services/audit/event.go` logs insert errors and receives free-form metadata. Existing `services/cron/tasks_extended.go` prunes the legacy event table by age alone. Dedicated storage prevents legacy readers and cleanup from bypassing the compliance boundary. Historical attribution uses IDs and validated snapshots, with display labels omitted if they cannot be safely projected.

**Alternatives considered**. Converting legacy metadata in place would require retroactive sanitization and scope reconstruction. Post-commit notifier capture cannot roll back a failed append.

## Mutation boundaries

**Decision**. Append sanitized audit and outbox rows in the caller’s transaction for DB mutations. Hold success responses and credential issuance until durable capture. For Git refs and other external writes, persist a typed prepared operation that binds the actor, expected state and intended changes. Tie finalization to an authoritative operation receipt or verify old/new state under the same resource lock before further writes. For Git, cover the pre-receive, post-receive and internal ref update paths and preserve the exact accepted subset. Require recoverable staging or compensation where a path spans database and filesystem/object storage. Retain unresolved operation evidence, report it as degraded, and prevent conflicting writes until reconciled.

**Rationale**. `models/db/context.go` reuses the caller’s transaction. Git hook callbacks and repository transfers cross storage boundaries. A crash after an accepted write must leave durable evidence that can be finalized with the same event IDs. A denied mutation records its outcome outside the reverted transaction. If recording is unavailable, it remains denied and a payload-free operational fault is raised.

**Alternatives considered**. A successful post-receive record alone leaves an evidence gap on crash. Treating a prepared operation as a success overstates the evidence.

## Reads and delivery

**Decision**. Use indexed keyset reads over an immutable capture sequence, stable scope keys and a fixed upper watermark. Use short-lived signed cursors and an export read fence that defers cleanup of eligible rows until the stream finishes or its lease expires. Use DB-backed outbox work with bounded worker leases, generation checks and per-destination retry/backoff. Reuse Gitea worker lifecycle and `modules/egress/policy` host and address checks, with a dedicated operator allowlist, dial-time address checks and no redirects or implicit proxies. Tighten the default to deny unmatched destinations. Use HTTPS bearer credentials and optional operator-managed mTLS credentials for both TLS transports. Protect database-stored bearer credentials using existing Gitea secret encryption patterns.

**Rationale**. GitHub documents aggregate enterprise views and at-least-once streaming. GitLab documents distinct instance/group streams and stable IDs to deduplicate. These patterns support additive Gitea routing and replay-safe receivers. Keep repeat attempts bounded and durable, with no dependency on whether the configured task queue is persistent. [GitHub audit access](https://docs.github.com/en/enterprise-cloud@latest/admin/monitoring-activity-in-your-enterprise/reviewing-audit-logs-for-your-enterprise/accessing-the-audit-log-for-your-enterprise) · [GitHub streaming](https://docs.github.com/en/enterprise-cloud@latest/admin/monitoring-activity-in-your-enterprise/reviewing-audit-logs-for-your-enterprise/streaming-the-audit-log-for-your-enterprise) · [GitLab instance streaming](https://docs.gitlab.com/administration/compliance/audit_event_streaming/) · [GitLab group streaming](https://docs.gitlab.com/user/compliance/audit_event_streaming/)

**Alternatives considered**. Offset pagination shifts under writes and expiry. A common retry queue without destination isolation lets an unhealthy receiver delay unrelated delivery. Redirect support introduces another credential and address boundary.

## Retention and integrity

**Decision**. Use SHA-256 over versioned canonical sanitized records, chained in capture order. Provision a separate operator-controlled append-only journal with authenticated append, read and independent durable head. Use a versioned protocol for prepare, commit and abort receipts for capture and purge, and signed coverage markers. Deploy the journal outside the ordinary audit DB and application-admin authority. Verification reads the independent head and reconciles pending receipts explicitly.

**Rationale**. A DB-only chain cannot prove that the newest valid suffix once existed. Durable external evidence before releasing mutation success makes receipt reconciliation possible after crashes. Sequence references and digests are sufficient for authorized purge evidence and contain no event payload.

**Alternatives considered**. A same-database hash table or local signing without a trusted latest head permits rollback or truncation. Periodic snapshots alone leave the newest suffix outside verified coverage.
