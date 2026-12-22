# Time tracking data model

Use Django UUID records, timestamps and existing workspace, project, issue and user references. Use active-record uniqueness constraints where soft deletion applies. Preserve approval and export lineage.

| Entity | Fields and relationships | Constraints |
|---|---|---|
| Workspace time settings | Workspace, default approver, rounding increment, calendar enabled | One per workspace. Defaults are one minute and calendar enabled. Default approver must be an active eligible workspace participant. |
| Billing profile | Workspace member, billing-manager flag, hourly-contractor flag | Separate flags from role. Grant and revoke billing-manager access through workspace admin settings. |
| Project settings | Existing tracking flag, client name, billable default | Billable defaults to true. Project admin controls these fields. |
| Timesheet | Workspace, credited user, local Monday, timezone used at creation, status, approver or admin-queue route, submission and approval metadata, content revision, last owner open | Unique workspace/user/Monday. Use the local Monday date as identity across year boundaries. Retain previous decisions through activity. |
| Timesheet row | Week, issue, explicitly added flag | Unique week/issue. Empty explicit rows persist. Remove only empty unlocked rows on request. Keep entries visible even in rows created implicitly. |
| Time entry | Row, work date, minutes, description, billable, source, actor, audit timestamps | Date in row's week. Minutes 1–1,440. Description up to 2,000 characters. Unique active timesheet-source row/date. Derive workspace, project and owner from relationships and check their consistency on write. Approval comes from the enclosing week. |
| Timer | User, issue, UTC started and optionally stopped timestamps, local date, version | One active or stopped-pending timer per user globally. Require owner access and eligibility to start. Persist idempotency for successful transitions and their linked entries. |
| Calendar feed | Workspace, person, encrypted URL, hostname, generation, latest successful sync, failure category/status, consecutive failure count, pause and manual throttling state | One per workspace/person. Increment generation on replacement or disconnect. Owner-only access. |
| Calendar occurrence | Feed generation, stable UID/recurrence key, interval, display title, candidate issue, conversion reference | Unique occurrence per feed generation. Keep a conversion receipt scoped by workspace/person and stable feed identity across resync and reconnect. Store converted entries independently of feed lifetime. |
| Rate card | Workspace/person, bill or cost kind, optional project for bill overrides, effective local date, decimal amount, currency | Unique effective date per scope and kind. Resolve project bill override then default bill. Cost uses default cost. Keep currency-specific totals. |
| Saved report | Workspace, creator, name, normalized date range, grouping, filters and preset | Store definitions. Recompute current viewer authorization at read and run time. |
| Export and export lines | Workspace, requester, month, client/project scope, format, lifecycle timestamps, private asset references. Lines retain week and entry IDs, reviewed revision, hours, rate, currency and amounts | Freeze lines at generation. Index week membership for sent and superseded checks. Separate payout files by currency. |
| Week activity | Week, actor, event, timestamp, safe fields and optional comment or rejection reason | Append within the workflow transaction. Use existing issue activity for entry writes and existing delivery after commit. |

## State transitions and locking

- Opening or recording the first entry creates a draft week. Draft submits to submitted. Rejection requires a reason and returns it to draft. Resubmission recomputes the route. Submission without entries uses fallback routing.
- Content edits to submitted weeks increment their revision and add activity in the same transaction. Approval verifies the submitted status and client-reviewed revision under lock and records actor and timestamp. Comments add activity without changing the content revision.
- A move locks both source and destination weeks in stable order and checks them before writing. Timer switches, calendar conversions and CSV applies use the same write transaction rules. An approved sheet blocks every content mutation, including writes that would add an entry. Issue deletion paths lock the issue against concurrent time changes and reject deletion while approved time exists.
- Timers transition from idle to running, running to stopped pending, then saved to idle. A switch atomically saves the previous timer and replaces it. Retry and validation failure preserve the timer or return the already committed result.
- Exports go from pending to ready or failed. Finance can mark a ready export sent only while its included weeks remain approved at the captured revisions. Reopen locks affected records using the same ordering as generation and mark-sent, blocks on any sent export and supersedes affected unsent exports. A successful reopen returns the sheet to submitted.
- Calendar sync leases and generations coordinate scheduled and manual jobs. Ten consecutive failures pause automatic sync. Successful manual sync or reconnect restores automatic sync. Conversion writes the receipt and time entry in one transaction.
