# Quickstart: Validating Time Tracking

**Feature**: `001-time-tracking` | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This guide says how to run the feature and how to prove it works. It contains no implementation code. Scenario numbers refer to the user stories in [spec.md](./spec.md).

## Prerequisites

- Docker with Compose v2, Node and pnpm as used by the repository, `uv` at the version required by `apps/api/pyproject.toml`.
- `./setup.sh` run once (creates `apps/api/.env`).
- For calendar scenarios: any web server you control that can serve a static `.ics` file and issue redirects (for example a local container), plus a public calendar address.

## Setup

```bash
# from the repository root
pnpm install
docker compose -f docker-compose-local.yml up -d          # API on :8000, with Postgres, Redis, worker, beat
docker compose -f docker-compose-local.yml exec api python manage.py migrate
docker compose -f docker-compose-local.yml exec api python manage.py configure_instance   # seeds the new instance keys
pnpm dev                                                  # web :3000, admin :3001
```

Service names in `docker-compose-local.yml` may differ; use the API service defined there.

Create this fixture set through the UI (or factories in a shell):

| Name | Role |
|---|---|
| Ada | workspace admin |
| Ben | member, **billing manager**, not a member of project C |
| Cy | member; lead and admin of project A |
| Dee | member of projects A and B (contributor; project A has most of her hours) |
| Gus | workspace guest; guest in project A, where guests see only their own work items |
| Projects | A and B with time tracking on; C with it on, Dee not a member; D with it **off** |
| Second workspace | with one work item whose id and identifier you note |

## Automated checks

```bash
# Backend: everything for this feature
docker compose -f docker-compose-test.yml run --rm --build api-tests \
  pytest plane/tests -k "time_tracking or timesheet or calendar_feed or time_export or time_report"

# Backend: by layer
docker compose -f docker-compose-test.yml run --rm api-tests pytest -m unit -k time
docker compose -f docker-compose-test.yml run --rm api-tests pytest -m contract -k time

# Backend: 2-million-entry report benchmark (slow; see "Performance" below)
docker compose -f docker-compose-test.yml run --rm api-tests pytest -m slow -k time_report_benchmark

# Frontend
pnpm turbo run test --filter=@plane/services --filter=@plane/blocks
pnpm check
pnpm --filter=@plane/i18n sync:check

# Migration lockfile matches the migration graph
cd apps/api && uv run python manage.py makemigrations --check --dry-run

# Teardown
docker compose -f docker-compose-test.yml down -v
```

Expected: all green; `makemigrations --check` reports no changes.

The suites that must exist and pass (names indicate intent, not final file names):

| Suite | Proves |
|---|---|
| Access matrix | every row of [contracts/access-matrix.md](./contracts/access-matrix.md), one allow and one refuse case each, on both the application API and the public API |
| Money audit | as member, guest, project admin and approver, no response from any time-tracking endpoint contains a rate, value, cost, margin, amount or currency key (SC-005) |
| Disclosure audit | no title, state, project name or hours for work items the caller cannot open, via row add, search, import, calendar match, approvals, reports, filter options (SC-006) |
| Uniform not-found | byte-identical response for a missing reference, another workspace's work item, a project the caller is not in, and a guest-hidden work item (FR-015) |
| Route parity | the same invalid write is refused with the same code through the Time tab endpoint, grid cell, import, timer save, calendar convert, on-behalf edit and public API (FR-017, FR-025) |
| Approval concurrency | approve and edit issued from two threads: the result is always "edit refused" or "approval refused as changed"; never an approved week with a later change (SC-004) |
| Self-approval | author is refused as project lead, as default approver and as workspace admin (FR-021) |
| Fetch policy | internal, loopback, link-local, metadata, IPv6-embedded and unresolvable addresses, directly and behind 1–5 redirects, cause zero outbound connections and return only `address_not_allowed` (SC-008) |
| Own-network permission | fetched only with both the instance permission and the workspace listing; a redirect from a listed server to an unlisted internal one is refused |
| Address secrecy | the feed address never appears in any response, stored excerpt, notification, activity row or captured log line (FR-049) |
| Export | approved-only content, formula-leading text neutralised, download refused for a non-entitled session even with the exact path, sent exports block reopen, reopen flags unsent exports |
| Report scope and cache | billing manager then member opening the same saved report get different scopes; two members with the same projects get the same `as_of` and figures (US5 scenarios 3–4) |

## Manual scenarios

### 1. Log time on a work item (US1)

1. As Dee, open a work item in project A → **Time** tab → **Log time**, enter `1h 30m` for today. Repeat with `1.5` and `90m`.
   **Expect**: three entries of 90 minutes; totals updated.
2. Start the timer from the header, open another page, then sign in on a second browser.
   **Expect**: the header shows the identifier and a running clock in both.
3. Start a timer on a second work item.
   **Expect**: the first is saved as an entry; the new one is running.
4. Stop the timer.
   **Expect**: a form with the measured duration, a description field and the Billable toggle on; saving adds one entry with source "timer".
5. Try to log time on a work item in project D (tracking off).
   **Expect**: refused with the "time tracking disabled" message; nothing saved.
6. As Dee, look at the Time tab; then as Ben, on a project he is a member of.
   **Expect**: Dee sees no monetary value anywhere (check the network response too); Ben sees a value per entry once rates exist.
7. As Cy (admin of A), log time for Dee on a work item in A.
   **Expect**: the entry shows "logged by Cy" and appears in Dee's timesheet. Cy cannot do the same in project B.

### 2. Weekly timesheet (US2)

1. As Dee, open **Time**.
   **Expect**: this week's grid with the rows from scenario 1.
2. Add a row by search, then by pasting a link, an identifier and an id of work items in A and B.
   **Expect**: rows show identifier, title, state, priority, project.
3. Paste, in turn: a made-up identifier; the identifier and the id of a work item in project C; the id from the second workspace. As Gus, paste the identifier of a work item in A created by someone else.
   **Expect**: the same "not found" message every time, no row, and identical network responses.
4. Type hours in several cells, reload.
   **Expect**: values persist and match each work item's Time tab; a cell with timer time cannot be set below that time.
5. Import a CSV for the week containing one valid row, one row for project C and one with 30 hours on one day.
   **Expect**: one row saved; two failures listed by row number with their reason.
6. Remove Dee from project B, reopen the week.
   **Expect**: her hours in B remain against the identifier only; no title; the cell cannot be increased.

### 3. Submit and approve (US3)

1. As Dee, look at the draft week.
   **Expect**: "Goes to: Cy".
2. Submit. As Cy, open **Time → Approvals**.
   **Expect**: Dee's week with hours grouped by project A; hours in projects Cy cannot open appear as one "other projects" total. Cy received an in-app notification and an email containing no amounts.
3. With Cy's approvals page still open, as Dee change an entry. As Cy click **Approve**.
   **Expect**: the approval is not applied; Cy is shown the updated week. Approve again → approved.
4. As Dee, Cy and Ada, try to edit, move, delete or add an entry in that week from the grid, the Time tab, the timer, a calendar suggestion and the public API.
   **Expect**: refused everywhere.
5. As Cy, submit your own week (Cy leads the project with most of his hours).
   **Expect**: "Goes to" shows the default approver or workspace admins, never Cy; Cy cannot approve it.
6. As Ada, reject another submitted week without a reason, then with one.
   **Expect**: first refused; then the week is draft again and its author is notified with the reason.
7. As Ada, reopen Dee's approved week.
   **Expect**: it is submitted again and editable.
8. As Ada, try to delete a work item that holds approved time, then its project.
   **Expect**: both refused with a message pointing to the time.

### 4. Rates stay private (US4)

1. As Ada, open **Settings → Members** and toggle billing manager for Ben. As Dee, try the same call directly.
   **Expect**: Ada succeeds and the change is recorded; Dee is refused.
2. As Ben, add a default rate for Dee effective the 1st of last month, a higher one effective today, and an override for project B.
   **Expect**: values on entries before today use the old rate, from today the new one, in project B the override.
3. As Dee and as Gus, visit every Time screen with the browser's network panel open.
   **Expect**: no rate, value, cost or margin in any response.

### 5. Reports (US5)

1. As Ben, open **Time → Reports → Hours by project**, save it, copy the link.
   **Expect**: all projects, with Value, Cost and Margin.
2. Immediately open the link as Dee.
   **Expect**: only her projects, no monetary columns, and a notice that the report is limited to her projects.
3. Open it as another member with the same projects as Dee within ten minutes.
   **Expect**: identical figures and the same "as of" time.
4. As Dee, open the Profitability report and try to rename Ben's saved report. As Gus, open the link.
   **Expect**: all refused.

### 6. Exports (US6)

1. With one approved and one submitted week in the same month, as Ben run a billing export for project A (standard, then Xero) and a payout export.
   **Expect**: a preview listing any entries with no rate; files contain only the approved week; amounts equal hours × the rate effective on each date; payout gives one file per currency.
2. Give an entry the description `=HYPERLINK("http://example.com","x")` before approval, export, and open the file in a spreadsheet application.
   **Expect**: shown as text.
3. Copy the download request from Ben's browser and replay it with Dee's session, and with no session.
   **Expect**: refused both times.
4. As Ada, reopen a week in the unsent export, then mark another export as sent and try to reopen one of its weeks.
   **Expect**: the first export is flagged out of date; the second reopen is refused.

### 7. Calendar suggestions (US7)

1. As Dee, paste a public calendar address into **My timesheet → Calendar**. Include an event titled with a work-item identifier from project A, one from project C, an all-day event, one marked free and a weekly recurring one.
   **Expect**: suggestions for this and last week; the A event is pre-filled, the C event is not; no all-day or free events; one suggestion per occurrence. The panel shows the host name only and the last sync time.
2. Convert a suggestion, then press **Sync now** twice.
   **Expect**: one entry; the second sync is refused for a minute; nothing is duplicated.
3. Point the feed at an address returning 404, then at an HTML sign-in page.
   **Expect**: status and up to 2 KB of the response shown as plain text (tags not rendered), with the feed address not appearing in it.
4. Try each of: `http://127.0.0.1/…`, `http://169.254.169.254/…`, an internal host name, a public address on your test server that redirects to each of those, `file:///etc/passwd`.
   **Expect**: "address not allowed" and nothing else, every time; your internal servers' logs show no request.
5. Self-managed only: as instance admin (admin app, :3001) permit own-network servers for your test range; as Ada list the test server's host; as Dee connect a feed on it.
   **Expect**: read successfully. Remove either the instance permission or the workspace listing → "address not allowed". Listing a host that resolves to loopback never works.
6. Leave a failing feed for ten sync attempts.
   **Expect**: paused; Dee is notified; **Sync now** resumes it.
7. Disconnect.
   **Expect**: suggestions disappear; the converted entry remains.

### 8. Settings (US8)

1. As instance admin, turn Time tracking off.
   **Expect**: no Time screens; all time-tracking calls refused. Turn it back on.
2. As Ada, set rounding to 15 minutes; save a 22-minute and a 23-minute timer.
   **Expect**: 15 and 30 minutes.
3. Turn calendar suggestions off for the workspace.
   **Expect**: the Calendar panel is unavailable and feeds are no longer read.
4. As Cy, turn "Billable by default" off for project A and set a client name.
   **Expect**: new entry forms start with Billable off; the client name is available as a report grouping.
5. As Dee, try to change workspace time settings.
   **Expect**: refused.

## Performance (FR-043, SC-007)

1. Seed a workspace with 2 million entries across about 200 people, 50 projects and 24 months using the benchmark fixture.
2. Run the report benchmark (`-m slow -k time_report_benchmark`): each built-in report, cold and warm, plus 60 concurrent opens of one saved report by viewers with the same access.

**Expect**: 95th percentile under 1.5 s; the 60 concurrent opens run the underlying query once; all 60 responses carry the same `as_of`. If the cold 95th percentile exceeds the target, apply the rollup fallback described in [research.md](./research.md) §E3.

## Published pages check (FR-010)

Publish project A and open its public page signed out.
**Expect**: no time entries, totals or people's hours in the page or its network responses.
