# Contract: Shared Error Shape and Money Visibility

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Research**: R-3, R-7

These rules apply to every endpoint in this feature, in-app and public.

## Error shape

Every refusal returns a JSON body of this form, with an HTTP status from the table:

```json
{
  "error": {
    "code": "WEEK_LOCKED",
    "message": "This week is approved and can no longer be changed. Ask a workspace admin to reopen it.",
    "details": {}
  }
}
```

- `message` is human-readable and is the text the UI shows (FR-003 requires the exact sentence "time tracking is disabled for this project" for that code).
- `details` never contains data the caller cannot see (FR-056). For example, a refused work-item reference returns no title, state or project.
- Unhandled exceptions are logged with `log_exception` and return a generic 500 with no internal detail.

| Code | HTTP | Used when |
|---|---|---|
| `TIME_TRACKING_DISABLED` | 409 | Project has time tracking off (FR-003) |
| `WEEK_LOCKED` | 409 | Write targets an approved week (FR-036) |
| `DURATION_INVALID` | 422 | Zero, negative or unreadable duration; message lists accepted formats |
| `DURATION_TOO_LONG` | 422 | More than 1440 minutes on one entry; message asks to split |
| `NOTHING_RUNNING` | 409 | Stop with no running timer (FR-002) |
| `NOT_A_WEEK_START` | 422 | Week identifier is not a Monday |
| `INVALID_STATE` | 409 | Action not allowed from the current week status |
| `REASON_REQUIRED` | 422 | Reject without a reason (FR-035) |
| `ROW_HAS_TIME` | 409 | Remove row that has hours |
| `EXPORT_SENT` | 409 | Reopen blocked by a sent export (FR-037) |
| `ALREADY_SENT` | 409 | Mark an export as sent a second time (FR-053) |
| `RATE_EXISTS` | 409 | Duplicate rate key |
| `SUGGESTIONS_DISABLED` | 409 | Calendar suggestions turned off for the workspace |
| `INVALID_ADDRESS` | 422 | Calendar address not an acceptable URL |
| `BLOCKED_HOST` | 422 | Calendar host private and not listed (FR-026) |
| `SYNC_TOO_SOON` | 429 | Sync now within 60 seconds (FR-021) |
| `INVALID_HOST_ENTRY` | 422 | Calendar allow-list entry is neither hostname nor CIDR |
| `ENCRYPTION_FAILED` | 500 | Address could not be encrypted; nothing stored (R-6) |
| `PERMISSION_DENIED` | 403 | Caller lacks the permission for the action |
| `NOT_FOUND` | 404 | Resource missing or not visible; used for work-item references the caller cannot see (FR-056) |
| `INVALID_EXPORT_FORMAT` | 422 | `xero_csv` requested for a payout export; Xero CSV is billing only (tasks.md decision 5) |

Bulk operations (approve selected, CSV import) return per-item results with the same `code` values, not a single error (spec US3 scenario 8; US2 import).

## Money visibility rule

**Money** means any of: `bill_rate`, `cost_rate`, `value`, `cost`, `margin`, rate-card rows, and any amount derived from a rate.

- **Rule**: money keys are **absent** (not `null`, not masked) from every response, export, report and event for callers who are not rate viewers (FR-043, SC-007).
- **Who is a rate viewer**: workspace admin, or a person with an active billing-manager grant (R-8).
- **Where it is enforced**: `plane/utils/time_tracking/visibility.py` declares `MONEY_FIELDS` and `can_see_money(user, workspace)`. Serializers, report builders and export builders call these; no view builds money fields directly.
- **Activity and notifications**: payloads written to `IssueActivity` and `TimesheetActivity` never include money (R-13). Email notices never include money.
- **Testing**: each contract's test suite runs the same endpoints as a member and as a rate viewer and asserts key presence/absence. A new endpoint without this test fails the review checklist.

## Lock rule

Every write path calls `assert_week_editable` before changing a `TimeEntry`, `TimesheetRow` or `Timesheet` (R-3, FR-036). Approved weeks change only through the admin reopen path (FR-037), which returns the week to `submitted` and is refused when covered by a sent export.

## Visibility of time data

- Hours, billable hours and approved hours are visible to every workspace member and guest who can see the relevant work item or project (US1 scenario 7, US7 scenario 1, FR-008).
- Guests see time only on projects they belong to (spec edge case; FR-055).
- Members see only projects they belong to in reports (FR-046).
- Another person's timesheet is visible only to workspace admins, billing managers and that week's approver (see timesheets contract).
