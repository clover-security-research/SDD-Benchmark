# Contract: Signed-in API

JSON, session authentication and CSRF as elsewhere. `G` = `/g/:group_name/reports`. Access names refer to [data-model.md](../data-model.md#access-rules).

## Common behaviour

| Situation | Response |
|---|---|
| Feature off, group unknown, dashboard unavailable, or requester fails `can_view?` | `404`, same body as a group report today |
| Viewer who is not a manager calls a manager action | `403` |
| Not an admin on an admin endpoint | `403`, as the plugin's admin endpoints do today |
| Invalid input | `422` with `errors`; parameter errors also carry `param_errors: { "days": "…" }` |
| `lock_version` or `layout_version` out of date | `409` with `error_type: "stale"` |
| Rate limit | `429` |

A tile or subscription id that belongs to another group's dashboard gives `404`.

## Existing endpoints

`GET G.json`, `GET G/:id.json`, `POST G/:id/run` and the `data-explorer` API keep their behaviour. The new fixed paths are declared before `G/:id`; report ids are numeric, so they cannot clash.

`group_show` gains `can_manage_report_dashboard` (members and admins, feature on).

## Dashboard and tiles

| Method and path | Who | Purpose |
|---|---|---|
| `GET G/dashboard` | `can_view?` | Dashboard with all tiles; never runs a report; records a visit |
| `PUT G/dashboard/layout` | manager | `{ layout_version, tile_ids }`; must list every tile exactly once |
| `GET G/dashboard/report-options` | manager | `{ group_reports, other_reports }`, each with `param_info` and `unusable_reason` (`current_user` or null) |
| `POST G/dashboard/preview` | manager who can open the report | Runs once and returns a result plus `suitability`; nothing is saved. 10 per minute per user |
| `POST G/dashboard/tiles` | manager | `201`; starts a first refresh |
| `GET G/dashboard/tiles/:id` | `can_view?` | One tile with all rows |
| `PUT G/dashboard/tiles/:id` | manager who can see the result | `title`, `params`, `visualization`, `size`, `lock_version`; `query_id` is refused |
| `DELETE G/dashboard/tiles/:id` | manager | `204` |
| `POST G/dashboard/tiles/:id/refresh` | manager | `202`; one per minute per tile across all managers |
| `GET G/dashboard/tiles/:id/result.csv` | `can_see_result?` | Stored result as CSV |

Create body:

```json
{
  "tile": {
    "query_id": 42,
    "title": "Backlog — last 2 weeks",
    "params": { "days": "14" },
    "visualization": "bar",
    "size": "2x1"
  },
  "share_with_group": false
}
```

`share_with_group: true` is accepted only from an admin (`403` otherwise) and calls the existing `AddQueryGroups` service.

Dashboard response:

```json
{
  "dashboard": {
    "layout_version": 7,
    "can_manage": true,
    "can_designate": false,
    "max_tiles": 24,
    "tiles": [
      {
        "id": 12,
        "position": 0,
        "size": "2x1",
        "state": "ready",
        "title": "Backlog — last 2 weeks",
        "visualization": "bar",
        "refreshed_at": "2027-01-25T08:12:00Z",
        "query_id": 42,
        "shared_with_group": true,
        "lock_version": 3,
        "params": { "days": "14" },
        "result": {
          "columns": ["priority", "tickets"],
          "colrender": {},
          "rows": [["high", 12]],
          "row_count": 1,
          "relations": {},
          "hidden_relations": {}
        }
      },
      { "id": 13, "position": 1, "size": "1x1", "state": "restricted" }
    ]
  }
}
```

- `result` has the shape `QueryResult` and the admin dashboard card already use. Table tiles carry at most 100 rows here.
- `shared_with_group`, `lock_version`, `params`, `embed_enabled` and error details are sent to managers only. `error_message` is sent to admins only.
- SQL is never included.

**Live update**: when a refresh finishes, MessageBus publishes `{ tile_id, refreshed_at }` on `/data-explorer/dashboard/:group_id` to the group and admins. Clients then request that tile. The message holds no results.

## Report managers

| Method and path | Who |
|---|---|
| `GET G/dashboard/managers` | manager |
| `PUT G/dashboard/managers/:user_id` | `can_designate?`; `422` if not a member |
| `DELETE G/dashboard/managers/:user_id` | `can_designate?`; `204` |

## Subscriptions

| Method and path | Who | Purpose |
|---|---|---|
| `GET G/dashboard/subscriptions` | `can_view?` | Own personal subscriptions; managers also get team subscriptions with recipients |
| `POST G/dashboard/subscriptions` | `can_view?` for `personal`; manager for `team` | `201` |
| `PUT G/dashboard/subscriptions/:id` | Its member, or a manager for `team` | Requires `lock_version` |
| `POST G/dashboard/subscriptions/:id/take-over` | manager | Makes the caller responsible |
| `DELETE G/dashboard/subscriptions/:id` | Its member, or a manager for `team` | `204` |
| `POST G/dashboard/subscriptions/:id/recipients` | manager, `team` only | `{ user_ids, emails }`, all or nothing |
| `DELETE G/dashboard/subscriptions/:id/recipients/:recipient_id` | manager, `team` only | `204`; ends the manage link |

```json
{
  "subscription": {
    "kind": "team",
    "tile_id": null,
    "frequency": "monthly",
    "weekday": null,
    "time": "09:00",
    "timezone": "Europe/Madrid",
    "format": "table_and_csv",
    "skip_when_empty": true,
    "user_ids": [7, 9],
    "emails": ["chair@board.example"]
  }
}
```

- A `personal` request that contains `user_ids` or `emails` is refused with `403` for non-managers and `422` for managers.
- Creating a subscription for a tile requires `can_see_result?`. Email recipients on a tile whose report is not shared with the group give `422`.
- Recipient entries show address or user, status and who added them. They never include the manage link.

## Sharing and embedding

| Method and path | Who | Purpose |
|---|---|---|
| `GET G/dashboard/tiles/:id/sharing` | manager who can see the result | Links and embed state |
| `POST G/dashboard/tiles/:id/share-links` | same | `{ expires_in_days: 7 \| 30 \| 90 \| null }`; omitted means 90. `201` with `url`, shown only this once |
| `DELETE G/dashboard/share-links/:id` | manager | Revokes; `204` |
| `PUT G/dashboard/tiles/:id/embed` | same | `{ enabled }`; returns `snippet` and `hosts` |
| `POST G/dashboard/tiles/:id/embed/replace` | same | New identifier; old snippets stop at once |

Creating a link or turning on embedding for a report not shared with the group gives `422`.

## Export and import

See [dashboard-file.md](./dashboard-file.md) for the format.

| Method and path | Who | Response |
|---|---|---|
| `GET G/dashboard/export` | manager | `{ filename, file, omitted_tiles, reports_without_sql }`; the client saves `file` |
| `POST G/dashboard/import/preview` | manager | `{ digest, tiles, replaced }`; writes nothing |
| `POST G/dashboard/import` | manager | `{ file, digest, layout_version, create_reports }`; the new dashboard |

- `file` is the file's text, at most 2 MB.
- Preview outcomes are `ready`, `only_visible_to_some` (matched, not shared with the group), `needs_admin`, and for admins `will_create` with the SQL. `replaced` counts the tiles, tile subscriptions, links and embeds that will go.
- `create_reports: true` is accepted only from admins.
- Any invalid tile gives `422` naming its position and title.

## Admin

Under `/admin/plugins/discourse-data-explorer`:

| Method and path | Purpose |
|---|---|
| `GET import-requests` | Pending requests with requester, group, waiting tiles, SQL and fingerprint, and any identical existing report |
| `POST import-requests/:id/approve` | `{ sql_fingerprint }`, or `{ query_id }` when the file had no SQL. `409` if already decided or the fingerprint differs |
| `POST import-requests/:id/reject` | `204` |

The existing query create, update and details endpoints gain `exportable_by_managers`. Details also gain `outside_audiences: { share_links, embeds, email_recipients }` for the warning in FR-044. Both are admin only.
