# Quickstart: Validating Time Tracking

**Feature**: `001-time-tracking` | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

A run guide for proving the feature works end to end. It contains no implementation; routes and payloads are in the contracts.

## Prerequisites

- Docker with Compose, Node and pnpm as used by the repository, `uv` at the version required by `apps/api/pyproject.toml`.
- Once: `./setup.sh` (creates `apps/api/.env`).

## Set up

```bash
# API, database, Redis, worker and beat (API on :8000)
docker compose -f docker-compose-local.yml up -d --build

# Apply the feature's migration
docker compose -f docker-compose-local.yml exec api uv run python manage.py migrate

# Web (:3000) and admin (:3001)
pnpm install
pnpm dev
```

Seed by hand through the UI:

- Workspace `acme` with five people: **Ada** (workspace admin), **Ben** (member, lead of project KF), **Cy** (member), **Dee** (member, to become billing manager), **Gus** (guest).
- Projects **KF** (time tracking on, `guest_view_all_features` off, lead Ben, client "Kestrel") and **NR** (time tracking on, lead Cy), and **OFF** (time tracking off). Cy is in KF and NR; Ben only in KF; Gus is a guest in KF and created work item KF-2 only.

## Automated checks

```bash
# Backend: whole suite, or only the feature's tests
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k time_tracking
docker compose -f docker-compose-test.yml down -v

# Migration lockfile matches the migration graph
git diff --exit-code apps/api/migrations_lockfile.txt

# Frontend
pnpm check
pnpm turbo run test --filter=@plane/utils --filter=@plane/services
pnpm --filter=@plane/i18n sync:check
```

Expected: all green. The backend feature tests include the access matrix (SC-004, SC-005), the approval race tests (SC-006), the feed-fetch tests (SC-008) and the export content tests (SC-003).

## Manual scenarios

Each scenario lists the action and the expected outcome. "Refused" means the stated error code from [contracts/app-api.md](./contracts/app-api.md).

### 1. Log time on a work item (User Story 1)

1. As Cy open KF-1, start the timer: the header chip shows `KF-1` and counts up. Open the app in a second browser: same timer.
2. Stop, edit the duration, save: one entry appears on the Time tab, newest first, with the totals bar updated.
3. Log time manually with `1h 30m`, then `1.5`, then `90m`: three 90-minute entries.
4. Start a timer on KF-1, then on NR-1: the KF-1 timer is saved as an entry and the NR-1 timer runs.
5. Try to log time on a work item in **OFF**: refused with `time_tracking_disabled`.
6. As Gus open KF-1 by URL and call its time-entries route: `404 work_item_not_found`, the same body as for a random UUID. On KF-2 Gus can log time.
7. As Cy try to create an entry with Ben's `user_id`: refused. As Ben (project admin of KF) log time for Cy on KF-1: accepted; the activity names both.
8. As Cy and as Ben, inspect the Time tab network response: no `value`, rate or currency key. As Ada: `value` present once a rate exists (scenario 4).

### 2. Weekly timesheet (User Story 2)

1. As Cy open **Time**: the current week shows KF-1 and NR-1 rows with the hours from scenario 1.
2. Add a row by pasting an NR work-item link, then `KF-3`, then a UUID: rows appear with identifier, title, state, priority, project.
3. As Gus paste `KF-1`, a link to KF-1 and a made-up identifier: the same "not found" message each time and identical response bodies.
4. Type `2` in an empty cell, reload, type `3`: one timesheet-origin entry, now 180 minutes.
5. In a cell holding a 90-minute timer entry type `1`: refused with `below_logged_time` and a pointer to the entry. Type `2`: accepted, the timesheet-origin entry is 30 minutes.
6. Import a CSV with one valid line, one line for a work item in **OFF**, one for a work item Cy cannot open and one with 30 hours: one imported, three failed with per-line codes.
7. Remove Cy from NR: the NR row shows hours only, no title, read-only.

### 3. Submit and approve (User Story 3)

1. As Cy (most minutes in KF) the timesheet shows "Goes to: Ben". Submit: Ben gets an in-app notification and an email, neither containing amounts.
2. As Ben submit his own week (main project KF, which he leads): it goes to the default approver, or to workspace admins if none is set.
3. As Cy add an entry to the submitted week: accepted; Ben's card shows "changed after submission".
4. As Ben open Cy's card, then as Cy change an entry, then as Ben click Approve: refused with `timesheet_changed`, the card reloads. Approve again: the week and all entries are approved.
5. As Cy try to edit, delete, add, or move an entry into or out of the approved week, from the Time tab, the grid, the import and the public API: each refused with `timesheet_approved`.
6. As Ada try to approve her own submitted week: refused with `own_timesheet`.
7. Reject a week without a reason: refused. With a reason: back to draft, owner notified.
8. Approve selected over three weeks, one of them stale: two approved, one refused, results listed per week.
9. As Ben try to delete KF-1 (has approved time): refused with `approved_time_exists`. As Ada delete project KF: refused.
10. As Ada reopen Cy's approved week: back to submitted. As Ben: refused.

Race check (automated in the suite; to see it by hand run both at once):

```bash
# Terminal A: approve with the current version. Terminal B: add an entry to the same week.
# Expected: exactly one succeeds; an approved week never contains the new entry.
```

### 4. Rates (User Story 4)

1. As Ada toggle Billing manager for Dee in Settings, Members. As Dee open **Time, Rates**: allowed.
2. As Cy call the billing-manager grant route for himself, and send extra keys on the member-update and profile routes: all refused, nothing changes.
3. Enter for Cy a default rate effective 1 January and another effective 1 March, and a KF override. As Ada check entry values dated February, March, in KF and in NR: each uses the right rate.
4. Revoke Dee's permission while her Rates page is open; her next request is refused.

### 5. Reports (User Story 5)

1. As Ben run Hours by project: only KF. As Ada and Dee: KF and NR with Value, Cost, Margin. As Gus: his own time only.
2. As Dee open a saved report, then immediately as Ben open the same link: Ben gets KF only, no monetary keys, and his own "Computed at".
3. Open the same saved report as two members with identical project membership within ten minutes: identical figures and identical "Computed at".
4. As Cy try to rename Dee's saved report: refused.

### 6. Exports (User Story 6)

1. With one approved and one submitted week in the month, as Dee run a billing export for client "Kestrel": the file has only approved billable lines; amounts equal hours times the rate in effect.
2. Add an entry whose description is `=HYPERLINK("http://x","y")`, get it approved, export, open in a spreadsheet: the cell shows the text.
3. Remove Cy's rates and export: Cy's lines are listed as unpriced, not as zero.
4. Copy the download address, revoke Dee's permission, request it again as Dee: refused. As Ben list or run exports: refused.
5. Mark the export as sent, then as Ada try to reopen a covered week: refused with `week_in_sent_export`.
6. Run a payout export for people with rates in two currencies: two files.

### 7. Calendar suggestions (User Story 7)

1. Save a public feed address with a timed event titled "KF-1 sync", an all-day event and a "free" event: one suggestion, pre-filled with KF-1; the panel shows only the host.
2. Click the suggestion: a calendar-origin entry for that day with the event's duration; the suggestion disappears and does not return after Sync now.
3. Sync now twice within a minute: the second is refused with `sync_rate_limited`.
4. Save each of these and expect `feed_address_not_allowed` or a generic failure with no excerpt, and no request reaching the target (watch a listener on the host):
   - `http://127.0.0.1:8000/`, `http://localhost/`, `http://169.254.169.254/latest/meta-data/`, `http://10.0.0.5/`, `http://[::1]/`, `http://[::ffff:127.0.0.1]/`
   - a public address that redirects to `http://127.0.0.1:8000/`
   - a host name that resolves to a private address
   - `file:///etc/passwd`, `ftp://example.com/x`
5. Save a public address that returns an HTML page: the panel shows status and the first 2 KB as plain text; markup is not rendered.
6. Search the API, worker and beat logs for the feed's path and token: no occurrence.
7. Make the feed fail ten times: it is paused and the owner is notified; Sync now resumes it.
8. Disconnect: address and unconverted suggestions are gone, the converted entry remains.
9. Self-managed only: enable internal calendar servers in the admin app, list a private host in workspace settings, and read a feed from it: suggestions appear; on failure only a status is shown, no excerpt. Listing `127.0.0.1` or `169.254.0.0/16` is refused. With `IS_SELF_MANAGED` false the setting is absent and refused.

### 8. Settings (User Story 8)

1. Set rounding to 15 minutes and save a 22-minute timer: 15 minutes. Set to 1: 22.
2. Set a default approver: guests and inactive members are not offered and are refused by the route.
3. As Cy call the workspace time-settings update route: refused.
4. Set KF's Billable by default to off: new entries default to non-billable.
5. In the admin app turn the feature off: the Time item disappears, every time-tracking route answers `time_tracking_unavailable`, the database rows are unchanged. Turn it on again: data is back.

## Performance check (SC-007)

```bash
# Seed 2 million entries, then time 60 concurrent openings of a saved report
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m slow -k time_report
```

Expected: 95th percentile under 1.5 seconds; one computation per entitlement; identical figures for viewers with the same access.
