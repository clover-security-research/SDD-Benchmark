# Contract: Vault webhook events

Sent only to active webhooks of the workspace with `vault_export` enabled. It is off by default and is not switched on by the "all events" option. Signing, headers, retries and logging follow the existing webhook mechanism (`apps/api/plane/bgtasks/webhook_task.py`).

`X-Plane-Event: vault_export`

```json
{
  "event": "vault_export",
  "action": "completed",
  "webhook_id": "…",
  "workspace_id": "…",
  "workspace_slug": "acme",
  "data": {
    "id": "…",
    "trigger": "scheduled",
    "status": "completed",
    "initiated_by": "…",
    "schedule": "…",
    "size_bytes": 104857600,
    "created_at": "…",
    "started_at": "…",
    "finished_at": "…",
    "expires_at": "…"
  },
  "activity": null
}
```

- `action` is `completed` or `failed`. A failed event adds `failure_code` and has null `size_bytes` and `expires_at`.
- `initiated_by` is a user id, or null for scheduled runs.
- The payload is built from this fixed list, not from a model serializer. It never contains links, storage locations, keys, or destination details.
- Imports send no events.
