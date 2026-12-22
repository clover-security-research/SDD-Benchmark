# API and file contracts

These are proposed route suffixes under the repository's existing API prefixes. UUIDs identify resources, dates are ISO calendar dates, and timestamps are UTC. Minute counts are integers and monetary decimals are serialized as strings. Standard DRF list pagination and authentication apply.

## Worklogs and timer

| Surface | Route | Contract |
| --- | --- | --- |
| Session | `/api/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/time-entries/` | GET newest-first entries and totals, native estimate, mapped remaining minutes. POST manual entry. PATCH or DELETE with appended entry UUID. |
| Integration | `/api/v1/workspaces/{slug}/projects/{project_id}/work-items/{issue_id}/time-entries/` | GET list or entry detail, POST API entry, PATCH or DELETE by entry UUID. Existing API-key identity and throttle apply. |
| Both | Workspace time item resolver under the respective API prefix | Resolve link, project identifier plus sequence number, or UUID within the current workspace. Return issue UUID, identifier, title, state, priority and project. |
| Session | `/api/users/me/time/timer/` | GET active timer or null, including UUID, visible item identifier, start time and optional frozen stop time. POST to `start/`, `prepare-stop/` or `confirm-stop/` with an idempotency key and expected timer UUID for stop actions. |

Entry input includes date, duration, optional description and billable flag. Recognized manual/timer text formats include `1h 30m`, `1.5` (decimal hours) and `90m`. JSON integrations may use integer minutes. Actor defaults to self, with person on create restricted to eligible admin delegation. An entry PATCH cannot change its person, work item or provenance. An entry duration update replaces that entry. A cell write adjusts the grid-owned entry only. The same eligibility and week-lock checks apply to each path. Read responses include entry UUID, item, person, local date, minutes, billable and provenance. They include monetary value or missing-price status only for current finance viewers with access to the work item.

Start takes workspace and work item, and returns the active timer plus the automatic prior entry reference if present. Concurrent starts serialize. On a failed prior save the active timer remains recoverable. Prepare-stop freezes elapsed time and returns form defaults. Confirm-stop saves the editable fields atomically. Clients reconcile from server state after an action, focus change or regular polling.

## Workspace Time session routes

All suffixes below are scoped under `/api/workspaces/{slug}/time/`.

| Method and suffix | Request and response |
| --- | --- |
| GET `timesheets/mine/` | Optional Monday date, default current week. Create on first open. Return week ID, state/version, seven dates, totals, rows, cells and editability. |
| GET `items/search/` | Query or exact reference. Search recent interactions within 30 days and apply access/eligibility. Return canonical item cards. |
| POST/DELETE `timesheets/{week}/rows/` | POST reference, returning the canonical row even if already present. DELETE by row ID for an empty row. |
| PUT `timesheets/{week}/cells/` | Item reference, date and total minutes or blank. Return authoritative total, independent minutes, grid minutes and sheet content version. |
| POST `timesheets/{week}/import/` | UTF-8 CSV with `work_item,date,total_minutes`. Report each input row number, canonical item when resolved, status and actionable reason. Reject repeated item/date cells within the same upload. Apply valid cells independently. |
| GET `timesheets/{week}/submission-preview/` | Current assignment candidate, routing reason and week version. |
| POST `timesheets/{week}/submit/` | Recalculate assignment, submit and notify. Return stored routing and current version. |
| GET `approvals/`, GET `timesheets/{week}/` | Review queue, totals with billable minutes and per-project summaries, permitted entry details and version. Exclude the reviewer's own weeks. |
| POST `timesheets/{week}/{comment,reject,approve,reopen}/` | Comment text or rejection reason as applicable. Approve and reject carry reviewed version. Reopen requires admin and includes reason for any blocked transition. Return updated state/version and activity. |
| POST `approvals/bulk-approve/` | Array of week IDs and reviewed versions. Return independent outcome and current version or error per item in input order. |
| GET `timesheets/{week}/activity/` | Authorized, scoped review and change history. |
| GET/PATCH `settings/` | Workspace admin settings. Keep project settings on the existing project surface with project admin authorization. |
| GET/PUT/DELETE `calendar/feed/` | Owner-only status, setup or replace URL, or disconnect. Response exposes host, timestamps, safe failure/status and bounded inert diagnostic. |
| POST `calendar/feed/sync/` | Schedule an admitted request and return 202. Return 429 with retry timing when throttled. |
| GET `calendar/suggestions/`, POST `calendar/suggestions/{id}/convert/` | List own eligible period. Convert against suggested or replacement item, returning entry and replay status. |
| GET/POST `reports/saved/`, GET/PATCH/DELETE `reports/saved/{id}/` | Workspace-visible definitions and stable links. Only owner or workspace admin changes an existing definition. Project/person facets displayed to each reader follow their scope. |
| POST `reports/query/` | Preset or normalized definition, optionally via saved ID. Includes date range, project/person/billable/approval filters, project/person/client/week/label dimensions. Returns as-of time, bounded snapshot expiry, rows and totals. Include monetary buckets and missing-rate counts only for finance. |
| GET/PUT/DELETE `finance/rates/`, PATCH `finance/contractors/{person}/` | Finance-only effective date, scope, kind, currency and decimal amount maintenance, and contractor classification. Rate IDs identify updates or deletes. |
| GET/PUT/DELETE `finance/grants/{person}/` | Workspace-admin billing-manager grant management. |
| GET/POST `finance/exports/`, GET `finance/exports/{id}/` | Finance-only history and async request/status. Request month, billing client/project or payout scope, format, and Xero fields when applicable. Status gives a blocking missing-rate list when needed. |
| GET `finance/exports/{id}/files/{file}/`, POST `finance/exports/{id}/mark-sent/` | Current finance check on each download or mark sent. Private storage behind authorized retrieval. Email links return through Plane. Invalidated files cannot be retrieved or sent. |

Report queries use approval state from the entry's week, with total, billable and approved minutes in each bucket. Utilization reports include billable-to-logged ratio. Missing rate flags identify missing bill and cost separately. Currency buckets include value, cost and margin when calculable, with explicit unavailable margin for mismatched currencies. Multi-label grouping may overlap. Grand totals count each entry once.

## Files and errors

- Billing CSV columns are `date,person,work_item,description,hours,bill_rate,amount,currency`. Include only approved billable entries in the selected month and scope. Split output by currency.
- Xero billing CSV retains the [official customer invoice template](https://central.xero.com/0/article/Import-customer-invoices-GL). Each line uses the exact customer name and invoice reference, entry details in Description, hours in Quantity, rate in UnitAmount and the proper currency. An accompanying billing detail file retains the calculated amount and date. Match the reference/date per invoice and verify precision against a Xero import fixture.
- Payout CSV columns are `contractor,hours,cost_amount,currency`, grouped by contractor in one file per currency. Include all approved hours for explicitly classified contractors and compute per-entry cost before aggregation.
- Use the existing CSV escaping and formula-neutralization conventions. Validate column names, date and minute inputs, limit import size and return per-row errors. Calendar diagnostics and work descriptions render as text.
- Errors include stable `code`, `detail`, and field or row context where safe. Use 400 for invalid duration, date, cell or reference format, 403 for disallowed role actions, and 404 for inaccessible or foreign resources. Use 409 for `tracking_disabled`, `week_locked`, `stale_week_version`, `timer_changed`, `sent_export_blocks_reopen`, `export_invalidated` and approved-time deletion conflicts. A conflict can include a reviewable week/entry reference when the actor has permission. No error includes feed secrets, inaccessible project details or private rates.
