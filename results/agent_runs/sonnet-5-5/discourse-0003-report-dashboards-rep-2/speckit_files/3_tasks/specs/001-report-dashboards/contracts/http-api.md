# HTTP contracts (authenticated, JSON)

Base: `/g/:group_name/reports/dashboard...` and `/data-explorer/...`. All return 404 when the setting is off, the group has no reports (managers/admins excepted), or the viewer is not a member. Mutations are POST/PUT/PATCH/DELETE with CSRF.

| Method & path | Who | Success | Notes |
|---|---|---|---|
| GET `/g/:g/reports/dashboard.json` | member | 200 `{tiles:[...], can_manage}` | tiles carry `result` only if entitled, else `placeholder: true`; includes `refreshed_at`, `state`; never runs a report |
| POST `/g/:g/reports/dashboard/tiles` | manager | 201 tile | 422 names the bad parameter; 422 on cap; queues refresh |
| PUT `/g/:g/reports/dashboard/tiles/:id` | manager | 200 tile | editor becomes owner |
| DELETE `/g/:g/reports/dashboard/tiles/:id` | manager | 204 | ends links/embeds/subscriptions |
| PUT `/g/:g/reports/dashboard/layout` | manager | 204 | `{tile_ids:[...]}` full ordering |
| POST `.../tiles/:id/refresh` | manager | 204 | 429 "try again shortly" within 1 min |
| GET `/g/:g/reports/dashboard/report_options` | manager | 200 `{this_group:[], other:[]}` | picker sections |
| PUT/DELETE `/g/:g/reports/managers/:user_id` | owner/admin | 204 | logged |
| GET/POST `/g/:g/reports/subscriptions` | member (own) / manager (any) | 200 / 201 | manager may include `emails[]`, `user_ids[]` |
| PATCH/DELETE `.../subscriptions/:id` | creator, manager, admin | 200 / 204 | logged |
| GET/POST/DELETE `.../tiles/:id/share_links[/:link_id]` | manager | 200 / 201 `{url}` (url only on create) / 204 | expiry `7|30|90|never` |
| PUT `.../tiles/:id/embedding` | manager | 200 `{snippet?}` | `allow` + `confirm:true` required to enable |
| GET `/g/:g/reports/dashboard/export` | manager/admin | 200 file `<group>.dcdashboard.json` | see dashboard-export-v1.md |
| POST `.../dashboard/import/preview` | manager/admin | 200 `{add, remove, blocked, warnings, digest}` | no writes |
| POST `.../dashboard/import` | manager/admin | 200 | requires `confirm:true` and the preview `digest`; 422 names failing tile |

Errors use Discourse standard `{errors:[...]}`; 403 for lacking role, 404 for invisible resources.
Rate limits: refresh 1/min/tile; subscription creation and import via `RateLimiter`.
