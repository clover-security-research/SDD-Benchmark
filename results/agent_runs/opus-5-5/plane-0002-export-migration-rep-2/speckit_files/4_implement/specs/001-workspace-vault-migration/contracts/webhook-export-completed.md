# Contract: `export.completed` webhook (FR-015, D4)

Delivered through the existing `webhook_send_task` (`apps/api/plane/bgtasks/webhook_task.py`) to active `Webhook`
rows of the workspace with `vault_export = true`. Same headers, HMAC signature, retry and pinned
SSRF-safe transport as other Plane webhooks.

Headers: `X-Plane-Event: export` (plus the standard delivery/signature headers).

Body (exactly these keys; a test asserts the key set and that no value matches a URL, storage key or
`X-Amz-`/`X-Goog-` pattern):

```json
{
  "event": "export",
  "action": "completed | failed",
  "webhook_id": "uuid",
  "workspace_id": "uuid",
  "workspace_slug": "string",
  "data": {
    "id": "uuid",
    "kind": "manual | scheduled",
    "status": "completed | failed",
    "actor_id": "uuid | null",
    "created_at": "iso8601",
    "started_at": "iso8601",
    "completed_at": "iso8601",
    "size_bytes": 123456789,
    "checksum_sha256": "hex"
  },
  "activity": {"actor": {"id": "uuid"}}
}
```

Sent on both terminal states. `action` and `data.status` are both `completed` or both `failed`. `size_bytes`/`checksum_sha256` are null
on failure. Never contains: storage key, bucket, download link, destination details or credentials, passphrase,
error stack traces.
