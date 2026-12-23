# Dashboard Interface Contracts

These plugin-owned HTTP/UI contracts belong to discourse-data-explorer. They do not extend JSON:API Kit. Concrete routes may follow current plugin conventions, but authorization and payload semantics are required.

## Authenticated group dashboard

All routes require Data Explorer and dashboard settings enabled. Membership/admin status and current query-group grants are checked on every response. Manager routes also require group owner/admin or current report-manager assignment.

| Operation | Contract |
|---|---|
| Read dashboard | GET /g/:group_name/reports/dashboard.json returns ordered eligible tiles with tile/query ids, title, visualization, size, result snapshot, refresh time, and result state. It never executes SQL. Omit saved params and manager actions from member responses. |
| Manager assignments | Group owner/admin-only create/remove operations designate current group members as report managers. Reject nonmembers and recheck assignment before every manager action. |
| Report picker | GET /g/:group_name/reports/dashboard/queries.json returns eligible report summaries partitioned into reports granted to this group and other reports the manager can access. Only current-group-granted queries may be added. |
| Create/update/remove tile | Manager-only POST /g/:group_name/reports/dashboard/tiles, PATCH .../tiles/:id, DELETE .../tiles/:id. Validate grant, parameters, visualization, size, and tile cap. |
| Reorder/layout | Manager-only update accepts full ordered tile-id list and sizes in one request. Reject missing, duplicate, foreign-dashboard, or unauthorized IDs without partial updates. |
| Request refresh | Manager-only POST .../tiles/:id/refresh atomically enforces one request per tile per minute and enqueues work. Return accepted/current state; do not run synchronously. |
| List view | Existing /g/:group_name/reports remains usable with current query access/run semantics. Dashboard is the default when enabled and the group has eligible reports. |

Member responses contain no controls for changing saved query parameters. A tile whose query grant is removed becomes unavailable immediately, independent of cleanup jobs. Manager-created shares/embeds become unavailable if their creator loses management authority; manager-created external deliveries stop in the same case.

## Subscriptions

Member endpoints create subscriptions for self; managers can create for current group members and a capped number of external addresses. Each recipient has a stable management URL with opaque token. Never return token digests.

At delivery, account recipients receive a PM and email-only recipients receive email. Use latest eligible snapshot and tile order. Charts are tables; requested CSV is attached using Data Explorer conversion. Skip empty suppresses an occurrence. Recheck group membership and each tile grant before constructing/sending content.

Unauthenticated management routes accept only the recipient token and allowed preference changes: pause/resume, delivery time, timezone, format, unsubscribe, and add external email within the configured cap. They cannot change the delivery target. Invalid or inactive tokens return generic not-found.

## Share links and CSV

Manager creates a tile link with expiry 7d, 30d, 90d, or never; default 90d. Creation returns the full URL once. Revocation is authenticated and idempotent.

GET /data-explorer/dashboard-shares/:token requires a matching active digest, non-expired link, existing tile, current group grant, and snapshot. It shows only title, snapshot, refresh time, and CSV action. CSV is derived from the same snapshot. Invalid or unauthorized capabilities return not-found and no result bytes.

## Embeds

A manager enables/disables embedding and receives an iframe snippet for a tile-specific token. GET /data-explorer/dashboard-embeds/:token requires active grant, tile embed permission, current group grant, snapshot, and a browser origin/referrer matching the normalized administrator setting data_explorer_dashboard_embed_hosts. Missing/unapproved origin fails closed. Apply a restrictive frame-ancestors policy scoped to the validated host. theme=light|dark selects scheme; other values use the default. Signed-in viewers see an Open in Discourse link.

## Export/import

- GET .../export.json downloads versioned dashboard JSON without snapshots, recipients, credentials, or assignments.
- POST .../imports/preview accepts a bounded upload, validates version, references, definitions, params, and tile limits, then returns a change summary and per-tile errors. No writes.
- POST .../imports/confirm accepts preview id and explicit confirmation. Revalidate manager authority and input, then apply report reuse/creation and dashboard replacement in one transaction. Any error returns an issue list and changes nothing.

## Errors

Use standard Discourse JSON errors. Return validation errors for invalid manager input, not-found for inaccessible group/query/token, and conflict/rate-limit for refresh inside the one-minute window. Do not expose raw SQL or credentials in public errors.
