# Compliance audit interfaces

## Admin web routes

All routes use the existing session, CSRF and admin middleware. The org route resolves the org and verifies its current admin role on every request. Both surfaces require operator-enabled compliance.

| Method and suffix | Behavior |
| --- | --- |
| GET base | Audit investigation page at `/admin/audit` or `/orgs/{org}/audit` |
| GET `/export` | Stream filtered evidence as an NDJSON attachment using `application/x-ndjson` |
| GET `/destination` | View local destination configuration and health |
| POST `/destination` | Validate and save a destination |
| POST `/destination/remove` or `/destination/probe` | Cancel destination work or request a credential-free TLS probe |
| GET `/policy`, POST `/policy/retention` or `/policy/redaction` | Site-only policy view and updates |
| POST `/holds` or `/holds/{id}/lift` | Site-only hold management |
| GET `/integrity`, POST `/integrity/verify` | Site-only coverage status and verification |
| GET `/usage` | Site-only aggregate usage |

Accept conjunctive `from`, `to`, `actor`, `action`, `target`, and `scope` filters and a bounded page size. Use RFC 3339 times and stable typed identifiers. Site scope defaults to all and may select instance or a particular org. Org scope is fixed to the route. Bind each opaque signed cursor to caller, resolved scope, normalized filters, watermark and traversal position. Validate access before parsing or returning scoped evidence. Reject unauthorized scope or cursor reuse across scopes with an authorization error. Return a validation error for malformed filters or stale cursors in the authorized scope.

Order newest capture sequence first. Stream the complete matching snapshot through bounded chunks under an export read fence. Recheck current access before each chunk and stop the response on access loss or read error. A partial stream ends abnormally. Use attachment and no-store headers. All outputs use the same sanitized event projection. Export has no summary or error records mixed into the event stream.

## Receiver contract

An event contains `schema_version`, `id`, `timestamp`, `actor`, `action`, `outcome`, `target`, `scope`, `source_ip` and `context`. Optional attribution and unavailable IP may be null. Safe changes use typed before/after values. Fields masked by policy serialize as `***`.

HTTPS sends bounded POST batches with one event per NDJSON line. A 2xx acknowledges the whole batch. A receiver that only partially accepts a batch must tolerate stable-ID replay. TLS syslog sends RFC 5424 messages using RFC 5425 octet-counted framing, with the sanitized JSON event as the message. A successful write is transport success. It carries no ingestion acknowledgement.

Validate scheme, endpoint, resolved addresses and TLS identity before sending payloads or bearer authentication. Where mTLS is configured, release the client credential proof only after peer validation. Reject redirects. Show scope-local pending count, terminal failures, current health and last successful delivery. Use classified errors without remote body or credential data. Removing or replacing a destination cancels undelivered work and fences the previous generation before the change completes.

## Operator contract

`[audit] COMPLIANCE = false` ships by default. Operators control activation, the network allowlist, integrity verification, journal access and mTLS provisioning. Site admins manage compliance retention, holds and redaction through the web UI. Activation records an epoch. Disable stops compliance access, capture, delivery and ordinary compliance cleanup and preserves data and active holds. Re-enable opens a new epoch and resumes eligible delivery.

The independent journal exposes authenticated, idempotent appends and a consistent read of its head and entries. Appends compare the expected head and carry operation ID, receipt kind, epoch and digest/range metadata. Store immutable history, give verification read-only access and restrict the writer to append. Use a stable instance identity across restarts. Refuse to silently initialize a fresh journal for an existing instance. Restore Gitea and the journal using the same instance identity and reconcile receipts against the trusted head before resuming capture.
