# Contract: `vault.export_completed` webhook event

Requirement: FR-019 (spec decision D3). Delivered through the existing workspace webhook mechanism (`apps/api/plane/bgtasks/webhook_task.py`: HMAC signature header, SSRF-pinned delivery, retries, `WebhookLog`).

## Subscription

- New boolean `vault` on the `Webhook` model (default `false`), editable by workspace admins alongside the existing event toggles.
- Sent to every active webhook of the workspace with `vault = true` when a manual export or scheduled backup reaches a terminal outcome (`completed` or `failed`).
- Sent only after the archive is fully assembled and verified (`VaultArchive.status == "available"`) for the `completed` outcome (FR-009).
- Not sent when Vault is disabled.

## Payload

```json
{
  "event": "vault",
  "action": "export_completed",
  "webhook_id": "uuid",
  "workspace_id": "uuid",
  "workspace_slug": "acme",
  "activity": null,
  "data": {
    "job_id": "uuid",
    "trigger": "manual",
    "initiated_by": {"id": "uuid", "display_name": "Jane Admin"},
    "started_at": "2026-12-25T10:00:00Z",
    "finished_at": "2026-12-25T10:07:41Z",
    "outcome": "completed",
    "size_bytes": 734003200
  }
}
```

- `initiated_by` is `null` for scheduled backups.
- `outcome`: `completed` | `failed`. `size_bytes` is `null` on failure.
- The envelope (`event`, `action`, `webhook_id`, `workspace_id`, `workspace_slug`, `data`, `activity`) and the `X-Plane-*` headers are those the existing `webhook_send_task` already produces; `activity` is always `null` for this event.
- `data` is produced by a dedicated serializer with exactly these fields.

## Must never appear

In the payload, headers, or the `WebhookLog` row for this event:

- download link or any signed address,
- storage object key, bucket, prefix or any other storage location,
- workspace key, data key, passphrase-derived material, recovery material,
- destination address or credentials,
- failure detail beyond the `outcome` value.

## Tests

- Unit: payload keys equal the allow-list exactly, for manual/scheduled × completed/failed.
- Unit: not emitted while the archive is `assembling`; emitted once per job.
- Part of the SC-008 scan: `WebhookLog.request_body` for this event contains no storage key, URL or canary secret.
