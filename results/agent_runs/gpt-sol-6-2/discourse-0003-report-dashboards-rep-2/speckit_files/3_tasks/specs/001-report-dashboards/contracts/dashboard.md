# Dashboard Interface Contract

## Group Reports

The Reports index opens Dashboard when the feature is enabled and the group has an eligible report. List remains selectable. Existing report list JSON, report detail URLs and manual execution keep their current contracts. Register fixed Dashboard and List paths ahead of the query ID route.

Use same-origin session authentication for the proposed JSON endpoints under `/g/:group_name/reports/dashboard`. Validate CSRF on mutations and scope nested IDs to the named group.

| Operation | Interface |
| --- | --- |
| Read dashboard | GET base path as JSON. Return layout version, viewer capabilities, ordered tiles with size and visualization, and result state `pending`, `ready`, `stale`, or `unavailable`. Eligible results include capture time, columns and rows. |
| Discover reports | GET `/report-options`. Return This group's reports and Your other reports, flagging destination eligibility and explaining that an admin share is needed for other reports. |
| Edit dashboard | POST `/tiles`, PATCH or DELETE `/tiles/:id`, PATCH `/layout`. Accept report ID, title, saved parameter map, visualization, size and position as applicable. Layout writes submit ordered tile IDs and expected version. |
| Manual refresh | POST `/tiles/:id/refresh`. Return 202 after accepting background work, or 429 within the per-tile cooldown. |
| Download | GET `/tiles/:id.csv`. Recheck grants and project the stored result for the requesting audience. |
| Designate managers | POST `/managers` with user ID and DELETE `/managers/:user_id`. Owner or admin only. |
| External approval | Admin-only mutation on the query's destination-group sharing controls. Approval is independent of the internal share. |
| Scheduling | GET and POST `/subscriptions`, DELETE `/subscriptions/:id`. Accept dashboard or tile scope, frequency, optional weekly day, local time, timezone, format, skip-empty and destinations. Members can create and inspect their own subscriptions. Managers can manage the subscriptions they create. |
| Sharing | GET and POST `/tiles/:id/shares`, DELETE `/tiles/:id/shares/:grant_id` and PATCH `/tiles/:id/embed`. Share creation accepts 7, 30, 90 or Never and returns the copyable URL. Embed mutation returns the snippet when enabled. |
| Portability | GET `/export` downloads the file. POST `/import/preview` returns version, named tile matches and tile-specific errors. POST `/import` takes the same file and expected dashboard version. |

Return 201 with resource data on creation, 204 on bodyless successful deletion, 409 for version conflicts, and 422 for invalid configuration or files with localized errors and field or tile references. Deny unauthorized actions and conceal out-of-scope IDs. Disabled dashboard routes are unavailable. SQL, query internals and bearer credentials are excluded from ordinary dashboard responses.

## External pages and delivery

- GET `/report-shares/:token` returns tile title, projected result, freshness and CSV control. GET the same resource with `.csv` returns CSV after the same authorization. Deny expired, revoked or ineligible grants. Authorized HTML views increment the successful-view count.
- GET `/report-embeds/:tile_id` accepts a `scheme` of `light` or `dark`. Require iframe destination and an eligible browser referring page and enforce the resulting origin with CSP. Serve the external projection even for signed-in viewers. Show Open in Discourse when signed-in membership can be established.
- GET `/report-subscriptions/manage/:token` renders schedule and recipient controls without changing state. Accept explicit CSRF-protected POST forms for pause, resume, format, local time, unsubscribe and add colleague. The token scopes all mutations to its recipient and never grants dashboard or report access. Invalid links return a generic unavailable response.
- PM and email subjects include site, target title and local schedule date. Body shows freshness and up to 100 rows when Table is selected. Charts use tables in messages. CSV is a MIME attachment for email and a recipient-scoped CSV download for PM. Dashboard deliveries omit unavailable tiles and retain the published order. Skip when there are no available results, or when skip-empty is set and all available results have zero rows.
- External responses containing result data or credentials use no-store and avoid leaking link tokens in third-party requests, history events or telemetry.

## Transfer file

Download `<group>.dcdashboard.json` as version 1 JSON. Top-level members are `version`, `source_site`, `source_group`, `layout` (ordered local tile references), and `tiles`. Each tile includes `ref`, `title`, `visualization`, `size`, `params` and a `report` descriptor containing name and canonical definition digest. An admin export also carries the full report definition in that descriptor. Use lower-case visualization identifiers `table`, `number`, `bar`, `line` and size identifiers `1x1`, `2x1`, `2x2`.

Compute the digest from deterministic serialization of execution-relevant definition fields, omitting site-local IDs. Match by name and digest, then check destination sharing. Reject ambiguous matches, unknown versions, repeated or dangling references, malformed definitions, invalid parameters and oversized layouts. Admins may create and destination-share missing definitions during confirm, with imported-dashboard tagging and importer attribution. Exclude result data, subscriptions, tokens and publication grants from the file.
