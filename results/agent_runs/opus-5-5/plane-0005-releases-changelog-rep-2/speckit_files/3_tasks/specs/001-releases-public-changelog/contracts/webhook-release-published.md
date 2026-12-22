# Contract: Webhook event `release.published`

Delivered by the existing webhook pipeline (`apps/api/plane/bgtasks/webhook_task.py`: signing with the webhook's `secret_key`, `X-Plane-Signature`, retries, `WebhookLog`) to every active workspace webhook with the new `release` toggle on.

- Sent **once** per release, on the first publish (`ReleasePublication.kind = initial`). Edits, renames, re-renders and archive do not emit (FR-008, FR-022).
- Sent in the transaction's `on_commit`, after the snapshot is `live` — never before the publish time (embargo).

Headers (existing convention): `X-Plane-Event: release`, `X-Plane-Delivery: <uuid>`, `X-Plane-Signature: <hmac-sha256>`.

Body:

```json
{
  "event": "release",
  "action": "published",
  "webhook_id": "uuid",
  "workspace_id": "uuid",
  "workspace_slug": "acme",
  "data": {
    "id": "uuid",
    "name": "Web",
    "version": "3.8.0",
    "version_slug": "3.8.0",
    "published_at": "2027-03-22T08:00:00Z",
    "published_without_approval": false,
    "trigger": "scheduled",
    "url": "https://<space-host>/acme/changelog/3.8.0",
    "audience_ids": [],
    "snapshot": {"revision": 3, "sections": [{"name": "New", "audience_ids": [],
                 "entries": [{"id": "uuid", "title": "…", "html": "<p>…</p>", "audience_ids": []}]}]}
  },
  "activity": {"actor": {"id": "uuid", "display_name": "…"} }
}
```

`activity.actor` is `null` for scheduled publishes. The snapshot is the sanitized one; targeted nodes are included with their `audience_ids` because webhook receivers belong to the workspace, but live work-item data (identifiers, assignees, project names) is never included.
