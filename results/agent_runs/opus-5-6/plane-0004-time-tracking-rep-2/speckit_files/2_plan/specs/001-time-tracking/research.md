# Research: Time Tracking

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Findings come from reading this repository. No stakeholder was available, so each open choice is decided here. Items marked **Confirm** are product choices that someone should review.

## R1. Where the code lives

- **Decision**: Extend `apps/api` (models in `plane.db`, session API in `plane.app`, API-key API in `plane.api`, tasks in `plane.bgtasks`) and `apps/web`. Put all business rules in one package, `plane/utils/time_tracking/`, which every view, task and public endpoint calls.
- **Rationale**: FR-001 requires identical rules on eight routes. `plane.app` and `plane.api` currently duplicate permission logic, and duplicated rules drift. Views only parse input, call the package and serialize.
- **Alternatives considered**: A new Django app (separate migrations and lockfile line, but every model needs FKs into `db`, and no other feature does this). Rules in serializers (would be bypassed by tasks and by the timer).

## R2. "Can open the work item"

- **Decision**: One module, `access.py`, with `visible_issues_q(user, prefix)` for querysets and `get_openable_issue(...)` for single items. The rule: active `ProjectMember` (not soft-deleted) and role above guest, or `project.guest_view_all_features`, or `issue.created_by == user`. It uses `Issue.objects`, so archived and closed items qualify, as in `IssueViewSet.retrieve`.
- **Rationale**: The same predicate already exists as `_visible_issues_q` (`app/views/workspace/user.py`), `visible_issue_q` (`api/views/issue.py`) and `issue_hidden_from_guest` (`app/permissions/base.py`). The first is moved to the shared module and re-imported at its current location; behaviour does not change.
- **Note**: A workspace admin who is not a project member cannot open that project's items. They can still see whole weeks (FR-018).
- **Responses**: Item-nested routes answer as each API's issue detail does (web: 403 for a restricted guest or non-member, 404 for a missing item; public API: 404). Pasted references, weeks, entries by ID, feeds, reports and exports always give the same 404.

## R3. Consistency: the week row is the lock

- **Decision**: Every write to an entry runs in `transaction.atomic()` and locks rows in this fixed order: user (timer only) → projects → issues (parents and children sorted by ID) → timesheets (sorted by ID) → export rows → `WorkspaceTimeSettings`. Projects and issues are locked with `select_for_update(no_key=True)`; timesheets with `select_for_update()`. After locking, the code re-reads access, the project switch and the week status. It then writes, increments `Timesheet.content_version`, and adds a `TimesheetActivity` row carrying that version.
- **What this gives**:
  - Approve, edit, move and delete are serialized per week (FR-036). Approval compares the version the client was shown with the locked row (FR-035).
  - All of a person's entries for one date are in one week, so the 24-hour check (FR-008) is race-free.
  - Locking the project serializes writes with the time-tracking switch and with project deletion.
  - "What changed" (FR-035, FR-038) is the activity with a version above the one seen, or above `submitted_version`.
- **Read order**: Week detail reads `content_version` before the entries. A concurrent edit can then only make the returned version too old, which causes a refusal and never a wrong approval.
- **Locked state is derived** from `timesheet.status == approved`, not copied to entries, so locking is one row update.
- `NO KEY UPDATE` does not block foreign-key checks, so creating work items in a project is not held up.
- **Alternatives considered**: `updated_at` comparison (misses deletions; clock resolution). A content hash (works, but gives no list of changes). Serializable isolation (needs retries everywhere; not used in this repo).

## R4. Deletion of work items and projects

Findings that shape the design:

1. `Model.delete()` soft-deletes one row, then `soft_delete_related_objects` cascades asynchronously to every reverse relation, treating `PROTECT` like `CASCADE`. It would silently delete approved entries.
2. `Issue.parent` is `CASCADE`, so deleting a parent also deletes its sub-items.
3. `BulkDeleteIssuesEndpoint` uses `QuerySet.delete()`, an `UPDATE` with no cascade, which would leave live entries on deleted items.
4. The nightly `hard_delete` physically deletes in sequence with no error handling, so a database-level `PROTECT` on `Worklog.issue` could stop the whole job.

- **Decision**: `deletion.py` provides `delete_issues(...)` and `delete_project(...)`. In one transaction they lock the item and all descendants (or the project), lock affected weeks, refuse with `approved_time_exists` if any is approved, soft-delete unapproved entries while incrementing week versions, and soft-delete the items. The existing side effects follow on commit. Routes that must use it:

  | Route | File |
  |---|---|
  | Work item delete, bulk delete | `app/views/issue/base.py` |
  | Intake delete (also deletes the item) | `app/views/intake/base.py`, `api/views/intake.py` |
  | Public API work item delete | `api/views/issue.py` |
  | Project delete | `app/views/project/base.py`, `api/views/project.py` |

  Bulk delete is all-or-nothing: if any item is blocked, nothing is deleted. The guard stays active when the feature is switched off, because data is kept (FR-080).
- `soft_delete_related_objects` skips `Worklog`, `Timesheet` and `TimeExport*` rows unless the root is a workspace, as a second line of defence.
- `Worklog.issue`/`project` stay `CASCADE` in the schema so `hard_delete` works. `user` is `PROTECT` (FR-042); the application only deactivates users.
- **Confirm**: Deleting a whole **workspace** is still allowed and removes its time data. FR-041 names work items and projects only, and blocking it could make a workspace undeletable.

## R5. Timer

- **Decision**: One `WorklogTimer` table with status `running` or `held`, and a partial unique constraint on `user` where `status = running`, across all workspaces.
  - **Stop** moves the timer to `held` with the elapsed time frozen; the form opens; **log** creates the entry and removes the timer in one transaction; **discard** removes it. A closed form or refused save therefore loses nothing.
  - **Start** while another runs: the first is saved in the same transaction. If it cannot be saved (week approved, tracking off, access lost, daily total exceeded), it becomes `held` with the reason, and the new timer starts.
  - Over 24 hours: Stop holds it with `needs_confirmation`. If another timer is started instead, it is saved at 1,440 minutes with `needs_correction = true`, or held if the daily limit forbids that.
  - The local date is fixed at start from the user's timezone.
- Start, stop, log and discard lock the user row and name the timer ID, so two devices cannot save the same stretch twice. A stop for a timer already gone returns 409 with the current state.
- For a timer in another workspace the API returns only `{"running_elsewhere": true, "started_at": …}`.
- Clients refresh on window focus and every 60 s. No websocket is added.

## R6. Durations and cells

- **Decision**: The server parses text: `1h 30m`, `1h`, `90m`, `1.5` (a bare number means hours). It rounds half-up to the workspace increment, with one increment as the minimum. The client has the same parser for preview only; shared test vectors keep the two aligned.
- **Cells**: The typed **total** is rounded, then the timesheet entry is set to `total − other entries` exactly. Rounding the difference instead could produce a total the person did not type (e.g. 37 timer minutes with a 15-minute increment). A partial unique constraint allows one `timesheet`-source entry per person, item and date.
- **Import**: Lines for the same item and day are combined into that one entry. If the cell already has a timesheet entry the line is refused (`cell_already_filled`), so importing a file twice does not double hours. Limits: 1 MB, 1,000 lines, UTF-8.

## R7. Approver eligibility

- **Decision**: `approvals.resolve_approver(timesheet)` is the only router. A lead qualifies when they are the current `project_lead`, are not the owner, hold a `ProjectLeadConfirmation` for that project, are active in the workspace and project, and can open every item with time in the week.
- **Confirmation** is a separate table. `ProjectSerializer` uses `fields = "__all__"` with a short read-only list, so a column on `Project` could be set by any project admin. `Project.save()` deletes the confirmation when `project_lead_id` changes (added to `TRACKED_FIELDS`); the four create/update views then add one if the caller is an active workspace admin. A missed path therefore fails closed.
- **Re-routing** runs when an approver lists, opens or acts on a week; after every entry write to a submitted week; and in a 10-minute sweep over submitted weeks, which covers departures and lead changes even when they come from bulk updates that skip signals.
- **All admins** is stored as `approver = null, approver_kind = "admins"`; membership is evaluated on each request.
- **Self-approval** is possible only when the owner is the sole active workspace admin and no lead or default approver qualifies. It is evaluated inside the approval transaction and recorded on the week.

## R8. Money confidentiality

- **Decision**: Rate viewer means an active workspace admin, or an active member with `BillingProfile.is_billing_manager`. It is read from the primary database on every request.
  - `BillingProfile` is its own table. `WorkSpaceMemberSerializer` exposes `"__all__"` columns to every member, so a flag on `WorkspaceMember` would leak.
  - Serializers without money are the default. Separate `*WithMoney` serializers are chosen in one place, and money keys are absent (not null) for others.
  - Rate, export and money-report endpoints return 404 to others.
  - The public API has no money fields at all, which also keeps them out of `APIActivityLog`, which stores response bodies.
  - Webhooks receive no time-tracking events.
- The flag is cleared when a membership is deactivated and again when one is reactivated, so a missed departure path cannot restore it.

## R9. Rates and arithmetic

- **Decision**: `Decimal` throughout. Line amount = `minutes × rate ÷ 60`, rounded half-up to the currency's minor unit; totals add rounded lines. Reports use the same rule in SQL, so reports and exports agree to the cent.
- Rates are dated rows; the one in force is the latest `effective_from ≤ entry date`. A project override row with a null amount means "use the default again from this date".
- `rates.py` exposes the calculation once in SQL (window function giving validity intervals, joined to entries) and exports use that same query.
- Missing rate: `amount = null`, `reason = "no_rate"`. Never zero.

## R10. Reports

- **Decision**: Query PostgreSQL directly with covering indexes; cache aggregated results in Redis for 10 minutes.
  - **Key**: SHA-256 of workspace, normalized definition, money flag and **entitlement scope**. Scope is `all` for rate viewers. For others it is the sorted list of accessible projects, plus the user ID when any of them restricts that guest. Scope is recomputed from the primary database on every request before the cache is touched, so removal takes effect immediately and people share a result only when entitled to the same data.
  - Because the key contains the definition and not the report ID, edits apply immediately.
  - A short Redis lock lets one request compute while others wait; if the wait exceeds 5 s they compute themselves.
  - `calculated_at` is stored with the result.
- **Guest scope**: In a project that restricts a guest, they get their own entries plus entries on items they can open.
- Grouping by label counts an entry under each of its labels; totals are computed separately and count it once. The report says so.
- "Utilization" is billable hours ÷ logged hours, since no capacity data exists. **Confirm**.
- **Gate**: The performance test in [quickstart.md](./quickstart.md#performance) runs against 2 million entries. A daily rollup table is the fallback if it fails; it is not built up front because it would have to be updated in every entry write.
- **Alternatives considered**: The `cache_response` decorator (keyed by path and user, checks nothing on a hit). A read replica (lag would break FR-006).

## R11. Exports

- **Decision**: New `TimeExport*` tables, generated by a Celery task inside a `REPEATABLE READ` transaction so lines and totals come from one snapshot. `ExporterHistory` is not reused: `upload_to_s3` stores a 7-day presigned URL. `FileAsset` is not used either, because generic asset endpoints serve assets by ID to ordinary members.
- Files get random keys under `{workspace_id}/time-exports/`. Download checks rate-viewer status, then issues a presigned URL valid for 60 s.
- **Sent once**: `TimeExportSentEntry` has a unique constraint on `(kind, worklog_id)`. Marking as sent locks the weeks, the export and the settings row (also locked by rate writes). It re-checks status, entry content and rates against the stored lines, then inserts the ledger. SC-006 is thereby enforced by the database.
- Reopening a week locks it and checks the ledger for its entries.
- Exported lines are copies (names, identifier, text, rate, amount) and survive later changes.
- Text goes through `sanitize_csv_value`, extended to handle leading whitespace before a formula character. Amount columns are numbers and are not altered.
- The Xero file leaves account code and tax type blank because Plane has no such data. **Confirm** column needs with a finance user.

## R12. Calendar fetching

`plane/utils/url_security.py` already resolves once, validates, pins the connection to the checked IP, and repeats this on each redirect. Four gaps for this feature:

| Gap | Decision |
|---|---|
| `allowed_ips` applies to any hostname and even permits loopback if listed | Add an optional per-hop `address_policy(hostname, port, ip)` callback. Existing callers are unaffected. |
| Time limit is per hop and per address | Add an overall `deadline`; every connect and read uses the time left. |
| No record of whether a private address was used | The policy records this for FR-072. |
| `trust_env = False`, so an internal CA cannot be configured | Operator setting `CALENDAR_FEED_CA_BUNDLE`, used only for permitted private hosts. Without it an Exchange server with an internal certificate could not sync. |

- **Policy**: Always refuse loopback, link-local, unspecified, multicast and metadata addresses (including `fd00:ec2::254`, `100.100.100.200`, `168.63.129.16`), and IPv6 forms that embed them, before looking at any allowlist. Public addresses pass. A private address passes only if the instance is self-managed, the IP is in `CALENDAR_ALLOWED_PRIVATE_NETWORKS`, **and** the workspace's list contains the hostname (with port, if not 80/443). If a name resolves to several addresses, all must pass.
- **Same message** for "not allowed" and "name not found", so the feature cannot be used to discover internal hostnames.
- **Body**: Streamed, stopped at 5 MB after decompression with the existing `read_capped_body`.
- **Secrecy**: `requests` exceptions contain the full path, and many feeds carry the secret there. Fetch code never logs or re-raises them, and never calls `log_exception`; it maps them to fixed codes with `raise … from None`. Celery arguments contain only the feed ID. The excerpt is redacted of every hop's URL, path, query and long path segments before the 2 KB cut. The address is sent only in a request body.
- `encrypt_data` returns `""` on failure; saving a feed then fails rather than storing an empty secret. A failed decrypt asks the owner to reconnect.
- `webcal://` is treated as `https://`.

## R13. Calendar parsing and scheduling

- **Decision**: Add `icalendar` 7.3.3 (BSD-2-Clause) and `recurring-ical-events` 3.10.3 (LGPL-3.0-or-later, compatible with AGPL-3.0). Both support Python 3.12. Hand-written recurrence handling would get exceptions, time zones and overrides wrong.
- **Limits**: 20,000 events per file, 1,000 occurrences kept; rules more frequent than daily are skipped; the task has a 50 s soft and 60 s hard limit.
- **Scheduling**: A beat task runs every minute, claims at most 200 due feeds with `select_for_update(skip_locked=True)`, moves `next_sync_at` 15 minutes ahead and queues one task per feed. One bad feed therefore cannot delay others.
- **Races**: Each feed has a `generation`. Results are saved only if it still matches, so a disconnected or replaced feed is never repopulated.
- **Deduplication**: Unique on feed, event UID hash and recurrence ID. Converted suggestions are never changed by a sync.
- **Matching**: The first identifier in the title, then the description, that the owner can open. The match is checked again on every read. Unmatched and hidden matches look identical.
- **Deletion** uses `delete(soft=False)`. The default soft delete would keep the encrypted address for 60 days. It runs on disconnect and in the three departure paths, with a daily sweep for inactive members.

## R14. Notifications and activity

- **Decision**: Create `Notification` rows directly, with entity names `timesheet`, `worklog`, `time_export` and `calendar_feed`, and send email from a dedicated task.
- **Why not the existing pipeline**: `EmailNotificationLog` rows are grouped and rendered as work items (`Issue.objects.get`), so another entity would fail. `NotificationViewSet.list` filters `entity_name="issue"`, and the web card renders nothing without a project and issue activity. Both must be extended, along with the unread count and mark-all-read.
- Notification data holds IDs, dates and status only: no titles, descriptions or money.
- Work item activity uses `issue_activity` with a `worklog` field, showing duration only. It is sent with `notification=False` so subscribers are not notified for each entry.
- All tasks are queued in `transaction.on_commit`.

## R15. Feature switch and settings

- **Decision**: Instance configuration `ENABLE_TIME_TRACKING` (default `0` until the approval phase is complete, then `1`) edited in the admin app. `is_time_tracking_available(workspace)` is the one check, and the place where Plane Cloud adds its per-plan rule; this repository has no plan system. Projects remain off by default through `is_time_tracking_enabled`.
- `client_name` and `is_time_billable_by_default` are columns on `Project`. They are not sensitive, and existing project-update permissions fit.
- `CALENDAR_ALLOWED_PRIVATE_NETWORKS` is an environment variable, like `WEBHOOK_ALLOWED_IPS`, and is ignored unless `IS_SELF_MANAGED`. Workspace admins and instance admins cannot change it from the UI.

## R16. Web app

- **Decision**: A `/:workspaceSlug/time/` section with Timesheet, Approvals, Reports, Rates and Exports; a `time-tracking` MobX store; and a `Time` tab in the existing `IssueActivity` component, which serves both the full page and the peek view.
- Rates and exports sit under Time, not workspace settings, because settings access is decided by role and a billing manager may be a guest or member.
- `apps/web` has no test runner. The grid primitive goes in `packages/blocks`, API clients in `packages/services` (both run vitest), and duration/date helpers in `packages/utils`, which gains a vitest script from the existing catalog version.
- New strings go in a `time-tracking` namespace, registered in `packages/i18n/src/constants/namespaces.ts` and added to all locales with the `translate` skill.

## R17. Measurement (FR-083)

- **Decision**: Adoption, approval time and rejection rate are derived from stored rows. Report duration and calendar outcomes are logged as structured `plane.time_tracking` events containing IDs, codes and durations only. Instance-level counts join the existing telemetry push, which already respects the telemetry opt-out.

## Items to confirm

| Item | Default taken |
|---|---|
| Deleting a workspace that holds approved time | Allowed (R4) |
| Definition of utilization | Billable ÷ logged hours (R10) |
| Xero account code and tax type | Left blank (R11) |
| Importing onto a cell that already has a timesheet entry | Line refused (R6) |
| D1, D3, D4, D9 in the spec | Implemented as specified |
