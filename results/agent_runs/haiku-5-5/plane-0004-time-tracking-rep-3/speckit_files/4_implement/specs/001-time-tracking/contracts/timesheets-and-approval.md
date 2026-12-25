# Contract: Timesheets, Rows, Submission and Approval

**Feature**: [../spec.md](../spec.md) | **Data**: [../data-model.md](../data-model.md) | **Errors**: [errors-and-visibility.md](./errors-and-visibility.md)

Base path: `/api/workspaces/{slug}/time-tracking/` (in-app). Week identifiers are the Monday date (`week_start`, ISO week in the person's timezone).

## Permission summary

| Action | Who may act |
|---|---|
| Open, edit and submit own timesheet | Any workspace member or guest (FR-055); guests only for their own time on projects they belong to |
| Read another person's timesheet | Workspace admin, billing manager, and that week's approver (FR-033, FR-056) |
| Approve, reject | The week's approver, or any workspace admin (FR-033). If `routed_to_admins`, any workspace admin |
| Approve selected | Same as approve, applied per week (FR-033) |
| Reopen approved week | Workspace admin only, and only if not covered by a `TimeExport` with `marked_sent_at` (FR-037) |

## Timesheet

### Get a week (creates it if missing)

`GET /api/workspaces/{slug}/time-tracking/timesheets/{week_start}/`

`{week_start}` must be a Monday (`YYYY-MM-DD`); any other date is refused with 422 `NOT_A_WEEK_START`.

Side effects: creates an empty `draft` timesheet if none exists (US2 scenario 1); updates `last_opened_at` (D-20).

200:

```json
{
  "week_start": "2026-12-21",
  "week_end": "2026-12-27",
  "status": "draft | submitted | approved",
  "approver": {"id": "uuid", "display_name": "string"} ,
  "routed_to_admins": false,
  "goes_to_label": "Goes to: Ada Lovelace",
  "submitted_at": "string|null",
  "approved_at": "string|null",
  "approved_by": {"id": "uuid", "display_name": "string"} ,
  "rejection_reason": "string",
  "rows": [
    {
      "id": "uuid",
      "issue": {
        "id": "uuid",
        "identifier": "KF-142",
        "title": "string",
        "state": {"id": "uuid", "name": "string", "group": "string"},
        "priority": "string",
        "project": {"id": "uuid", "name": "string", "identifier": "KF"}
      },
      "days": {"2026-12-21": 120, "2026-12-22": 0},
      "row_total_minutes": 120
    }
  ],
  "week_total_minutes": 120,
  "billable_total_minutes": 90,
  "approver_preview": {"id": "uuid", "display_name": "string", "project_id": "uuid"}
}
```

- `approver_preview` is the approver that submission would pick now (FR-030: "Goes to: [name]" before submission). Computed by `route_approver` (R-9).
- `rows` include every work item with time that week plus rows added by the person (FR-012). Rows with zero hours persist (FR-014).
- `days` values are minutes. The UI presents hours; the minutes contract avoids float rounding.
- No money keys for any caller on this endpoint. Totals show hours only (FR-045 applies to reports; the timesheet never shows value, cost or margin for anyone, which keeps the grid rate-free; value appears only in the work-item Time tab for rate viewers, US6 scenario 6).

### Add row

`POST /api/workspaces/{slug}/time-tracking/timesheets/{week_start}/rows/`

```json
{ "reference": "https://.../browse/KF-142 | KF-142 | <issue-uuid>" }
```

- Resolved on the server (FR-013) through `resolve_work_item_reference()`, which is the same resolver the public API and CSV import use.
- Success: 201 with the row. Failure to resolve, or work item not visible to the caller: 404 with the non-revealing message "work item not found or not accessible" (US2 scenario 5, FR-056).
- Refused with `WEEK_LOCKED` when the week is approved.

Suggestion search (FR-015):

`GET /api/workspaces/{slug}/time-tracking/work-item-suggestions/?q=<text>`

Returns up to 20 work items from the last 30 days where the caller is assignee, creator, commenter or time logger, filtered by title prefix or identifier (US2 scenario 3). Items in projects the caller cannot access are never returned.

### Remove row

`DELETE /api/workspaces/{slug}/time-tracking/timesheets/{week_start}/rows/{row_id}/`

Removes the row only when it has zero hours; otherwise 409 `ROW_HAS_TIME`. Refused with `WEEK_LOCKED` when approved.

### Save cell

`PUT /api/workspaces/{slug}/time-tracking/timesheets/{week_start}/cells/`

```json
{ "issue_id": "uuid", "entry_date": "2026-12-22", "minutes": 120 }
```

- Creates, updates, or (when `minutes` is 0) removes the person's single timesheet entry for that work item and day (FR-016, US2 scenario 7–8).
- `minutes` is parsed the same way as entry duration; the 1 to 1440 range applies to non-zero values.
- Concurrency: last save wins for the same row and day; no duplicate is created (spec edge case). Implemented with a unique key on the cell's entry scope and `select_for_update`.
- Refused with `WEEK_LOCKED` when approved; refused with `TIME_TRACKING_DISABLED` for projects that have it off.
- Response: 200 with the updated row and `week_total_minutes`.

### Import rows and hours (CSV)

`POST /api/workspaces/{slug}/time-tracking/timesheets/{week_start}/import/`
multipart form, field `file` (CSV). Columns: `reference,date,minutes` (FR-017).

- Each line goes through the same resolver, cell save and lock rules as the grid. The response reports per-line success or failure; one bad line does not stop the rest.

## Submission and approval

### Submit

`POST /api/workspaces/{slug}/time-tracking/timesheets/{week_start}/submit/`

- Allowed with zero hours (FR-018, US3 scenario 5).
- Runs `route_approver`, sets `approver` or `routed_to_admins`, moves `draft → submitted`, notifies the approver in app and by email (FR-031), writes `TimesheetActivity` (FR-039).
- On re-submission after rejection, the approver is recomputed (FR-030).
- Refused with 409 `INVALID_STATE` if not `draft`.
- Response: 200 with the timesheet object.

### Edit a submitted week

Edits go through the cell, row, and entry endpoints above while the week is `submitted`. Each edit writes `TimesheetActivity` `entry_changed` (FR-032, US3 scenario 6). No re-notification (spec Assumption).

### Approve

`POST /api/workspaces/{slug}/time-tracking/timesheets/{week_start}/approve/`

- Allowed for the approver or any workspace admin (FR-033). Otherwise 403 `PERMISSION_DENIED`.
- Sets week and all its entries to `approved`; records `approved_at` and `approved_by` (FR-034).
- Refused with 409 `INVALID_STATE` unless `submitted`.

### Reject

`POST /api/workspaces/{slug}/time-tracking/timesheets/{week_start}/reject/`

```json
{ "reason": "string (required, non-empty after trim)" }
```

- Missing or blank reason: 422 `REASON_REQUIRED` (US3 scenario 9).
- Returns the week to `draft`, stores the reason visible to the author, keeps the entries editable (FR-035).

### Approve selected (bulk)

`POST /api/workspaces/{slug}/time-tracking/approvals/approve-selected/`

```json
{ "weeks": [{"user_id": "uuid", "week_start": "2026-12-21"}] }
```

Each week is processed on its own (spec Assumption). Response:

```json
{
  "approved": [{"user_id": "uuid", "week_start": "2026-12-21"}],
  "failed": [{"user_id": "uuid", "week_start": "2026-12-14", "code": "INVALID_STATE", "message": "string"}]
}
```

### Approvals list

`GET /api/workspaces/{slug}/time-tracking/approvals/?status=submitted`

Returns one card per submitted week the caller can act on: person, total hours, billable hours, and entries grouped by project (US3 scenario 7, FR-033). Admins see all submitted weeks in their workspace.

### Reopen (admin)

`POST /api/workspaces/{slug}/time-tracking/timesheets/{week_start}/reopen/`

- Workspace admin only (FR-037). Returns `approved → submitted`.
- Refused with 409 `EXPORT_SENT` when a `TimeExport` with `marked_sent_at` covers the week (FR-037, US3 scenario 11).
- The week is excluded from later exports until it is approved again (spec Assumption).

## Lock behaviour (tested for every write path)

Writes refused by a locked week:

- Entry create/edit/delete for a date in an approved week;
- Cell save, row add, row remove, CSV import for an approved week;
- Timer stop into an approved week (kept as draft, see worklogs contract);
- Calendar suggestion conversion into an approved week (see calendar contract);
- Public API writes to that week.

Each path calls `assert_week_editable` (R-3).
