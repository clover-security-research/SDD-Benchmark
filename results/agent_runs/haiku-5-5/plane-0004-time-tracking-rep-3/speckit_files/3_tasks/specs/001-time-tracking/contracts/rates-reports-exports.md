# Contract: Rate Card, Reports, Exports and Settings

**Feature**: [../spec.md](../spec.md) | **Data**: [../data-model.md](../data-model.md) | **Research**: R-7, R-8, R-10, R-11

Base path: `/api/workspaces/{slug}/time-tracking/`.

## Who is a rate viewer

A **rate viewer** is a workspace admin or a person holding an active `BillingManagerGrant` (R-8). Rate viewers are the only callers who receive `bill_rate`, `cost_rate`, `value`, `cost`, `margin`, or the rate card itself (FR-042, FR-043).

## Rate card

Rate viewers only. Any other caller receives 403 `PERMISSION_DENIED` with no rate figures in the body (spec US6 scenario 2).

### List rates

`GET /api/workspaces/{slug}/time-tracking/rates/?user_id=<uuid>`

```json
{
  "rates": [
    {
      "id": "uuid",
      "user": {"id": "uuid", "display_name": "string"},
      "project": null,
      "kind": "bill | cost",
      "amount": "85.00",
      "currency": "EUR",
      "effective_from": "2026-12-01"
    }
  ]
}
```

- `project` set means a per-project bill-rate override (FR-040).

### Create / update / delete rate

`POST /api/workspaces/{slug}/time-tracking/rates/`, `PATCH .../rates/{id}/`, `DELETE .../rates/{id}/`

- `amount` ≥ 0; `currency` is an ISO 4217 code; `effective_from` is a date.
- Duplicate (`user`, `project`, `kind`, `effective_from`) → 409 `RATE_EXISTS`.
- Changing a rate never rewrites a stored entry value; values are computed from the rate in effect on the entry's date at read or export time (US6 scenario 3).

### Rate lookup rule (tested in unit tests)

For entry date D, project P, person U:

- bill rate = latest `bill` override for (U, P) with `effective_from ≤ D`; if none, latest default `bill` for U with `effective_from ≤ D`;
- cost rate = latest default `cost` for U with `effective_from ≤ D`;
- value = `duration_minutes / 60 × bill rate` (billable entries only); cost = `duration_minutes / 60 × cost rate`.

If no rate applies, value and cost are `null` and the UI shows "no rate" to rate viewers.

## Billing managers

Workspace admins only (FR-054).

- `GET /api/workspaces/{slug}/time-tracking/billing-managers/` — list grants.
- `POST /api/workspaces/{slug}/time-tracking/billing-managers/` with `{ "member_id": "uuid" }` — grant (201).
- `DELETE /api/workspaces/{slug}/time-tracking/billing-managers/{member_id}/` — revoke (204). Revocation does not cancel an export already requested (spec edge case); the revoked person cannot request new exports or see the rate card afterwards.

## Reports

### Run a report

`POST /api/workspaces/{slug}/time-tracking/reports/run/`

```json
{
  "kind": "utilization | hours_by_project | profitability | custom",
  "range": {"from": "2026-12-01", "to": "2026-12-31"},
  "group_by": "project | person | client | week | label",
  "filters": {
    "project_ids": [],
    "person_ids": [],
    "billable": "any | yes | no",
    "approval_status": ["draft", "submitted", "approved"]
  }
}
```

`group_by` applies to `custom`; built-ins fix their own grouping (Utilization by person, Hours by project, Profitability by project; FR-044).

200:

```json
{
  "computed_at": "2026-12-24T09:12:00Z",
  "reused": true,
  "rows": [
    {
      "group": {"id": "uuid|string", "name": "string"},
      "hours": 120.5,
      "billable_hours": 98.0,
      "approved_hours": 80.0,
      "value": "rate viewers only",
      "cost": "rate viewers only",
      "margin": "rate viewers only"
    }
  ],
  "totals": { "hours": 120.5, "billable_hours": 98.0, "approved_hours": 80.0 }
}
```

- Every caller receives `hours`, `billable_hours`, `approved_hours` (FR-045).
- `value`, `cost`, `margin` appear only for rate viewers. They are **absent keys** for members, not `null` (SC-007 is verified by key absence).
- Projects: members see only projects they belong to; rate viewers see all projects (FR-046). Projects the caller cannot see are excluded before aggregation, so their totals do not appear in any row.
- `reused: true` with `computed_at` shows figures reused inside the 10-minute window; the UI shows "computed at …" (FR-048, spec edge case).
- Cache key: (report definition hash, date range, viewer scope), where viewer scope is (rate-viewer flag, sorted visible project ids) (D-12). Two people with the same scope see the same figures within the window (SC-009).
- Performance target: 1.5 s for 95% of openings at 2 million entries (FR-049, SC-008). Verified in the quickstart load step.

### Saved reports

- `POST /api/workspaces/{slug}/time-tracking/reports/` with `{ "name": "string", "kind": "custom", "definition": {...} }` → 201 with `share_token`. Name required (FR-047).
- `GET /api/workspaces/{slug}/time-tracking/reports/` → every saved report in the workspace, visible to every member (FR-047, US7 scenario 6).
- `GET /api/workspaces/{slug}/time-tracking/reports/{id}/` → the definition and a `run` shortcut.
- `GET /api/workspaces/{slug}/time-tracking/reports/share/{share_token}/` → same as the saved report opened by link. Any workspace member may open it; figures follow the caller's visibility (FR-046, FR-047).
- `PATCH` and `DELETE` by the creator or a workspace admin.

## Exports

Rate viewers only (FR-054). Exports read live approved data (FR-052).

### Request an export

`POST /api/workspaces/{slug}/time-tracking/exports/`

```json
{
  "kind": "billing | payout",
  "format": "csv | xero_csv",
  "period_month": "2026-11-01",
  "scope": { "client_name": "string", "project_id": "uuid|null" }
}
```

- `format = xero_csv` is valid only for `billing` (US8 scenario 2).
- `payout` takes no client scope; it produces one file per currency (FR-051).
- Returns 202 with the `TimeExport` row (`status = queued`). The background task (`bgtasks/time_tracking_export_task.py`) builds the file(s), uploads to storage, sets `status = ready`, and emails the requester a download link (FR-052, US8 scenario 6).
- Small exports may be produced inline by the same task; the response is still 202 so the flow is the same.

### Export content (must match exactly)

Billing CSV, one row per approved billable entry for the client or project and month:

```text
date, person, work_item, description, hours, bill_rate, currency, amount
```

Xero-ready CSV uses the Xero column layout defined in `plane/utils/time_tracking/exports.py` (layout fixed in tasks, after checking against Xero's import template).

Payout CSV, one file per currency, one row per contractor for the month:

```text
person, approved_hours, cost_rate, currency, cost
```

- Only `approval_status = approved` entries are included (FR-050, FR-051, SC-006). Submitted and draft time is excluded (US8 scenario 4).
- Billing export amounts use the rate's currency and the file says so (spec edge case).

### Read and download

- `GET /api/workspaces/{slug}/time-tracking/exports/` — list (kind, period, scope, requested_by, status, marked_sent_at).
- `GET /api/workspaces/{slug}/time-tracking/exports/{id}/` — status and a short-lived download link when `ready`. The link lifetime follows the platform's file-delivery defaults (spec Assumption).

### Mark as sent

`POST /api/workspaces/{slug}/time-tracking/exports/{id}/mark-sent/`

- Records `marked_sent_at` and `marked_sent_by` (US8 scenario 5, FR-053). May be done once; a second call returns 409 `ALREADY_SENT`.
- The weeks covered by the export become non-reopenable (FR-037).

## Settings

### Workspace time-tracking settings

Workspace admins only (FR-058, US9 scenario 6).

`GET` and `PATCH /api/workspaces/{slug}/time-tracking/settings/`

```json
{
  "default_approver": {"id": "uuid", "display_name": "string"} ,
  "rounding_minutes": 1,
  "calendar_suggestions_enabled": true,
  "calendar_allowed_hosts": ["calendar.internal.example", "10.20.0.0/16"]
}
```

- `rounding_minutes` ∈ {1, 5, 6, 15} (FR-010).
- `calendar_allowed_hosts` entries are hostnames or CIDR ranges; invalid entries → 422 `INVALID_HOST_ENTRY`.
- `default_approver` must be a workspace member; otherwise 422.

### Project time-tracking settings

Project admins (FR-059, US9 scenario 4–5). The fields live on the existing project settings endpoint:

- `is_time_tracking_enabled` (exists)
- `client_name` (new, optional)
- `billable_by_default` (new, default true)

These fields are returned with the existing project serializer. They carry no money.

### Instance flag

`TIME_TRACKING_ENABLED` (environment, D-16). When off, every route in this contract returns 404 with no time-tracking UI rendered (spec US9 scenario 7). The default is decided in D-16 and flagged for review.
