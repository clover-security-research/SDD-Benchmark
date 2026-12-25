# Contract: Approvals

| Method & path | Who | Purpose |
|---|---|---|
| `GET  /workspaces/<slug>/approvals/?status=submitted` | approver or workspace admin | Cards: `{id, user, week_start, total_minutes, billable_minutes, content_version, changed_since_submit, projects[{project{id,name}, minutes, entries[]?}], comments[]}`; `entries` omitted for projects the viewer cannot access (FR-030) |
| `POST …/approvals/<id>/approve/` body `{content_version}` | same | 409 `week_changed` (+ fresh card) when version differs; 409 `week_locked` if not submitted |
| `POST …/approvals/<id>/reject/` body `{reason}` | same | `validation_error` if reason blank; week → draft |
| `POST …/approvals/approve-batch/` body `{items:[{id, content_version}]}` | same | `{approved:[ids], skipped:[{id, reason}]}`; each week independent |
| `POST …/approvals/<id>/comments/` body `{comment}` | approver/admin; author reads | Adds comment (week activity) |
| `GET  …/timesheets/<id>/activity/` | owner, approver, admin | Lifecycle + post-submission edits |
| `POST …/approvals/<id>/reopen/` | workspace admin | approved→submitted; 409 `in_sent_export` naming the export |

Author cannot approve own week unless the self-approval rule applies; response then records `self_approved`.
Notifications: submit→approver, approve/reject→author (in-app + email).
