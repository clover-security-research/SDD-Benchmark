# Contract: `release.published` webhook event

Emitted exactly once per publish through the existing webhook pipeline (workspace webhooks with the release event enabled).

```json
{
  "event": "release",
  "action": "published",
  "webhook_id": "<uuid>",
  "workspace_id": "<uuid>",
  "data": {
    "id": "<uuid>", "name": "Web", "version": "3.8.0", "slug": "3-8-0",
    "published_at": "2027-03-22T08:00:00Z", "page_url": "https://…/changelog/3-8-0",
    "snapshot": { "sections": [ { "title": "New", "audiences": [], "entries": [ { "key": "…", "html": "…", "audiences": [] } ] } ] }
  },
  "activity": { "actor": { "id": "<uuid>", "display_name": "…" }, "field": "status", "new_value": "published" }
}
```
Includes audience tags (consumers are workspace-configured). Re-publishing edits does **not** re-emit.
