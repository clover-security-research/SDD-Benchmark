# Time Tracking Quickstart Validation

Use this guide after implementation to validate time tracking end to end in a local development environment. It includes both manual scenarios and repeatable automated validation procedures.

## Prerequisites

- Repository development dependencies installed (`pnpm install` and `cd apps/api && uv sync`).
- Local environment configured once with `./setup.sh`.
- Docker and Docker Compose available for the local API/database stack.
- A test workspace with one workspace admin, one billing manager, one member, one guest, one project admin, and a project lead. Provide two projects with time tracking enabled and one disabled project.
- For calendar validation, a reachable HTTPS ICS fixture with a timed busy event, an all-day event, a free event, a recurrence, and a recognizable Plane issue identifier. An approved customer-network host can be used to validate the allowlist path.

## Start the application

From the repository root, start the local backend dependencies/API and the frontend in separate terminals:

```bash
docker compose -f docker-compose-local.yml up
```

```bash
pnpm dev
```

The API is available at `http://localhost:8000`; the web app is available at `http://localhost:3000` per the repository development guide. Sign in with the prepared users.

## Validation Scenarios

### 1. Manual entry, project gate, and totals

1. Enable tracking for a project and open a work item, including a closed or archived item.
2. Log an entry using hours/minutes, decimal hours, and minutes; include an entry with a description and one without.
3. Open its Time tab as a regular member and confirm entry ordering, logged totals, estimate, and remaining duration.
4. Repeat on a project with tracking disabled.

Expected: enabled work items accept normalized integer-minute entries; disabled projects refuse logging with a clear message; archived/closed work items remain loggable when their project is enabled. Members see hours and billable status only.

### 2. Timer and concurrent requests

1. Start a timer on work item A, refresh the browser, and verify it continues running.
2. Start a timer on work item B, then inspect the saved entry for A and edit B's stopped timer before saving.
3. Send two simultaneous start requests for the same person from separate sessions.

Expected: only one timer remains active; switching saves the prior timer; timer elapsed time uses server timestamps and remains valid across browser sessions.

### 3. Timesheet, retained rows, import, and timezone

1. Open a Monday-start week for the member and verify the seven local dates.
2. Add rows using recent work search, a work-item URL, identifier, and UUID. Add a row without hours and reload.
3. Enter hours on multiple days and compare the grid with entries recorded from a timer and the work-item form.
4. Import a CSV containing valid identifiers and one invalid work item reference.

Expected: each input resolves to the same work item; blank rows persist; entries appear once in the matching day cells; invalid import rows report errors without mapping to another item; a single sheet exists for each person/week.

### 4. Approval routing and immutable approvals

1. Submit sheets with entries in one project, multiple projects, tied project minutes, and zero hours.
2. Confirm the selected approver before submission and verify notification and activity afterward.
3. Edit a submitted sheet, reject it with and without a reason, resubmit after changing project minutes, and approve both individually and in bulk.
4. Attempt owner edits and admin reopen after approval; then send an export containing an approved sheet and retry reopen.

Expected: routing follows project minutes/latest-entry tie break, then project lead/default/all admins; reasonless rejection fails; submitted edits remain available and audited; approval locks entries; only an admin can reopen an unsent approval; a sent export keeps its sheet locked.

### 5. Calendar feed security and conversion

1. Connect a valid feed and confirm settings show its host but never its full URL.
2. Request two syncs within one minute; inspect suggestions for busy timed, free, all-day, recurring, and issue-identifier events.
3. Convert a suggestion twice, inspect the resulting timesheet and entry, then disconnect the feed.
4. Try an unapproved private-network address, a public host redirecting to a private address, more than five redirects, and an approved customer-network host.
5. Simulate repeated read failures and inspect owner/admin diagnostics.

Expected: only eligible events appear; conversion is idempotent; sync throttles at one minute; unauthorized private destinations and unsafe redirects are refused; approved private hosts work through pinned fetch; after ten consecutive failures the feed pauses; diagnostic excerpts never exceed 2 KB; disconnect removes the secret URL and unconverted suggestions.

### 6. Billing privacy, reports, and sharing

1. Set effective-dated member rates and a project override. Create entries before and after the effective dates.
2. Run utilization, hours-by-project, profitability, and custom grouped reports as an admin, billing manager, member, and guest.
3. Save and share the report definition; open it as users with different project access and financial permissions.
4. Change entries and compare report figures immediately and after the ten-minute freshness window.

Expected: date-effective rates and project override calculations are correct; regular members see only authorized projects and no rate-derived amounts; admins/billing managers see financial columns; shared definitions do not widen project or financial access; report results are consistent within the freshness window.

### 7. Billing and contractor exports

1. Create billing and payout exports for a month containing draft, submitted, and approved entries, with multiple currencies.
2. Inspect each generated file, formulas/spreadsheet-leading cells, row totals, creator, status, and snapshots.
3. Mark the export sent and attempt to reopen an included week.

Expected: only approved billable entries appear in billing output; only approved contractor hours and effective cost rates appear in payout output; output splits by currency without conversion; CSV formulas are sanitized; sent snapshot is auditable and blocks reopening.

## Automated Validation Commands

Run only when implementation work is ready for verification:

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
```

```bash
pnpm --filter=web check:types
```

The repository-wide alternatives are `pnpm check` and the full backend suite documented in `apps/api/tests/RUNNING_TESTS.md`. Database model changes require generated migrations and a committed `apps/api/migrations_lockfile.txt` update, following the repository's `makemigrations` workflow.

For the report latency acceptance target, repeat the report open benchmark against a workspace seeded to 2 million entries and record p95 response/render time. Validate query plans and index effectiveness with PostgreSQL `EXPLAIN (ANALYZE, BUFFERS)`; do not use the cached result to claim export performance because exports must use current approved rows.

The repeatable benchmark helpers create a temporary workspace and its 2 million time entries. Run them against a disposable PostgreSQL database:

```bash
cd apps/api
uv run python -m plane.tests.performance.seed_time_tracking_report_fixture prepare --fixture-id <fixture-id>
```

Use the printed workspace, person, project, and issue IDs to seed the rows:

```bash
uv run python -m plane.tests.performance.seed_time_tracking_report_fixture seed \
  --fixture-id <fixture-id> --workspace-id <workspace-id> --person-id <person-id> \
  --project-id <project-id> --issue-id <issue-id> --count 2000000
```

Run `test_time_tracking_report_performance.py` with `TIME_TRACKING_BENCHMARK_WORKSPACE_ID` and `TIME_TRACKING_BENCHMARK_VIEWER_ID` set to those IDs. The test makes 30 report-cache-cold opens, prints p95, captures `EXPLAIN (ANALYZE, BUFFERS)` for the aggregation query, and enforces the 1,500 ms p95 target. Remove the fixture afterward:

```bash
uv run python -m plane.tests.performance.seed_time_tracking_report_fixture cleanup --fixture-id <fixture-id>
```

## Execution Record

Run on 2026-12-22 in this working tree:

- Backend unit suite: **673 passed**.
- Focused time-tracking unit and API contract tests: **49 passed**; the broader backend unit suite also passed with **673 passed**. The optional benchmark test skips unless the benchmark workspace IDs are set.
- Web dependency build, `pnpm --filter=web check:types`, `pnpm --filter=web build`, and `pnpm --filter=@plane/i18n sync:check`: **passed**. All 21 non-English locales contain the English source keys; translated locale copy is still needed.
- Django system checks and `makemigrations --check --dry-run`: **passed**. Ruff checks passed for changed backend files.
- Two-million-entry PostgreSQL benchmark: **p95 654.3 ms** over 30 report-cache-cold opens. `EXPLAIN (ANALYZE, BUFFERS)` for the grouped report query completed in **677.0 ms**, using a parallel sequential scan, joins to projects and timesheets, and a parallel hash aggregate. PostgreSQL's data pages were warm from an earlier run; the report cache was cleared before every measured open.
- Browser-based manual validation of the seven scenarios above was **not run**. API contract journeys covered entry logging, timer save, timesheet entry and approval, calendar feed conversion, effective rates, reporting, export snapshots, and sent-export locking. The manual browser checks for concurrent timer requests, unsafe redirect destinations, and the full multi-role workspace remain to be run.

## References

- [Data model](data-model.md)
- [API contract](contracts/time-tracking-api.md)
- [Feature acceptance scenarios](spec.md)
