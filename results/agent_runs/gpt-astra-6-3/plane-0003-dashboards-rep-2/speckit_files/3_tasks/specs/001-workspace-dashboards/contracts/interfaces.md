# Dashboard interface contracts

Proposed DRF routes under `/api/workspaces/{slug}/dashboards/`. B denotes `{board_id}/` relative to this root. JSON uses UUIDs, snake_case, ISO dates and UTC timestamps. Require authenticated active membership and enabled workspace on every operation. Return 201 for creation, 200 for reads/updates, 204 for deletion, 202 for queued sends. Return 400 with field errors for invalid input, 401 unauthenticated, 403 forbidden action, 404 hidden or retired resource and 409 stale revision. Include expected revision on edits.

## Board actions

| Method and relative path | Input → output and policy |
|---|---|
| GET /, POST / | Accessible summaries only. Member/admin creates with name, description and icon → private board owned by caller. |
| GET B | Identity, capabilities, defaults and layout, sanitized widget descriptors. Private allows owner/editors, specific adds named viewers, workspace adds all including guests. |
| PATCH B | Owner/editor submits details, defaults and/or complete grid with widget additions, changes and removals → updated revision. |
| GET B/options/ | Owner/editor receives owner project choices and compatible axes. Limit to configuration metadata. |
| PUT B/access/, POST B/transfer/, DELETE B | Owner or workspace admin sets mode and grants, transfers to active member/admin or deletes. Editors must be members/admins. Admin management list at GET management/ gives IDs and access metadata only, never private report data. |
| POST B/duplicate/ | Any viewer including guest submits new name → independent private copy per [model](../data-model.md). |
| POST B/results/ | Viewer sends personal overrides and widget IDs → revision and per-widget typed result, freshness and timestamp. |
| POST B/widgets/{id}/detail/ | Same filters plus optional bar/slice bucket and cursor → scoped work items or metric readings. |
| POST B/widgets/{id}/export/ | Same selection and format png/csv → image/png or text/csv attachment. Plane CSV includes all matching ID, title, state, assignee and due date. Escape spreadsheet formulas. |

Support number, bar, line, pie/donut, table and external number. Plane settings include project IDs, count/estimate/cycle progress, compatible state, state group, priority, assignee, label, cycle, module or created/completed date dimensions. Require date axis for lines and cycle scope for progress. Tables require allowlisted columns, sort with ID tie-break and limit 1–50. Apply date, priority, label and assignee fields plus overdue, open and priority threshold per [research](../research.md). Intersect configured eligible projects with caller memberships and visible items for every interactive operation. Empty scope yields empty series/rows without excluded labels. Provide View as table, PNG and CSV menus, in-app bucket drill-in and navigation-free presentation polling every five minutes.

## Sources and controls

Owner/editor POST B/sources/test/ accepts draft or existing source reference plus edits. Perform one immediate logical GET and return status and masked first 4096 bytes. Save through widget settings. Header value is write-only, return has_header. Restrict header names to safe application headers, exclude transport overrides, reject URL credentials and mask secrets before truncating diagnostics. Parse a bounded key/index JSON path without executable expressions. Missing or nonnumeric values fail.

Validate HTTP(S) and all resolved addresses at save, test, scheduled refresh and each hop. Deny localhost, loopback, link-local and reserved targets. Allow private hosts only under matching self-managed admin approval. Pin approved addresses, retain TLS hostname verification, cap redirects at five, strip credentials across origins and require fresh authorization to attach new ones. Bound entire retrieval including DNS and streaming to ten seconds and 1 MB decoded. Enforce intervals independently of board opening. Return stale/unavailable warnings, with sanitized tooltip status/excerpt only for editors and owners. Never return secrets in logs or exports.

Workspace admin GET/PATCH settings/ manages internal approvals, public switch and digest sender. Instance admin configuration exposes separate public and external switches. Enforce switches in API and workers including cached reads, downloads and queued mail. Hide disabled metrics and stop tests and polling.

## Delivery

Owner/editor GET/POST B/digests/ and PATCH/DELETE B/digests/{id}/ use [schedule and recipient fields](../data-model.md). Show resolved audience and current owner scope before saving or sending. POST B/digests/{id}/send/ with idempotency key queues the whole subscribed audience. Self-only configuration provides preview. Deduplicate normalized addresses across member and external entries. Use saved owner results, inline numbers, light PNG per widget and CSV of displayed rows per Table. Send separate messages. GET then POST `/api/public/dashboard-unsubscribe/{token}/` confirms then idempotently suppresses only that digest/address using a signed personal token.

## Publication

Owner/admin PUT or DELETE B/publication/ enables or retires access. POST B/publication/rotate/ replaces page link. While enabled owner/editor GET B/publication/ copies link and POST B/publication/embeds/ issues expiring iframe HTML for Confluence, Notion and Google Sites. Configure frame policy for supported hosts on embed routes only.

Space routes `/dashboards/{token}` and `/dashboard-embeds/{token}` consume corresponding GET paths under `/api/public/` with trailing slash. Append `widgets/{id}/{table|csv|png}/` for public actions. Check token kind, generation, expiry, both public gates, workspace, owner and deletion before every response. Return generic 404 on failure. Use no-store and no-referrer, bypass CDN caching and redact tokens in logs.

Allowlist layout, safe generated titles, chart styles, anonymous buckets, aggregate values and displayed table count only. Suppress identifying labels and free text, contacts, item details, comments, source metadata and diagnostics in payloads, images and files. Public table/CSV show only displayed aggregates. PNG mirrors public rendering. No filters, drill-ins or editing.
