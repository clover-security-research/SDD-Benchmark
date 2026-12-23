# Data Explorer Dashboard API Contract

This contract extends the existing plugin-owned Rails JSON routes. Responses follow the plugin's current JSON conventions; identifiers are site-local numeric IDs except random capability tokens. All manager routes require a current group owner, explicitly granted manager, or site administrator. Member routes require current group membership. Public capability routes perform current eligibility checks on every request.

## Group dashboard

| Method and path | Purpose |
|---|---|
| `GET /g/:group_name/reports` | Preserve the current List response for compatibility and List view. |
| `GET /g/:group_name/reports/dashboard` | Return dashboard metadata, ordered tile configuration, latest successful snapshots and refresh ages. Must not execute a query. |
| `POST /g/:group_name/reports/dashboard/tiles` | Create a tile after manager authorization, report-access check, parameter validation, supported-size validation, and max-count check. |
| `PATCH /g/:group_name/reports/dashboard/tiles/:tile_id` | Update title, parameters, visualization, size, or position with the same validations. |
| `DELETE /g/:group_name/reports/dashboard/tiles/:tile_id` | Remove a tile and revoke/cancel dependent tile capabilities and deliveries. |
| `POST /g/:group_name/reports/dashboard/tiles/:tile_id/refresh` | Queue a refresh if the tile has not been manually requested in the preceding minute. Return accepted/queued state, not report output. |
| `GET /g/:group_name/reports/dashboard/available-reports` | Return reports the current manager can access, marking whether each is directly shared with the dashboard group. |

Member response tile fields: `id`, `query_id`, `title`, `visualization`, `width`, `height`, `position`, typed `result` or null, `refreshed_at`, `refresh_age`, and refresh-in-progress/error status that does not overwrite last successful data. The server enriches raw cached rows for the current viewer's Guardian context; it does not reuse related-resource visibility computed for the tile creator. Saved parameters are visible to managers only; ordinary members do not receive them.

## Manager access

| Method and path | Purpose |
|---|---|
| `GET /g/:group_name/reports/dashboard/managers` | List explicit manager grants and implicit group owners. |
| `PUT /g/:group_name/reports/dashboard/managers/:user_id` | Grant manager access; only a group owner or administrator may change grants. |
| `DELETE /g/:group_name/reports/dashboard/managers/:user_id` | Remove a grant; group owners/admins remain privileged by policy. |

## Subscriptions

| Method and path | Purpose |
|---|---|
| `POST /g/:group_name/reports/dashboard/subscriptions` | Create a self-subscription as a member or team subscription as a manager/admin. Accept dashboard or tile target, schedule, timezone, format, skip-empty, account recipients, and up to the configured number of external emails. |
| `PATCH /g/:group_name/reports/dashboard/subscriptions/:subscription_id` | Manager changes target/configuration/recipients, subject to permission and recipient limit. |
| `DELETE /g/:group_name/reports/dashboard/subscriptions/:subscription_id` | Manager deletes the subscription; self-service recipients instead unsubscribe their own recipient record. |
| `GET /reports/subscriptions/manage/:token` | Resolve a recipient's stable manage link without login; return only that recipient's preferences and subscription scope. |
| `PATCH /reports/subscriptions/manage/:token` | Update that recipient's schedule/time/timezone/format/pause state or unsubscribe; cannot change another recipient. |
| `POST /reports/subscriptions/manage/:token/recipients` | Add an email-only colleague subject to the configured external-recipient limit. |

Delivery sends account recipients a private message and email-only recipients equivalent email content. Account recipients must still be members and all targeted reports must still be available at send time. Chart output is table-formatted in messages; CSV is attached only when selected. Each recipient has an independent manage URL/token and delivery state.

## Tile share links and embeds

| Method and path | Purpose |
|---|---|
| `POST /g/:group_name/reports/dashboard/tiles/:tile_id/share` | Create a manager-owned public share token and return its URL with Never, 7, 30, or 90-day expiry. |
| `DELETE /g/:group_name/reports/dashboard/tiles/:tile_id/share` | Revoke the tile share. |
| `GET /reports/shared/:token` | Return public tile title, latest eligible snapshot, and refresh age without login. |
| `GET /reports/shared/:token.csv` | Download the same eligible result as CSV. |
| `PUT /g/:group_name/reports/dashboard/tiles/:tile_id/embed` | Enable embed for a tile; manager/admin only. |
| `DELETE /g/:group_name/reports/dashboard/tiles/:tile_id/embed` | Disable embed; manager/admin only. |
| `GET /reports/embed/:token` | Render tile in an iframe only when enabled, referrer host is approved, and current authorization remains valid. `scheme=light|dark` selects presentation; signed-in members are offered an Open in Discourse link. |

Public and embed responses must not be served from a cache after revocation or authorization loss. Embed output must deny framing for all unapproved origins and must escape/render report values through existing safe Data Explorer result components.

## Import/export

| Method and path | Purpose |
|---|---|
| `GET /g/:group_name/reports/dashboard/export` | Download version 1 `.dcdashboard.json` document. |
| `POST /g/:group_name/reports/dashboard/import/preview` | Parse, validate, resolve exact name+SQL matches, and report replacement tiles/new reports/errors without writes. |
| `POST /g/:group_name/reports/dashboard/import` | Require a valid preview/confirmation payload, then import definitions and replace tiles all-or-nothing in a transaction. |

Import errors identify the failing tile/report and leave existing tiles and report shares unchanged. Import-created report definitions are not editable by non-administrators. The confirmation payload is bound to the validated file content (for example, by a server-side digest) to prevent changing the file between preview and apply.

## Recurring automation conversion

The existing recurring Data Explorer PM/topic automation routes and scripts remain supported. Add a conversion action to its management UI that creates a corresponding group subscription after the administrator selects/validates a destination group and subscription recipients. Conversion does not silently delete or disable the original automation.

## Error behavior

- `403`/existing Discourse access error: current actor lacks group membership/manager/report access.
- `404`: hidden, removed, expired, revoked, or currently ineligible public capability; avoid revealing whether a token once existed.
- `422`: invalid parameter, schedule, timezone, format, visualization, size, file version, import tile, or recipient count; structured validation errors name the field/tile.
- `429`: manual refresh throttle or manage-link rate limit.
- `202`: accepted background tile refresh request.
