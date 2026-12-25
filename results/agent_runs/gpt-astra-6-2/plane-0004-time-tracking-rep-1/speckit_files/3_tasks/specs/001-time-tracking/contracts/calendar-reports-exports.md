# Calendar, reporting and financial interfaces

Browser paths are relative to `/api/workspaces/{slug}/time/`. All operations recompute current workspace membership and the specific capability. Finance means an active billing manager or workspace admin.

## Calendar

| Method and subpath | Contract |
| --- | --- |
| GET/PUT/DELETE `calendar/feed/` | Owner-only singleton. PUT accepts a secret published ICS address and replaces or resumes the connection. GET returns host, last attempt/success, healthy/failed/paused state, failure count, safe status/name and at most 2 KB of safe plain text. DELETE clears the secret and unused suggestions, retaining converted entries. |
| POST `calendar/feed/sync/` | 202 when queued, 429 with retry timing within one minute. Worker syncs every 15 minutes for owners active within seven days. Calendar-off suspends fetching and conversion. Ten consecutive failures pause and notify once. |
| GET `calendar/suggestions/` | Owner-only day chips for current and previous local week. Each includes occurrence id, title, local display dates/times, elapsed duration, accessible unique item match if any, and conversion state. Only timed busy events qualify. |
| POST `calendar/suggestions/{id}/convert/` | Optional explicit item reference or use the proposed match. Resolve access again. Create calendar-origin time once, including any midnight splits, and return entry ids on retries. Sync uses stable occurrence identity for recurrence exceptions. |

Only authorized calendar workers receive decrypted addresses. Apply destination policy per hop, limit to five redirects, 20 seconds overall and 5 MB. Record only a sanitized diagnostic from an allowed endpoint, bounded after encoding. Suppress disallowed destination bodies. Plain-text rendering and redaction cover URL paths, credentials and secret query parameters.

## Reports and administration

| Method and subpath | Contract |
| --- | --- |
| POST `reports/run/` | Supply preset (utilization by person, hours by project, profitability by project), date range, grouping (project/person/client/week/label), and optional project, person, billable, approval-state filters. Return grouping keys, minutes, billable and approved minutes, utilization when applicable and scope-filtered overall totals. Finance may also receive value, cost, margin and missing-rate indicators by currency. |
| GET/POST `reports/`, GET/PATCH/DELETE `reports/{id}/` | Workspace participants create named definitions. List visible saved definitions in the sidebar. Owner maintains their definition. Share its authenticated workspace link. Opening runs it against the current viewer's scope. Only configuration is stored or shared. |
| GET/POST `rates/`, PATCH/DELETE `rates/{id}/` | Finance only. Supply person, effective date, currency, default hourly cost/bill rates or project-specific hourly bill rate. Responses use decimal strings. Preserve sent snapshots through rate changes. |
| PATCH workspace time settings, participant finance settings and project settings | Workspace admin sets default reviewer, rounding (1/5/6/15), calendar suggestions, authorized destinations and billing managers. Finance designates hourly contractors. Project admin sets existing tracking toggle, client and billable default. Apply instance entitlement and operator network policy server side. |

Ordinary report viewers see their current member projects only. Finance sees all workspace entries. Project group filters intersect that scope before detail, aggregation or cache lookup. Omit monetary fields from all ordinary projections, including error and download payloads. Select effective rates by work date. Value uses billable hours, cost uses all hours, margin subtracts like-currency cost from value. Report missing inputs explicitly, and preserve independent currency totals. Label groups may overlap. Count each distinct entry once in the grand total. Zero logged hours yields undefined utilization. Cache at most ten minutes per equivalent authorized scope and query.

## Export requests and files

| Method and subpath | Contract |
| --- | --- |
| POST `exports/` | Finance submits month, kind (billing/payout), format and scope. For billing choose exactly one client or project and CSV or Xero CSV. Payout CSV includes designated contractors. Return 202 and job id. Worker rechecks finance and selects live approved entries, failing with actionable missing-rate details where necessary. |
| GET `exports/{id}/` | Finance sees runner, scope/month, status, currency files, included counts, amounts, failure details, and sent actor/time. On completion email the runner an expiring authenticated link. |
| GET `exports/{id}/files/{file}/` | Recheck finance and link expiry at delivery. Serve the private file without exposing a reusable public object URL. |
| POST `exports/{id}/sent/` | Under the accounting locks, compare all currently eligible entry ids, approved state, hours and computed line amounts/currencies with the generated manifest. On change return 409 requiring regeneration. On success freeze the snapshot and timestamp. Repeated sends preserve the first receipt. |

Billing CSV columns are work date, person, item identifier, description, hours, bill rate, currency and amount. Include approved billable entries only. Payout CSV totals each contractor's approved billable and non-billable time and cost by currency, one file per currency. For mixed effective costs retain entry-level detail in the manifest. Use decimal calculation on full minutes and currency minor-unit rounding on each settlement line, then sum settled lines. Neutralize spreadsheet formulas in user-controlled text. Handle commas, line breaks and quotes using a CSV writer.

For Xero billing use the customer-invoice import template with its original headers. Set ContactName to the client, InvoiceNumber to the stable export reference per client/currency, Description to the entry's work date, person, identifier and description, Quantity to hours, UnitAmount to bill rate and Currency to the settlement currency. Verify imported quantities and rounded line amounts against the manifest, including fractional-hour examples. Expose generation errors for missing client or unrepresentable lines. Leave organization-specific optional accounting fields blank. [Xero customer-invoice import](https://central.xero.com/0/article/Import-customer-invoices-GL)
