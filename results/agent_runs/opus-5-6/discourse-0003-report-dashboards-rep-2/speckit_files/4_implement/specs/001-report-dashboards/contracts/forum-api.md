# Contract: Forum API

JSON endpoints used by the group **Reports** tab and the admin pages. Session authenticated, with normal CSRF protection.

## Rules for every endpoint

- Feature or plugin off: **404**.
- Not a member of the group and not an admin: **404**, the same as an unknown group.
- Member without the needed role: **403**.
- `M` = member or admin. `R` = report manager or admin. `O` = group owner or admin. `A` = admin.
- Endpoints marked `v` take `version`. If it is out of date: **409** `{ "error_type": "stale_dashboard" }`. On success they return the new `version`.
- Validation errors: **422** `{ "errors": [...] }`, naming the parameter or tile.
- Tile, subscription and recipient ids are always looked up *within* the group in the path.

Paths are relative to `/g/:group_name/reports`. They must be declared before the existing `/:id` route.

## Dashboard and tiles

| Method and path | Role | Purpose |
|---|---|---|
| GET `/dashboard` | M | Dashboard with stored results. Never runs a report. |
| GET `/dashboard/tiles/:id/result` | M | All stored rows of one tile |
| GET `/dashboard/available` | R | `{ group_reports, other_reports }` with `param_info`; viewer-dependent reports have `usable: false` and a reason |
| POST `/dashboard/tiles` | R v | Add a tile; 201 |
| PUT `/dashboard/tiles/:id` | R v | Edit a tile, or take it over |
| DELETE `/dashboard/tiles/:id` | R v | Remove; 204 with the new version in `X-Dashboard-Version` |
| PUT `/dashboard/layout` | R v | `{ tiles: [{ id, size }] }` in order; must list every tile exactly once |
| POST `/dashboard/tiles/:id/refresh` | R | 202; at most once a minute per tile, else 429 |

**GET `/dashboard`**

```json
{
  "id": 5,
  "version": 12,
  "can_manage": true,
  "can_appoint_managers": false,
  "limits": { "max_tiles": 24 },
  "tiles": [
    {
      "id": 41, "size": "2x1", "state": "active",
      "title": "Ticket backlog by priority",
      "query_id": 7, "borrowed": false,
      "visualization": "bar", "shown_as": "bar",
      "refreshed_at": "2027-01-25T08:15:00Z", "refresh_failed": false,
      "result": {
        "columns": ["priority", "open"], "colrender": {}, "numeric_columns": [1],
        "rows": [["high", 14]], "row_count": 1, "truncated": false
      }
    },
    { "id": 42, "size": "1x1", "state": "hidden" }
  ],
  "relations": { "topic": [], "user": [] },
  "hidden_relations": {}
}
```

- `id` is null until the dashboard is first changed. It names the message channel `/data-explorer/group-dashboards/:id`, which tells an open page to load again.
- A tile the viewer cannot open contains **only** `id`, `size` and `state: "hidden"`.
- Table results contain at most 100 rows here; `row_count` gives the total. Charts contain all stored rows.
- `relations` is shared by all tiles and filtered for the viewer.
- `shown_as` differs from `visualization` when the result does not suit it.
- For managers only, tiles they can open also have `params`, `owner`, `error`, `fallback_reason`, `attention` and `outside_access` (`{ share_links, embed }`), and the dashboard has `email_only_recipient_count` and `stopped_access`.

**POST or PUT a tile**

```json
{ "version": 12, "query_id": 7, "params": { "days": "14" }, "visualization": "bar",
  "title": "Ticket backlog by priority", "size": "2x1", "confirm_end_outside_access": false }
```

Changing `query_id` on a tile with live links or an embed returns **422** `{ "error_type": "ends_outside_access" }` unless confirmed. A `query_id` the manager cannot open gives the same error as one that does not exist.

## Managers

| Method and path | Role | Purpose |
|---|---|---|
| GET `/managers` | O | Owners and marked managers, and who appointed them |
| POST `/managers` | O | `{ username }`; must be a member; 201 |
| DELETE `/managers/:user_id` | O | 204 |

## Sharing

| Method and path | Role | Purpose |
|---|---|---|
| GET `/dashboard/tiles/:id/sharing` | R | Links with creator, expiry, state and views; embed state and snippet; `unavailable_reason` |
| POST `/dashboard/tiles/:id/share-links` | R | `{ expires_in_days: 7, 30, 90 or null, replaces_id }`; 201 with `url`, **returned only this once**. `replaces_id` revokes a stopped link as it is replaced. |
| DELETE `/dashboard/tiles/:id/share-links/:link_id` | R | Revoke; 204 |
| PUT `/dashboard/tiles/:id/embed` | R | Turn on; returns `snippet`; 422 if no hosts are listed |
| POST `/dashboard/tiles/:id/embed/reset` | R | New secret; also how another manager takes over |
| DELETE `/dashboard/tiles/:id/embed` | R | Turn off; 204 |

Creating links or embeds for a borrowed, waiting or unavailable tile: 422 with the reason. Omitting `expires_in_days` means 90; `null` means never.

## Subscriptions

| Method and path | Role | Purpose |
|---|---|---|
| GET `/subscriptions` | M | Own subscriptions; managers also get team ones |
| POST `/subscriptions` | M, or R for team | 201 |
| PUT, DELETE `/subscriptions/:id` | creator, or R for team | |
| GET `/subscriptions/:id/recipients` | R | Everyone, their state, and who added them |
| POST `/subscriptions/:id/recipients` | R | `{ usernames: [], emails: [] }`; all or nothing |
| DELETE `/subscriptions/:id/recipients/:recipient_id` | R | `{ remove_added: true }` also removes colleagues they added |
| POST `/subscriptions/:id/take-over` | R | `{ recipient_ids: [] }` as reviewed; 409 if the list changed |

```json
{ "tile_id": null, "kind": "team", "frequency": "weekly", "day_of_week": 1,
  "local_time": "08:30", "timezone": "Europe/Madrid", "format": "table_csv", "skip_empty": true,
  "usernames": ["tomas"], "emails": ["board@example.org"] }
```

- `kind: "personal"` ignores `usernames` and `emails`.
- CSV formats need `csv` in the site's authorized extensions when there are member recipients.
- Personal subscriptions are never listed for other people, managers included.
- Manage links are never returned here.

## Export and import

| Method and path | Role | Purpose |
|---|---|---|
| GET `/dashboard/export/preview` | R | Tiles included and left out. Tiles the exporter cannot open are listed by position only. |
| POST `/dashboard/export` | R | The [file](./dashboard-file.md) as a download; recorded in the log |
| POST `/dashboard/import/preview` | R | Changes nothing. `{ digest, version, adding, replacing, ending, waiting, new_reports }` |
| POST `/dashboard/import` | R v | File plus `digest`; 422 if the file differs from the preview |

`waiting` lists tile titles that need approval and never says whether a matching report exists. `new_reports`, with SQL, is included for admins only.

## Admin review

Under `/admin/plugins/discourse-data-explorer/pending-reports`. Role `A` throughout; moderators get 404.

| Method and path | Purpose |
|---|---|
| GET `/` | Waiting reports grouped by import: name, full SQL, parameters, requester, group, tiles, `digest`, `matches_existing` |
| POST `/:id/approve` | `{ digest }`; 409 if it does not match |
| POST `/:id/reject` | |
| POST `/imports/:import_id/approve` | `{ digests: { id: digest } }`, covering every waiting report; all or nothing |
| POST `/imports/:import_id/reject` | |

## Changes to existing endpoints

- `GET /admin/plugins/discourse-data-explorer/queries/:id` adds `outside_access_groups: ["support"]` for admins.
- `GET /g/:group_name.json` adds `can_manage_report_dashboard` for members and admins.
- `GET /g/:group_name/reports.json` does not change.

## Live updates

MessageBus channel `/data-explorer/group-dashboards/:dashboard_id`, limited to the group and admins. Payload: `{ "tile_id": 41, "refreshed_at": "..." }`. It never contains titles, results or errors.
