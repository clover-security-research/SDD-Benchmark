# Quickstart: Time Tracking validation guide

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [app-api.md](./contracts/app-api.md), [public-api.md](./contracts/public-api.md) | **Data**: [data-model.md](./data-model.md)

This guide proves the feature works end to end. It does not repeat implementation detail. Each scenario names the spec acceptance scenario it checks.

## Prerequisites

- Docker, pnpm and uv are installed. Node and Python versions follow the repo.
- `./setup.sh` has been run once (generates `apps/api/.env`).
- The workspace has at least three members: `member-a`, `member-b` (both project members), `billing-manager` (`is_billing_manager = true`), one workspace admin, and one project lead.
- Two projects exist, `KF` and `OPS`. `KF` has time tracking enabled, with "Billable by default" on and a client name. `OPS` has time tracking enabled.
- A third project `ARCH` has time tracking disabled.
- Rates exist: a default bill rate and cost rate for `member-a`, effective from 1 January, plus a project override on `KF`.

## 1. Set up

```bash
pnpm install
pnpm dev                                   # web :3000, admin :3001, space :3002, live :3100
docker compose -f docker-compose-local.yml up -d   # API on :8000
cd apps/api && uv sync                     # local env for backend tooling
```

Confirm the flag is on: `TIME_TRACKING_ENABLED` is unset or `1` (default on, R-03).

## 2. Automated checks

Run these before any manual scenario.

```bash
# Backend unit and contract tests (Docker)
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
# Subset
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/contract/app -k time_tracking

# Migrations match the lockfile
cd apps/api && uv run python manage.py makemigrations --check --dry-run

# Web and repo checks
pnpm check:types
pnpm check:lint
pnpm check:format
pnpm --filter=@plane/i18n sync:check --ci
```

Expected: all green. The money-scope contract test (`test_time_tracking_money_scope_app.py`) must pass, since it is the evidence for SC-007.

## 3. Scenario walkthrough

### A. Log time on a work item (US1)

1. As `member-a`, open a `KF` work item and its **Time** tab.
2. Start the timer, wait ~1 minute, stop it. **Expect**: a form with the measured duration, an empty description, and Billable on (from "Billable by default"). Save. **Expect**: one entry in the list (FR-001, US1 scenario 1).
3. Click **Log time**, enter `1h 30m` on today's date. **Expect**: 90 minutes shown as `1h 30m`, newest first, totals updated (US1 scenario 3, FR-010).
4. Start a timer on a second work item. **Expect**: the first timer is stopped and its time saved; only the second runs (US1 scenario 2, FR-002).
5. Open the same account in a second browser. **Expect**: the running timer and its identifier are visible in the workspace header (US1 scenario 4).
6. As `member-a`, check the totals bar and entries. **Expect**: no bill rate, value or cost anywhere (US5 scenario 5, SC-007).
7. Open a work item in `ARCH`. Try to log time through the UI and through `POST /projects/.../time-entries/`. **Expect**: refused with "time tracking is disabled for this project"; nothing saved (US1 scenario 7, FR-003).

### B. Weekly timesheet (US2)

1. Open **My timesheet** for the current week. **Expect**: the current ISO week, Monday to Sunday, in your timezone (US2 scenario 1).
2. Paste a work-item link from `OPS` (for example `https://<host>/<workspace>/browse/OPS-12/`). **Expect**: a row with identifier, title, state, priority and project, in under 2 s (US2 scenario 3, SC-002).
3. Paste `OPS-99999` (does not exist). **Expect**: "Work item not found or not accessible", no row (US2 scenario 4).
4. Type `2` in the Tuesday cell of the `OPS-12` row and leave the cell. **Expect**: a 120-minute entry for that Tuesday; the cell shows `2:00` (US2 scenario 5).
5. Log a 60-minute timer on the same row and day. Set the cell to `0:30`. **Expect**: refused with an explanation; cell unchanged (US2 scenario 6, FR-016).
6. Reload the page. **Expect**: the row and cell persist; the entry appears in that work item's Time tab (US2 independent test).
7. Import a CSV with one good and one bad row. **Expect**: the good row is created and the bad row is reported on its own (US2 scenario 9, FR-018).

### C. Submit, approve, lock, reopen (US3)

1. As `member-a`, log time in `KF` and `OPS` for the current week. Open **Submit**. **Expect**: "Goes to:" names the lead of the project with the most minutes (US3 scenario 1, Assumptions).
2. Submit. **Expect**: the approver is notified in-app and by email, with a link to **Time → Approvals** (US3 scenario 3, FR-032).
3. As `member-a`, edit an entry. **Expect**: saved, appears in the week's activity, week stays `submitted` (US3 scenario 4, FR-033).
4. As the approver, reject with no reason. **Expect**: blocked. Reject with a reason. **Expect**: week returns to `draft`; author notified with the reason (US3 scenario 6).
5. Resubmit. As the approver, select two submitted weeks and click **Approve selected**. Make one fail deliberately (for example, a week whose entries were removed). **Expect**: the other week is approved and the failure is shown on that week only (US3 scenario 7, FR-036).
6. As `member-a`, try to add, edit or delete an entry in the approved week. **Expect**: refused; status shown as approved (US3 scenario 8, FR-038).
7. As a non-admin and non-approver, try to approve. **Expect**: refused (US3 scenario 11).
8. As a workspace admin, click **Reopen**. **Expect**: week returns to `submitted` and entries are editable (US3 scenario 9).

### D. Calendar suggestions (US4)

1. Paste a valid ICS feed address in **My timesheet → Calendar**. **Expect**: last sync time shown; this week's and last week's meetings appear as grey chips (US4 scenario 1).
2. Check that the panel shows only the host, not the full address (US4 scenario 11, FR-021).
3. An event whose title contains `KF-142` is pre-filled with that work item. Convert it. **Expect**: an entry with the event's duration and date, source "calendar" (US4 scenarios 2 and 3).
4. Paste an address that returns a sign-in page. **Expect**: the HTTP status and the first 2 KB of the body are shown (US4 scenario 5, SC-008).
5. Paste an address on an internal network. **Expect**: "address not permitted". Add its host to the workspace allowlist and sync again. **Expect**: the read proceeds (US4 scenario 10, FR-028).
6. Press **Sync now** twice within a minute. **Expect**: the second press starts no read and shows when the next sync is allowed (US4 scenario 7, FR-022).
7. Disconnect. **Expect**: the stored address and open suggestions are gone; converted entries stay (US4 scenario 9, FR-027).

### E. Rates and privacy (US5)

1. As `billing-manager`, add a bill rate and cost rate for `member-a` effective 1 January. Add a `KF` override effective 1 March. **Expect**: saved (US5 scenario 1).
2. As `member-a`, open **Settings** and try the rate-card URL directly. **Expect**: not shown; the request is refused (US5 scenario 4).
3. As `billing-manager`, open a `KF` work item's Time tab. **Expect**: value per entry and a value total (US1 scenario 6). Entries dated 15 February use the 1 January rate; entries on `KF` after 1 March use the override (US5 scenarios 2 and 3).
4. A workspace admin toggles `member-a`'s billing manager flag off in **Settings → Members**. **Expect**: `member-a` immediately loses rate access, verified by reloading (US5 scenario 6).

### F. Reports (US6)

1. As `member-a`, open **Time → Reports**. **Expect**: three built-in reports with Hours, Billable hours, Approved hours only (US6 scenario 1, FR-047).
2. As `billing-manager`, open the same report. **Expect**: Value, Cost and Margin columns (US6 scenario 2).
3. Save a report with a name. Open its link as `member-b`. **Expect**: same figures; only projects `member-b` belongs to (US6 scenarios 4, 5, 8, FR-048).
4. Load test (optional, for SC-005 and SC-011): open the same saved report from 60 sessions within a few minutes. **Expect**: identical figures on every view and a p95 under 1.5 s on the seeded dataset.
5. Change an entry, reopen the report within 10 minutes. **Expect**: the earlier figure may still show; after 10 minutes it is correct. Exports are always current (FR-050).

### G. Billing and payout exports (US7)

1. As `billing-manager`, run a billing export for a client and month, with one approved week and one submitted week present. **Expect**: the file contains only approved billable entries with date, person, work item, description, hours, bill rate and amount; the summary says how many weeks were excluded (US7 scenario 1, SC-006).
2. Run it again as Xero-ready CSV. **Expect**: the file is in that format (US7 scenario 2).
3. Run a payout export with contractors in two currencies. **Expect**: one file per currency (US7 scenario 4, FR-052).
4. Check the email. **Expect**: a link that expires (US7 scenario 5).
5. Mark the export as sent. Try to reopen one of its weeks as a workspace admin. **Expect**: refused; the message names the export (US7 scenario 6, US3 scenario 10).
6. As `member-a`, try to start an export. **Expect**: refused (US7 scenario 7).

### H. Work-item deletion and edge cases

1. Delete a work item with only unapproved time. **Expect**: confirmation naming the hours removed; entries removed after confirming (Assumptions).
2. Delete a work item with approved time. **Expect**: refused, with a message that points to the approved time (FR-040).
3. Log 25 hours in one entry. **Expect**: refused (FR-001, Edge case).
4. Start a timer at 23:50 and stop it at 00:20. **Expect**: two entries, split at midnight (Edge case, Assumptions).

## 4. Public API smoke test

```bash
# Replace TOKEN, WS, PROJECT, ITEM with real values. The token is a personal API token.
curl -sS -X POST "http://localhost:8000/api/v1/workspaces/$WS/projects/$PROJECT/work-items/$ITEM/time-entries/" \
  -H "X-API-Key: $TOKEN" -H "Content-Type: application/json" \
  --data '{"entry_date":"2026-12-24","duration":"1h 30m","description":"desktop timer"}'
```

**Expect**: `201` with `source: "api"`. Repeat against an `ARCH` work item: `403 TIME_TRACKING_DISABLED`.

## 5. Teardown

```bash
docker compose -f docker-compose-test.yml down -v
```

## Done when

- All automated checks in section 2 pass.
- Every scenario in sections 3 and 4 behaves as expected.
- The money-scope contract test passes, and a manual review of network responses for members and guests shows no money keys (SC-007).
