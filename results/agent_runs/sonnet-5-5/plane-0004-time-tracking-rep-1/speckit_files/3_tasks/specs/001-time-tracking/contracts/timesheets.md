# Contract: My timesheet

| Method & path | Purpose |
|---|---|
| `GET  /workspaces/<slug>/timesheets/current/?week=YYYY-MM-DD` | Get-or-create the caller's week. Returns `{id, week_start, status, content_version, goes_to{id,display_name}\|null, rows[], totals, rejection_reason?, comments[]}`; stamps `last_opened_at` |
| `GET  …/timesheets/<id>/` | Same, by id; owner only (403 otherwise) |
| `POST …/timesheets/<id>/rows/` body `{reference}` | Add row from link / `KF-142` / UUID. Idempotent: returns existing row. Unknown/inaccessible → `404 work_item_not_found` |
| `DELETE …/timesheets/<id>/rows/<row_id>/` | Remove row (only if no entries that week) |
| `PUT  …/timesheets/<id>/cells/` body `{issue, date, duration, expected_minutes?}` | Create/update the single `timesheet`-source entry. If `expected_minutes` differs from stored → `200` with `updated_elsewhere: true` and current value, no overwrite of other sources |
| `GET  …/timesheets/search-issues/?q=` | Candidate rows: assigned/created/commented/logged in last 30 days, accessible only |
| `POST …/timesheets/<id>/submit/` | draft→submitted, routes approver, notifies. Zero hours allowed |

**Row**: `{id, issue{id, identifier, title, state{id,name,group}, priority, project{id,name,identifier}}, cells{"2026-12-21": minutes}, total}`; cell totals include all sources.
**Errors**: `week_locked` for approved weeks; non-owner → 403.
