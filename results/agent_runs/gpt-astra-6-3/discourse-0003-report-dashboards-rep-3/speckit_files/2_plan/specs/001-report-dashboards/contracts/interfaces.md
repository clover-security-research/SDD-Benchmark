# Proposed interfaces

## Authenticated group UI and JSON

Reports opens Dashboard when eligible and otherwise retains existing behavior. Keep List and manual detail routes. Register static routes before /:id. JSON base is `/g/:group_name/reports/dashboard`. Require login, CSRF on writes and server checks on every nested resource. Use 200 for reads and returned updates, 201 with resource for creation, 202 for queued refresh, 204 for empty successful mutations, 403 for insufficient role, 404 for hidden or unavailable resources, 409 for stale versions, 422 with field paths and localized messages, 429 with Retry-After for throttling.

| Method and suffix | Input and result |
| --- | --- |
| GET base | Member or admin receives version, capabilities, limits and ordered tiles with title, size, visualization, saved values, status, success time, filtered preview and authorized cards. Managers also receive corrective guidance for suspended tiles. |
| GET /reports | Manager receives destination and other accessible report choices with declarations and missing destination grant reason. |
| PUT or DELETE /managers/:user_id | Owner or admin designates or removes member. |
| POST /tiles, PATCH or DELETE /tiles/:id | Manager supplies layout version and tile fields per model. PATCH can explicitly adopt a suspended tile. |
| PUT /layout | Manager submits version and complete ordered unique IDs with sizes. Reject missing or foreign IDs. |
| POST /tiles/:id/refresh, GET /tiles/:id.csv | Manager requests work. Member download returns authorized full saved rows. |
| POST /subscriptions | Scope via optional tile_id, cadence, weekday, time, zone, format, skip_empty. Default self. Team requires manager and member IDs or outside emails. |
| GET /subscriptions, DELETE /subscriptions/:id | Own schedules or managed team schedules only. Removal ends controls. |
| GET /tiles/:id/sharing | Manager sees active publications, expiry, counts and embed state. |
| POST /tiles/:id/links, DELETE /tiles/:id/links/:link_id | Manager selects 7, 30, 90 (default) days or never. Return URL once. Revoke individually. |
| PUT /tiles/:id/embed | Manager sets enabled boolean. Return snippet when active. |
| GET /export, POST /imports/preview, POST /imports/confirm | Manager downloads, validates or replaces as below. |

## Signed-out routes

Use private no-store responses, no-referrer and uniform unavailable responses without result metadata. Exempt only these specific surfaces from login. Keep CSRF protection for personal writes.

- GET `/reports/share/<token>` returns current title, saved presentation, age and Download CSV. Append `/download.csv` for full CSV. Count successful HTML views only. Recheck expiration, revocation and authority for both. Never execute SQL reports here.
- GET `/reports/embed/tiles/<id>?scheme=dark` accepts light (default) or dark. Supply 600×400 iframe with strict-origin-when-cross-origin replaced by referrerpolicy="no-referrer-when-downgrade" for full HTTPS page evidence. Require Sec-Fetch-Dest iframe and approved HTTPS Referer via EmbeddableHost.record_for_url. Reject missing or ambiguous restricted paths. Scope CSP frame-ancestors to matched origin and relax conflicting frame denial only here. No token or cookies required. Show Open in Discourse only for identifiable signed-in members. Deny direct navigation.
- GET `/reports/subscriptions/manage/<token>` is inert and shows only own schedule and controls. Accept unrelated tracking query parameters. POST beneath that path to pause, resume, preferences (format, local time, zone), unsubscribe or colleagues (one email, team only). Resolve recipient solely from proof, validate eligibility again and never return other destinations. No authority from numeric IDs.
- One system PM per account or individual email per outside address. Subject `[site title] dashboard or tile title — date` uses recipient local date. Table and table_csv include first 100 rows per tile in order including chart data as tables. csv and table_csv include full CSV per tile. Include ages, subscription reason and final Manage this subscription link.

## Transfer v1

Admin engine POST `/admin/plugins/discourse-data-explorer/dashboard-approvals` accepts destination group ID and exact report definition. DELETE by approval ID withdraws future creation permission. Existing grants remain separately administered.

GET export downloads `<group>.dcdashboard.json` as application/json. Example:

```json
{
  "version": 1,
  "source_site": "https://forum.example",
  "group": "support",
  "reports": [
    {"ref": "r1", "name": "Open", "description": "Open count", "sql": "SELECT 1 AS count", "parameters": []}
  ],
  "tiles": [
    {"ref": "t1", "report_ref": "r1", "position": 0, "width": 1, "height": 1, "size": "1x1", "title": "Open", "visualization": "number", "values": {}}
  ]
}
```

Declarations encode parsed name, type, required status, default and permitted values where applicable. Verify against SQL. Preserve exact SQL bytes. Allowlist fields and reject duplicate refs, missing or unused definitions, inconsistent sizes, invalid order, over-limit layouts and invalid values. No credentials, distributions or results.

Preview uses URL destination only. Return every replacement tile, reuse/create decisions, affected dependencies, version and signed short-lived confirmation bound to actor, group, file digest and decisions. Cancellation does nothing. Confirm resubmits file and proof. Reject changed preview, recheck approvals and grants, and report indexed errors such as tiles[2].values.days. Create each approved missing report once with importer ownership, imported-dashboard tag and approved grant. Never modify existing definitions. Replace with fresh tile IDs and importer responsibility atomically, preserving dashboard schedules. Return new version.
