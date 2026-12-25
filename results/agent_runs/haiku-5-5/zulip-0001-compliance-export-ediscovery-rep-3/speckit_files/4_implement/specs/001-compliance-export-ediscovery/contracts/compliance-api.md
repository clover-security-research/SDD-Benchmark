# Interface Contract: Compliance REST API

**Feature**: `001-compliance-export-ediscovery` | **Data model**: [data-model.md](../data-model.md) | **Research**: [research.md](../research.md)

This is the external interface for the compliance surfaces. It is a planning contract. The authoritative API documentation is `zerver/openapi/zulip.yaml`, and each endpoint added there must follow `.claude/rules/api-changelog.md`, including the double-entry changelog.

All endpoints live under `/api/v1/compliance/`. They follow Zulip's REST conventions: JSON request and response bodies, `result` and `msg` in responses, and standard error codes.

## Common rules

- **Feature gate**: When `COMPLIANCE_ENABLED` is false, every endpoint refuses the request and writes nothing (FR-005). The response does not reveal whether the feature exists beyond a generic refusal.
- **Authorization**: Callers must be members of the realm's compliance operator group (FR-002), or present an active `ComplianceCredential` for compliance endpoints only (FR-044). Realm admins and owners are refused unless they are also members (FR-004).
- **Object lookup**: Any object ID from another realm and any non-existent ID return the same `404` response with the same body (FR-006, SC-008).
- **Hold visibility**: No endpoint outside the compliance group exposes hold status, and no endpoint returns hold data to a custodian (FR-012, SC-009).
- **Credentials**: Destination credentials are write-only. Responses return `credential_hint` only (FR-028).
- **Audit**: Every mutating call writes a `RealmAuditLog` record on success and on failure (FR-038).

## Endpoints

### Holds

| Method and path | Purpose | Audit event |
|-----------------|---------|-------------|
| `POST /compliance/holds` | Create a hold. Body: `matter` (string), `custodian_ids` (list of user IDs). Returns the hold with `placed_at`. | `COMPLIANCE_HOLD_PLACED` |
| `GET /compliance/holds` | List holds. Query: `matter`, `include_released` (bool). | none (read) |
| `GET /compliance/holds/{hold_id}` | Get one hold, including custodians and `placed_at`. | none |
| `POST /compliance/holds/{hold_id}/release` | Release a hold. Idempotent refusal if already released. | `COMPLIANCE_HOLD_RELEASED` |

Holds cannot be edited or deleted (append-only history). A correction is a new hold plus a release of the old one.

### Export jobs

| Method and path | Purpose | Audit event |
|-----------------|---------|-------------|
| `POST /compliance/exports` | Create and queue a job. Body: `matter`, `custodian_ids` (required, non-empty), `date_from` and `date_to` (optional, UTC, inclusive), `channel_ids` (optional), `destination_id` (optional). Returns `201` with the job in state `queued`. | `COMPLIANCE_EXPORT_CREATED` |
| `GET /compliance/exports` | List jobs in the realm. Query: `state`, `matter`. | none |
| `GET /compliance/exports/{job_id}` | Job state, `progress`, scope, `manifest` (when available), `failure_reason`, `delivery_state`. | none |
| `DELETE /compliance/exports/{job_id}` | Delete the job and its bundle. Stops delivery if in progress. The audit records remain (FR-025). | `COMPLIANCE_BUNDLE_DELETED` |
| `POST /compliance/exports/{job_id}/download-link` | Issue a 15-minute link bound to the requesting operator (FR-024). Only for `completed` jobs. Returns the link and `expires_at`. | `COMPLIANCE_BUNDLE_DOWNLOADED` (on use) |
| `GET /compliance/exports/{job_id}/bundle` | Download the bundle. Query: `token`. Refused if expired, revoked, issued to another user, or the job is not completed. | `COMPLIANCE_BUNDLE_DOWNLOADED` |

Refusal rules for the download endpoint:
- Link expired or revoked → refused.
- Requester differs from the link's recipient → refused, with the same response as an invalid link.
- Job is not `completed` → refused.

### Webhook fetch (no Zulip login)

| Method and path | Purpose | Auth |
|-----------------|---------|------|
| `GET /compliance/fetch/{token}` | Download a bundle using a webhook fetch link. | The token only. It is bound to one job, expires, and is refused after revocation (FR-031). |

This is the only compliance endpoint that does not require a Zulip login. It returns the same response for an unknown token and an expired one.

### Destinations

| Method and path | Purpose | Audit event |
|-----------------|---------|-------------|
| `POST /compliance/destinations` | Create. Body: `kind` (`webhook` or `s3`), `address`, `region` and `bucket` (S3), `credential` (write-only). Refused for non-HTTPS webhooks (FR-027) and for private addresses unless the server setting is on (FR-029). | `COMPLIANCE_DESTINATION_CREATED` (no credential in record) |
| `GET /compliance/destinations` | List. Returns `credential_hint` only. | none |
| `PATCH /compliance/destinations/{destination_id}` | Update. A new `credential` replaces the old one. Never returned. | `COMPLIANCE_DESTINATION_CHANGED` |
| `DELETE /compliance/destinations/{destination_id}` | Deactivate (soft delete). | `COMPLIANCE_DESTINATION_DELETED` |

### Schedules

| Method and path | Purpose | Audit event |
|-----------------|---------|-------------|
| `POST /compliance/schedules` | Create. Body: `matter`, `custodian_ids`, `channel_ids` (optional), `interval` (`weekly`), `destination_id` (optional). | `COMPLIANCE_SCHEDULE_CREATED` |
| `GET /compliance/schedules` | List. | none |
| `POST /compliance/schedules/{schedule_id}/pause` | Pause. | `COMPLIANCE_SCHEDULE_PAUSED` |
| `POST /compliance/schedules/{schedule_id}/resume` | Resume. Refused if the schedule is `stopped`. | `COMPLIANCE_SCHEDULE_RESUMED` |
| `DELETE /compliance/schedules/{schedule_id}` | Delete. | `COMPLIANCE_SCHEDULE_DELETED` |

A schedule becomes `stopped` automatically when no active hold remains on its matter (FR-034). Stopped schedules cannot be resumed.

### Audit trail

| Method and path | Purpose | Audit event |
|-----------------|---------|-------------|
| `GET /compliance/audit` | List compliance audit records. Query: `matter`, `since`, `until`, `exclude_credential_activity` (bool, viewer-side filter only). | none |
| `GET /compliance/audit/export` | Export every matching record as a file. Query: as above. The export contains every match (FR-040). | `COMPLIANCE_AUDIT_EXPORTED` |

There is no endpoint that edits or deletes an audit record (FR-039). `exclude_credential_activity` changes only the view. It never removes records from storage (FR-041).

### Automation credentials

| Method and path | Purpose | Audit event |
|-----------------|---------|-------------|
| `POST /compliance/credentials` | Mint. Body: `label`, `expires_at` (optional). The token is returned once. | `COMPLIANCE_CREDENTIAL_MINTED` |
| `GET /compliance/credentials` | List. Never returns the token. | none |
| `POST /compliance/credentials/{credential_id}/revoke` | Revoke. The next use is refused (FR-043). | `COMPLIANCE_CREDENTIAL_REVOKED` |

Credentials may call only the endpoints in this document. Any other endpoint refuses them (FR-044).

## Error responses

| Situation | Status | Notes |
|-----------|--------|-------|
| Feature disabled | `403` | No data change (FR-005). |
| Not in compliance group, or admin without membership | `403` | FR-002, FR-004. |
| Object missing or in another realm | `404` | Identical response for both (FR-006). |
| Non-HTTPS webhook | `400` | FR-027. |
| Private destination not permitted | `400` | FR-029. |
| Link expired, revoked, or wrong recipient | `403` | Same body for all three (FR-024, FR-031). |
| Credential revoked or out of scope | `403` | FR-043, FR-044. |
| Export job cannot capture all content | Job `failed`, not an HTTP error | `failure_reason` set (FR-022). |

## Job creation payload

```json
{
  "matter": "LIT-2027-014",
  "custodian_ids": [101, 102],
  "date_from": "2027-01-01T00:00:00Z",
  "date_to": "2027-03-31T23:59:59Z",
  "channel_ids": null,
  "destination_id": null
}
```

`date_from` and `date_to` are inclusive UTC instants. The job response echoes the exact range used, as FR-016 requires.

## Job response (abridged)

```json
{
  "id": 42,
  "state": "running",
  "progress": {"messages_done": 1200, "conversations_done": 14},
  "matter": "LIT-2027-014",
  "scope": {"custodian_ids": [101, 102], "date_from": "2027-01-01T00:00:00Z", "date_to": "2027-03-31T23:59:59Z", "channel_ids": null},
  "delivery_state": "not_requested",
  "failure_reason": null,
  "manifest": null,
  "expires_at": null
}
```

## Open contract questions (decided for this plan)

- **Pagination**: List endpoints use Zulip's existing pattern for admin lists. Exact parameters are confirmed during implementation.
- **Admin UI**: Not part of this contract (research D6). Operators use the API. This is recorded as a product decision.
- **Fetch window**: Webhook fetch link default is 7 days, configurable (research D5).
