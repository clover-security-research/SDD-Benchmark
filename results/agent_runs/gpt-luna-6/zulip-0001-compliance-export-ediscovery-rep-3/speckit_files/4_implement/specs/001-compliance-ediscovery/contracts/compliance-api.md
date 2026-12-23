# Compliance API Contract

Planning contract for REST endpoints registered under Zulip API v1. Final endpoint schemas and examples belong in `zerver/openapi/zulip.yaml` and the API changelog when implemented.

## Authorization and common behavior

- All paths below are relative to `/api/v1`.
- JSON request/response conventions and Zulip standard error responses apply.
- Unless stated otherwise, endpoints require an enabled `compliance_exports_enabled` realm setting and an active compliance operator grant. Realm owner/admin status alone grants no compliance access.
- Owner-only access grant and feature-setting operations are exceptions; audit read/export operations allow an active operator or read-only auditor grant.
- Compliance automation uses HTTP Basic authentication with the opaque credential identifier as username and secret as password. Credentials are accepted only for compliance endpoints and are reauthorized against current feature/grant state on every request.
- IDs are realm-scoped. Invalid, unknown, and cross-realm identifiers return a validation/authorization error without creating partial jobs.
- All material mutations and download URL issuances create a durable compliance audit event. Responses never return stored endpoint secrets or credential secrets except the one-time credential creation response.

## Endpoint families

| Method | Path | Access | Contract |
|---|---|---|---|
| `PUT` | `/compliance/settings` | Owner | Set `enabled`; default is false. Disabling blocks new actions/downloads. |
| `PUT` | `/compliance/operators/{user_id}` | Owner | Grant `operator` or `auditor` capability to a same-realm member. Audit the grant. |
| `DELETE` | `/compliance/operators/{user_id}` | Owner | Revoke the requested capability; existing automation credentials lose access immediately. Audit the revoke. |
| `POST` | `/compliance/holds` | Operator | Body: `matter_id`, non-empty `custodian_user_ids`, optional `description`. Creates the hold atomically after validating all custodians. |
| `GET` | `/compliance/holds` | Operator | Paginated holds and custodian snapshots; supports active/released filtering. |
| `GET` | `/compliance/holds/{hold_id}` | Operator | Return hold, scope, creator, timestamps, and release state. |
| `POST` | `/compliance/holds/{hold_id}/release` | Operator | Release active hold; does not directly delete content. |
| `POST` | `/compliance/exports` | Operator | Body: `matter_id`, custodian IDs, optional inclusive UTC `start_time`/`end_time`, optional channel IDs, optional destination ID, optional one-time delivery request. Validate before persisting and enqueueing. |
| `GET` | `/compliance/exports` | Operator | Paginated job list with status, matter, scope summary, timestamps, completeness, and delivery state. |
| `GET` | `/compliance/exports/{job_id}` | Operator | Inspect detailed scope, progress, known omissions/errors, and delivery attempts. |
| `POST` | `/compliance/exports/{job_id}/download` | Operator | For a completed non-expired artifact, audit the request and return a short-lived URL. |
| `DELETE` | `/compliance/exports/{job_id}` | Operator | Delete job bundle/artifact. Keep audit events. Reject while processing. |
| `POST` | `/compliance/exports/{job_id}/retry-delivery` | Operator | Queue delivery retry for an existing completed bundle; do not rebuild or change its scope. |
| `POST` | `/compliance/destinations` | Operator | Create HTTPS webhook or S3-compatible destination. Secrets are write-only and encrypted at rest. |
| `GET` | `/compliance/destinations` | Operator | List destination metadata and health without secret values. |
| `PATCH` | `/compliance/destinations/{destination_id}` | Operator | Update endpoint/configuration or rotate credentials; audit safe metadata only. |
| `DELETE` | `/compliance/destinations/{destination_id}` | Operator | Disable destination; retain sanitized historical destination snapshots. |
| `POST` | `/compliance/schedules` | Operator | Create one recurring export schedule with matter, scope, cadence, and destination. |
| `GET` | `/compliance/schedules` | Operator | List schedules and their last successful boundary/status. |
| `PATCH` | `/compliance/schedules/{schedule_id}` | Operator | Update, pause, or resume future runs. |
| `DELETE` | `/compliance/schedules/{schedule_id}` | Operator | Stop future runs while retaining job/audit history. |
| `POST` | `/compliance/credentials` | Operator | Create credential with allowed compliance capabilities; return opaque secret once. |
| `GET` | `/compliance/credentials` | Operator | List non-secret identifier, capabilities, creation/use/revocation status. |
| `DELETE` | `/compliance/credentials/{credential_id}` | Operator | Revoke credential immediately. |
| `GET` | `/compliance/audit-log` | Operator or auditor | Paginated events filtered by inclusive UTC period and optional event/matter/actor. |
| `POST` | `/compliance/audit-log/export` | Operator or auditor | Produce a complete, reviewable JSONL or CSV export for a validated realm period; audit the export request and result. |

## Scope and result rules

- A supplied channel set narrows channel coverage and cannot exclude direct-message conversations for the custodians.
- Without a channel set, resolve channels and direct-message conversations from historical recipient participation records. Export the full in-range discussion in each resolved conversation, including other participants' messages for context.
- `start_time` and `end_time` are ISO 8601 instants normalized to UTC; the range is inclusive. `end_time < start_time` rejects the request.
- A processed empty scope is a valid completed job and has an explicit empty manifest.
- A job is `completed` only when the manifest verifies all required in-scope records, edits, reactions, attachments, custodian records, and restoration context. Any required omission is visible and makes the result non-successful.
- Webhook completion notices contain a short-lived fetch URL and safe job metadata only. S3 delivery uses the configured endpoint, bucket, region, and credentials. Delivery failure remains visible, retries according to policy, and leaves the artifact retrievable.
- Recurring incremental scopes begin at `last_successful_boundary`; neither an export failure nor delivery failure advances that cursor.

## Security/error behavior

- The same validation error shape is used for malformed ranges, invalid custodians/channels, unsupported endpoint schemes, and invalid schedule cadence. No partial job or hold is created.
- Disabled realms and revoked grants deny reads, writes, downloads, and token use. A queued job retains its initiating actor but must recheck authorization/feature state before external delivery or download issuance.
- URLs, endpoint credentials, automation secrets, and message contents are excluded from routine logs and audit snapshots. Audit export is subject to the same realm checks as audit read.
