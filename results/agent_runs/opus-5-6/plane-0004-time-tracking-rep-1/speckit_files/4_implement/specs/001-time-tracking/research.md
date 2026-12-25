# Research: Time Tracking — Worklogs, Timesheets & Billable Reports

**Feature**: [spec.md](./spec.md) | **Date**: 2026-12-25

All findings come from reading this checkout (`18bdefae3`) unless a source is named. Decisions marked **(own decision)** were made without a reviewer and are worth a look.

## 1. What exists and what does not

| Spec assumption | Finding |
|---|---|
| Projects store the switch | `Project.is_time_tracking_enabled` exists; the public API can write it. The web app has no control for it. |
| Wording and artwork exist | Yes: `project_settings.features.time_tracking.*`, `common.time_tracking`, the `worklog` empty-state illustration, a `WORKLOG` activity type. |
| Time estimates | **Not usable.** `EstimateType` has only `categories` and `points`; the `time` system is `is_ee: true` in `packages/constants/src/estimates.ts`. The endpoint does not validate `type`, so a `"time"` row could exist through the API. |
| Release "1.14" | This repository is version 1.5.0. No version check is needed; the feature is on wherever it is deployed. |
| Per-plan availability on Cloud | No plan gating exists here. One function, `is_time_tracking_available(workspace)`, is the hook for it. |

**Decision**: The Time tab shows estimate and remaining only when `project.estimate.type == "time"`, reading the value as decimal hours. Otherwise it shows logged time only. Adding a time estimate type is out of scope.

## 2. One rule set for every route

- **Decision**: Put all rules in `apps/api/plane/utils/time_tracking/`. App views, public API views, CSV import, calendar conversion and Celery tasks call these functions; views only parse input and shape output.
- **Rationale**: FR-001 and FR-016 need identical behaviour on about eight entry points. The repository usually puts logic in views, separately for `plane/app` and `plane/api`, which is how those two drift apart. `plane/utils` is the existing home for shared code.
- **Alternatives**: Logic in views (would be written twice); model `save()` hooks (bypassed by `bulk_*` and `.update()`, and they do not know the actor).

## 3. "Can open" and uniform refusals

- **Decision**: `openable_issues(user, workspace)` returns a queryset with the same conditions as `IssueViewSet.retrieve`: active workspace member, active non-deleted project membership, and (role above guest, or `guest_view_all_features`, or creator). It starts from `Issue.objects`, **not** `Issue.issue_objects`, which drops archived items that FR-007 says must accept time.
- **Decision**: Do not use `allow_permission` or `issue_hidden_from_guest` for these endpoints. They answer 403, which reveals existence. All refusals to access a record return one identical 404 body (FR-003).
- **Decision**: `time_tracking_disabled` is returned only after the access check passes.
- **Decision (own)**: When a project admin logs time for someone else, that person must also be able to open the work item. Otherwise it would surface in a restricted guest's timesheet.
- **Decision (own)**: Owners who lose project access may still correct or delete their unapproved entries by ID. Responses hide the work item's details. They cannot add time or move entries there.
- Workspace admins see time in all projects within time-tracking screens (spec assumption) but this does not let them log time on items they cannot open.

## 4. Edits versus approval

- **Decision**: The `Timesheet` row is the lock and carries an integer `version`. Every entry write does, in one transaction: lock the timesheet(s) with `SELECT … FOR UPDATE` in ID order; refuse if approved; write; increment `version`; write activity; re-route if submitted and the main project changed. Approval takes the same lock and requires `submitted`, a currently eligible approver, and `version` equal to the one displayed.
- Reopening also increments `version`. Approving, comments and empty rows do not.
- Reads that show a version read the timesheet row **first**, then its entries. If a write lands in between, the screen shows newer entries with the older version, so approving is refused rather than wrongly accepted. No read lock is needed.
- **Rationale**: Gives FR-032, FR-033 and SC-008 directly, and costs one row lock per person-week.
- **Alternatives**: Content hash (still needs the lock); `updated_at` comparison (misses deletions, clock resolution); serializable isolation (retries everywhere).
- **Lock order everywhere**: running timer → issue/project → export → timesheets by ID.

## 5. Approver routing

- **Decision**: Store `approver` plus `approver_basis` (`project_lead`, `workspace_default`, `admins`). With `admins`, `approver` is null and every other workspace admin may act.
- **Decision**: Eligibility is re-evaluated on every read and action, so a stale approver is refused at once. The basis matters: someone who stops being the lead is no longer eligible as lead even if still a member.
- Moving the week to a new approver happens in `reroute_ineligible_timesheets`, enqueued where memberships, project lead, or default approver change, and run every 10 minutes as a safety net.
- **Rationale**: `is_active` is changed in at least seven places, several with `.update()` or `bulk_update`, so signals would miss them.
- **Self-approval**: allowed only when exactly one active non-bot member exists, checked at approval time and stored as `is_self_approved`.

## 6. Deleting work items and projects

Traps found in existing deletion:

1. `Issue.parent` is `CASCADE`. Deleting a parent soft-deletes its sub-work-items in a background task.
2. `BulkDeleteIssuesEndpoint` soft-deletes by queryset without cascading, but the nightly `hard_delete` later removes children through Django's collector.
3. Intake endpoints (app and public) delete the issue too.

- **Decision**: `guard_time_before_delete(...)` runs in the same transaction, before the delete, in all seven routes: app and public work item delete, bulk delete, app and public intake delete, app and public project delete. It covers **all descendants by `parent`, across projects**; locks issues, then their timesheets; refuses with 409 `approved_time_exists` if any week is approved; otherwise soft-deletes the unapproved entries and updates the affected weeks.
- Entry creation and moves lock the target issue (`select_for_update(of=("self",), no_key=True)`) through a queryset that excludes deleted issues. They wait for a running delete, then find nothing, so an entry cannot be added to an issue being deleted. For a project, the guard locks all of its issues.
- Sub-work-items stay until the background task (or, after a bulk delete, `hard_delete`) removes them. Until then they refuse time, because one of their parents is deleted. The background task leaves time entries alone.
- State deletion is already refused when work items exist. Whole-workspace deletion is deliberately not guarded.
- Entry foreign keys use `CASCADE`. `PROTECT` would make the nightly `hard_delete` task fail for the whole instance.
- `SoftDeleteModel.delete` dispatches its cascade task immediately, not on commit. The guard therefore runs first, and nothing that can fail follows `delete()` inside the transaction.

## 7. Timer

- **Decision**: One `RunningTimer` row per user, unique across workspaces, hard-deleted on stop. The stop request names the timer; the resulting entry stores `timer_id` under a unique constraint, so a second stop returns the existing entry with `already_stopped: true`.
- If saving fails, the timer keeps its elapsed time (`stopped_at`, `blocked_reason`) and blocks new timers until saved elsewhere or discarded.
- The timer's issue FK is `SET_NULL`, so deleting the work item leaves a timer that can still be saved elsewhere.
- The local start date is stored at start, because the user may change timezone while it runs.
- Other devices learn about changes through SWR focus revalidation and a 30-second refresh. A websocket is not justified; the live server only serves the editor.

## 8. Keeping rates private

- **Decision**: Rates, billing-manager status, paid-by-the-hour status and client names live in **new tables with their own serializers**.
- **Rationale**: `ProjectSerializer`, `WorkSpaceMemberSerializer` and `WorkspaceMemberMeSerializer` use `fields = "__all__"`, and project data is also sent to webhooks. A column on `Project` or `WorkspaceMember` would leak automatically.
- **Decision**: Two serializer classes for entries and reports, with and without money, chosen from the caller's *current* status. Money keys are absent, not null.
- **Decision**: Time-tracking public API views set a flag on the request that makes `APITokenLogMiddleware` drop request and response bodies. It currently stores up to 10 KB of both in `api_activity_logs`, which would copy `value` into a log.
- Sorting or filtering by a money column as a non-finance viewer gives the same 400 as an unknown column.

## 9. Rates and money

- `MemberRate` rows are dated. A default row has bill rate and cost rate; a project row has a bill rate only. Each row has one currency.
- Entry amount = `round(minutes × rate / 60, 2)` half-up, in `Decimal`/`numeric`; totals are sums of lines. Reports round per entry too, so reports and exports agree.
- A project bill rate may have another currency than the cost rate. Margin is then not computed; it is marked incomplete, since no conversion exists.
- Nothing is copied onto entries. Past-dated rate changes therefore reach reports and unsent exports, while sent export lines keep their own copy.

## 10. Reports: fast, consistent, never cross-access

- **Decision**: Cache viewer-independent **snapshots split into shards**, then assemble per viewer.
  1. Key = hash of the normalised definition with dates resolved in the *workspace* timezone (so everyone's "this month" is the same).
  2. The first open computes all projects of the workspace in **one SQL statement**, hence one moment (`as_of`).
  3. Results are stored per project as separate `hours` and `money` shards. For projects with guest members, extra shards per guest creator hold only that guest's own work items.
  4. Each open reads current access from the primary database, then fetches only permitted shards. `money` keys are never fetched for non-finance viewers.
  5. Snapshot lifetime is 10 minutes from `as_of`; a cache lock ensures one computation while others wait.
- **Rationale**: Per-viewer caching (the existing `cache_response`) breaks FR-050 and means 60 heavy queries for SC-005; one shared result breaks FR-049.
- A person whose role became restricted guest during the period has no shard. A new period then starts for everyone; the unrestricted shard is never used for them.
- By-label reports store an unexploded total beside label rows so that the grand total counts each entry once.
- Rate lookup uses a CTE that turns the small rate table into date ranges with `LEAD()`, then joins. A correlated subquery per entry would run 2 million lookups.
- **Verify in implementation**: a benchmark with 2 million entries (see quickstart). If the all-time first open exceeds the target, warm recently opened saved reports from Celery beat; the design does not otherwise change.
- **Measured** (2026-12-25, 2 million entries, 200 projects, 60 people, on a shared machine that was about three times oversubscribed):

  | Opening | First | 95% | Median |
  |---|---|---|---|
  | Built-in reports (this month), each by 60 people | 1.14 s | 0.40 s | 0.13 s |
  | Saved report over this year (about 1 million entries), by 60 people | 8.26 s | 0.15 s | 0.11 s |
  | The same after the warming task | 0.04 s | | |

  A final run on the finished code gave 95% under 0.25 s for the built-in reports and 0.18 s for the saved one (first opening 5.08 s, 0.02 s after warming).

  Two findings changed the query: default and project rates are separate CTEs (filtering one CTE by `project_id IS NULL` made PostgreSQL expect one row and use a nested loop, 4 s instead of 1 s), and JIT is off for the statement. Because the first opening of a long period exceeds the target, `refresh_time_reports` runs every two minutes and recomputes, before they expire, reports that took over 0.75 s and were opened in the last 24 hours (at most 50).
- **Alternatives**: materialised views (refresh cost, per-definition); a daily rollup table (does not support per-entry rounding).

## 11. Exports

- **Decision**: New `TimeExport`, `TimeExportFile`, `TimeExportLine` tables, with file bytes **in PostgreSQL**, streamed through an authenticated view.
- **Why not the existing export flow**: `ExporterHistory` stores a 7-day presigned URL that itself grants access (against FR-059), and a nightly task deletes files after 8 days (against FR-057).
- **Why not object storage**: `update_bucket` writes a bucket policy that makes **every object existing at that moment public**. Payout files must not depend on operators never running it. Files are small text.
- **Marking as sent**: lock the export and all its timesheets; every line must match an approved timesheet with the same `version` as when run. A partial unique constraint on `(kind, entry)` where sent enforces SC-009 in the database. Reopening takes the same lock, so the two cannot interleave.
- **Decision (own)**: Lines missing a rate are listed in a separate `missing-rate` file and **stay unsent**, so they appear in a later export once a rate exists. Marking them sent would mean the person is never paid for them.
- Paid-by-the-hour status is kept when someone leaves, so final approved hours can still be paid. Billing-manager status ends.
- Existing `sanitize_csv_value` handles formula injection.

## 12. Calendar fetching

- **Decision**: Build on `plane/utils/url_security.py` (validated IP pinned for the connection, every redirect re-validated), adding a separate, stricter policy for calendars.
- **Existing allow-lists cannot be reused**: `allowed_hosts` skips all IP checks and `allowed_ips` can permit loopback and link-local, both against FR-069. The new policy checks a **never-allow** set first (loopback, link-local, unspecified, multicast, reserved, and cloud metadata addresses, including `fd00:ec2::/32`, `100.100.100.200` and `168.63.129.16`, plus IPv4 embedded in IPv6), then the operator list, then `is_blocked_ip`. Webhook settings are not consulted.
- The fetch result records whether any hop was internal. If so, no response content is stored or shown.
- Limits apply to the **whole chain**: one deadline of 20 s, one 5 MB budget, 5 redirects, `Accept-Encoding: identity`. A Celery `soft_time_limit` of 30 s and `time_limit` of 40 s cover slow DNS and slow headers, which `requests` timeouts do not.
- `webcal://` is treated as `https://`.
- **Secrecy**: tasks receive only the feed ID. Exceptions from `requests` contain the URL, so they are mapped to a cause code and never logged as text. `urllib3` writes addresses to its own log, so its loggers are silent during these requests. Response excerpts are scrubbed of the URL, path, query and their encoded forms.
- `encrypt_data` returns `""` on failure instead of raising. The caller must treat an empty result as failure and save nothing.
- **Libraries**: add `icalendar==7.3.3` and `recurring-ical-events==3.10.3` (versions and mutual compatibility checked on PyPI on 2026-12-25). Hand-writing exceptions, overrides and timezones on `dateutil` is error-prone. Guards: at most 10,000 events per file and 2,000 expanded occurrences; `SECONDLY` and `MINUTELY` rules, rules with more than 48 repetitions a day, and files whose rules repeat more than about 500,000 times since they began are rejected. A calendar has one running sync at a time, and connecting and resuming are limited per person, so that nobody can keep the workers busy.

## 13. Settings

- Instance keys `IS_TIME_TRACKING_ENABLED` (default `"1"`) and `CALENDAR_ALLOWED_INTERNAL_SERVERS` join `core_config_variables`; `configure_instance` creates them on upgrade.
- Only the on/off flag goes into `/api/instances/`, which is public. The server list is shown to workspace admins through workspace settings.
- When `settings.IS_SELF_MANAGED` is false, the server list is ignored at runtime, hidden, and not writable.
- The configuration endpoint has no validation today; a validator for this key rejects malformed entries and never-allowed ranges.

## 14. Notifications

- `NotificationViewSet.list` returns only `entity_name="issue"`, while the unread count counts everything. New notification kinds would cause a **permanent unread dot with nothing to read**. The list, its type filters, and the web card must handle the new kinds.
- `stack_email_notification` treats every log as an issue, so time tracking has its own email task following `project_add_user_email_task`.
- **Decision (own)**: No new notification preferences in v1. Changes to a submitted week are marked in Approvals, not sent as notifications.

## 15. Web and tests

- Web routes go in `app/routes/core.ts`; `extended.ts` is an empty extension point for other editions.
- State goes in a new MobX store folder `apps/web/store/time-tracking/`, services in `apps/web/services/time-tracking/`.
- `apps/web` and `packages/utils` have no test runner. Pure logic (durations, weeks, totals) goes in `packages/utils`, which gains Vitest from the existing catalog entry. The server remains the authority on parsing.
- All locales must receive every new key; use the `translate` skill and `sync:check`.

## 16. Smaller decisions

| Topic | Decision |
|---|---|
| CSV import source | Stored as `manual`; FR-006 fixes the list of sources. |
| CSV re-import | Each line gets a key from date, work item, minutes, billable, description and its occurrence number within the file. Existing keys are skipped. |
| Rounding of timesheet cells | Applied to the adjusting entry only. |
| Daily total | No limit beyond 1,440 minutes per entry; the spec sets none. |
| Future dates | Accepted. |
| Suggestion longer than 24 h | Capped at 1,440 minutes; zero-length events are ignored. |
| Report grouping | One or two levels. |
| Xero file | `DueDate` equals `InvoiceDate`; `AccountCode` and `TaxType` are blank, since tax is a non-goal. |
| Webhooks | No time-tracking events in v1. |

No NEEDS CLARIFICATION items remain.
