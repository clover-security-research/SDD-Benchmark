# Contract: authenticated JSON endpoints

Base: Discourse session auth, CSRF on non-GET. All return 404 when `data_explorer_dashboards_enabled` is off
or the caller cannot see the group's dashboard. `:group_name` is the group name as in `/g/:group_name/reports`.
Roles: **member**, **manager** (admin, owner or marked manager), **admin**. Errors use Discourse's standard
`{errors: [...]}`; validation errors on parameters include `{param: "<identifier>"}`.

| Method & path | Who | Purpose | Success |
|---|---|---|---|
| GET `/g/:group_name/reports/dashboard` | member | tiles, layout, results (viewer-filtered), `can_manage` | 200 |
| POST `/g/:group_name/reports/dashboard/tiles` | manager | add tile `{query_id, params, visualization, title, size}` | 201 + tile |
| PUT `…/tiles/:id` | manager | edit (needs `lock_version`) | 200 + tile / 409 stale |
| DELETE `…/tiles/:id` | manager | remove tile and dependents | 204 |
| PUT `…/tiles/order` | manager | `[{id, position, lock_version}]` | 200 `{applied, stale}` |
| POST `…/tiles/:id/refresh` | manager | refresh now; 1/min/tile | 202 / 429 |
| GET `…/tiles/picker` | manager | `{group_reports, other_reports}` with `available` | 200 |
| PUT `…/tiles/:id/embedding` | manager | `{allow_embedding}` | 200 |
| GET/POST `…/tiles/:id/share_links`, DELETE `…/share_links/:id` | manager | list (hint only), create `{expiry: 7\|30\|90\|never}` (returns URL once), revoke | 200/201/204 |
| GET `…/subscriptions` | member (own) / manager (all) | list | 200 |
| POST `…/subscriptions` | member (self only) / manager | create | 201 |
| PUT/DELETE `…/subscriptions/:id`, `…/recipients/:rid` | owner of entry / manager | edit, remove | 200/204 |
| POST `…/subscriptions/:id/recipients` | manager | add members/emails (limit enforced) | 201 / 422 |
| PUT/DELETE `/g/:group_name/reports/dashboard/managers/:user_id` | owner, admin | mark/unmark manager | 200/204 |
| GET `…/export` | manager | `<group>.dcdashboard.json` | 200 file |
| POST `…/import` `{file, dry_run, confirm}` | manager (own group), admin | dry run returns `{removed, added, missing_reports}`; confirm replaces | 200 / 422 |

Notes
- Members cannot create manager-style subscriptions; member requests that name other recipients are 403.
- Every read endpoint passes through `Dashboards::Access`; viewer-filtered results include `hidden_relations`
  placeholders, never objects the viewer cannot see.
- Tile payload: `{id, title, visualization, size, position, status, attention (manager only), refreshed_at,
  columns, rows (bounded preview), relations, colrender, lock_version}`. `public_id` and embed snippet are
  returned to managers only.
- Existing `/g/:group_name/reports` list routes and `/api/data-explorer/*` are unchanged.
