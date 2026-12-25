# Contract: `export.completed` Webhook

**Feature**: [spec.md](../spec.md) | **Research**: [research.md](../research.md) (R-11) | **FR**: FR-013, SC-009

Sent when a Vault export job reaches `completed`, to every **active** `Webhook` configured for the workspace (`Webhook.is_active = true`, `Webhook.workspace = <job workspace>`).

## Request

- Method: `POST`
- URL: the receiver's configured `Webhook.url`, delivered through the pinned fetcher (`plane/utils/url_security.py::pinned_fetch`), so the SSRF rules apply to webhook receivers as they already do (research R-06).
- Headers:

| Header | Value |
|--------|-------|
| `Content-Type` | `application/json` |
| `User-Agent` | `Autopilot` (same as existing webhook deliveries) |
| `X-Plane-Delivery` | Random UUID for this delivery |
| `X-Plane-Event` | `export.completed` |
| `X-Plane-Signature` | Hex HMAC-SHA256 of the raw request body, keyed with `Webhook.secret_key` (same scheme as `plane/bgtasks/webhook_task.py`) |

## Body

```json
{
  "event": "export.completed",
  "action": "create",
  "webhook_id": "<uuid>",
  "workspace_id": "<uuid>",
  "workspace_slug": "<slug>",
  "data": {
    "job_id": "<uuid>",
    "workspace_id": "<uuid>",
    "completed_at": "<ISO-8601>",
    "size_bytes": 123456,
    "checksum_sha256": "<64 hex chars>"
  },
  "activity": null
}
```

- `event`, `action`, `webhook_id`, `workspace_id`, `workspace_slug` and `activity` keep the envelope the existing webhook system uses, so receivers that already parse Plane webhooks need no change. `action` is `create` and `activity` is `null` (no model activity is involved).
- `data` carries exactly the four fields required by FR-013 plus `job_id`/`workspace_id` for clarity.

## Must not contain (FR-013, SC-009)

- Any storage location: no S3 key, bucket, object path, presigned URL, or endpoint (spec Assumptions, "Webhook payload excludes the storage object key").
- Any credential, token, signature of the archive, or link.
- The destination configuration of a backup.

A contract test checks the exact key set of `data` and the absence of the substrings `X-Amz-`, `http`, `key`, and the bucket name in the serialized body.

## Delivery semantics

- At least once. Receivers deduplicate by `X-Plane-Delivery`.
- Failed deliveries use the existing webhook retry and deactivation behaviour; a delivery failure does not change the export job status, which is already `completed`.
- Export completion is not delayed by webhook delivery: the webhook is queued after the job commits.
