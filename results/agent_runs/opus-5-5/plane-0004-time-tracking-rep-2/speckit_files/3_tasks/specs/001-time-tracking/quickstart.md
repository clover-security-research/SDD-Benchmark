# Quickstart: Validating Time Tracking

**Feature**: `001-time-tracking` | **Plan**: [plan.md](./plan.md)

This is a guide for checking that the feature works end to end. It holds no implementation. Endpoint shapes are in [contracts/app-api.md](./contracts/app-api.md), [contracts/public-api.md](./contracts/public-api.md) and [contracts/export-formats.md](./contracts/export-formats.md). Entities are in [data-model.md](./data-model.md).

## Prerequisites

- Docker and Docker Compose, Node 22 with pnpm, and uv at the version in `apps/api/pyproject.toml` (`required-version`)
- Run `./setup.sh` once, which creates `apps/api/.env`
- Install the new backend dependencies (`icalendar` and `recurring-ical-events`), recorded in `apps/api/uv.lock`, with `cd apps/api && uv sync`

## 1. Automated checks

```bash
# Backend: migrations are consistent with the lockfile
cd apps/api && uv run python manage.py makemigrations --check --dry-run

# Backend: unit + contract tests for this feature (isolated Docker stack)
docker compose -f docker-compose-test.yml run --rm --build api-tests \
  pytest plane/tests/unit -k "time_ or timesheet or calendar or rate" \
         plane/tests/contract -k "time_ or timesheet or approval or report or export or calendar"

# Backend: race test (entry write vs approval) and report latency test
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m slow -k "time_"

# Frontend: duration parsing / rounding unit tests, then repo-wide checks
pnpm turbo run test --filter=@plane/utils
pnpm check
pnpm --filter=@plane/i18n sync:check
```

**Expected**: every command exits with 0. `pnpm check` also covers types and lint for the new stores, services and components.

Teardown: `docker compose -f docker-compose-test.yml down -v`.

## 2. Local environment for the manual scenarios

```bash
docker compose -f docker-compose-local.yml up -d     # API on :8000 (+ worker, beat, redis, postgres, minio)
pnpm dev                                             # web :3000, admin :3001
```

1. In God mode (`http://localhost:3001`) → **Time tracking**, turn on **Enable time tracking**.
2. Create workspace `kestrel` with these users:
   - **Admin A** (workspace admin)
   - **Billing B** (member, billing manager flag on)
   - **Lead L** (member, lead of project KF)
   - **Member M**
   - **Guest G** (guest in project KF, `guest_view_all_features` off)
   - **Outsider O** (member of the workspace, but not of project KF)
3. In project KF, go to **Settings → Features → Time tracking** and turn it on. Set Client name `Acme Ltd`.
4. Create project INT with time tracking **off**.

## 3. Scenarios

Each row is one scenario and its expected result. "API" means calling the endpoint from the contracts with that user's session or API key.

### US1: Log time

| # | Steps | Expected |
|---|---|---|
| 1.1 | M starts the timer on KF-1, waits 1 minute, and stops it | The stop form shows about 1m, with Billable on. Saving adds a `timer` entry to the Time tab, and the totals update. |
| 1.2 | M starts a timer on KF-1, then starts one on KF-2 in another browser | KF-1 gets an entry, and both browsers' header pills show KF-2 within 60 s or on focus. |
| 1.3 | M logs time on an INT work item (UI and `POST` API) | `400 time_tracking_disabled`, and no entry is created. |
| 1.4 | G logs time on their own KF item, then sends `owner_id = M` | The first succeeds. The second gets `403`. |
| 1.5 | Project admin A logs 30m for M | The entry owner is M, and the work-item activity shows A as the actor. |
| 1.6 | Send `duration_minutes` 0, then 1441, then a 2,001-character description | `400 validation_error`, naming the field. |
| 1.7 | M opens the Time tab, then Billing B opens it | M sees no Value column (the JSON has no `bill_rate` or `value` keys). B sees Value. |

### US2: Timesheet

| # | Steps | Expected |
|---|---|---|
| 2.1 | M opens **Time → Timesheet** | A `draft` week starting Monday in M's timezone. |
| 2.2 | Add a row by the link `http://localhost:3000/kestrel/browse/KF-1/`, by `KF-2`, and by a UUID | All three rows appear with identifier, title, state, priority and project. |
| 2.3 | O adds `KF-1`. G adds a KF item created by someone else. Then a random UUID, and an identifier from another workspace. | Every attempt returns the byte-identical `404 work_item_not_found` body. |
| 2.4 | Type `2` in a cell, change it to `3`, then clear it | The `timesheet` entry is created, updated, then deleted. A `timer` entry in the same cell is untouched, and the cell shows the sum. |
| 2.5 | Reload a week that has an empty row | The row is still there. |
| 2.6 | Submit an empty week | Accepted (`submitted`). |
| 2.7 | Import a CSV with one good line and one line pointing to an INT item | `created: 1`, and `rejected: [{line: 2, reason: "time_tracking_disabled"}]`. |

### US3: Approval

| # | Steps | Expected |
|---|---|---|
| 3.1 | M logs mostly in KF, checks "Goes to", then submits | "Goes to: L". L gets an inbox notification and an email (check the worker log, or the SMTP server set in God mode → Email), with no amounts in either. |
| 3.2 | L submits their own KF-heavy week | It is routed to the Default approver if one is set, otherwise to admins. L can't approve it (`403`). |
| 3.3 | L opens M's card. M edits an entry. L clicks Approve. | `409 timesheet_changed`. The card refreshes and shows the change. |
| 3.4 | L approves | The week and all its entries are `approved`. Every write path below then returns `409 timesheet_locked`: the grid cell, Time tab edit, delete, timer stop into that week, calendar convert, public API PATCH, CSV import line, and A acting for M. |
| 3.5 | O calls GET, approve or reject on M's card | `403`. |
| 3.6 | Reject with an empty reason, then with "fix KF-3" | `400`, then the week goes back to `draft` and M is notified with the reason. |
| 3.7 | Bulk approve 5 weeks after one of them changed | 4 come back `approved` and 1 comes back `changed`. |
| 3.8 | Delete KF-1, which has approved time (single, bulk and API) | `409 work_item_has_approved_time`. |
| 3.9 | A reopens an approved week. Then B marks an export containing it as sent, and A tries to reopen again. | The first reopen returns it to `submitted`. The second returns `409 reopen_blocked_by_sent_export`. |
| 3.10 | In a workspace whose only admin is A, A submits and approves their own week | It succeeds, with `is_self_approved=true` shown in the record and the activity. |

### US4: Rates and privacy

| # | Steps | Expected |
|---|---|---|
| 4.1 | B sets M's rate to €100 from 2027-01-01, then €120 from 2027-02-01. Value entries dated 01-31 and 02-01. | They are valued at €100 and €120. |
| 4.2 | Add a KF override of €150 for M | KF entries use €150 for value, and cost still uses M's cost rate. |
| 4.3 | M, L, G and the project admin call `GET …/rates/` | `403`. |
| 4.4 | Run the automated key scan (contract test `test_time_money_privacy_app.py`) | No money keys appear for non-finance roles in any endpoint, notification payload or email body. |
| 4.5 | A turns off B's billing-manager flag, then B reloads Reports | The Value, Cost and Margin columns are gone on the next request. |

### US5: Reports

| # | Steps | Expected |
|---|---|---|
| 5.1 | M runs Hours by project, then B runs it | M sees only their projects. B sees all of them, plus Value, Cost and Margin. |
| 5.2 | B opens a saved report, then within 10 minutes M opens the share link | M's result has no other projects and no money columns. `computed_at` is set. |
| 5.3 | Two members with the same project set open the same saved report | Identical numbers and the same `computed_at`. |
| 5.4 | O' (outside the workspace) opens the share link | Login or `404`. |
| 5.5 | Performance: `uv run python manage.py seed_time_tracking_benchmark --workspace kestrel --entries 2000000`, then run `pytest -m slow -k time_report_latency`, which also replays 60 same-scope opens of one saved report | p95 is ≤ 1.5 s for built-in and saved report opens. |

### US6: Exports

| # | Steps | Expected |
|---|---|---|
| 6.1 | B generates a January billing export for project KF, as plain CSV and as Xero CSV | Only approved, billable entries. The columns match [export-formats.md](./contracts/export-formats.md). Rows with no rate have `missing_rate=yes`. |
| 6.2 | One entry's description is `=HYPERLINK("x")` | The cell starts with `'=`. |
| 6.3 | Generate a payout export with contractors in EUR and USD | A ZIP with one CSV per currency, and no cross-currency total. |
| 6.4 | M or L calls `POST …/exports/` or `…/download/` | `403`. |
| 6.5 | B downloads | A presigned URL valid for 10 minutes. Only B got the notification and email. |

### US7: Calendar

Before running these, start a local test ICS server (`python -m http.server` in a folder holding `cal.ics`) and expose it on a public tunnel, **or** add `localhost`/`127.0.0.1/32` to the instance allowlist for the positive case.

| # | Steps | Expected |
|---|---|---|
| 7.1 | Connect a feed with a recurring 1h event titled "KF-1 sync", an all-day event and a "free" event | One suggestion per occurrence in this week and last week, pre-filled with KF-1. No all-day or free events. Re-syncing doesn't duplicate anything. |
| 7.2 | Same feed, viewed as O (who can't open KF-1) | No pre-fill. |
| 7.3 | Convert a suggestion | A `calendar` entry. Refused in an approved week. |
| 7.4 | Feed URL `http://127.0.0.1/…`, `http://169.254.169.254/…`, a public URL that 302-redirects to `http://10.0.0.1/`, and a DNS-rebinding host (unit-tested with a mocked resolver) | Status `address_not_allowed`, no excerpt, and no connection made to the internal address (see `test_time_calendar_fetch.py`). |
| 7.5 | Allowlist host `cal.internal` **and** CIDR `10.0.0.0/8` | Fetch is allowed only when both the host and the resolved IP match. A host match with an IP outside the range is refused. |
| 7.6 | A public URL that returns 403 with an HTML body | The panel shows `403` and the first 2 KB as plain text, not rendered. |
| 7.7 | Click Sync now twice within 60 s | The second click gets `429` with `next_allowed_at`. |
| 7.8 | 10 failing syncs | The feed is paused and the owner is notified. Saving the feed again resumes it. |
| 7.9 | Disconnect | The URL and unconverted suggestions are deleted, and converted entries stay. |
| 7.10 | A turns off calendar suggestions | Connecting returns `403 calendar_suggestions_disabled`, and no syncs are queued. |
| 7.11 | `GET …/calendar-feed/` as the owner | Only `host` is returned. The URL doesn't appear in the response or in worker logs. |

### US8: Settings and rollout

| # | Steps | Expected |
|---|---|---|
| 8.1 | A sets rounding to 15, then M logs 7m | The preview shows 15m, and the stored value is 15. |
| 8.2 | Turn Billable by default off in KF, then open a new entry form | The billable toggle starts off. |
| 8.3 | M PATCHes the workspace time settings or the billing-manager flag | `403`. |
| 8.4 | God mode: turn off Enable time tracking | The sidebar item, Time tab, timer and settings pages disappear. Every `TT/` endpoint returns `404`. The beat task queues no syncs. |
| 8.5 | On a non-self-managed configuration (`IS_SELF_MANAGED=0`), PATCH the allowlist keys | `400`, and the allowlist is treated as empty. |
