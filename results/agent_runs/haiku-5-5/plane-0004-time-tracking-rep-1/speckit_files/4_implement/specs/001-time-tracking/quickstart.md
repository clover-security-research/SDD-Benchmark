# Quickstart: Validate Time Tracking

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [app-api.md](./contracts/app-api.md), [public-api.md](./contracts/public-api.md) | **Data model**: [data-model.md](./data-model.md)

This guide describes how to run the feature and prove each user story works end to end. It points to contracts and the data model rather than repeating them. It does not contain implementation code; that belongs to `tasks.md` and the implementation phase.

## 1. Prerequisites

- Docker and Docker Compose, Node with pnpm, and `uv` at the version pinned in `apps/api/pyproject.toml` (`required-version`).
- Repository checked out at the feature branch. The worktree is currently detached; create or switch to a branch before opening a PR (PRs target `preview`).

## 2. Setup

```bash
# once: create apps/api/.env from .env.example
./setup.sh

# backend local environment (dev, test and production groups are installed by default)
cd apps/api && uv sync && cd -

# frontend workspace
pnpm install
```

Run the feature locally:

```bash
pnpm dev                              # web :3000, admin :3001, space :3002, live :3100
docker compose -f docker-compose-local.yml up -d   # API on :8000
```

Enable the feature (R1). It is on by default for self-managed installs. To verify the switch:

- `ENABLE_TIME_TRACKING=0` in the instance configuration: all time-tracking endpoints return 404 `FEATURE_DISABLED`, and the Time tab and timesheet route are hidden.
- Default or `1`: the feature is available.

## 3. Migrations and lockfiles

Run only when the models change. Never edit the lockfile by hand.

```bash
cd apps/api
uv run python manage.py makemigrations db -n time_tracking
# commit: plane/db/migrations/0126_time_tracking.py and migrations_lockfile.txt together
uv run python manage.py migrate
```

Adding dependencies (R11):

```bash
cd apps/api
uv add icalendar==<pinned>
uv add recurring-ical-events==<pinned>
# commit pyproject.toml and uv.lock together
```

Inside containers always use `uv sync --inexact` (AGENTS.md).

## 4. Automated checks

Backend (the isolated test stack, `docker-compose-test.yml`):

```bash
# unit tests for helpers and models (duration, rounding, weeks, approval routing, rates, visibility, reports keys, ICS filtering, CSV writers)
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit

# contract tests for endpoints, including the per-role rate privacy matrix (SC-004)
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract

# full suite before the PR
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml down -v
```

Local, without containers (faster iteration):

```bash
cd apps/api && uv run pytest -m unit -k time_tracking
```

Frontend and shared packages:

```bash
pnpm --filter=@plane/utils test          # duration parser (Vitest), if the package has a test script; otherwise add it per packages/blocks
pnpm --filter=@plane/blocks test         # composites
pnpm --filter=@plane/i18n sync:check     # every locale has the time-tracking keys
pnpm check                               # format, lint, types across the repo
```

Lint and format for Python: `cd apps/api && uv run ruff check . && uv run ruff format --check .`

## 5. Manual validation scenarios

Use two member accounts (A and B), one guest, one billing manager, one workspace admin, and one project with time tracking on. Each scenario lists the expected outcome; the contract names the endpoint behind it.

### Story 1: Log time on a work item (P1)

1. As admin, enable time tracking on the project (Project settings). Expect: Time tab appears on its work items.
2. As A, open a work item, start a timer, wait or stop after 14 min 32 s. Expect: stop form with editable duration (14 or 15 min depending on rounding), description and billable toggle set to the project default (`time-summary`, `timer/start`, `timer/stop`).
3. Log `1h 30m`, `1.5` and `90m` manually on three dates. Expect: entries display as `1h 30m` each (FR-010 grammar).
4. Start a timer on item B while A's timer runs on item A. Expect: A's timer is saved, B's is running (FR-002).
5. Open the Time tab as B (a member who can open the item). Expect: totals bar (logged, estimate if used, remaining) and entries newest first with avatar, date, duration, description, billable state. No value column (SC-004).
6. Turn time tracking off on the project, then log time on the item in app and via public API. Expect: refused with `TIME_TRACKING_DISABLED` (Story 1.5).
7. Archive or close the item and log time. Expect: accepted (FR-003, Story 1.6).

### Story 2: Weekly timesheet (P1)

1. As A, open the timesheet for the current week. Expect: Monday to Sunday, no rows (Story 2.1).
2. Type a title fragment. Expect: recent items (assigned, created, commented or logged in 30 days) suggested (FR-015).
3. Paste `https://<host>/<workspace>/browse/KF-142/`, `KF-142` and the work-item ID in turn. Expect: the same row each time, with identifier, title, state, priority and project (FR-010, SC-002 under 2 s).
4. Paste an identifier of a work item A cannot see. Expect: `WORK_ITEM_NOT_FOUND` with the same message as for a non-existent identifier (Story 2.4).
5. Enter 0.5 h on Tuesday for KF-142. Expect: one timesheet entry for that day; it appears on KF-142's Time tab (Story 2.6).
6. Add a timer entry for KF-142 on Tuesday, reload. Expect: cell shows the sum (Story 2.7). Lower the cell below the timer minutes. Expect: `CELL_BELOW_OTHER_SOURCES` (R18).
7. Import a CSV with one unknown identifier. Expect: valid rows imported and the unknown row listed as unresolved, not dropped (Story 2.8, FR-014).

### Story 3: Submit and approve (P2)

1. As A, with entries in two projects, open the week before submitting. Expect: the approver is shown and it is the lead of the project with the most minutes (Story 3.1). Tie-break: most recent entry (Story 3.2).
2. Submit a week with zero hours. Expect: accepted (FR-012, Story 3.12).
3. As the approver, open Approvals. Expect: person, total hours, billable hours and entries grouped by project, with no money fields (Story 3.5).
4. Reject with a reason. Expect: week back to draft, reason shown to A (Story 3.6). A corrects and re-submits; approver recalculated (Story 3.7).
5. Approve selected for several weeks, including one that cannot be approved (for example, the author is the approver). Expect: the valid weeks approved, the failure listed with its reason (Story 3.8, Edge: partial batch).
6. As A, try to edit an entry in an approved week. Expect: `WEEK_APPROVED`.
7. As a non-admin approver, try to reopen. Expect: `PERMISSION_DENIED`. As a workspace admin, reopen. Expect: back to submitted and editable (Story 3.10).
8. Run an export (section 5, Story 7) that includes the week, mark it sent, then try to reopen. Expect: `WEEK_LOCKED_BY_EXPORT` (Story 3.11).
9. Remove the lead of a project and submit a week there with a default approver set. Expect: the default approver receives it (Story 8.2). With no default approver: every workspace admin sees it (Story 8.3).

### Story 4: Calendar suggestions (P2)

1. Create a test ICS feed served from a host you list under "Calendar servers on your network" (for example a local HTTP server on the Docker network). Contents: one timed event with `KF-142` in the title, one all-day event, one event marked free, and one recurring event with an exception.
2. Connect the feed. Expect: saved, host shown, full address never shown (Story 4.1, 4.10, FR-016).
3. Open the timesheet for the visible week. Expect: a grey chip on the event's day pre-filled with KF-142 only; the all-day and free events produce no chips (Story 4.2, 4.4). The timed event with no identifier produces a chip that requires the person to pick a work item (Story 4.3).
4. Click the chip. Expect: an entry with the event duration, source `calendar`, and the chip disappears (Story 4.5).
5. Point the feed at a URL that returns HTTP 500 and a login page. Expect: the panel shows the status, the time of the last attempt and the first 2 KB of the body (Story 4.6, SC-007).
6. Press Sync now twice within one minute. Expect: the second press returns `CALENDAR_SYNC_TOO_SOON` with the next allowed time (Story 4.7).
7. Fail the feed ten times (the scheduled read every 15 minutes, or Sync now after each minute). Expect: paused and the person notified (Story 4.8).
8. Redirect the feed to a private, non-listed address. Expect: the redirect is refused with `CALENDAR_FEED_BLOCKED` semantics and counted as a failed read (FR-021, FR-022). Redirect more than five times. Expect: failed read.
9. Disconnect the feed. Expect: address and unconverted suggestions removed (Story 4.9).

### Story 5: Rate card and private rates (P2)

1. As a billing manager, set a bill rate of 80 for A effective 1 March. Expect: row saved (`rates/`).
2. Log time for A on 28 February and on 2 March. Expect: 28 February shows `no rate` (not zero); 2 March shows value at 80 (Story 5.2, FR-038).
3. Set a project override for A on that project. Expect: entries on that project use the override (Story 5.3).
4. As a member and as a guest, open the rate card URL and call `rates/` directly. Expect: `RATE_ACCESS_DENIED` (Story 5.4).
5. As a member and as a guest, open every Time tab, timesheet, approvals view and report, and inspect responses and CSV exports. Expect: no key among `value`, `cost`, `margin`, `bill_rate`, `cost_rate`, `rate_status` (Story 5.5, SC-004). This is the same check the contract matrix automates.

### Story 6: Reports (P3)

1. As A (member of projects A and B), run a custom report across the workspace. Expect: only A and B included (FR-039, Story 6.1).
2. As a billing manager, run the same report. Expect: all projects and Cost and Margin columns (Story 6.2, FR-041).
3. Save a report grouped by person; open it from a second account in the workspace. Expect: same figures (Story 6.4, SC-006).
4. Open the same saved report as a guest. Expect: only their projects, no cost or margin (Story 6.6).
5. Change entries, then reopen within 10 minutes. Expect: figures may be from before the change; after 10 minutes, the changes appear (Story 6.5, FR-043).
6. Performance: load a workspace with 2,000,000 generated entries (seed script from the test helpers, not committed data). Open built-in and saved reports. Expect: 95% of openings under 1.5 s (SC-005). Record the timings in the PR.

### Story 7: Exports (P3)

1. As A (member), try to run an export. Expect: `PERMISSION_DENIED` (Story 7.5).
2. As a billing manager, run a billing export for a client and month with one unapproved week. Expect: only approved billable entries for the chosen client or project (Story 7.1, SC-003).
3. Run the Xero-ready export. Expect: the columns in the layout constant (see Open items).
4. Run the payout export for the month. Expect: one file per currency, each contractor's approved hours and cost amount (Story 7.3).
5. Mark an export as sent. Expect: marked time and person recorded; covered weeks cannot be reopened (Story 7.4).
6. Change a rate, then re-run an earlier export. Expect: the earlier sent file and snapshot are unchanged (edge case "rate change after export").

### Story 8: Settings (P3)

1. As admin, set default approver and rounding 15. Log 7 minutes on a project. Expect: stored as 15 (Story 8.1, R4). Existing entries stay as they were.
2. As a non-admin, open the workspace time-tracking settings and call the endpoint. Expect: `PERMISSION_DENIED` (Story 8.6).
3. With suggestions turned off, open the calendar panel. Expect: it explains that the workspace turned suggestions off and offers no sync (Story 8.4, `CALENDAR_SUGGESTIONS_OFF`).

### Cross-cutting checks

- Work-item delete with approved time: expect 409 with a message pointing to the time, and the item is not deleted (FR-032, R16).
- Desktop timer with an API token: start, stop, and conflicting start across two devices. Expect: the same rules as the app (FR-007, public-api.md).
- Timer over 24 hours: the 5-minute beat task stops it at 1440 minutes and notifies the person (edge case, R13). Simulate by setting `started_at` back in a test database.
- Calendar feed encryption: the database column holds ciphertext; no API response or log contains the full URL (FR-016, R12).
- Rotating `SECRET_KEY` in a test environment makes stored feeds unreadable; the panel asks the person to reconnect. Recorded in the release notes (R12 caveat).

## 6. Open items and follow-ups

| Item | Owner | Status |
|---|---|---|
| Xero-ready column layout (FR-045, spec Assumptions) | Design partner Kestrel & Finch | Open. Layout kept in one constant (`XERO_COLUMNS`, R14). Confirm before GA. |
| Cloud per-plan rollout and design-partner gating | Cloud configuration (outside this repository) | Open. The feature switch (R1) is the only code hook. |
| Exact versions of `icalendar` and `recurring-ical-events` | Implementer | Pin at `uv add`; confirm Python 3.12 support. |
| `SECRET_KEY` rotation invalidates stored feed addresses (R12) | Release notes | Document before release. |
| Dismiss endpoint for calendar suggestions (contracts/app-api.md, section 5) | Product | Added as a decision; confirm it is wanted. |
| Work-item deletion guard location (R16) | Implementer | Confirm the delete path in `plane/app/views/issue/base.py` covers bulk delete too. |

## 7. Done checklist

- [ ] Migration `0126_time_tracking` and `migrations_lockfile.txt` committed together
- [ ] `pyproject.toml` and `uv.lock` committed together
- [ ] `pytest -m unit` and `pytest -m contract` pass in `docker-compose-test.yml`
- [ ] Rate privacy matrix passes for member, guest, billing manager and admin (SC-004)
- [ ] `pnpm check` passes; `pnpm --filter=@plane/i18n sync:check` passes
- [ ] Each user story's validation scenario has been run and its outcome recorded in the PR
- [ ] New `.py`, `.ts`, `.tsx` files carry the COPYRIGHT header
