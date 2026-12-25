# Proposed HTTP and file contracts

Use plugin Rails routes and JSON with snake_case fields as defined in [data model](../data-model.md). Require both plugin and dashboard settings, current site scope, strong parameters and CSRF on writes. Use 200 for reads and changed representations, 201 with resource for creation, 204 for empty mutations, 202 for queued refresh, 403 for insufficient management rights, 404 for absent or inaccessible resources, 409 for stale revision, 422 with field, tile reference and translated reason for validation, 429 with Retry-After for throttling. Capability failures return indistinguishable data-free 404s. Use private no-store responses and no-referrer on capability pages.

## Group API

Base B = /g/:group_name/reports/dashboard. Register static routes before /reports/:id. Scope every child lookup to its parent. Preserve existing Reports, query detail and run APIs.

| Method and suffix under B | Caller and contract |
|---|---|
| GET / | Member or admin receives revision, title, permissions and ordered tiles with ID, presentation, state, refreshed_at, bounded preview rows, types, truncation and authorized cards. No query execution. Return empty tiles when eligible. |
| GET /catalog | Manager receives this group and other accessible reports with declarations, publication eligibility and reason. No source group access implied. |
| POST /managers, DELETE /managers/:user_id | Owner/admin appoints current member by user_id or removes appointment. |
| POST /tiles, PATCH or DELETE /tiles/:id | Manager submits revision and applicable configuration from model. Return updated tile and revision on save. Revalidation via explicit PATCH after renewed approval. |
| PUT /layout | Manager submits revision and complete ordered placements keyed by tile ID. Reject unknown, missing or duplicate IDs. |
| POST /tiles/:id/refresh | Manager requests coalesced background work. Atomically enforce 60 seconds across actors. |
| GET /subscriptions, POST /subscriptions | Member sees own preferences or submits personal schedule with optional tile_id. Manager may list team records and create team schedule with member IDs and external addresses. |
| PATCH or DELETE /subscriptions/:id | Manager edits team defaults or ends team subscription. Personal creator can end own. Revalidate additions under lock. |
| GET /tiles/:id/sharing, POST /tiles/:id/shares, DELETE /tiles/:id/shares/:share_id | Manager lists status, expiry and views, creates with lifetime_days 7, 30, 90 (default) or explicit never, receives URL once, or revokes. |
| PUT /tiles/:id/embed | Manager sends enabled boolean. Return current state and 600×400 snippet when enabled. |
| GET /export, POST /imports/preview, POST /imports/confirm | Manager downloads snapshot, submits file for read-only validation and proposed ordered tile list, then submits same file, preview digest, revision and explicit confirmation. Cancellation sends nothing. |

Admin engine under /admin/plugins/discourse-data-explorer exposes POST /dashboard-approvals with destination group and reviewed definition and DELETE /dashboard-approvals/:id. Only admins may approve or revoke future creation. Existing grants remain independently administered.

## External and recipient routes

- GET /reports/share/:token serves latest authorized single tile, current title, age, status and Download CSV. GET /reports/share/:token/download.csv streams the full current snapshot only. Count successful page GETs once, excluding HEAD and downloads.
- GET /reports/embed/tiles/:id accepts scheme light or dark. Require active issuance, current host/path match and iframe destination. Use matched origin for CSP frame-ancestors, relax conflicting frame headers only here. Snippet requests full URL referrer on secure requests. Show Open in Discourse only to recognized authorized users.
- GET /reports/subscriptions/:token presents schedule and own settings without login or mutation. Use URL-safe path secrets preserved through email redirect rewriting. PATCH same route accepts pause/resume, time, zone or format. DELETE unsubscribes. POST /colleagues beneath it accepts one external email on active team grants only. Use session CSRF proof from the landing page, rate limits and generic errors. No directory, other preferences or numeric authentication.
- Schedule accepts daily, weekdays, weekly (ISO weekday) or monthly (1–31), HH:mm, IANA zone, table, csv or both and skip_empty. Subject is `[<site title>] <dashboard or tile title> — <date>` using recipient local date. Per tile include title, age, first 100 rows for tables and full CSV when selected. Render charts as tables. End with reason, dashboard and target names and recipient-specific Manage this subscription.

## Version 1 interchange

Download application/json as `<group>.dcdashboard.json`. Require version 1, origin_site, group, ordered layout array of {ref,x,y,w,h} and tiles array of {ref,title,visualization,size,params,report}. Report contains name, description, sql and parameter declarations derived from SQL. Visualization values are table, number, bar and line. Size strings 1x1, 2x1 and 2x2 must agree with dimensions. Require a bijection of unique refs and matching spatial order. Exclude local identities, results, people, subscriptions and sharing state. Reject unknown versions, malformed or extra fields and inconsistent declarations.

At confirmation repeat preview validation under destination lock, lock matched reports, grants and approvals in stable order and serialize concurrent identical creations. Reuse authorized exact matches, reject conflicting names or unauthorized existing reports. Deduplicate identical missing definitions within file. Create only approved missing definitions owned by importer with imported-dashboard tag and destination grant through a narrow service. Retire old tiles and insert all replacements with importer as creator in one transaction including history. Queue refresh only after commit. Roll back everything on any failure.
