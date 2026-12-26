# Time tracking HTTP and web contracts

All paths below are proposed, relative to the mounts in `apps/api/plane/urls.py`. IDs are UUIDs, local dates use YYYY-MM-DD, instants are offset-aware ISO 8601, and JSON field names use snake_case. Session requests use the existing app authentication and CSRF handling. Public v1 uses its authenticated API token principal, pagination and throttles. Both adapters call the same authorization and mutation service.

## Entry and resolution interfaces

| Mount | Resource |
| --- | --- |
| App | `/api/workspaces/{slug}/projects/{project_id}/issues/{item_id}/time-entries/` |
| Public | `/api/v1/workspaces/{slug}/projects/{project_id}/work-items/{item_id}/time-entries/` |
| Both | `workspaces/{slug}/time/items/resolve/` under the respective mount |

GET collection returns newest-first entries. POST creates (201) and defaults a missing local_date to today in the time owner’s timezone. GET/PATCH/DELETE `{entry_id}/` reads, changes (200) or deletes (204). Resolve via POST `{"reference":"OPS-17"}`. Accept UUID, identifier, canonical `/{slug}/browse/OPS-17/` or local Plane full/archived issue permalink. Parse links locally and require the configured Plane origin and selected workspace. Unknown, foreign, disabled and inaccessible references produce the same generic 404. Successful resolution returns item UUID, identifier, title, project, state and priority. All mutations recheck the item even after resolution.

Example create body: `{"local_date":"2027-02-22","duration_minutes":90,"description":"Workshop","billable":true}`. Support `duration` as an alternative human input (decimal hours or explicit h/m); require one duration representation. Default person to the principal and billability to the project. Only project admins acting within the project may supply another eligible person. Source is server-assigned (`manual` via the item form, `api` via public v1); dedicated timer, grid and calendar commands assign their own sources. Return persisted minutes, person and avatar summary, item, local date, description, billability, source and ID. Only finance-authorized callers can receive a currency and monetary value. Project role alone grants no access to finance fields, including nested payloads, input errors or activity.

| Status | Client behavior |
| --- | --- |
| 400 | Field errors for minutes outside 1–1,440 or text over 2,000 characters. On a known accessible item where logging is disabled, return `{"code":"time_tracking_disabled"}`. |
| 403 / 404 | Denied operation on an otherwise visible resource / hidden or unknown resource. Never return hidden item metadata in errors, CSV results or suggestion matches. |
| 409 | Conflict with approved week, protected deletion, stale timer/review version, insufficient cell total or stale export. Include authorized identifiers and a stable machine-readable code. |
| 429 | Throttled manual sync; include retry interval. |

## App commands

The following paths are relative to `/api/workspaces/{slug}/time/`, except the global timer. Successful writes return the committed state. Restrict timesheet owner resources to the current member. Assigned reviewers get only the review projection for their routed sheets; workspace admins can review every submitted sheet. Recheck the current principal at every read, mutation and download.

| Method and resource | Input and observable result |
| --- | --- |
| GET `items/recent/` | Optional search query; return accessible tracking-enabled items touched in the last 30 days by assignment, creation, comment or logging. Use the resolver's peek fields. |
| GET `weeks/{monday}/` | Open or retrieve owner's local ISO week, including persisted rows, seven daily totals in minutes, contributing sources, status, version, approver preview/assignment and activity. |
| PUT / DELETE `weeks/{monday}/rows/{item}/` | Persist an empty row idempotently or remove an empty row. Removing a populated row conflicts. |
| PUT `weeks/{monday}/rows/{item}/cells/{date}/` | Set `total_minutes` for owner's date; return actual rounded total, immutable-source subtotal and editable grid contribution. Reject a negative residual or a contribution that cannot be represented at the configured increment. Repeated identical inputs produce the same entry, and a zero contribution deletes it while retaining the row. |
| POST `weeks/{monday}/import/` | Multipart weekly CSV using the import contract. |
| GET `/api/users/me/time/timer/`; POST `start/`, `stop-preview/`, `stop/` beneath it | Global per-user state including timer ID and start time. Start takes workspace/item and a client operation UUID. Switching persists the prior elapsed duration once. Preview freezes elapsed time in the editable stop form; confirmation sends timer ID, captured stop instant, edited duration/description/billability and operation UUID. Cancel leaves the server timer running. Reject stale timer IDs. Failed persistence preserves the current timer. Reconcile server state across tabs on change, visibility/focus and bounded polling, including across workspaces. |
| POST `weeks/{monday}/submit/` | Return assigned reviewer IDs or pending status with explanation. Recompute on resubmission. Empty weeks allowed. |
| GET `approvals/`, GET `approvals/{sheet}/` | Queue and detail include contributor, total/billable minutes, grouped project entries, activity and reviewed version. No financial data for ordinary reviewers. |
| POST `approvals/{sheet}/{action}/` | Actions `comment` (text), `reject` (required reason), `approve` (expected version), `reopen` (workspace admin). Self-approval forbidden. On change since review, return 409 and require a fresh detail read. On sent export conflict, return blocking export reference visible to admin. |
| POST `approvals/bulk-approve/` | List of sheet ID/version pairs; return one status or conflict per sheet in request order. Commit eligible sheets independently; refresh queue. |
| GET/PUT/DELETE `calendar/feed/`; POST `calendar/feed/sync/` | One owner feed. PUT accepts a published address; GET returns only host, sync time, paused flag, consecutive failures and sanitized diagnostic. Manual sync returns 202 or 429. Disconnect removes outstanding chips and credentials. |
| GET `calendar/suggestions/?week={monday}`; POST `calendar/suggestions/{id}/convert/` | Owner-only chips for eligible busy occurrences. Include optional authorized match. Convert accepts chosen item or confirmed valid match and returns the entry ID, also on a retry of a successful conversion. |
| GET/POST `rates/`; PATCH/DELETE `rates/{id}/` | Workspace admin or billing manager. Specify person, effective date, currency, decimal-string bill and cost rates or a project-specific bill-rate override. Unset and explicit zero are distinct. |
| GET/POST `reports/`; GET/PATCH/DELETE `reports/{id}/` | Named definitions with workspace member access; owner manages their definition. Share URL locates the definition. Reapply current membership before showing filter labels or running a saved report. |
| POST `reports/run/` | Supply a saved definition ID or inclusive start/end dates, grouping (project/person/client/week/label) and optional project, person, billability and approval-state filters. Presets are Utilization by person, Hours by project and Profitability by project. Return snapshot instant, minutes, billable and approved minutes by group and grand total. Utilization shows billable share (undefined for zero hours). Finance adds per-currency decimal-string value/cost/margin and missing-rate hours. Recompute scope for every cached response. |
| POST `exports/`; GET `exports/{id}/`, `exports/{id}/download/`; POST `exports/{id}/send/` | Finance only. Request kind, month and scope (billing/Xero require one client or project). Return 202 with export ID; use the file layouts and import semantics in [csv.md](csv.md). Email links point back to the authenticated application. Detail returns file status, period, requester, missing-rate problems and sent time. Protect bytes at retrieval; revalidate approval and manifest on send. Return 409 for a stale draft. |

## Web and settings

Register the workspace routes in `apps/web/app/routes/core.ts`. `/{workspace}/time/` opens the current week, with links to Approvals and Reports; saved report links open the definition within that workspace. Mount the Time tab and assignee-adjacent timer in shared item detail/peek and current timer in the workspace header. Show logged minutes, and estimate and remaining only for a time-based estimate. Use the local date and timezone of the time owner. The UI should reflect permissions supplied by the API, with server checks on every action.

Extend the existing project settings API with client (maximum 255 characters), billable default (true) and existing project switch. Workspace admin settings expose default approver, rounding increment (1, 5, 6 or 15), suggestions toggle and permitted calendar hosts/ranges within deployment bounds. Members settings exposes explicit billing-manager and contractor flags. Instance administration exposes the availability gate. Apply deployment availability and project enablement on every logging surface, including public v1.
