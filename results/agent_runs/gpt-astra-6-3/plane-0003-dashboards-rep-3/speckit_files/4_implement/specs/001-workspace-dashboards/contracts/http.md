# HTTP and user interface contract

Proposed DRF routes use trailing slashes and snake_case JSON. Authenticated paths below are relative to `/api/workspaces/{slug}/`. D means `dashboards/{dashboard_id}/`. Use session authentication and CSRF on writes. Return 201 on creation, 200 on reads/updates, 204 on removal, 202 with occurrence_id for queued sends. Return field errors (400), unauthenticated (401/403), forbidden action (403), inaccessible/missing parent or child (404), or stale revision (409 with current revision). Require expected revision for saved mutations. Prompt reload or explicit resubmission after reviewing conflicts.

| Path and method | Request and result |
|---|---|
| GET, POST dashboards/ | Accessible summaries only, or name, description and icon → private owner detail. Admin/member creation only. |
| GET, PATCH, DELETE D | Reader detail with capabilities, defaults, ordered widgets and revision. Owner/editor patch details, defaults and complete widgets atomically. Owner/admin delete. |
| GET D/projects/ | Owner/editor picker with current owner project IDs and names. No work rows. |
| POST D/duplicate/ | Any reader → private copy owned by caller. |
| GET, PUT D/sharing/ | Owner/admin read or replace mode and viewer/editor user IDs. POST D/transfer/ accepts eligible user_id. Separate admin GET dashboard-settings/reports/ lists management IDs and owner IDs only. |
| POST D/results/ | Optional temporary filters and widget_ids → revision and keyed results with status ok/empty/error/stale/unavailable, computed_at and value, series or rows. |
| POST D/widgets/{id}/rows/ or download/ | Same filters, optional validated bucket and cursor for rows, format png or csv for attachment. Rebuild matching predicate server-side. |
| POST D/connections/test/ | Owner/editor supplies connection input or same-board widget with retained secret → status, masked preview and numeric selection or safe error. No persisted change. |
| GET, POST D/digests/ and GET, PATCH, DELETE D/digests/{id}/ | Owner/editor CRUD returns schedule, recipients, suppression, next and last send. POST .../{id}/send/ takes Idempotency-Key UUID, no recipient override. |
| PUT D/publication/ and POST D/publication/rotate/ | Owner/admin enables, disables or rotates. GET D/publication/link/ and POST D/publication/embed/ give owner/editor enabled URL or iframe with expiry. |
| GET, PATCH dashboard-settings/ | Workspace admin controls availability, public permission, sender and internal approvals. Accessible for recovery when disabled. Instance admin uses existing /api/instances/ configuration for public and external flags. |

Private admits owner and eligible editors, people adds named viewers, workspace adds active participants including guests. Admin management endpoints confer no report access. Never include protected fields in normal detail. Provide separate editor settings projection with masked header, has_credential and sanitized diagnostics.

## Input and result semantics

- Plane widgets use kind number/bar/line/pie/donut/table, project_ids, measure count/estimate/cycle_progress, filters, applicable group_by and date axis. Dimensions are state, state group, priority, assignee, label, cycle, module, creation and completion date. Require categorical buckets for slices and a time axis for lines. Count each item once per matching bucket, preaggregate estimates before many-to-many joins. Empty denominator yields no data.
- Temporary date, priority, label or assignee selections replace corresponding saved defaults in this view only. Intersect with widget constraints and current visibility. OR within a field, AND across fields. Resolve workspace-local half-open date bounds. Support overdue and open predicates. Tables require allowlisted ordered columns, sort field/direction with UUID tie-break and limit 1–50.
- View as table presents series or rows. Bar/slice selection opens matching work. Plane CSV includes all matching ID, title, state, assignee, due date before display limit. Escape spreadsheet formulas. PNG reflects display. External CSV contains displayed readings only.
- External input includes HTTP(S) URL without userinfo or localhost, optional header name and write-only value or retain flag, numeric path (object keys and array indexes only), unit, sparkline and interval 5/15/60. Reject unsafe transport headers and line breaks. Clear credentials on origin change unless supplied anew. Test performs one retrieval with permitted redirects. Return at most first 4096 bytes after masking and redact before truncation, including partial secret boundaries. Only editors/owners see failure tooltip.
- Digest requires subject, HH:mm, zone, daily, weekly with nonempty ISO weekdays or monthly day 1–31, member_ids and external_emails (≤20 valid external, ≥1 total). Show owner-scope notice before save and send. Send identical light PNGs for all widgets, inline numbers and displayed Table CSVs in chosen column order. Individual envelopes differ in unsubscribe link.

## Anonymous surfaces

GET `/api/public/dashboards/{page_token}/` and `/api/public/dashboard-embeds/{embed_token}/` use separate signing purposes. Verify dashboard, generation, signature, current gates and active owner before cache access. Enforce 365 days from embed issuance. Return generic 404 on invalidity. No child routes or filter input. Use no-store, no referrer and no token logging. Allow framing only on the dedicated Space embed route.

Return only ordered grid coordinates, chart kind, safe category labels, aggregate values/units and table displayed counts. Use generic labels for unsafe text, suppress contacts, free-form titles, internal identifiers, diagnostics, rows and configuration throughout HTML, hydration, network responses and tooltips. Space renders the same read-only layout directly and in wiki frames without authenticated controls. GET `/api/public/dashboard-unsubscribe/{token}/` confirms, POST idempotently suppresses that digest/address only. Sign separately and allow opt-out even while delivery is disabled.
