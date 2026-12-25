# Dashboard HTTP and UI contracts

Use DRF JSON, UUID IDs, ISO timestamps and trailing slashes for API routes. Fields and limits follow [the model](../data-model.md). Return 200 reads/updates, 201 creates, 202 jobs with run ID, 204 deletes, 400 field errors, 401 unauthenticated, 403 denied action, 404 unavailable resource, 409 stale revision and 429 throttled. Require CSRF for session mutations and expected revision for edits. Never serialize credentials, cache keys or raw exceptions.

## Workspace API

Base B = /api/workspaces/{slug}/dashboards/ and D = B{dashboard_id}/. Require enabled workspace and active membership on every operation. Private admits owner and editors, specific adds named viewers, workspace adds all including guests. Admin management by ID returns management metadata only unless independently admitted.

| Method and suffix | Contract |
|---|---|
| GET / POST B | Paginated visible summaries / create from name, description and appearance as admin or member. |
| GET / PATCH / DELETE D | Reader gets metadata, capabilities, saved defaults and ordered safe widget descriptors. Owner/editor patches details or defaults. Owner/admin deletes. |
| GET / PUT D access/ | Owner/admin read or atomically replace audience and member roles. POST D transfer/ takes successor user ID. |
| POST D duplicate/ | Any reader supplies copy name and receives new private ID. Server clones protected configuration. |
| GET D choices/ | Owner/editor gets current owner project IDs and names and applicable configuration choices. Exclude work rows. |
| POST D widgets/ and GET / PATCH / DELETE D widgets/{id}/ | Owner/editor create or manage one configuration. Protected fields represented by header_name and has_value. PUT D layout/ takes complete list of widget IDs and rectangles. |
| POST D results/ | Reader submits widget IDs and personal filter overlay. Return revision, as_of, per-ID status ok/empty/error/stale/unavailable, typed scalar, series, displayed rows or measurement, and safe warning. No client-selected principal. |
| POST D widgets/{id}/{table,drill,csv,png}/ | Same overlay plus optional validated group key for bar/slice and pagination cursor for JSON. Recompute scope. Return matching rows or image/png or text/csv attachment. Plane CSV includes ID, title, state, assignee and due date for underlying filtered items. Escape spreadsheet formulas. External returns displayed measurements only. |
| POST D sources/test/ | Owner/editor submits URL, optional same-dashboard widget ID, header operation and path. One immediate retrieval returns status, masked first 4096 bytes when available and numeric field choices. Omitted header retains existing binding, explicit clear removes, replace supplies new name/value. Require replacement on credentialed origin change. Editor-only widget detail includes latest masked diagnostics. |
| GET / POST D digests/ and PATCH / DELETE D digests/{id}/ | Owner/editor manages schedules and selections. Return next due, last sent and subscription status. POST D digests/{id}/send/ takes idempotency UUID and uses saved recipients without changing next due. |
| POST D publication/{enable,disable,rotate}/ | Owner/admin changes publication. GET D publication/ supplies active page URL to owner/editor. POST D publication/embeds/ issues iframe code and expiry to owner/editor. |
| GET / PATCH B settings/ | Workspace admin manages sender and public permission. Internal destination list writable only on self-managed instances. Use existing instance configuration API for instance admin switches and workspace feature controls for rollout. |

## Anonymous interfaces

- GET /dashboards/{anchor} and /embed/d/{token} serve Space pages. GET /api/public/dashboards/{kind}/{key}/ where kind is page or embed returns sanitized layout and widgets. GET beneath it at widgets/{id}/{table,csv,png}/ returns only that same aggregate projection as JSON or attachment. Validate key type, signature and expiry as applicable, current anchor or generation, all gates, owner and widget parent each time. Return generic 404 on failure. Use private no-store including SSR and files, exclude tokens from logs and referrers. Permit framing on embed responses only, including proxy headers.
- Allow only position, kind, opaque widget ID, safe generated captions, numeric aggregates, nonidentifying date/priority/state-group categories, generic numbered labels for sensitive categories, external numeric series and displayed table count. Omit arbitrary text, underlying IDs, filters, contacts, source metadata and diagnostics from markup, hydration, tooltips and file metadata. No drill, edits or filters.
- GET /api/public/dashboard-unsubscribe/{signed_delivery_id}/ renders confirmation without login. POST confirms idempotently for only the bound digest/address. Reject invalid signatures. No address in URL or response.

## Client behavior

Web sidebar opens list and create flow. Show controls by capability. Keep personal overlays in current view only, with explicit save-defaults action. Present hides navigation and controls, refreshes every five minutes and cancels timers on exit. Discard late responses after scope changes. Provide all three widget actions and bar/slice drill. Show stale badge and editor-only tooltip. Explain owner-visible disclosure at recipient selection and Send now, including self-only preview. Copy link and fresh iframe while published. Place Internal sources under Settings → Dashboards.
