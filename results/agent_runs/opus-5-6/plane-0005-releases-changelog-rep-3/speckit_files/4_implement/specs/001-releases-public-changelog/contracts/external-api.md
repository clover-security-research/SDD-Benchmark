# Contract: Public API for CI, and Webhook

## Public API (`/api/v1/workspaces/{slug}/`)

Authentication and rate limits are those of the existing API (`X-API-Key`). Rights are those of the token's user, applied by the same functions as the app. Documented with drf-spectacular like the other v1 endpoints.

| Method and path | Notes |
|---|---|
| `GET releases/` | `status` and `project` filters, cursor pagination, FR-015 filtering |
| `POST releases/` | `name`, `version`, `target_date` |
| `GET releases/{id}/` | |
| `PATCH releases/{id}/` | `name`, `version`, `target_date` |
| `POST releases/{id}/items/` | `{"identifiers": ["WEB-12", "https://…"], "confirm": false}`, at most 500 |

Response of `items/`: `added` (identifiers), `unresolved` (each with `not_found_or_unavailable`), `duplicate_count`, `already_added_count`. Valid lines are added even when others fail.

A change that would return an approved or scheduled release to draft needs `confirm: true`, otherwise 409 `confirmation_required`.

Submitting, approving, scheduling, publishing and settings are not offered. `status` in a body is ignored.

The existing work-item endpoints read and write `release_note_html`, with the same sanitizing and limit as the app.

## Webhook: `release.published`

Sent once per release and webhook, at first publication, to webhooks with `release` turned on. Signature and headers are those of existing webhooks.

```json
{
  "event": "release.published",
  "action": "published",
  "webhook_id": "uuid", "workspace_id": "uuid", "workspace_slug": "acme",
  "data": {
    "id": "uuid", "delivery_id": "uuid",
    "name": "Web", "version": "3.8.0",
    "url": "https://…/changelog/3-8-0",
    "published_at": "2027-03-22T08:00:00Z",
    "published_without_review": false,
    "is_targeted": false, "audiences": [],
    "intro_html": "",
    "sections": [{ "name": "New", "is_targeted": false, "audiences": [],
      "entries": [{ "id": "uuid", "title": "…", "html": "…",
                    "is_targeted": true, "audiences": ["enterprise"] }] }]
  },
  "activity": null
}
```

- `url` is `null` when the release has no public content.
- An entry is restricted if it, its section or the release is targeted. Receivers must check all three.
- `delivery_id` is the same on every retry, so receivers can ignore repeats.
- Webhook logs contain this payload, as for existing events, and are visible to workspace admins only.
