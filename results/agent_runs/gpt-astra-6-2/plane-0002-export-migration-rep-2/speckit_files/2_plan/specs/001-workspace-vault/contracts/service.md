# Vault service contract

Proposed session-authenticated Plane app routes use the existing CSRF policy. Let W be `/api/workspaces/{slug}/vault`. Resolve the workspace and active membership before looking up its resources. Return 404 for a hidden workspace, job, or capability. Return 403 for a visible resource when the caller lacks the operation grant. Redact secret inputs and return machine-readable error codes with a safe field or record pointer.

| Method and route | Caller and request | Observable result |
| --- | --- | --- |
| POST W/exports/ | Workspace admin, empty body | 202 with job ID and status URL. Concurrent manual start returns 409 with the active workspace job ID. |
| GET W/exports/ and W/exports/{id}/ | Active member, paginated list or detail | 200 with trigger, progress, state, safe failure, creation/delivery outcomes and expiry. Ready jobs include object key and the current issued link and original expiry, or null until issuance. |
| GET W/exports/{id}/download/ | Active member | Atomically issue or reuse a ten-minute signed redemption URL, record request and any issuance, then 302. Incomplete jobs return 409, expired jobs 410. |
| GET W/exports/{id}/content/?token=… | Active member, valid job-bound token | Recheck scope, expiry and retention. Audit redemption. Stream application/octet-stream with .plane filename, 200 or 206 for valid Range. Expired token requires a fresh download request. |
| GET or PUT W/policy/ | Admin, enabled, UTC cron, retention_days, optional destination reference | Read or replace policy. Return sanitized destination, next due UTC and effective retention. |
| POST W/destinations/ | Admin, kind, HTTPS endpoint, bucket and credential input for bucket kinds, receiver configuration for HTTPS | 201 with opaque version reference and safe display fields. Credentials are write-only. S3 variants use access key credentials, GCS uses interoperable HMAC credentials. |
| POST W/exports/{id}/deliveries/ | Admin, retry failed delivery | 202 or existing delivery state. Preserve original archive result and destination version. |
| POST W/imports/ | Existing target admin, migration input | 202 with scoped import ID and status URL. Resolve privilege on W before fetching. |
| POST /api/vault/clones/ | Authorized workspace creator, new slug/name and restore input | 202 with creator-scoped status URL. Existing target identifier returns 409. |
| GET W/imports/{id}/ or /api/vault/clones/{id}/ | Target admin or initiating authorized creator respectively | Phase, safe validation error or completed target identifier. |

Restore starts accept multipart archive upload or a JSON HTTPS source URL, exactly one source, and an Idempotency-Key header. Enforce size and time limits during intake. The request determines mode and target. For URL sources enforce five accepted starts per rolling hour and one active fetch per target (per creator for clone). Return 429 with Retry-After for the binding limit. Validate typed input synchronously (400). Report asynchronous validation, trust, identity and collision failures through job status. Recheck permission before network acquisition and final commit.

The settings UI presents separate archive and delivery results, copy/download, next run and expiry. Clone requires a new workspace identifier. Migrate displays the selected existing target before submission. A failed restore identifies the conflict or unsupported field for reconciliation.

## Audit and operator interfaces

Emit signed `export.completed` to active audit subscriptions of the source workspace with event ID, timestamp, workspace ID, job ID, trigger, archive key, size and expiry. Retries reuse the event ID. Audit every download request including denials and range requests, and each new issuance, with actor, time, workspace/job, route and allowlisted query context. Represent unknown identifiers on denied requests as untrusted input. Omit tokens, signed URLs, credentials and raw external responses. Apply private/no-store to link-bearing responses and do not forward referrers.

Provide a restricted service operation for support recovery with authenticated operator, source workspace, archive ID, required reason and optional approved recipient installation. Check a distinct recovery grant and trusted recipient before requesting unwrap/rewrap. Audit requested and terminal outcome, including denial. Deliver an archive-bound transfer package to the designated authority over authenticated transport. Neither API clients nor operators receive plaintext data keys or platform recovery secrets.
