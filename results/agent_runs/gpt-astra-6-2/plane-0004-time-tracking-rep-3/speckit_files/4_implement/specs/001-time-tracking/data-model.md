# Time tracking data model

Use Plane's Django UUID and audit conventions in `apps/api/plane/db/models/`. The names below describe proposed models. Use conditional PostgreSQL unique constraints for live rows in soft-deleted tables. Keep imported and timed work on the same write path as manual work.

## Configuration and membership

| Record | Fields and rules |
| --- | --- |
| Project | Keep `is_time_tracking_enabled` and `project_lead`. Add optional client name (255 characters) and `billable_default` (initially true). Instance availability and Cloud eligibility gate use of the project switch. |
| Workspace time settings | One per workspace. Optional active default reviewer, rounding increment in {1,5,6,15} (default 1), calendar suggestions enabled (default true), and workspace-trusted hosts/ranges subject to the deployment's network policy. |
| WorkspaceMember | Add independent billing-manager and hourly-contractor flags, both initially false. Finance access requires current active workspace admin or billing-manager status. Contractor status selects payout entries and carries no extra access. |

## Work, weeks and review

| Record | Fields, relationships and constraints |
| --- | --- |
| Timesheet | Workspace, owner (User), local Monday date, draft/submitted/approved status, monotonically increasing revision, submitted time, nullable approved time and approver. Unique live (workspace, owner, Monday). Create on first open or entry, including empty weeks. Use the Monday date as the key across ISO year boundaries. |
| TimesheetRow | Sheet and Issue, unique live pair. Materialize for explicit additions and entry creation. Removing the last entry retains the row. Only an empty row may be explicitly removed. |
| Worklog | Row, local date, whole minutes (database check 1–1,440), description (up to 2,000 characters), billable flag and origin enum: manual, timer, timesheet, calendar, api. Derive item, person, project and workspace through row, sheet and Issue. Validate matching workspace and date within the sheet. One live timesheet-origin entry per row/date via a partial unique index. Index item entries by row and descending local date/creation time. Preserve creation time for routing ties. |
| RunningTimer | Unique owner across the installation, issue, server UTC start, immutable session UUID. The user's row serializes starts even before a timer exists. Record each accepted start/stop operation UUID with its owner and result so replaying a start cannot switch back to an older item. Persist a completed-session receipt with all resulting worklog IDs for replay-safe stop/switch after the timer row changes. |
| ReviewAssignment | Sheet, submission cycle and assigned reviewer, unique per cycle/reviewer. Persist the chosen set on submission and retain assignment during corrections. No independent reviewer leaves a submitted sheet pending with a visible routing reason. |
| WeeklyActivity | Sheet, revision, actor, UTC timestamp, event kind, optional entry reference and review text or changed fields. Record submission, comments, submitted corrections (including move-in/out), rejection reason, approval and reopen. A durable delivery record keyed by event, recipient and channel supports post-commit notification retries. Use stable event IDs for work-item create/edit/delete activity. Exclude rates, amounts and private calendar payloads from activity. |

Resolve actor and time owner separately. Use the owner's local date and store it with the worklog. Profile timezone changes leave recorded dates intact. An admin writing for another person must be a project admin and the designated person must belong to the project. For enabled accessible items, closed/archived status permits logging. Summaries count all live item minutes. For the TIME estimate system, interpret the selected EstimatePoint value as minutes, as the existing estimate UI does.

### Aggregate-level writes

1. Resolve the target with current permissions. Within an atomic transaction create or find all affected sheets with the unique key and lock them in workspace/person/Monday order. Lock/re-read the entry and retry resolution if a concurrent move changed its sheet. Validate both original and proposed scopes before updating either. Guard row and issue deletion against the same concurrent entry/approval changes, including soft deletion and bulk paths.
2. Parse input into minutes, round to the workspace increment (nearest, ties upward, positive minimum one), then enforce the entry bounds. For an absolute grid edit sum other origins under the sheet lock, reject a target below that subtotal or an unrepresentable difference, and upsert/delete only the timesheet contribution. A replay of the current total is a no-op. The grid cell can exceed the single-entry ceiling when its individual entries are valid.
3. For a timer switch lock the owner before all sheets. Split elapsed work at owner-local midnights and into bounded entries. Commit the previous session, receipt and next running timer together. An explicit stop confirms the editable preview against its session ID. A blocked save leaves the original timer recoverable.
4. Every change affecting the reviewed week increments its revision, even if total minutes stay constant. Update all affected rows and both histories atomically. Approved sheets reject all entry changes. For item removal, return blocking approved time within the caller's visibility.

| Transition | Guards and effects |
| --- | --- |
| draft → submitted | Allow zero hours. Select the project with most minutes, then latest created entry on ties (stable entry ID for an exact tie). Route to its eligible independent lead, then eligible workspace default, then active workspace admins excluding author. Persist preview-equivalent routing under lock, log submission, queue in-app and email notices after commit. |
| submitted → submitted | Corrections preserve assignment. Reviewer comments create activity. Acting reviewer must currently qualify as assigned reviewer or workspace admin. |
| submitted → draft | Independent reviewer rejects with a nonblank reason. Retain past assignment and activity. Next submission starts a new routing cycle. |
| submitted → approved | Under lock require current role, independent reviewer, submitted status and exact reviewed revision. Set approver and timestamp, advance revision, lock entire sheet by status. Bulk accepts/rejects each sheet in its own transaction. |
| approved → submitted | Workspace admin only. Lock the sheet and its affected exports, refuse with blocking export reference if any included entry was sent. Invalidate affected draft files and clear current approval metadata, retaining audit history. |

## Calendar ingestion

**CalendarFeed** is unique per workspace/owner. Store encrypted URL, display host, last timesheet open, last manual request, last attempt/success, safe HTTP status or error name, sanitized inert diagnostic text (at most 2 KB), consecutive failure count and pause state. Owner-only serializers exclude ciphertext. An atomic manual throttle and one in-flight job per feed coordinate manual and scheduled reads. Record the tenth consecutive failure and owner notification once, reset the counter on success. Disconnect invalidates outstanding jobs and erases the subscription address, diagnostics and outstanding suggestions.

**CalendarOccurrence** stores feed, UID, normalized recurrence identity (stable single-event sentinel or original RECURRENCE-ID), start/end instants, display title, nullable candidate issue and conversion receipt. Uniqueness covers the full identity tuple. Upsert current/previous local-week timed busy instances, retire removed or cancelled unconverted occurrences after a successful authoritative sync. Recheck selected item access and the week lock on conversion. Commit the worklog and conversion marker together. Keep the consumed identity for the feed lifetime even if the entry is subsequently removed. Deleting the feed may delete its receipts but cannot cascade to worklogs.

## Finance, snapshots and delivery

- **Rate history** stores workspace, person, effective local date, ISO currency and nullable decimal default bill and cost rates. Project bill overrides are separate rows with workspace, person, project, effective date, currency and bill rate. Enforce one default and one override per corresponding key/date, nonnegative amounts and matching workspace. Resolve the latest applicable overrides and defaults independently; a missing rate is distinct from zero. Index each lookup key with descending effective date.
- **SavedReport** holds workspace, creator, name and a validated definition (preset, date range, grouping and filters). The shared URL identifies the definition. Re-evaluate all access, including financial fields, on every run.
- **Report facts** reference entry, workspace, local date, person, project, client, approval and billability, minutes, dated rate references and currency-specific amounts. Label bridges support multi-label groupings; grand totals read distinct entries. Maintain daily aggregates and an atomically published workspace generation. Index workspace/project/date and workspace/person/date. Refresh affected facts when source data changes, including historical rate edits. Result-cache scope and the ten-minute freshness rule are specified in [research.md](research.md).
- **FinanceExport** records workspace, requester, kind (billing, Xero or payout), project/client scope or contractor payout scope, calendar month, currency, private artifact key, generation status and sent actor/time. One payout artifact per currency. Keep a durable failure or stale status and issue a new generation on regeneration.
- **ExportLine** links export, entry and sheet/review revision. Store immutable local date, person/item display identity, description, approved minutes, applicable dated rate and currency, rounded line amount and grouping dimensions used in the delivered file. Persist contributing entries even when the file presents contractor totals. Enforce unique (export, entry) and index sheet/entry for reopen checks. Compute money per line with decimal arithmetic and currency minor-unit rounding before summing. Keep separate currency buckets when cost and value differ.
- Build from a consistent live approval and rate snapshot under sheet locks; any missing required rate blocks the affected file. Finish generation and mark-sent only after verifying all included sheets are still approved at their captured revisions. Reopen and sent transitions acquire sheet locks in the same order before locking export rows. A pending worker cannot publish over an invalidated generation. Email carries an authenticated retrieval link; authorize generation, retrieval and marking sent against current finance grants.

## Migration and retention

Introduce additive tables and fields with the defaults above. Existing projects retain their tracking switch and members retain current access. Initialize sheets/settings lazily so deployment does not fabricate historical worklogs. Generate the Django migration and migrations lockfile together. Validate the old-data upgrade and constraints against PostgreSQL. Use approved-entry and sent-export guards on normal and background deletion paths to preserve reconciliation.
