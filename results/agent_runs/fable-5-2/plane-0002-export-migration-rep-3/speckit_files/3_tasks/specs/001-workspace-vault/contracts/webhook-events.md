# Contract: Vault Audit Webhook Events

Delivered through the existing workspace webhook mechanism (`webhook_send_task`): same headers, HMAC signature (`X-Plane-Signature`), retry policy, SSRF protection and delivery log as every other Plane webhook. A webhook receives Vault events only when its new `vault` flag is on (default off).

## Event: `vault_export`

Sent once when an export job (manual or scheduled) reaches `completed` or `failed` (FR-013). Not sent for `skipped` occurrences.

Headers: `X-Plane-Event: vault_export`, plus the standard `X-Plane-Delivery` and `X-Plane-Signature`.

```json
{
  "event": "vault_export",
  "action": "completed",
  "webhook_id": "uuid",
  "workspace_id": "uuid",
  "workspace_slug": "acme",
  "data": {
    "job_id": "uuid",
    "trigger": "manual",
    "initiated_by": {"id": "uuid", "display_name": "Ada"},
    "started_at": "2026-12-26T01:00:00Z",
    "completed_at": "2026-12-26T01:07:12Z",
    "outcome": "completed",
    "failure_code": "",
    "archive_size_bytes": 734003200,
    "format_version": 1
  },
  "activity": null
}
```

| Field | Notes |
|---|---|
| `action` / `data.outcome` | `completed` or `failed` |
| `data.initiated_by` | `null` for scheduled backups |
| `data.failure_code` | Stable code when failed, otherwise empty |
| `data.archive_size_bytes` | `null` when failed |

## What the payload never contains

The payload is assembled from the fixed field list above — it is not a serialisation of the job or archive rows. It never includes:

- the archive's storage key, bucket, or any storage location;
- a download link or any part of one;
- encryption keys, key versions' material, or transfer secrets;
- backup-destination addresses or credentials;
- error text from storage, destinations or remote hosts.

A contract test builds the payload for completed and failed jobs and asserts the exact key set, and the suite-wide secret scan (SC-010) covers stored webhook logs.

## Not sent as webhooks

Download-link issuance, status views, delivery outcomes, transfer-secret issuance and imports are recorded in the audit trail (`GET /api/workspaces/{slug}/vault/audit/`) only.
