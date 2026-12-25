# Contract: Vault webhook event and admin notifications

## 1. Webhook: export completed (FR-014)

Sent through the existing webhook pipeline (`webhook_send_task`: HMAC `X-Plane-Signature`, pinned
connection, retries, `WebhookLog`) to every active webhook of the workspace with `vault = true`.
Sent when an export job reaches `completed` or `failed`, for manual and scheduled runs.

Headers: `X-Plane-Event: vault_export`, plus the pipeline's standard headers.

```json
{
  "event": "vault_export",
  "action": "completed",
  "webhook_id": "uuid",
  "workspace_id": "uuid",
  "data": {
    "job_id": "uuid",
    "workspace_id": "uuid",
    "trigger": "manual | scheduled",
    "initiated_by": "uuid | null",
    "status": "completed | failed",
    "failure_code": "",
    "started_at": "RFC 3339",
    "completed_at": "RFC 3339",
    "size_bytes": 0,
    "expires_at": "RFC 3339"
  }
}
```

The `data` object is built from exactly these fields. It MUST NOT contain a download link, a storage
location, a bucket or key, a destination address, credentials, a transfer secret, or key material
(FR-011, FR-012). A contract test asserts the payload's key set and scans the serialized body and the
resulting `WebhookLog` row for `http`, `vault/`, `X-Amz-` and `pvts_`.

## 2. Email to workspace admins

| Trigger | Recipients | Content |
|---|---|---|
| Scheduled backup delivery failed after the last attempt (FR-020) | Active admins of the workspace | Workspace name, run time, generic reason code text, statement that the platform copy is retained until its expiry, link to the Vault settings page |
| Destination suspended after repeated failures | Same | Same, plus how to re-enable |
| Scheduled export failed | Same | Workspace name, run time, generic reason |

Emails use the existing template and task conventions (`apps/api/templates/emails/`,
`plane/bgtasks/*_task.py`). They contain no links to archives, no storage locations, no destination
credentials, and no text received from the remote side (FR-025).

## 3. Generic reason codes shown to users

| Code | Text |
|---|---|
| `refused_by_policy` | The destination address is not allowed. |
| `unreachable` | The destination could not be reached. |
| `rejected` | The destination did not accept the upload. |
| `timeout` | The transfer took too long. |
| `too_large` | The transfer exceeded the size limit. |
