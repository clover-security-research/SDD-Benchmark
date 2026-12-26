# Quickstart: validating Time Tracking end to end

**Feature**: `001-time-tracking` | **Date**: 2026-12-26

How to run the feature locally and prove each user story works. Interfaces are in [contracts/](./contracts/), entities in [data-model.md](./data-model.md), decisions in [research.md](./research.md).

## Prerequisites

- Docker, Node with pnpm, and uv at the version required by `apps/api/pyproject.toml`.
- Once: `./setup.sh` (creates `apps/api/.env`).

## Run it

```bash
# API, worker, beat, database, redis, storage
docker compose -f docker-compose-local.yml up -d --build

# web :3000, admin :3001
pnpm install
pnpm dev
```

The migration for this feature is applied by the local stack's migrator. The calendar read schedule needs the beat worker of the local stack to be running.

## Automated checks

```bash
# Backend: whole suite, or only this feature
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k time_tracking
docker compose -f docker-compose-test.yml down -v

# Frontend and shared packages
pnpm check
pnpm turbo run test --filter=@plane/utils
pnpm --filter=@plane/i18n sync:check

# Migration lockfile matches the migration graph
cd apps/api && uv run python manage.py makemigrations --check --dry-run
```

Expected: all pass. The time-tracking tests include the role matrix in [contracts/access-matrix.md](./contracts/access-matrix.md), concurrent approve-versus-edit and timer-start tests, calendar address tests (private address, redirect to private address, name that changes address, listed server, loopback despite listing), CSV formula tests and the report cache-separation tests.

## Seed data for the walkthrough

In one workspace create:

| Who | Workspace role | Projects |
|---|---|---|
| Ada | admin | lead of *Alpha* |
| Ben | member | member of *Alpha*, lead of *Beta* |
| Cy | member | member of *Beta* only |
| Gus | guest | guest of *Alpha* (guests see only their own work items) |
| Fin | member, billing manager (set in step 4) | none |

Turn Time tracking on for *Alpha* and *Beta* in Project settings → Features. Leave it off for a third project *Gamma*.

## Walkthrough

### 1. Worklogs (US1)

1. As Ben open an *Alpha* work item. Start the timer, navigate elsewhere: the timer shows in the workspace header. Stop it: the form opens with the elapsed duration; save.
2. Log `1h 30m`, `1.5` and `90m` manually: three 90-minute entries.
3. Start a timer on a second work item while one runs: the first is saved, one timer runs.
4. As Gus open a work item Gus did not create by URL and call its time-entries route: not found, exactly like a made-up id.
5. As Ben call the time-entries route of a *Gamma* work item: refused with `TIME_TRACKING_DISABLED`.
6. As Ben view the Time tab: hours only. Compare the response body with Ada's: Ada's has `value`, Ben's has no such key.

### 2. Timesheet (US2)

1. As Ben open Time → My timesheet: this week, rows for the work items from step 1.
2. Add row by search; add row by pasting a *Beta* work-item link; type hours in cells; reload: rows and hours persist and match the Time tabs.
3. As Cy paste the identifier of an *Alpha* work item, an identifier from another workspace and a non-existent one: three identical "not found" answers.
4. Import a CSV with one valid line and one line referring to an *Alpha* work item as Cy: one created, one "not found".

### 3. Submit and approve (US3)

1. As Ben (most time on *Alpha*): timesheet shows "Goes to: Ada". Submit. Ada gets an in-app notification and an email with hours only.
2. As Ada open Approvals. In another browser, as Ben, change an entry. As Ada click Approve without reloading: refused, current content shown. Approve again: approved.
3. As Ben try to edit, delete, move an entry of that week, stop a timer into it, and create an entry by public API for a date in it: all refused with `WEEK_LOCKED`.
4. Make Ben's main project *Beta* (which Ben leads) in another week and submit: it does not go to Ben; it goes to the Default approver, or to workspace admins when none is set.
5. As Cy call the approve route for Ben's week: refused. As Ada (sole admin) submit her own week with *Alpha* as main project: the timesheet says no approver is available yet.
6. Try to delete a work item that has approved time: refused with a message pointing to the approved time.

### 4. Rates and money privacy (US4)

1. As Ada, Settings → Members: give Fin the billing-manager flag. As Fin try to give it to Ben: refused.
2. As Fin, Settings → Billing rates: set Ben's bill and cost rate from the 1st of last month, and an override for *Beta* from today.
3. As Cy request the rates route and a report: no access to rates; report responses have no value, cost or margin keys.
4. As Ada remove Fin's flag; as Fin reload the rate card: refused at once.

### 5. Reports (US5)

1. As Cy run Hours by project: only *Beta*. As Fin (flag restored): all projects, with Value, Cost, Margin.
2. As Fin save a report and copy its link. Open it as Cy: *Beta* only, hours columns only, with its own "calculated at" time.
3. Open the same saved report as Ben twice within ten minutes, changing an entry in between: identical figures and the same "calculated at".
4. As Gus open the link: refused.

### 6. Exports (US6)

1. As Fin run a billing export for *Alpha* for the month: the file lists approved billable entries only; Ben's unsubmitted week is absent.
2. Put `=1+1` in an entry description in an approved week and export: the cell opens as text in a spreadsheet.
3. Copy the download link and open it as Cy: refused. Remove Fin's flag and open it as Fin: refused.
4. As Fin mark the export as sent; as Ada try to reopen a week it contains: refused.

### 7. Calendar (US7)

1. As Ben, My timesheet → Calendar: paste a public ICS address with a timed event this week whose title contains an *Alpha* identifier. The panel shows the host only; the chip appears pre-filled; convert it; it is not offered again.
2. Add an event whose title contains a *Beta*-only identifier that Ben can open and one Ben cannot: only the first is pre-filled.
3. Paste `http://127.0.0.1:8000/`, `http://169.254.169.254/latest/meta-data/` and a public address that redirects to a private one: each is reported as not allowed, and the API container logs show no outbound request to those addresses.
4. In the admin app list an internal calendar host under Time tracking → Calendar servers on your network; connect a feed on it that returns an error page: the panel shows status and content type, no excerpt.
5. Click Sync now twice within a minute: the second is refused. Disconnect: suggestions disappear, the converted entry stays.

### 8. Settings (US8)

1. In the admin app turn Time tracking off: the Time navigation disappears and every time route answers not found. Turn it back on.
2. As Ada set rounding to 15 minutes; log `20m`: stored as 15. As Ben try to change the setting: refused.
3. Turn Time tracking off for *Alpha*: logging there is refused; *Alpha* hours still appear in reports and exports.

## Performance check (FR-040, SC-007)

Seed 2 million entries with the seeding command added for this feature, then run the report benchmark described in the test plan: each built-in report, as a member, a billing manager and a workspace admin, cold and warm, and 60 simultaneous openings of one saved report. Expected: 95% under 1.5 s. If the cold path misses, apply the rollup fallback in research.md R-09.
