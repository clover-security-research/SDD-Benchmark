# Time tracking HTTP contract

Paths below are proposed additions. Browser workspace paths are relative to `/api/workspaces/{slug}/` and use the existing session and CSRF handling. Public paths are relative to `/api/v1/workspaces/{slug}/` and use `X-Api-Key`. IDs are UUIDs, local dates and Mondays are ISO dates, instants are UTC ISO timestamps, amounts are decimal strings with ISO currency. Use existing API pagination on entry, approval and report-definition lists. The UI uses integer minutes as the canonical quantity.

## Shared entry and timer commands

| Interface | Request and response |
| --- | --- |
| Browser `projects/{project}/issues/{item}/time-entries/`, public `projects/{project}/work-items/{item}/time-entries/` | GET lists newest entries first. POST accepts work date, duration, optional description and billable flag, optional person for a project admin. Returns 201 and the persisted entry. Server assigns source from the command interface, project default when billable is omitted, and sheet from person/date. GET, PATCH and DELETE on `{entry}/` return 200, 200 and 204 respectively. PATCH may move date/item subject to both source and target authorization, enabled/lock rules for recording and target participation. |
| Browser and public `time/items/resolve/` | POST `{reference}` with UUID, Plane work-item URL or project identifier and sequence. Match precisely in this workspace across accessible live items, including archives. Return only an unambiguous item's id, project, identifier, title, state and priority. Unresolvable references share one 404 without metadata. |
| Browser `time/items/recent/` | GET with optional search text returns accessible items with qualifying assignment, creation, comment or logging activity in the last 30 days. Exact reference resolution is independent of recency. |
| Browser and public `time/timer/` | GET returns server time and nullable active timer with id, item and started_at. Only the owner can act. On another workspace's active timer, return only an opaque timer token and start time unless that item's details remain visible to the actor. |
| Browser and public `time/timer/start/`, `time/timer/stop/` | POST start with item reference and expected current timer id (null when idle). Switch saves the prior interval and starts the new one atomically. POST stop with expected id and optional revised duration, description and billable status. Present editable server-derived defaults before confirmation. A successful command returns the current timer and saved entries, including local-midnight splits. A failed switch leaves the old timer intact. |

An entry includes id, workspace/project/item, person display details, work date, minutes, description, billable, origin and sheet id/status. Include monetary fields only in a finance-authorized projection. Item summary returns logged minutes and nullable time-estimate and remaining minutes. Use a 2,000-character description limit. Parse `1h 30m`, `1.5` and `90m` equivalently. Validate and apply the configured rounding once per entry. Reject invalid durations or stored values outside 1–1,440 minutes.

Require an `Idempotency-Key` on replayable timer and create commands. Replays return the original result only after current access checks. Reusing a key with a different payload or sending a stale timer token returns 409. Other conflicts, including approved sheets, return 409 with a stable code. An authorized log in a disabled project returns 400 with `{"code":"time_tracking_disabled"}`. Resolve item visibility first. Unauthenticated requests follow the adapter's authentication behavior. Use 403 for a denied action on an otherwise visible resource and 404 for inaccessible resources.

## My timesheet and approvals

Browser workspace routes use the `time/` prefix.

| Method and subpath | Contract |
| --- | --- |
| GET `weeks/current/` or `weeks/{monday}/` | Owner's sheet, lazily created. Return id, status, revision, seven dates, accessible rows, cell totals and other-source minutes, activity, billable/total minutes and prospective or assigned reviewer/queue. Mark the owner active for calendar scheduling. |
| POST `weeks/{monday}/rows/` and DELETE `weeks/{monday}/rows/{item}/` | Resolve reference and retain one owner-managed item row. Repeat adds reuse it. Delete removes empty row only. |
| PUT `weeks/{monday}/cells/{item}/{date}/` | Body contains desired total minutes and observed revision. Set the single grid entry to total less all other entries. A zero difference removes just that entry. Reject totals below the floor. Round a positive difference as one entry, retaining the other-source minutes exactly. Return actual cell total and revision. |
| POST `weeks/{monday}/import/` | Owner CSV upload with headers `item,date,total_minutes`. Each row uses the same resolver and cell command. Reject duplicate cells, out-of-week dates and invalid totals with line-indexed errors without revealing inaccessible metadata. Validate/apply as one transaction against the observed sheet revision. |
| POST `weeks/{monday}/submit/` | Draft owner submits current revision, including empty sheet. Return submitted time and fixed reviewer/queue. On resubmission route anew. |
| GET `approvals/` and GET `approvals/{sheet}/` | List assigned submitted weeks, all submitted for workspace admins. Detail returns grouped entries, person, total/billable minutes, activity and reviewed revision. Scope assigned guest visibility to this review. |
| POST `approvals/{sheet}/comments/`, `reject/`, `approve/` | Reviewer or eligible workspace admin. Comment requires text. Reject requires reason, returns draft. Approve requires the revision recorded for this reviewer by review detail and locks all entries atomically. Exclude the sheet author from review decisions. |
| POST `approvals/bulk-approve/` | Submit pairs of sheet id and reviewed revision. Return one outcome per pair, including approved, changed since review or inaccessible. Commit each independently. |
| POST `approvals/{sheet}/reopen/` | Workspace admin only. Locked week returns to submitted unless a sent export includes any of its entries. Return 409 if blocked. |

Week revision changes on content corrections, including submitted edits from any source. A new read is required before approving the changed content. Repeated cell and import writes use operation identity to return the original committed revision for exact retries. Otherwise a stale observed revision returns 409 with refresh instructions. Deleting an item containing approved time returns 409 and identifies the affected approved time within the actor's visibility.

## Browser interaction

Place start/stop beside the work-item assignee. The workspace header uses the same active timer record and computes elapsed time from server time. Reconcile on focus, after actions and while the timer is visible so a switch on another device appears without restarting the page. In the enabled project's Time tab, show the summary, optional estimate and remaining minutes floored at zero, followed by entries with avatar, work date, duration, description and billable status.

Workspace Time opens My timesheet at the current Monday. Show the seven-day grid, empty retained rows, recent search and paste/add, and the prospective reviewer before submission. Cell editors show the immutable other-source floor. Display the server-normalized total after saving. Calendar day chips open a conversion confirmation with the matched item or an item picker. Approvals groups detail by project and refreshes a changed week before another approval attempt. Bulk results identify which weeks still need review. Saved report links route to the definition, with metrics and project choices initialized for the current viewer.
