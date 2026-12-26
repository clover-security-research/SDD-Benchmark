# Contract: Access, Locking and Redaction

Internal contract for `apps/api/plane/utils/time_tracking/`. Every route in [app-api.md](./app-api.md) and [public-api.md](./public-api.md), every Celery task and the deletion guard depend on it.

## Access checks

| Function | True when | Used for |
|---|---|---|
| `require_time_tracking(workspace)` | instance switch on | every endpoint and job |
| `active_member(user, workspace)` | active `WorkspaceMember` | every endpoint |
| `resolve_work_item(user, workspace, ref)` | user can open it (research D1) | anything naming a work item |
| `openable_issues(user, workspace)` | queryset with the same predicate | search, lists, redaction |
| `is_effective_project_admin(user, project)` | active project member and (project role 20 or active workspace admin) | FR-013, FR-026 |
| `is_finance_viewer(user, workspace)` | active and (workspace role 20 or billing manager) | money, rates, exports |
| `report_scope(user, workspace)` | all projects, or project IDs plus the subset limited to own items | reports |

All read the primary database. None are cached between requests.

**Who may write an entry**

| Caller | Create | Edit | Delete |
|---|---|---|---|
| The person, can open the item | yes | yes | yes |
| The person, can no longer open the item | no | no | yes |
| Effective project admin, for another person | yes, if that person is an active project member who can open the item | same; moving to another project needs admin of both | same as edit |
| Guest, for another person | no | no | no |
| Anyone, week approved | no | no | no |

`project.is_time_tracking_enabled` is required to create an entry, add a row, start a timer, or move an entry to a different project. It is not required to correct or delete an entry.

Fields taken from a caller: work item, date, duration, description, billable flag, and person (project admins only). Any other field in the request (`source`, `timesheet`, `status`, `value`, `created_by`, …) is ignored and has no effect.

## Lock order

Everything that writes time data runs in `transaction.atomic()` and takes locks in this order. Skipping steps is fine; reversing them is not.

1. The user's `RunningTimer` row, `FOR UPDATE`.
2. Project time locks, ascending by project ID: `pg_advisory_xact_lock_shared` for entry writes, `pg_advisory_xact_lock` for deletions and moves. The two-integer form is used with a namespace constant so it cannot collide with the single-integer lock in `Issue.save()`.
3. `Timesheet` rows, `FOR UPDATE`, ascending by ID.
4. `TimeExport` row, `FOR UPDATE`.

State is read **after** its lock is held. Values read earlier are not trusted. Notifications, email and cache work are queued with `transaction.on_commit`.

## Operations

**Write an entry** (create, edit, move, delete, cell, conversion, import, timer save)

1. Shared lock on the source and target projects. Re-read work item and project; check not deleted, tracking and access.
2. Get or create the target week. A concurrent creation is resolved by the unique constraint and a re-read inside a savepoint.
3. Lock the source and target weeks. If either is `approved`: `week_locked`, nothing written.
4. Write the entry, add 1 to each affected week's `content_version`, write `TimesheetActivity`.
5. For a `submitted` week, run routing and record any change of approver.
6. On commit: `IssueActivity`, and a notification to the person if someone else made the change.

**Approve** — lock the week, then check in this order: caller is not the author (`self_approval`), caller is current approver or workspace admin (`not_approver`), status is `submitted` (`invalid_state`), sent version equals `content_version` (`content_changed`, with activity after the sent version). Then set `approved`, `approved_version`, and `approval_count + 1`.

**Approve selected** — the same function once per week, each in its own transaction. At most 50 weeks. One refusal does not affect the others.

**Reject** — the same checks except version; a reason is required.

**Reopen** — workspace admin only. Lock the week; refuse with `in_sent_export` and the export's name if any sent export covers it. Then set `submitted` and run routing.

**Mark an export as sent** — lock all its weeks, then the export. Refuse with `already_sent`, `week_changed` (a week not approved, or a different `approval_count`) or `lines_already_sent`. Then set `sent_at` and `sent_by`.

## Deletion guard

`guard_time_for_deletion(...)` wraps:

| Route | File |
|---|---|
| Delete work item (app) | `app/views/issue/base.py` `IssueViewSet.destroy` |
| Bulk delete (app) | `app/views/issue/base.py` `BulkDeleteIssuesEndpoint` |
| Delete intake item (app) | `app/views/intake/base.py` |
| Delete work item (public) | `api/views/issue.py` |
| Delete intake item (public) | `api/views/intake.py` |
| Delete project (app, public) | `app/views/project/base.py`, `api/views/project.py` |

Existing permission checks run first, so the guard's answer never reaches someone who could not delete anyway.

1. Exclusive lock on the projects involved, including those of descendants. Descendants are listed again after locking; if a new project appears, start again.
2. Find worklogs on the items, plus all descendants where the route cascades. Bulk delete does not cascade.
3. Lock their weeks. Any `approved` week: `409 approved_time_exists`, nothing deleted.
4. Soft-delete the worklogs, raise versions, write activity, re-route submitted weeks.
5. Delete the items (descendants individually, through their own `delete()`) or the project.

A future route that moves a work item between projects must call `guard_time_for_move`, which makes the same check and moves unapproved entries with the item.

## Redaction

| Viewer | Work item they can open | Work item they cannot open |
|---|---|---|
| Entry owner, own week | full | date, minutes, entry ID; label "Work item you can no longer open" |
| Workspace admin, or default approver for a week routed to them that way | full | full |
| Project lead as approver | full | date, minutes, billable flag, under "Other projects" |

The same rule applies to activity: for a move between items each side is redacted on its own. Redacted objects omit the hidden keys and set `is_restricted: true`; no work-item ID or project ID is sent, except entry IDs to the owner so that they can delete.

Approval responses contain no money for anyone.

## Required tests

- Parametrised refusal test: missing, other workspace, no project access and restricted guest give byte-identical bodies for UUID, identifier and link, on every route that takes a reference.
- Two-connection tests: edit against approve, reopen against mark-sent, delete against log, delete parent against approve child, first open in two tabs, timer start on two devices.
- A static test that worklogs and timesheets are written only from `plane/utils/time_tracking/`.
- A test listing all routes under the feature's URL modules and failing for any that is missing from the role matrix.
