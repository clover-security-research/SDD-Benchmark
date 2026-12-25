# Contract: `release.published` webhook

Delivered once per publish through the existing `webhook_task` pipeline to workspace webhooks that subscribe to the new `release` event type. Not re-sent on re-render (guarded by `announced_at`).

```json
{
  "event": "release",
  "action": "published",
  "webhook_id": "uuid",
  "workspace_id": "uuid",
  "data": {
    "id": "uuid", "name": "Web", "version": "3.8.0", "version_slug": "3-8-0",
    "published_at": "2027-03-22T08:00:00Z", "item_count": 46,
    "public_url": "https://<host>/<slug>/changelog/3-8-0"
  },
  "activity": { "actor": { "id": "uuid", "display_name": "..." }, "field": "status" }
}
```
The payload excludes audience-targeted content and notes.
