# Contract: Programmatic API (v1) and `release.published` webhook

## API v1 for build pipelines (FR-082)

Base: `/api/v1/workspaces/{slug}/` — existing `X-Api-Key` personal token authentication and API-key rate limit.

The token acts with exactly the rights of its user. The same access module as the app API is used: feature switch, workspace Member/Admin role, release-level rights and the "may view the work item" rule (FR-009).

| Method & path | Who | Notes |
|---|---|---|
| `GET releases/` | Member, Admin | id, name, version, status, target date, owner |
| `POST releases/` | Member, Admin | Body `name`, `version`, `target_date`. Token user becomes owner. `201`. |
| `GET releases/{release_id}/` | Member, Admin | Same item-visibility rule as the app API |
| `POST releases/{release_id}/items/` | owner, editor, workspace admin | Body `work_items`: up to 500 identifiers (`PROJ-123`) or ids. Response `{ "added": [...], "already_in_release": [...], "not_found": [...] }`; `not_found` gives no reason. `409` when published or archived. Adding to an approved/scheduled release returns it to review (FR-035). |

Not offered through v1 in this feature: submit, approve, schedule, publish, settings, secrets.

Errors follow the existing v1 shape: `400`, `401` (bad token), `403`, `404`, `409`, `429`.

## Webhook `release.published` (FR-043)

Sent to the workspace's own webhooks that have the new **Releases** event enabled, once per release, when it is published. Not sent for previews, edits, re-renders or name fixes.

Headers follow existing deliveries (`X-Plane-Event: release`, signature with the webhook secret).

```json
{
  "event": "release",
  "action": "published",
  "webhook_id": "…",
  "workspace_id": "…",
  "data": {
    "id": "…",
    "name": "Web 3.8.0",
    "version": "3.8.0",
    "url": "https://<space-host>/<workspace_slug>/changelog/3.8.0",
    "published_at": "2027-03-22T08:00:00Z",
    "review_skipped": false,
    "sections": [
      { "name": "New", "entries": [ { "id": "…", "title": "…", "note_html": "…" } ] }
    ]
  }
}
```

`sections` contains public (untargeted) content only. A release with no public content is delivered with `url: null` and empty `sections`.
