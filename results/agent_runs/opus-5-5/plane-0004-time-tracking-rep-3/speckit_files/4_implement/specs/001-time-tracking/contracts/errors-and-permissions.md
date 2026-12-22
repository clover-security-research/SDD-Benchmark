# Contract: Error codes & permission matrix

**Feature**: `001-time-tracking`. Error codes are defined once in `apps/api/plane/utils/time_tracking/errors.py` (`TimeTrackingError(code, status, **extra)`)
and mirrored in `packages/constants/src/time-tracking.ts` (`E_TIME_TRACKING_ERROR`) for UI messages in the `time-tracking` i18n namespace.

## Error codes

| Code | HTTP | When | Extra payload |
|---|---|---|---|
| `feature_disabled` | 404 | Instance flag off, or calendar suggestions off for calendar endpoints | — |
| `time_tracking_disabled` | 409 | Project has time tracking off (FR-003) | `project_id` |
| `work_item_not_found` | 404 | Unknown, inaccessible, cross-workspace or guest-hidden work item. **Byte-identical body in every case** (FR-013) | — |
| `timesheet_not_found` | 404 | Timesheet not the caller's (FR-015), or not visible to the approver | — |
| `forbidden_for_person` | 403 | Acting for someone else without project-admin rights over that project and person (FR-004) | — |
| `invalid_duration` | 400 | Unparseable, ≤ 0 or > 1,440 after rounding (FR-007) | `min`, `max` |
| `description_too_long` | 400 | > 2,000 chars | — |
| `timesheet_locked` | 409 | Any write into an approved week (FR-036) | `timesheet_id`, `week_start` |
| `timer_discarded` | 409 | Timer stop when the item is no longer accessible or tracking is off | `reason` |
| `timesheet_changed` | 409 | Approve with stale `version` (FR-032) | `card` (fresh ApprovalCard) |
| `timesheet_not_pending` | 409 | Approve or reject a non-submitted week | `status` |
| `self_approval_forbidden` | 403 | Author tries to approve or reject (FR-031) | — |
| `not_approver` | 403 | Not an effective approver and not a workspace admin | — |
| `reason_required` | 400 | Reject without a reason (FR-033) | — |
| `export_sent` | 409 | Reopen of a week in a sent export (FR-037) | `export_ids` |
| `approved_time_exists` | 409 | Delete work item or project with approved time (FR-036) | `timesheets: [{id, person_id, week_start}]` |
| `sync_rate_limited` | 429 | Sync now within 60 s (FR-019) | `retry_after_seconds` |
| `invalid_calendar_url` | 400 | Scheme not http/https/webcal or malformed | — |
| `export_expired` | 410 | Download after `expires_at` | — |

## Permission matrix

Legend: ✔ allowed, ✖ refused, "own" = only own data, "scope" = only projects with active membership (restricted guests: only items they created).

| Capability | Workspace admin | Billing manager | Project admin | Member | Guest (project) | Guest lead (approver) | Non-member / removed |
|---|---|---|---|---|---|---|---|
| Log, edit or delete own time on accessible items | ✔ (if project member) | ✔ (if project member) | ✔ | ✔ | ✔ (visible items) | ✔ | ✖ |
| Log or edit time for others | ✖ unless project admin | ✖ unless project admin | ✔ same project, current members | ✖ | ✖ | ✖ | ✖ |
| See Time tab hours | scope | scope | ✔ | ✔ | visible items | visible items | ✖ |
| See per-entry value / report money | ✔ | ✔ | ✖ | ✖ | ✖ | ✖ | ✖ |
| Own timesheet, rows, cells, import, submit | own | own | own | own | own | own | ✖ |
| Approve or reject a week | ✔ all except own | if effective approver, not own | if effective approver, not own | if effective approver, not own | ✖ | routed weeks only, not own | ✖ |
| Reopen approved week | ✔ (not in sent export) | ✖ | ✖ | ✖ | ✖ | ✖ | ✖ |
| Rate card read/write, audit log | ✔ | ✔ | ✖ | ✖ | ✖ | ✖ | ✖ |
| Grant/revoke billing manager | ✔ | ✖ | ✖ | ✖ | ✖ | ✖ | ✖ |
| Reports | all projects + money | all projects + money | scope, hours | scope, hours | scope, hours | scope, hours | ✖ |
| Saved report create | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✖ |
| Saved report edit/delete | ✔ | ✔ | creator | creator | creator | creator | ✖ |
| Exports run/list/download/mark sent | ✔ | ✔ | ✖ | ✖ | ✖ | ✖ | ✖ |
| Calendar feed | own | own | own | own | own | own | ✖ |
| Workspace time settings write | ✔ | ✖ | ✖ | ✖ | ✖ | ✖ | ✖ |
| Project time settings write | ✔ if project member (existing rule) | ✖ | ✔ | ✖ | ✖ | ✖ | ✖ |

"Workspace admin sees all projects" in reports follows FR-044. For **Time tab and entry writes**, a workspace admin still needs project membership,
the same as the existing `allow_permission` behaviour in `plane/app/permissions/base.py`.

The contract tests in `apps/api/plane/tests/contract/app/test_time_tracking_permissions_app.py` iterate this matrix.
