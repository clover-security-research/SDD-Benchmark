# Dashboard interfaces v1

## Group UI and JSON

Keep /g/:group_name/reports and its query detail and run routes. Default to Dashboard when eligible, with ?tab=list for List. Preserve prior behavior otherwise. Use /g/:group_name/report-dashboard as JSON base. Require session, Guardian checks, scoped lookups, strong parameters and CSRF protection for writes. Return 200 for reads and previews, 201 with created resource, 204 for bodyless updates/deletes, 202 for queued work, 403 for denied roles, 404 for hidden resources, 409 for stale layout versions, 422 with tile reference, field and localized message for validation, 429 with Retry-After for throttling.

| Relative route | Contract |
| --- | --- |
| GET / | Members and admins receive group title, version, capabilities and ordered tiles with ID, title, visualization, rectangle, status, refreshed_at and projected preview. No SQL or editable inputs. |
| GET /tiles/:id/rows?page=N | Same access, stored rows only. Resolve user, topic, post, badge and group cards under viewer Guardian in batches. |
| PUT or DELETE /managers/:user_id | Owner/admin grants or withdraws designation. |
| GET /sources | Managers receive destination and other eligible reports grouped by source with grant IDs and parameter schemas. |
| POST /tiles, PATCH or DELETE /tiles/:id | Managers send version and applicable title, query_id, query_group_id, values, visualization and rectangle. Confirm source and destination audience before save. |
| PUT /layout | Managers submit version and complete ID-to-rectangle map. |
| POST /tiles/:id/refresh | Managers request stored-input refresh once per rolling minute. |
| POST /subscriptions | Member self or manager team. Send optional tile_id, cadence, weekday/month day, time, zone, format, skip_empty and team recipients as user IDs or addresses. |
| GET /subscriptions, DELETE /subscriptions/:id | Scope to personal or managed subscriptions. Managers may end their team subscriptions. |
| GET /tiles/:id/sharing | Managers see link IDs, expiry, views, state and embed status. |
| POST /tiles/:id/shares, DELETE /tiles/:id/shares/:share_id | Managers choose 7, 30, 90 (default) days or never. Return secret URL on creation only. |
| PUT or DELETE /tiles/:id/embed | Manager enables or disables. Return snippet on enable. |
| GET /export, POST /imports/preview, POST /imports | Manager or admin transfer as below. |
| POST /views | Record authenticated render duration and visible tile IDs scoped to current layout. |

## Recipient and public surfaces

Use separate high-entropy URL-safe tokens, filtered logs, no-store, no-referrer on responses and no third-party assets. Deny invalid, ended, expired or withdrawn capabilities uniformly. Recheck eligibility for every file. Strip restricted related values and enrichment before rendering or exporting, using anonymous permissions for external channels. Escape cells, neutralize spreadsheet formulas and never expose raw errors.

- GET /reports/subscriptions/:token displays only this recipient's schedule and preferences, with no mutation or login redirect. Use the same stable URL through mail redirects. PATCH accepts pause/resume, local time, zone or format. DELETE ends this recipient. POST /reports/subscriptions/:token/colleagues accepts one email-only address on team subscriptions. Require explicit CSRF-protected submissions and rate limit attempts. Never return sibling records.
- Deliver daily, weekdays, weekly or monthly. Send one system PM per account or one email per external recipient. Subject is `[<site title>] <dashboard or tile title> — <date>` in recipient local date. Include ordered titles and ages, first 100 rows per table including charts, full CSV per tile for CSV or combined format. PM attachment downloads at GET /reports/deliveries/:id/files/:ordinal require the original account and current access. End with reason, dashboard name and “Manage this subscription”. Skip only when requested and all results have zero rows.
- GET /reports/share/:token returns only title, result, age and Download CSV. GET /reports/share/:token.csv projects the same snapshot. Count successful HTML views only. Tile identity survives edits.
- GET /reports/embed/tiles/:id?scheme=light accepts light or dark. Generate 600×400 iframe with referrerpolicy="no-referrer-when-downgrade" and no token. Apply [browser checks](../research.md) before returning any data, including for signed-in users. Scope framing header changes to this response. Show Open in Discourse only to recognized eligible members.

## Portable file

GET export downloads `<group>.dcdashboard.json`. Example shape follows.

```json
{
  "version": 1,
  "site": "https://source.example",
  "group": "support",
  "layout": {"a": {"x": 0, "y": 0, "width": 2, "height": 1}},
  "tiles": [{
    "ref": "a", "title": "Backlog", "visualization": "number",
    "size": "2x1", "values": {},
    "report": {"name": "Backlog", "description": "Open count", "sql": "SELECT 1 AS count", "parameters": []}
  }]
}
```

Allow table, number, bar and line. Use a two-column zero-based integer grid ordered by y then x. Require unique references, exactly one matching rectangle each, nonnegative coordinates, no overlap or overflow and matching 1x1, 2x1 or 2x2 sizes. Reject duplicate JSON keys. Parameter declarations must match the SQL parser. Exclude results, authority, recipients and publication settings.

Admin engine POST /dashboard-approvals accepts destination group ID and complete reviewed report definition including declarations and intended group grant. DELETE /dashboard-approvals/:id revokes future creation. Preview accepts file and optional source selections, returns destination, proposed ordered tiles, reuse/create decisions, version and file digest without writes. Confirm resubmits file, selections, version and digest. Revalidate everything against live state and reject changed decisions. Match exact name and SQL among eligible grants, prefer destination, require selection for remaining ambiguity. Reject inaccessible existing matches. For missing definitions require local approval, create once under importer, tag imported-dashboard and grant only approved destination. Keep SQL editing admin-only. Replace atomically, record actor and enqueue refresh after commit.
