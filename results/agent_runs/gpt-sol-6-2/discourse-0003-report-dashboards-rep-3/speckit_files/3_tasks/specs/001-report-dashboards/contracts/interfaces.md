# User and HTTP contracts — Report dashboards

These are same-site plugin interfaces. The group root below is `/g/:group_name/reports`. Keep the existing group List JSON, individual report URLs and run actions. Place static dashboard routes before the legacy dynamic route or constrain that route to supported report IDs.

| Method and relative path | Inputs and outcome | Authority |
| --- | --- | --- |
| GET `/dashboard` | HTML/JSON dashboard with revision, ordered tiles and per-tile authorized result state. | Current group member or admin. |
| GET `/dashboard/report-options` | This group's reports and Your other reports with share prerequisite and safe parameter descriptors. | Manager/admin. |
| PUT/DELETE `/dashboard/managers/:user_id` | Grant/revoke delegation, returning 204. | Owner/admin. |
| POST `/dashboard/tiles` | Report ID, saved parameters, title, visualization, size, dashboard revision. Returns created tile and revision with 201. | Manager/admin. |
| PATCH/DELETE `/dashboard/tiles/:id` | Edit or remove under revision. Edit returns tile and revision, removal returns 204. | Manager/admin. |
| PUT `/dashboard/layout` | Revision and complete ordered tile IDs with sizes. Returns revised layout. | Manager/admin. |
| POST `/dashboard/tiles/:id/refresh` | Request a coalesced background attempt, returning 202. Repeat within one minute gets 429 with retry information. | Manager/admin. |
| POST `/dashboard/tiles/:id/reauthorize` | Replace editor authority under current share, invalidate old result and queue refresh. Returns 202. | Manager/admin. |
| GET `/dashboard/subscriptions` | Current member's own subscriptions or group management view, according to authority. | Member/admin. |
| POST `/dashboard/subscriptions` | Scope, cadence, weekday, local time, IANA zone, skip-empty, allowed enrollment and formats. Returns 201. | Member for self, manager/admin for team. |
| PATCH/DELETE `/dashboard/subscriptions/:id` | Update or remove subscription, including authorized enrollment changes. Returns updated resource or 204. | Personal subscriber or current manager/admin for team scope. |
| GET `/dashboard/tiles/:id/sharing` | Current share grants and embed state. | Manager/admin. |
| POST `/dashboard/tiles/:id/shares` | Expiry choice. Returns 201 with the copyable URL. | Manager/admin. |
| DELETE `/dashboard/tiles/:id/shares/:share_id` | Revoke grant, returning 204. | Manager/admin. |
| PUT `/dashboard/tiles/:id/embed` | Enable/disable embedding. Returns current state and iframe snippet when enabled. | Manager/admin. |
| GET `/dashboard/export` | Downloads filename `<group>.dcdashboard.json`. | Manager/admin with role-specific output. |
| POST `/dashboard/import/preview` | Bounded v1 file. Returns tile list, errors and preview revision/digest. | Manager/admin. |
| POST `/dashboard/import` | Same file and preview revision/digest. Revalidates and atomically replaces layout. Returns new dashboard. | Manager/admin. |

Account mutations use session authentication, CSRF and group-scoped record lookups. Use 422 for field or import errors with affected tile/reference, 409 for stale revisions, and ordinary Discourse authorization behavior for denied group actions. Feature-off endpoints expose no dashboard content.

## Dashboard display

Group Reports defaults to Dashboard when enabled and the group has a shared report. Preserve explicit List navigation and individual report deep links. Dashboard shows an accessible grid in persisted order, responsive sizing and keyboard-accessible reorder controls. Tile state is pending, ready, stale or unavailable, with a timestamp only when an eligible snapshot is shown. Show eligible rich record cards and render Number, Bar and Line from the projected dataset. Use existing chart shape checks and display an accessible incompatible state for a mismatched result. Store and report view metrics without triggering execution.

## Outside-viewing and recipient management

- GET `/data-explorer/dashboard-shares/:token` shows current title, projected result and relative age. GET `/data-explorer/dashboard-shares/:token.csv` downloads the same eligible row projection with spreadsheet-safe escaping. Denied grants return a generic 404. A valid grant with no eligible data shows the applicable empty state and provides no CSV.
- GET `/data-explorer/dashboard-embeds/:tile_id?scheme=dark` returns minimal frame HTML with projected content only after current host, grant and audience checks. Light is the default. Include Open in Discourse for a recognized current member and enforce frame ancestors from approved origins. Direct browser navigation and iframe requests without required parent context receive no result. Use an HTTPS parent with a referrer policy compatible with configured host/path matching.
- GET `/data-explorer/dashboard-subscriptions/manage/:token` displays recipient controls signed out. POST on the same URL uses an allowlisted action (pause, resume, format, time, unsubscribe or add colleague), live eligibility and CSRF. Success redirects back to the landing or a generic confirmation for unsubscribe. Invalid credentials expose no subscription data. Colleague enrollment creates a separate recipient and token with defaults from the subscription.
- Token pages and embeds use private no-store responses. Token pages suppress referrers and avoid third-party assets. Keep bearer URLs out of application logs and audit metadata. All state changes require non-GET methods.

## Delivery content

Use one message per recipient, with site, dashboard or tile title and local date in the subject. Table and Table + CSV show at most 100 projected rows per tile, in dashboard order, including charts as tables. CSV and Table + CSV include CSVs of eligible bounded snapshots. Include timestamp/age and the stable Manage this subscription link for each recipient. Account recipients get system PMs with recipient-authorized attachments, email-only recipients get equivalent mail through Discourse email logging.

## Portable version 1

Top-level fields are `version: 1`, `source: {site, group}`, `reports` and `tiles`. Reports carry a unique file ref, name, canonical definition fingerprint and sanitized typed parameter definitions. Admin exports may also carry SQL and full definition fields. Each tile has a unique file ref, report ref, integer order, title, visualization, size and saved parameter object. Validate schema version, bounded payload, portable refs, duplicate positions, types and caps. Manager preview/confirm requires a unique matching shared report. Admins may match by identical name and SQL where a full definition is present, or create and share via existing admin services. Report ambiguous or invalid rows and reject the entire replacement.
