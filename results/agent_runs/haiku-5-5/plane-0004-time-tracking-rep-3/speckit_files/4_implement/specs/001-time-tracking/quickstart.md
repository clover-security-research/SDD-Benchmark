# Quickstart: Validate Time Tracking End to End

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/)

This is a validation and run guide. It does not repeat the design; it points at the contracts and data model for detail. Implementation tasks are in `tasks.md`, not here.

## Prerequisites

- Docker and Docker Compose, Node/pnpm as in `AGENTS.md`.
- Repository setup: `./setup.sh` once (creates `apps/api/.env`).
- Local stack: `pnpm dev` starts the web, admin, space and live dev servers; the API runs in Docker through `docker-compose-local.yml` on port 8000.
- Enable the feature for the run: set `TIME_TRACKING_ENABLED=1` in the API environment (D-16). Without it, no time-tracking routes or controls appear (spec US9 scenario 7).
- In the test workspace, enable time tracking on at least one project as a project admin (`Project.is_time_tracking_enabled`), and create at least two members, one guest, one billing manager (granted by a workspace admin), and a project lead.

## 1. Automated checks

Run from the repo root unless noted.

```bash
# Backend migrations are consistent with the lockfile (AGENTS.md, Migrations)
cd apps/api && uv run python manage.py makemigrations --check --dry-run
```

```bash
# Backend unit and contract tests, in the isolated test stack (AGENTS.md, Backend tests)
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
# Subsets while iterating:
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract
```

Expected: all `unit` and `contract` tests pass. The contract suite includes, for every endpoint in `contracts/`, the member-versus-rate-viewer key-presence checks (SC-007) and the lock-path checks (SC-005).

```bash
# Frontend and shared packages
pnpm check
pnpm --filter=@plane/i18n sync:check --ci
```

Expected: format, lint and type checks pass; every locale has the same `time-tracking` keys as `en`.

## 2. Scenario walk-through

Run each scenario in the running app. The number after each title is the spec user story it proves.

### A. Timer across devices (US5, US1)

1. Sign in as Member A in browser 1. Open a work item in a project with time tracking on and start its timer.
2. Expect: the workspace header shows the work-item identifier and a running elapsed time on any page.
3. Sign in as Member A in browser 2 (or a private window). Expect: the same timer is shown there.
4. Stop it in browser 2. Expect: one entry appears on the work item's Time tab with the elapsed duration (rounded per the workspace setting).
5. Stop again in browser 1. Expect: "nothing was running" and no second entry.

### B. Manual entry and validation (US1, FR-009)

1. On the Time tab, enter `1.5` with a past date, then `90m` on the same date. Expect two entries of 90 minutes each, and totals updated.
2. Enter `0`, `-5` and `soon`. Expect each to be refused with the accepted-formats message.
3. Enter `25h`. Expect the "split it" message (over 1440 minutes).
4. In a project with time tracking off, try to log time. Expect the exact message "time tracking is disabled for this project".

### C. Weekly timesheet (US2)

1. Open this week's timesheet. Expect an empty grid with Monday to Sunday columns, created on first open.
2. Paste a full work-item link and an identifier (`KF-142`) as rows. Expect each to show identifier, title, state, priority and project.
3. Paste an identifier the second member cannot see. Expect a refusal that reveals nothing about the item.
4. Type 2 hours into one day's cell, reload, and expect it to persist. Clear it to zero and expect the entry to disappear.
5. Open two browser sessions of the same person and save the same cell at the same time. Expect one entry, not two.

### D. Submit, approve, reject, reopen (US3)

1. Log time in two projects for one week. Open the timesheet and expect "Goes to: [lead of the project with most minutes]".
2. Submit. Expect the status to change to submitted, and the approver to get an in-app and email notice.
3. As the approver, approve. Expect the week to be approved and its entries not editable (try to edit one: refused with the locked-week message).
4. Repeat with a rejection without a reason (refused) and with a reason (week returns to draft, reason visible to the author).
5. As a workspace admin, reopen an approved week that is not in a sent export (returns to submitted). Then mark an export as sent that covers it and try to reopen again (refused).
6. Submit a week with zero hours (allowed).

### E. Calendar suggestions (US4)

1. Connect a public ICS address with a meeting titled `Sync KF-142` this week. Expect "Last synced" and a suggestion pre-filled with KF-142. Convert it. Expect a timesheet entry on the event's day.
2. Connect an invalid address. Expect the panel to show the HTTP status and the first part of the response.
3. Connect a private-network host that is not listed in workspace calendar servers. Expect "BLOCKED_HOST" with the private-network message. Add it to the workspace list and connect again. Expect success.
4. Click Sync now twice within a minute. Expect the second to be refused with "not repeated".
5. Disconnect. Expect the address gone from the panel and all unconverted suggestions removed.

### F. Rates and privacy (US6)

1. As a regular member, open a work item's Time tab and open the timesheet. Confirm there is no value, cost, rate or margin anywhere. Calling the rate-card endpoint must return 403 with no figures (`contracts/rates-reports-exports.md`).
2. As a billing manager, set a bill rate effective from the 1st of a month. Log time before and after a later rate change. Expect each entry valued with the rate in effect on its date.
3. Set a per-project override. Expect billable entries on that project valued with the override.

### G. Reports (US7)

1. Log and approve time for three people across two projects in a date range.
2. Open Utilization for that range. Expect hours that match the approved and submitted totals.
3. Save the report. Open its share link as a different member. Expect the same figures and a "computed at" time.
4. Confirm the member sees no Value, Cost or Margin columns, and sees only projects they belong to.

### H. Exports (US8)

1. With a month of approved billable time for one client, run a billing export. Open the file: only approved billable entries, with the listed columns and amounts.
2. Run the Xero-ready variant. Expect the Xero column layout.
3. Run a payout export with entries in two currencies. Expect one file per currency.
4. Confirm a member cannot request an export (refused).
5. Mark the billing export as sent. Confirm an admin cannot reopen one of its weeks.

### I. Settings and flag (US9)

1. As a workspace admin, set the default approver and rounding to 15 minutes. Log a 7-minute entry and expect 15 minutes.
2. As a project admin, set a client name and "billable by default" off. Start a timer and expect the entry to be non-billable.
3. As a member, try to change workspace time settings. Expect refusal.
4. Turn `TIME_TRACKING_ENABLED` off, restart, and check that no time-tracking page or control appears.

## 3. Performance check (FR-049, SC-008)

Target: built-in and saved reports open within 1.5 seconds for 95% of openings at up to 2 million entries.

1. Load a test workspace with about 2 million `TimeEntry` rows spread across projects, people and weeks (use a seed script written in tasks; keep it out of the production seed path).
2. Open each built-in report and a saved report 40 times, recording time to first render. Compute the 95th percentile.
3. If the 95th percentile is above 1.5 seconds, check the query plan for the report aggregates against the indexes in `data-model.md`. Only if indexes are not enough, record the rollup option from D-13 as a follow-up decision.

## 4. Reproduce the money-visibility check by hand

For each endpoint in `contracts/`, call it once as a member and once as a rate viewer and compare the JSON keys. Money keys must appear only in the rate-viewer response (SC-007).

## 5. Done when

- Section 1 passes.
- Every scenario in section 2 behaves as described.
- The section 3 result is recorded with its numbers.
- Section 4 finds no money keys for members across the work item, timesheet, report and export responses.
