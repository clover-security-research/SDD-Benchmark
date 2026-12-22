# Contract: `release.published` webhook event

- **Delivery**: through the existing workspace webhook pipeline (`plane/bgtasks/webhook_task.py`): HMAC-SHA256 `X-Plane-Signature`, SSRF-pinned delivery and the existing retry policy.
- **Who receives it**: active workspace webhooks with `release = true`.
- **How often**: exactly once per release, at its first publish (FR-023, FR-024). Re-renders, renames and archives do not fire it.

## Headers

```text
X-Plane-Event: release
X-Plane-Delivery: <uuid>          # stable per (webhook, publication); retries reuse it
X-Plane-Signature: <hex hmac>
```

## Body

```json
{
  "event": "release",
  "action": "published",
  "webhook_id": "<uuid>",
  "workspace_id": "<uuid>",
  "data": {
    "id": "<release uuid>",
    "name": "Web",
    "version": "3.8.0",
    "slug": "3.8.0",
    "published_at": "2027-03-22T08:00:00Z",
    "skipped_review": false,
    "url": "https://plane.example.com/spaces/acme/changelog/3.8.0",
    "audiences": [],
    "sections": [
      {"name": "New", "intro_html": "…", "audiences": [],
       "items": [{"work_item_id": "<uuid>", "identifier": "WEB-1412", "note_html": "…", "audiences": ["enterprise"]}]}
    ]
  },
  "activity": {"actor": {"id": "<uuid>", "display_name": "…"} }
}
```

- **Audience keys** are included because the receiver is configured by the workspace itself. Receivers must apply their own filtering before re-publishing content.
- **Ordering**: the event is never sent before the status change to `published` has committed (embargo, FR-029).
