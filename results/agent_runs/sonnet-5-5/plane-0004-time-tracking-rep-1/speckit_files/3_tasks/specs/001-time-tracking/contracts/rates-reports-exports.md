# Contract: Rate card, reports, exports

All endpoints in this file other than reports require **billing manager or workspace admin**; others get `403 forbidden`.

## Rate card
- `GET/POST /workspaces/<slug>/time-rates/`, `PATCH/DELETE …/time-rates/<id>/`
- Body: `{member, project?, bill_rate?, cost_rate?, currency, effective_from}`; negatives/non-numeric → `validation_error`; `cost_rate` only without `project`.
- `GET …/time-rates/history/` audit trail.

## Reports (any workspace member; guests only with billing-manager flag)
- `GET /workspaces/<slug>/time-reports/builtin/<utilization|hours-by-project|profitability>/?from&to`
- `POST …/time-reports/run/` body `{range{from,to}, group_by, filters{projects,people,billable,approval_status}, refresh?}`
- `GET/POST …/time-reports/`, `GET/PATCH/DELETE …/time-reports/<id>/`, `GET …/time-reports/<id>/run/`
- Response: `{computed_at, from_cache, columns[], rows[], overlapping_groups, currency_groups?}`; columns `hours, billable_hours, approved_hours` for all; `value, cost, margin` (and `currency`) privileged only. Profitability built-in returns 403 for non-privileged.
- Range: `to ≥ from`, ≤ 2 years, else `validation_error`.

## Exports
- `POST /workspaces/<slug>/time-exports/` body `{kind: billing|payout, format: csv|xero, period: "2026-12", scope{client_name?, projects?, people?}}` → `202 {id, status: queued}`
- `GET …/time-exports/`, `GET …/time-exports/<id>/` → `{id, kind, period, scope, status, created_by, sent_at, files[{id, currency, row_count}]}`
- `GET …/time-exports/<id>/download/?file=<id>` → permission check then 302 to short-lived URL
- `POST …/time-exports/<id>/mark-sent/`
- Billing columns: `date, person, work_item, description, hours, bill_rate, amount`. Payout: `person, hours, cost_rate, amount, currency`, one file per currency. Text cells starting with `= + - @` (or tab/CR) are prefixed with `'`.
