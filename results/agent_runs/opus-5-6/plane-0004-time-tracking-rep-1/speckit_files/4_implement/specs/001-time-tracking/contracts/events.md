# Contract: Activity, Notifications, Background Tasks, Measures

No payload here contains money, descriptions, event contents or calendar addresses.

## Work item activity

`IssueActivity` rows through the existing `issue_activity` task, types `time_entry.activity.created|updated|deleted`:
`field="time_entry"`, `verb`, `actor` = who acted, `old_value`/`new_value` = minutes, `old_identifier` = owner, `new_identifier` = entry ID. Sent on commit with `notification=False`, so subscribers are not alerted.

## Notifications (in-app and email)

`Notification.entity_name` and `data`:

| Entity | Sender suffix | Receiver | When |
|---|---|---|---|
| `timesheet` | `submitted` | Approver, or all other admins | Submit |
| `timesheet` | `rerouted` | Previous and new approver | Route changes |
| `timesheet` | `approved`, `rejected`, `reopened` | Owner | – |
| `timesheet` | `commented` | Owner, or approver | Comment by the other |
| `time_entry` | `changed_by_admin` | Owner | Project admin adds, edits or deletes |
| `time_export` | `ready`, `failed` | Person who ran it | Links to the export page only |
| `calendar_feed` | `paused` | Owner | 10th failure |

`data`: `{"timesheet": {"id", "week_start", "member_id"}, "event"}`, or the matching object. Links are built in the client from IDs. Emails link to the app page and require sign-in.

The notification list includes these entities under the "all" view, so that it matches the unread count.

## Celery tasks

| Task | Trigger |
|---|---|
| `schedule_calendar_syncs` | Beat, 15 min; feeds opened in 7 days, not paused, enabled, member active |
| `sync_calendar_feed(feed_id)` | Above, Sync now, connect |
| `reroute_ineligible_timesheets(workspace_id=None)` | Membership, lead or default-approver change; beat, 10 min. Also ends billing-manager status and deletes feeds of people who left |
| `refresh_time_reports` | Beat, 2 min. Recomputes slow reports (over 0.75 s) opened in the last 24 hours, at most 50 |
| `run_time_export(export_id)` | Running an export |
| `send_time_tracking_email(notification_ids)` | On commit |

All do nothing when time tracking is off for the instance. Arguments are IDs only.

## Measures

| Name | Buckets | Supports |
|---|---|---|
| `entry_created` | source | SC-012 |
| `reference_resolved` | `ok`, `failed` | SC-002 |
| `approval_hours` | `<4`, `<24`, `<72`, `72+` | SC-003 |
| `report_open_ms` | `<500`, `<1500`, `<5000`, `5000+` | SC-005 |
| `calendar_sync` | `ok` or failure code | SC-011 |
| `calendar_recovered` | – | SC-011 |

Totals are added to the existing opt-in telemetry push (`telemetry_metrics.py`).
