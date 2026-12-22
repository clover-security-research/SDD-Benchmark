# Contract: Vault Webhook Events

Vault events are delivered through the existing `plane.bgtasks.webhook_task.webhook_send_task`, which handles HMAC signing with `Webhook.secret_key`, SSRF-pinned delivery, retries and `WebhookLog`. They go only to webhooks with the new `vault=True` flag (research R-17).

The headers are unchanged: `X-Plane-Event: vault_export | vault_backup | vault_import`, `X-Plane-Delivery`, and the existing HMAC signature header. Vault events are emitted by a new `vault_webhook_activity(event, action, workspace_id, data, actor_id)` helper, which filters `Webhook.objects.filter(workspace_id=…, is_active=True, vault=True)` and enqueues `webhook_send_task` for each match.

## Envelope

The envelope is the same as the existing events:

```json
{ "event": "vault_export", "action": "completed", "webhook_id": "uuid", "workspace_id": "uuid", "workspace_slug": "acme",
  "data": { … }, "activity": { "actor": { "id": "uuid", "display_name": "…" } } | null }
```

## `data` payloads

These are built by `VaultWebhookPayloadSerializer` with an explicit field allow-list.

| Event | Actions | `data` fields |
|-------|---------|---------------|
| `vault_export` | `completed`, `failed` | `job_id`, `workspace_id`, `workspace_slug`, `trigger`, `status`, `size_bytes`, `created_at`, `started_at`, `finished_at`, `initiated_by_id`, `failure_reason` (code only) |
| `vault_backup` | `completed`, `failed`, `push_failed` | the `vault_export` fields plus `archive_id`, `destination_type`, `push_failure_reason` (code only), `schedule_state` |
| `vault_import` | `completed`, `failed` | `job_id`, `mode`, `target_workspace_id`, `status`, `created_at`, `finished_at`, `initiated_by_id`, `failure_reason`, `counts_summary` (`{entity: created}`) |

## Never present

These must never appear in a payload, and a contract test asserts it by walking every key and value:
- any URL or presigned URL
- `storage_key`, `object_key` or `key`
- `token`
- bucket name, endpoint URL or path prefix
- credentials
- passphrase, DEK, wrapped DEK or key reference
- the restore URL

`destination_type` (for example `s3`) is the only destination detail included.
