# Contract: HTTP endpoints

**Feature**: `001-report-dashboards` | **Data model**: [../data-model.md](../data-model.md)

All routes are added to `plugins/discourse-data-explorer/config/routes.rb` inside `Discourse::Application.routes.draw`.

Every controller declares `requires_plugin PLUGIN_NAME` and checks `SiteSetting.data_explorer_dashboards_enabled`. When the setting is off, every route responds `404`, the same response as an unknown route (FR-001).

## Conventions

- **Group endpoints** (`/g/:group_name/reports/dashboard...`) are JSON (XHR) and need a logged-in user. They follow the existing `group_reports_*` behavior: if the group does not exist, or the user is not a member and not an admin, the response is `404` (FR-002, US2 AS2). A manager-only action called by a plain member also returns `403` (`Discourse::InvalidAccess`), but only after the member has passed the visibility check.
- **Mutations** use POST, PUT or DELETE and need the CSRF token, as everywhere else in Discourse.
- **Success codes** follow `CLAUDE.md`:
  - `201` with the resource when something is created.
  - `200` with the resource when the client needs the updated data.
  - `204 No Content` for deletes and for actions that return nothing.
- **Validation errors** are `422`, shaped `{ "errors": [..], "error_type": "invalid_parameters", "details": { ... } }` (from `render_json_error`). Tile parameter errors add `details.params: { "<identifier>": "<message>" }`.
- **Rate limits** are `429`, shaped `{ "errors": [..], "extras": { "wait_seconds": N } }` (core `RateLimiter::LimitExceeded`).
- **Ids**: tile, link, subscription and recipient ids appear only on authenticated group endpoints. Public URLs carry only opaque tokens or keys.

## Serialized shapes

### `Tile`

```json
{
  "id": 42,
  "title": "Backlog — last 2 weeks",
  "visualization": "bar_chart",
  "size": "2x1",
  "position": 0,
  "status": "active",
  "availability": "available",
  "report": { "id": 17, "name": "Ticket backlog by priority" },
  "params": { "days": "14" },
  "result": {
    "refreshed_at": "2026-12-12T10:15:00Z",
    "columns": ["priority", "count"],
    "rows": [["high", "12"]],
    "row_count": 3,
    "total_row_count": 3,
    "truncated": false,
    "relations": {},
    "colrender": {},
    "hidden_relations": {}
  },
  "can_manage": true,
  "manager": {
    "refresh_user": { "id": 5, "username": "maya" },
    "last_error": null,
    "embed_enabled": false,
    "share_link_count": 1,
    "next_manual_refresh_at": null
  }
}
```

- `availability` is one of `available`, `unavailable` or `waiting_first_refresh`. `status` holds the stored state ([data-model.md#tile-states](../data-model.md#tile-states)).
- `result` is `null` when the tile is unavailable, pending, rejected, or still waiting for its first refresh. `rows` holds at most 100 entries. `relations` is resolved with the viewer's guardian ([R5](../research.md#r5-related-object-cards-on-stored-results-fr-009-d2)).
- The `manager` object is present only when `can_manage` is true. `last_error` is never sent to non-managers.
- `report` is `null` for tiles that are pending or rejected. Those tiles carry `pending_report_name` instead.

### `Dashboard`

```json
{
  "group": { "id": 3, "name": "support" },
  "layout_version": 7,
  "max_tiles": 24,
  "can_manage": true,
  "can_designate_managers": true,
  "tiles": [/* Tile */]
}
```

---

## Group dashboard (members, managers, admins)

| Method & path | Who | Purpose | Success | Notes |
|---|---|---|---|---|
| `GET /g/:group_name/reports/dashboard.json` | member, admin | Load the dashboard and all tiles with their stored results. | `200` Dashboard | Never runs a report (FR-012). Returns `{ "tiles": [] }` with `layout_version: 0` if no dashboard exists yet. |
| `GET /g/:group_name/reports/dashboard/available-reports.json` | manager | The **Add tile** picker. | `200` `{ reports: [{ id, name, description, params: [Parameter#to_hash] }] }` | Lists only `Query.for_group(group)` and excludes reports that declare internal params (FR-007, [R4](../research.md#r4-refresh-identity-and-reports-that-use-current_user_id)). |
| `POST /g/:group_name/reports/dashboard/report-requests` | manager | **Request a report for this group** (D1). | `204` | Body `{ description }`, 10–2000 characters. Sends a PM from the system user to the `admins` group. Rate limited to 3 per day per user per group. |
| `POST /g/:group_name/reports/dashboard/tiles` | manager | Add a tile. | `201` Tile | Body `{ query_id, title, visualization, size, params }`. Returns `422` for invalid params (with per-identifier details), for a report that is not shared, or when the tile limit is reached (message: "This dashboard already has the maximum of %{count} tiles"). Enqueues the first refresh. |
| `PUT /g/:group_name/reports/dashboard/tiles/:id` | manager | Edit a tile. | `200` Tile | Same body; every field is optional. The editor becomes `refresh_user` (FR-016). Changing params or the query enqueues a refresh. |
| `DELETE /g/:group_name/reports/dashboard/tiles/:id` | manager | Remove a tile. | `204` | Cascades as described in [data-model.md#lifecycle-and-cleanup](../data-model.md#lifecycle-and-cleanup). |
| `PUT /g/:group_name/reports/dashboard/layout` | manager | Save the order and sizes. | `200` `{ layout_version }` | Body `{ tiles: [{ id, position, size }] }` must list every tile exactly once. Last save wins (spec edge case). Returns `422` if the list does not match. |
| `POST /g/:group_name/reports/dashboard/tiles/:id/refresh` | manager | **Refresh now**. | `202` `{ next_manual_refresh_at }` | Enqueues the refresh job. Returns `429` with `wait_seconds` within one minute of the last refresh on the same tile (FR-015, US1 AS6). |
| `GET /g/:group_name/reports/dashboard/tiles/:id.csv` | member, admin | Download a tile's stored result as CSV. | `200 text/csv` | Uses the stored rows. Never runs the report. |

### Report managers (US8)

| Method & path | Who | Purpose | Success |
|---|---|---|---|
| `GET /g/:group_name/reports/managers.json` | member, admin | List effective managers: owners, flagged `owner: true`, plus designated users. | `200` `{ managers: [{ user: BasicUser, owner, designated_by }] }` |
| `POST /g/:group_name/reports/managers` | owner, admin | Body `{ username }`. The user must be a member. | `201` |
| `DELETE /g/:group_name/reports/managers/:username` | owner, admin | Remove the designation. Owners cannot be removed this way. | `204` |

A non-owner manager gets `403` on POST and DELETE (US8 AS2).

### Sharing panel (US5, US6)

| Method & path | Who | Purpose | Success |
|---|---|---|---|
| `GET /g/:group_name/reports/dashboard/tiles/:id/sharing.json` | manager | List active links (`{ id, url, created_by, expires_at, views_count, created_at }`) and embed state (`{ embed_enabled, embed_url, snippet, embedding_available }`). | `200` |
| `POST /g/:group_name/reports/dashboard/tiles/:id/share-links` | manager | Body `{ expires_in: "7" \| "30" \| "90" \| "never" }`, default `"90"`. | `201` `{ id, url, expires_at, ... }` |
| `DELETE /g/:group_name/reports/dashboard/tiles/:id/share-links/:link_id` | manager | Revoke a link. | `204` |
| `PUT /g/:group_name/reports/dashboard/tiles/:id/embedding` | manager | Body `{ enabled: bool }`. Returns `422` with "An admin must allow a host for report embedding first" when `data_explorer_dashboards_embed_hosts` is empty (US6 AS2). | `200` embed state |
| `POST /g/:group_name/reports/dashboard/tiles/:id/embedding/regenerate` | manager | Issue a new `embed_key`, which stops old snippets from working (FR-033). | `200` embed state |

The `snippet` is `<iframe src="{base_url}/reports/embed/tiles/{embed_key}" width="100%" height="{h}" frameborder="0" loading="lazy"></iframe>`. `embed_key` is URL-safe, and the snippet is HTML-escaped on render.

### Subscriptions — authenticated (US3, US4)

| Method & path | Who | Purpose | Success |
|---|---|---|---|
| `GET /g/:group_name/reports/dashboard/subscriptions.json` | member, admin | Members see their own `self` subscriptions and any `team` subscriptions they receive. Managers see every subscription on the dashboard, with all recipients, including colleague additions and paused or bounced state (FR-024). | `200` |
| `POST /g/:group_name/reports/dashboard/subscriptions` | member (`kind: self`), manager (`kind: team`) | Body `{ kind, tile_id?, name?, frequency, time_of_day: "HH:MM", day_of_week?, timezone, skip_when_empty, format, allow_colleague_additions?, member_usernames?: [], emails?: [] }`. Members may not send `emails`, `member_usernames` or `kind: team` (`403`, US3 AS6). Returns `422` if `emails` exceeds the outside-recipient limit (US4 AS1). The response includes `next_delivery_at` for display in the chosen timezone. | `201` |
| `PUT /g/:group_name/reports/dashboard/subscriptions/:id` | owner of a self subscription, manager | Update the schedule or format. A manager may also add or remove recipients, and may take over a team subscription with `{ take_over: true }`, which makes them the owner (US4 AS9). | `200` |
| `DELETE /g/:group_name/reports/dashboard/subscriptions/:id` | owner of a self subscription, manager | Delete the subscription. | `204` |
| `DELETE /g/:group_name/reports/dashboard/subscriptions/:id/recipients/:recipient_id` | manager | Remove a recipient, for example a colleague addition (FR-024). | `204` |

### Export and import (US7)

| Method & path | Who | Purpose | Success |
|---|---|---|---|
| `GET /g/:group_name/reports/dashboard/export.json` | manager | Download the dashboard file. The response has `Content-Disposition: attachment; filename="<group>.dcdashboard.json"`. | `200` [dcdashboard file](./dcdashboard-file.md) |
| `POST /g/:group_name/reports/dashboard/import/preview` | manager | Multipart `file`. Validates and resolves without writing anything. | `200` `{ valid, tiles: [{ index, title, resolution: "attach" \| "pending_approval" \| "admin_create", query_id?, errors: [] }], replaces_tile_count, affected: { share_links, subscriptions, embeds } }` |
| `POST /g/:group_name/reports/dashboard/import` | manager | Multipart `file` plus `confirm=true`. All-or-nothing (FR-040). | `200` Dashboard, or `422` `{ errors, details: { tiles: [{ index, title, message }] } }` |

Files over `data_explorer_dashboards_max_import_bytes` get `413`. A file that fails to parse, has an unknown version or contains extra fields gets `422`, and nothing changes.

---

## Public surfaces (anonymous; server-rendered HTML)

These controllers skip `check_xhr`, `preload_json`, `redirect_to_login_if_required` and `redirect_to_profile_if_required`. They render only stored data, and responses carry `Cache-Control: private, no-store` and `X-Robots-Tag: noindex, nofollow`.

### Share links (US5)

| Method & path | Behavior |
|---|---|
| `GET /reports/share/:token` | When the link is serving ([data-model.md#sharelink](../data-model.md#sharelink--data_explorer_dashboard_share_links)), returns `200` HTML (`no_ember` layout) with the title, the stored result (first 100 rows or the visualization), "Refreshed N min ago" and **Download CSV**, and increments `views_count`. Otherwise returns `404` with the generic "This link is no longer available" page. Unknown, expired, revoked and ineligible links all produce the same response. Rate limited per IP; over the limit, the response is `429` with the same page (FR-030). Responses send `X-Frame-Options: DENY`. |
| `GET /reports/share/:token.csv` | Same checks. Returns `200 text/csv` with `Content-Disposition: attachment; filename="<tile-slug>-<date>.csv"`. Does not increment the view count. |

### Intranet embeds (US6)

| Method & path | Behavior |
|---|---|
| `GET /reports/embed/tiles/:embed_key[?scheme=dark]` | Serves the tile only when all of these hold: dashboards are enabled, the tile has `embed_enabled`, the `Referer` host is in `data_explorer_dashboards_embed_hosts`, `Sec-Fetch-Dest` is `iframe` (when the header is present), and the tile is publicly eligible. Then it returns `200` HTML using the plugin embed layout. `X-Frame-Options` is removed, and the response sets `Content-Security-Policy: …; frame-ancestors <each allowed host as https:// and http://>` ([R8](../research.md#r8-intranet-embeds-and-framing-fr-031fr-035-d5)). Otherwise it returns `404` with an empty, no-data page and `frame-ancestors 'none'`. Shows **Open in Discourse** linking to `/g/:group_name/reports` when the request carries a session for a member or admin. |

### Manage pages (US4; FR-022–FR-025)

| Method & path | Behavior |
|---|---|
| `GET /reports/subscriptions/manage/:token` | Has **no side effects** (US4 AS4). If the token is valid, returns `200` HTML (`no_ember` layout) showing the subscription name, a human-readable schedule in its timezone, and this recipient's own format, delivery time, paused state and address (masked for email recipients). Other recipients' details never appear. The page offers forms with a CSRF token for each action. An unknown token gets `404` with "You are unsubscribed or this link is no longer valid". |
| `POST /reports/subscriptions/manage/:token/pause` and `/resume` | Pause or resume this recipient. Redirects back to the manage page (`303`). |
| `POST /reports/subscriptions/manage/:token/settings` | Body `format`, `time_of_day` ("HH:MM" or blank to use the subscription's time). Changes only this recipient's row (FR-025, D8) and recomputes their `next_delivery_at`. Returns `303`. |
| `POST /reports/subscriptions/manage/:token/unsubscribe` | Destroys the recipient row and renders "You are unsubscribed". This endpoint is also the RFC 8058 `List-Unsubscribe-Post` target: one-click POSTs carrying `List-Unsubscribe=One-Click` skip the CSRF check, as core `EmailController#unsubscribe` does. GET is never accepted. |
| `POST /reports/subscriptions/manage/:token/colleagues` | Body `email`. Allowed only when the subscription is `team`, `allow_colleague_additions` is set, the owner is still eligible, and the subscription is below the outside-recipient limit (FR-024, D4). Creates a recipient with `added_via: colleague`, emails the colleague a notice containing their own manage link, and writes a group history entry. Over the limit, the page shows "This subscription has reached its limit of outside recipients" (US4 AS6). Rate limited to 5 per hour per token. |

Every manage-page POST validates the token again, and every manage-page response sends `X-Frame-Options: DENY`.

---

## Email and PM content (FR-019)

| Element | Content |
|---|---|
| From | The system user for PMs. The site's notification email address for email-only recipients. |
| Subject / PM title | `[<site title>] <dashboard or tile title> — <date in the subscription timezone>`, from the translatable key `data_explorer.dashboards.subscription.subject` with placeholders. |
| Body | For each delivered tile, in dashboard order: the title, a table of the first 100 rows (charts are shown as tables), "Showing 100 of N rows" when the result is truncated, and "Refreshed N min ago". Ineligible tiles are left out silently (FR-021). |
| Attachment | A CSV per tile when the format is `csv` or `table_and_csv`. For PMs, it is an upload (requires `csv` in `authorized_extensions`). For email, it is a MIME attachment. |
| Footer | "You are subscribed to <name> (<schedule>). [Manage this subscription](<base_url>/reports/subscriptions/manage/<token>)" |
| Headers (email) | `List-Unsubscribe: <…/manage/<token>/unsubscribe>`, `List-Unsubscribe-Post: List-Unsubscribe=One-Click`. The email type is `data_explorer_dashboard_subscription`, and an `EmailLog` is written (FR-026). |

## Admin review queue (US7, D6)

There is no new endpoint. `ReviewableDashboardImportedReport` appears in `/review` for admins only. Its serializer exposes `{ group: { id, name }, report_name, description, sql, tile_count, importer }`. Its actions, `approve_imported_report` and `reject_imported_report`, go through the standard `PUT /review/:id/perform/:action_id` ([data-model.md](../data-model.md#reviewabledashboardimportedreport-core-reviewables-table-plugin-type)).
