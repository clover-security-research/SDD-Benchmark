# Time tracking interfaces

Proposed JSON routes use trailing slashes, UUIDs, ISO dates, UTC timestamps, integer minutes and decimal strings for prices. Use existing session authentication under /api/ and existing API key identity and pagination under /api/v1/. Document v1 with drf-spectacular. Return 200 for reads/updates, 201 for creates, 204 for deletes, 202 for jobs. Errors include code, detail and optional field errors. Use 400 for validation, 403 for forbidden actions, indistinguishable 404 for invisible or unknown objects, 409 for locks/conflicts and 429 with Retry-After for throttling.

## Worklogs (FR-001–007)

Both prefixes expose /workspaces/{slug}/projects/{project}/work-items/{issue}/time-entries/ GET and POST and {entry}/ PATCH and DELETE. Resolve item reference through the same scoped resolver before lookup. Example POST

```json
{"date":"2027-02-22","duration":"1h 30m","description":"Workshop","billable":true}
```

Accept minutes instead of duration, never both. 1.5 hours and 90m normalize to 90. Default person to actor and billable to project setting. Only project admins may credit or correct another participant. Require active project and workspace membership, enabled project and item visibility for logging, including archived and closed items. Date changes check both sheets. External creates set integration source. Disabled logging returns 403 with detail “Time tracking disabled”. Retain readable history.

List newest first with id, person/avatar, date, minutes, description, billable, source and permitted value/currency only. App item summary returns logged minutes, optional time estimate and max(estimate minus logged, 0). All item viewers see Time. Place timer next to assignee and running code/elapsed in workspace header. GET /api/users/me/time-timer/ returns generation, authorized active item, start and frozen end. POST start/, preview-stop/ and stop/ require generation, start target or confirmed segment edits (duration, description, billable). Switch saves old interval first. Refresh on conflict, focus and short polling. Redact inaccessible targets.

## Workspace app (FR-008–019)

Relative to /api/workspaces/{slug}/time/. Enforce current permissions server-side.

| Route | Contract |
|---|---|
| settings/, projects/{id}/settings/, members/{id}/billing/ | GET/PATCH [configuration](../data-model.md) by workspace admins, project admins for project settings. Instance admins use /api/instances/time-tracking/ GET/PATCH. |
| items/?q=, items/resolve/ | GET recent 30-day assignment, creation, comment or logging matches. POST references as Plane URLs, codes or UUIDs. Return only enabled member-visible id, identifier, title, state, priority and project. Never fetch pasted URLs. |
| weeks/{monday}/ | PUT open own sheet. Return id, status, revision, seven local dates, pinned and logged rows with source totals, activity and recipient preview. Hide unavailable item details. Default UI to current local week with previous/next. |
| weeks/{monday}/rows/, import/, cells/ | Owner POST rows by reference or multipart CSV with item column and optional date,minutes pair. Deduplicate rows, apply valid totals as grid edits, report generic row failures. DELETE rows/{issue}/ unpins only. PUT cells/ with issue, date, total_minutes and revision returns updated cell and revision. |
| sheets/{id}/submit/, approvals/ | Owner POST submit returns actual routing and basis. Notify in-app and email. GET approvals lists assigned submitted sheets or all for admins, including person, total/billable minutes, project groups, activity and review token. Limited review projection grants no item navigation rights. |
| sheets/{id}/comments/, reject/, approve/, reopen/ | POST text, mandatory rejection reason, reviewed token or admin reopen respectively. Return new status and revision per [transition rules](../data-model.md). |
| approvals/bulk/ | POST selections of sheet ID and token. Independent transactions return one status and explanation per selection. Refresh queue afterward. |
| calendar/, calendar/sync/ | Owner PUT published HTTPS URL, GET host and health only, DELETE disconnect. POST manual sync once per minute including paused feeds. Disabled calendar blocks sync and conversion. |
| suggestions/, suggestions/{id}/convert/ | GET grey chips for current and previous local weeks, ignoring transparent/free and all-day events. Match visible codes in title or description. POST optional issue, required unless unique match. Revalidate visibility and return created entry IDs or prior conversion on retry. |

## Reporting and exports (FR-020–025)

Same workspace prefix. Finance means active workspace admin or active billing manager. Recheck on each request and worker execution. Omit all monetary fields and derived data for others, including errors and activity.

- Finance GET/POST rates/ and PATCH/DELETE rates/{id}/ manage dated defaults and overrides.
- POST reports/run/ accepts preset (utilization by person, hours or profitability by project), inclusive from/to, group_by (project, person, client, week, label) and project/person/billable/approval filters. Return as_of, scoped choices, groups and totals with hours, billable and approved hours, utilization (null at zero), finance-only amounts per currency and missing flags. Count distinct entries overall even with overlapping labels. Include unassigned groups.
- GET/POST reports/ lists or saves named definitions in sidebar. GET reports/{id}/ via workspace Time link applies live viewer scope to definition and execution. Preserve restrictive inaccessible filters as empty matches. Ordinary users see only their current projects, finance sees workspace scope.
- Finance POST exports/ with kind billing or payout, YYYY-MM, format and billing client or project queues one file per currency. GET exports/{id}/ returns state. Email authenticated download/ link when ready. GET download/ streams privately after authorization. POST sent/ returns sent metadata or 409 stale. No reusable public storage URL.
- Standard UTF-8 CSV columns Date,Person,WorkItem,Description,Hours,BillRate,Amount. Billing uses approved billable entries only by local month. Xero adapter maps client to ContactName, configured InvoiceNumber, InvoiceDate, DueDate, AccountCode and TaxType, combined work details to Description, hours to Quantity and rate to UnitAmount. Validate receiving profile before use. Payout columns Person,Hours,CostRate,TotalOwed grouped by contractor and cost rate with person totals across rates, including approved nonbillable work. Sum rounded lines. Quote CSV safely and neutralize spreadsheet formulas in text. Block affected files on unavailable prices.
