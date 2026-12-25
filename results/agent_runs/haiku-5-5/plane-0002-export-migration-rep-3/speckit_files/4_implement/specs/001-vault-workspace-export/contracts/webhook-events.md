# Contract: Vault Webhook Event

**Feature**: [spec.md](../spec.md) | **Research**: [R-09](../research.md#r-09-export-completed-through-the-existing-webhook-pipeline)

## Event: `export.completed` (FR-009)

Delivered to every active workspace webhook that has the new `export` flag enabled. Delivery uses the existing `webhook_send_task` path: signed with the webhook's secret key, retried by the existing policy, logged in `WebhookLog`.

Emitted only after the archive is stored and its job is marked `completed`.

### Headers

- `X-Plane-Event: export`
- `X-Plane-Delivery`: existing per-delivery ID
- Existing signature header computed from the webhook secret

### Payload

```json
{
  "event": "export",
  "action": "completed",
  "workspace_id": "<uuid>",
  "job": {
    "id": "<uuid>",
    "kind": "manual",
    "started_at": "<ISO-8601>",
    "finished_at": "<ISO-8601>",
    "status": "completed"
  },
  "archive": {
    "id": "<uuid>",
    "storage_key": "<vault storage key>",
    "size_bytes": 0,
    "content_hash": "<hex>",
    "schema_version": "1",
    "entity_counts": { "issues": 0, "pages": 0, "comments": 0, "members": 0, "attachments": 0 }
  }
}
```

### Must not contain (FR-009)

- Download links or presigned URLs
- Encryption keys, wrapped keys, or the workspace KEK
- Destination credentials or endpoints
- Requester email or personal details beyond what the existing webhook envelope already carries

Tests assert the absence of these fields with a deny-list check on the serialized payload.

### Compatibility

- Additive. Existing webhooks have `export = false` by default and receive nothing new.
- The `export` flag is a new column on `Webhook` (migration with `migrations_lockfile.txt` update).
