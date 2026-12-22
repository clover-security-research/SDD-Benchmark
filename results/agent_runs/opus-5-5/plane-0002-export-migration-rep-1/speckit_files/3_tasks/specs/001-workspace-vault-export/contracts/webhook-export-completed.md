# Contract: `export.completed` webhook event

**Feature**: `001-workspace-vault-export` | Requirement: FR-014 | Rationale: [../research.md](../research.md) R18

Delivered by the existing `webhook_send_task` (pinned egress, `X-Plane-Signature` HMAC with the webhook's secret) to every **active** webhook of the workspace with `vault_export = true`. Sent once per job reaching `completed` (manual or scheduled). Failed jobs do not emit this event in v1.

Headers: same as existing webhooks, with `X-Plane-Event: export`.

Body (exact key set — a unit test asserts no additional keys):

```json
{
  "event": "export",
  "action": "completed",
  "webhook_id": "uuid",
  "workspace_id": "uuid",
  "data": {
    "job_id": "uuid",
    "workspace": {"id": "uuid", "slug": "acme"},
    "initiated_by": "uuid | null",
    "trigger": "manual | scheduled",
    "status": "completed",
    "started_at": "2026-11-22T02:00:03Z",
    "finished_at": "2026-11-22T02:14:41Z",
    "size_bytes": 1834423311
  }
}
```

MUST NOT contain: storage object keys or bucket names, download/presigned URLs, destination endpoints or credentials, transfer-secret material, key ids. SIEM correlation uses `job_id` with the Vault audit events.
